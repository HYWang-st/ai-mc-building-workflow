"""离线地形勘探与自动选址。

流程：编译并运行 Terrain.java（只读客户端，在临时目录生成世界）→ 逐列表层数据
→ 滑窗评分选候选址 → 地形图 PNG + 选址报告 Markdown + sites.json。
所有结果写入 projects/<id>/survey/，不修改项目外文件。
"""
import csv
import gzip
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402
from projects import now  # noqa: E402

STUDIO = Path(__file__).resolve().parent
BOX_LIMIT = 1024 * 1024

BIOME_ZH = {
    'plains': '平原', 'sunflower_plains': '向日葵平原', 'forest': '森林', 'flower_forest': '繁花森林',
    'birch_forest': '白桦森林', 'old_growth_birch_forest': '古白桦林', 'dark_forest': '黑森林',
    'jungle': '丛林', 'sparse_jungle': '稀疏丛林', 'bamboo_jungle': '竹林', 'savanna': '热带草原',
    'savanna_plateau': '热带高原', 'windswept_savanna': '风袭热带草原', 'desert': '沙漠',
    'badlands': '恶地', 'eroded_badlands': '侵蚀恶地', 'wooded_badlands': '疏林恶地',
    'snowy_plains': '雪原', 'snowy_taiga': '积雪针叶林', 'taiga': '针叶林', 'old_growth_pine_taiga': '古松林',
    'old_growth_spruce_taiga': '古云杉林', 'ice_spikes': '冰刺之地', 'grove': '雪林',
    'snowy_slopes': '积雪坡地', 'frozen_peaks': '冰峰', 'jagged_peaks': '尖峰', 'stony_peaks': '石峰',
    'meadow': '草甸', 'cherry_grove': '樱花林', 'swamp': '沼泽', 'mangrove_swamp': '红树林沼泽',
    'ocean': '海洋', 'deep_ocean': '深海', 'warm_ocean': '暖水海洋', 'cold_ocean': '冷水海洋',
    'frozen_ocean': '冻洋', 'river': '河流', 'beach': '沙滩', 'snowy_beach': '积雪沙滩',
    'stony_shore': '石岸', 'lush_caves': '繁茂洞穴', 'dripstone_caves': '溶洞', 'deep_dark': '深暗之域',
    'mushroom_fields': '蘑菇岛', 'pale_garden': '苍白花园', 'stony_peaks_placeholder': '石峰',
}


STRUCTURE_ZH = {
    'village_plains': '平原村庄', 'village_desert': '沙漠村庄', 'village_savanna': '热带草原村庄',
    'village_snowy': '雪原村庄', 'village_taiga': '针叶林村庄', 'mineshaft': '废弃矿井',
    'mineshaft_mesa': '恶地废弃矿井', 'trail_ruins': '古迹废墟', 'ocean_ruin_cold': '冷水海底废墟',
    'ocean_ruin_warm': '暖水海底废墟', 'shipwreck': '沉船', 'shipwreck_beached': '搁浅沉船',
    'ruined_portal': '废弃传送门', 'ruined_portal_nether': '废弃传送门（下界）', 'trial_chambers': '试炼密室',
    'stronghold': '要塞', 'ancient_city': '远古城市', 'pillager_outpost': '掠夺者前哨站',
    'woodland_mansion': '林地府邸', 'desert_pyramid': '沙漠神殿', 'jungle_pyramid': '丛林神庙',
    'swamp_hut': '沼泽小屋', 'igloo': '雪屋', 'bastion_remnant': '堡垒遗迹', 'fortress': '下界要塞',
    'end_city': '末地城', 'monument': '海底神殿', 'mansion': '林地府邸', 'buried_treasure': '埋藏的宝藏',
}


def biome_label(biome):
    return BIOME_ZH.get(biome, biome)


def structure_label(name):
    key = (name or '').removeprefix('minecraft:')
    return STRUCTURE_ZH.get(key, key)


def biome_color(biome, cover, wet):
    if wet:
        return (46, 130, 168)
    name = biome or ''
    if name in ('desert',):
        return (222, 200, 138)
    if 'badlands' in name:
        return (184, 104, 72)
    if name in ('snowy_plains', 'ice_spikes', 'snowy_slopes', 'frozen_peaks', 'jagged_peaks', 'snowy_beach', 'grove'):
        return (226, 233, 238)
    if 'jungle' in name:
        return (74, 128, 68)
    if name in ('forest', 'flower_forest', 'birch_forest', 'old_growth_birch_forest', 'dark_forest', 'taiga',
                'old_growth_pine_taiga', 'old_growth_spruce_taiga', 'snowy_taiga', 'pale_garden'):
        return (96, 142, 82)
    if name in ('savanna', 'savanna_plateau', 'windswept_savanna'):
        return (154, 150, 84)
    if name == 'cherry_grove':
        return (206, 168, 182)
    if 'swamp' in name:
        return (92, 118, 86)
    if name in ('beach', 'stony_shore'):
        return (210, 196, 152)
    if 'ocean' in name or name == 'river':
        return (54, 120, 160)
    if name in ('meadow', 'stony_peaks'):
        return (128, 158, 108)
    if cover and ('leaves' in cover or cover.endswith('_log')):
        return (86, 130, 74)
    return (130, 158, 102)


def validate_box(box):
    x, z, w, d = (int(v) for v in box)
    if w <= 0 or d <= 0:
        raise ValueError('宽和长必须为正')
    if x % 16 or z % 16 or w % 16 or d % 16:
        raise ValueError('起点 X、Z 与宽、长都必须按 16 格对齐')
    if w * d > BOX_LIMIT:
        raise ValueError(f'单次采样最多 {BOX_LIMIT:,} 列（如 1024×1024）')
    limit = 29999984
    if x < -limit or z < -limit or x + w > limit or z + d > limit:
        raise ValueError('超出世界水平边界')
    return x, z, w, d


def run_terrain(seed, box, dimension, workdir):
    """编译 Terrain.java 并在 workdir 生成 surface.csv 等文件。"""
    seed = int(seed)
    if not -2**63 <= seed < 2**63:
        raise ValueError('种子超出 64 位整数范围')
    x, z, w, d = validate_box(box)
    workdir = Path(workdir)
    src = STUDIO / 'Terrain.java'
    target = env.CACHE / 'terrain-classes'
    try:
        target.mkdir(exist_ok=True)
    except FileExistsError:
        pass
    stamp = target / 'Terrain.class'
    if not stamp.exists() or stamp.stat().st_mtime < src.stat().st_mtime:
        cp = env.classpath(work=target)
        proc = subprocess.run([env._java_tool('javac'), '-cp', cp, '-d', str(target), str(src)], cwd=target, capture_output=True, text=True)
        if proc.returncode:
            raise RuntimeError('Terrain.java 编译失败：\n' + (proc.stderr or proc.stdout)[-3000:])
    cp = env.classpath(work=target)
    (workdir / 'local.properties').touch()
    command = [env._java_tool('java'), '-Xmx4g', *env.JAVA_OPTS, '-cp', cp, 'Terrain',
               str(seed), str(x), str(z), str(w), str(d), dimension]
    log = workdir / 'gen.log'
    with log.open('w') as out:
        proc = subprocess.run(command, cwd=workdir, stdout=out, stderr=subprocess.STDOUT)
    if proc.returncode:
        tail = log.read_text(errors='replace')[-3000:]
        raise RuntimeError('Terrain.java 运行失败：\n' + tail)
    for name in ('surface.csv', 'structures.csv'):
        if not (workdir / name).is_file():
            raise RuntimeError('采样输出缺失 ' + name)
    with (workdir / 'surface.csv').open(encoding='utf-8') as fp:
        rows = sum(1 for _ in fp) - 1
    if rows != w * d:
        raise RuntimeError(f'采样列数不符：期望 {w*d}，实际 {rows}')
    return workdir


def store_survey(workdir, survey_dir, meta):
    survey_dir = Path(survey_dir)
    survey_dir.mkdir(parents=True, exist_ok=True)
    surface = survey_dir / 'surface.csv.gz'
    with (workdir / 'surface.csv').open('rb') as src, surface.open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as dst:
        shutil.copyfileobj(src, dst)
    for name in ('structures.csv', 'gen.log'):
        shutil.copyfile(workdir / name, survey_dir / name)
    (survey_dir / 'region.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')


def load_surface(survey_dir):
    survey_dir = Path(survey_dir)
    meta = json.loads((survey_dir / 'region.json').read_text())
    w, d = int(meta['width']), int(meta['length'])
    shape = (d, w)
    top = np.zeros(shape, np.int32)
    floor = np.zeros(shape, np.int32)
    wet = np.zeros(shape, np.uint8)
    cover = np.empty(shape, dtype=object)
    biome = np.empty(shape, dtype=object)
    material = np.empty(shape, dtype=object)
    with gzip.open(survey_dir / 'surface.csv.gz', 'rt', encoding='utf-8') as fp:
        reader = csv.DictReader(fp)
        x0, z0 = int(meta['x']), int(meta['z'])
        seen = 0
        for row in reader:
            i = int(row['z']) - z0
            j = int(row['x']) - x0
            if not (0 <= i < d and 0 <= j < w):
                raise ValueError('采样坐标超出 region 范围')
            top[i, j] = int(row['top'])
            floor[i, j] = int(row['floor'])
            wet[i, j] = int(row['wet'])
            cover[i, j] = row['cover']
            biome[i, j] = row['biome']
            material[i, j] = row['material']
            seen += 1
    if seen != w * d:
        raise ValueError(f'采样列数不符：{seen} != {w*d}')
    return meta, dict(top=top, floor=floor, wet=wet, cover=cover, biome=biome, material=material)


def _box_sum(a):
    return np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)


def _window_mean(integral, win, step):
    return (integral[win::step, win::step] - integral[:-win:step, win::step]
            - integral[win::step, :-win:step] + integral[:-win:step, :-win:step]) / (win * win)


def _sliding(values, win, step):
    from numpy.lib.stride_tricks import sliding_window_view
    return sliding_window_view(values, (win, win))[::step, ::step]


def analyze(survey_dir, window=65, top_n=8, step=16):
    """在已采样地形里寻找平整、干燥、少树的候选地块并写站点文件。"""
    survey_dir = Path(survey_dir)
    meta, data = load_surface(survey_dir)
    top = data['top']
    d, w = top.shape
    win = int(window)
    if win < 17 or win > min(w, d):
        raise ValueError(f'候选窗口 {win} 超出采样范围或过小（需 ≥17）')
    step = max(1, min(int(step), win))
    sea = 63
    wet = data['wet'].astype(bool)
    cover = data['cover']
    tree = np.zeros((d, w), bool)
    for i in range(d):
        for j in range(w):
            c = cover[i, j]
            if 'leaves' in c or c.endswith('_log') or c.endswith('_wood'):
                tree[i, j] = True
    gy, gx = np.gradient(top.astype(np.float64))
    slope = np.hypot(gx, gy)
    water = wet & (top <= sea + 1) if meta.get('dimension', 'overworld') == 'overworld' else wet
    integral_slope = _box_sum(slope)
    integral_water = _box_sum(water.astype(np.float64))
    integral_tree = _box_sum(tree.astype(np.float64))
    mean_slope = _window_mean(integral_slope, win, step)
    water_frac = _window_mean(integral_water, win, step)
    tree_frac = _window_mean(integral_tree, win, step)
    windows = _sliding(top, win, step)
    med = np.median(windows, axis=(-2, -1))
    p05 = np.percentile(windows, 5, axis=(-2, -1))
    p95 = np.percentile(windows, 95, axis=(-2, -1))
    mx = windows.max(axis=(-2, -1))
    mn = windows.min(axis=(-2, -1))
    relief = mx - mn
    nz, nx = med.shape
    ys = np.arange(nz) * step + win // 2
    xs = np.arange(nx) * step + win // 2
    biomes = data['biome'][np.ix_(ys, xs)]
    flat = 0.6 * np.clip(1 - relief / 28.0, 0, 1) + 0.4 * np.clip(1 - mean_slope / 1.2, 0, 1)
    dry = 1 - np.clip(water_frac, 0, 1)
    sparse = 1 - np.clip(tree_frac, 0, 1)
    score = 100 * (0.50 * flat + 0.30 * dry + 0.20 * sparse)
    score = np.where(water_frac > 0.25, score * 0.35, score)
    if meta.get('dimension') == 'nether':
        score = np.where(water_frac > 0.02, score * 0.3, score)

    structures = []
    struct_file = survey_dir / 'structures.csv'
    if struct_file.is_file():
        with struct_file.open(encoding='utf-8') as fp:
            for row in csv.DictReader(fp):
                x1, z1, x2, z2 = int(row['x1']), int(row['z1']), int(row['x2']), int(row['z2'])
                structures.append((row['id'], (x1 + x2) / 2, (z1 + z2) / 2))

    x0, z0 = int(meta['x']), int(meta['z'])
    order = np.argsort(score.ravel())[::-1]
    picked = []
    for flat_index in order:
        if len(picked) >= top_n:
            break
        iz, ix = divmod(int(flat_index), nx)
        cx, cz = x0 + xs[ix], z0 + ys[iz]
        if any(math.hypot(cx - p['centerX'], cz - p['centerZ']) < win * 1.05 for p in picked):
            continue
        biome = str(biomes[iz, ix])
        biome_mix = {}
        ib = data['biome'][iz * step:iz * step + win:4, ix * step:ix * step + win:4]
        for key in np.unique(ib):
            biome_mix[str(key)] = round(float(np.mean(ib == key)), 3)
        nearest = None
        for sid, sx, sz in structures:
            dist = round(math.hypot(cx - sx, cz - sz), 1)
            if nearest is None or dist < nearest['distance']:
                nearest = {'id': structure_label(sid), 'distance': dist}
        picked.append({
            'letter': chr(ord('A') + len(picked)),
            'x': int(x0 + ix * step),
            'z': int(z0 + iz * step),
            'centerX': int(cx),
            'centerZ': int(cz),
            'window': win,
            'surfaceY': int(round(float(med[iz, ix]))),
            'p05Y': int(p05[iz, ix]),
            'p95Y': int(p95[iz, ix]),
            'relief': int(relief[iz, ix]),
            'slope': round(float(mean_slope[iz, ix]), 2),
            'waterPct': round(float(water_frac[iz, ix]) * 100, 1),
            'treePct': round(float(tree_frac[iz, ix]) * 100, 1),
            'biome': biome,
            'biomeMix': biome_mix,
            'nearestStructure': nearest,
            'distanceToCenter': round(math.hypot(cx - (x0 + w / 2), cz - (z0 + d / 2)), 1),
            'score': round(float(score[iz, ix]), 1),
        })
    for i, site in enumerate(picked):
        site['name'] = f"{site['letter']} 号 · {biome_label(site['biome'])}"
        site['summary'] = (
            f"{site['window']}×{site['window']} 窗，台面 Y{site['surfaceY']}，高差 {site['relief']}，"
            f"水域 {site['waterPct']}%，树冠 {site['treePct']}%，{biome_label(site['biome'])}"
            + (f"，距 {nearest['id']} 约 {int(nearest['distance'])} 格" if (nearest := site['nearestStructure']) else '')
        )
    payload = {
        'schema': 1,
        'generatedAt': now(),
        'seed': meta.get('seed'),
        'version': meta.get('version'),
        'dimension': meta.get('dimension', 'overworld'),
        'box': [x0, z0, w, d],
        'window': win,
        'step': step,
        'note': '候选点由平坦度、水域占比、树冠占比综合评分；坐标为推算地形，不代表服务器内实测。',
        'sites': picked,
    }
    (survey_dir / 'sites.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
    render_map(survey_dir, meta, data, picked)
    write_report(survey_dir, meta, payload, data)
    return payload


def render_map(survey_dir, meta, data, sites, max_pixels=900):
    survey_dir = Path(survey_dir)
    top = data['top'].astype(np.float64)
    wet = data['wet'].astype(bool)
    biome = data['biome']
    cover = data['cover']
    d, w = top.shape
    rgb = np.zeros((d, w, 3), np.float64)
    palette = {}
    for i in range(d):
        for j in range(w):
            b = biome[i, j]
            if wet[i, j]:
                depth = max(0, 63 - int(top[i, j]))
                rgb[i, j] = (40, 108, 148) if depth > 12 else (61, 143, 178) if depth > 3 else (104, 175, 199)
            else:
                key = (b, cover[i, j])
                if key not in palette:
                    palette[key] = biome_color(b, cover[i, j], False)
                rgb[i, j] = palette[key]
    gy, gx = np.gradient(top)
    shade = np.clip(0.92 + 0.10 * gx - 0.14 * gy, 0.55, 1.35)
    shaded = np.clip(rgb * shade[..., None], 0, 255).astype(np.uint8)
    image = Image.fromarray(shaded, 'RGB')
    scale = min(1.0, max_pixels / max(d, w))
    out_w, out_h = max(1, round(w * scale)), max(1, round(d * scale))
    if scale < 1.0:
        image = image.resize((out_w, out_h), Image.Resampling.LANCZOS)
    footer = 34
    x0, z0 = int(meta['x']), int(meta['z'])
    caption = f"Seed {meta.get('seed')}  X {x0}..{x0 + w - 1}  Z {z0}..{z0 + d - 1}  {w}x{d}"
    canvas_w = max(out_w, 7 * len(caption) + 20)
    canvas = Image.new('RGB', (canvas_w, out_h + footer), (24, 28, 34))
    canvas.paste(image, (0, 0))
    draw = ImageDraw.Draw(canvas)
    for site in sites:
        sx = (site['x'] - x0) * scale
        sz = (site['z'] - z0) * scale
        ex = sx + site['window'] * scale
        ez = sz + site['window'] * scale
        draw.rectangle([sx, sz, ex, ez], outline=(255, 255, 255), width=2)
        draw.rectangle([sx + 1, sz + 1, ex - 1, ez - 1], outline=(20, 20, 20), width=1)
        label = site['letter']
        cx = (site['centerX'] - x0) * scale
        cz = (site['centerZ'] - z0) * scale
        draw.ellipse([cx - 4, cz - 4, cx + 4, cz + 4], fill=(255, 214, 102), outline=(20, 20, 20))
        draw.rectangle([cx - 9, cz - 20, cx + 9, cz - 5], fill=(255, 255, 255), outline=(20, 20, 20))
        draw.text((cx - 3, cz - 19), label, fill=(20, 20, 20))
    caption += f"  Y {int(top[~wet].min()) if (~wet).any() else 0}..{int(top.max())}"
    draw.text((10, out_h + 10), caption.encode('ascii', 'replace').decode(), fill=(230, 230, 230))
    image_path = survey_dir / '地形图.png'
    canvas.save(image_path)
    return image_path


def write_report(survey_dir, meta, payload, data):
    survey_dir = Path(survey_dir)
    top = data['top']
    wet = data['wet'].astype(bool)
    w, d = int(meta['width']), int(meta['length'])
    lines = [
        '# 地形勘探与选址报告',
        '',
        f"- 种子：`{meta.get('seed')}` · Java {meta.get('version')} · {meta.get('dimension', 'overworld')} · {meta.get('world', '')}",
        f"- 采样范围：X {meta['x']}…{meta['x'] + w - 1} / Z {meta['z']}…{meta['z'] + d - 1}（{w}×{d} = {w * d:,} 列）",
        f"- 地表高度：Y {int(top[~wet].min()) if (~wet).any() else '—'}…{int(top.max())}；水域列 {int(wet.sum()):,}（{wet.mean() * 100:.1f}%）",
        f"- 候选窗口：{payload['window']}×{payload['window']}，步长 {payload['step']}；生成时间 {payload['generatedAt']}",
        '',
        '## 候选选址',
        '',
        '| 选址 | 西北角 X / Z | 台面 Y | 高差 | 水域 | 树冠 | 群系 | 评分 | 说明 |',
        '|---|---|---:|---:|---:|---:|---|---:|---|',
    ]
    for s in payload['sites']:
        lines.append(
            f"| {s['name']} | {s['x']} / {s['z']} | {s['surfaceY']} | {s['relief']} | {s['waterPct']}% | {s['treePct']}% | "
            f"{biome_label(s['biome'])} | {s['score']} | {s['summary']} |"
        )
    lines += [
        '',
        '## 怎么读',
        '',
        '- **西北角 X / Z** 是候选窗口的西北角（最小 X、最小 Z），也是将来建筑投影原点 (0, 0, 0) 对齐的世界位置。',
        '- **台面 Y** 取窗口内地表中位数，是投影原点 Y 的建议值；高差为窗口内最高与最低地表之差。',
        '- **评分** = 平坦度 50% + 干燥度 30% + 少树冠 20%，只用于排序，不代替对具体设计尺度的判断。',
        '- 采样来自本机客户端离线生成，属于**种子推算**；服务器内的人工改动、插件地形、跨版本生成都不会体现在这里。',
        f'- 地形图：`{survey_dir.name}/地形图.png`（白框与字母为候选窗口，底图为生物群系与地表阴影）。',
        '',
        '## 下一步',
        '',
        '```sh',
        f'python3 mc.py site <项目> --name "{payload["sites"][0]["name"]}"' if payload['sites'] else 'python3 mc.py survey <项目> --box ...',
        '```',
        '',
    ]
    (survey_dir / '选址报告.md').write_text('\n'.join(lines))


def survey(folder, box, *, window=65, top_n=8, step=16, analyze_only=False):
    """对项目做一次完整勘探（采样 + 分析），返回 sites 数据。"""
    import projects as P
    folder = Path(folder)
    project = P.load(folder)
    survey_dir = folder / 'survey'
    if analyze_only:
        existing = json.loads((survey_dir / 'region.json').read_text())
        box = [existing['x'], existing['z'], existing['width'], existing['length']]
    box = validate_box(box)
    seed = project.get('seed')
    if not seed:
        raise ValueError('项目缺少种子，无法离线勘探')
    dimension = project.get('dimension', 'overworld')
    if not analyze_only:
        work = Path(tempfile.mkdtemp(prefix='survey-', dir=env.CACHE))
        print(f'采样 {box[2]}×{box[3]} 列（X {box[0]} / Z {box[1]}，种子 {seed}，{dimension}）…', flush=True)
        run_terrain(seed, box, dimension, work)
        meta = dict(version=project.get('version', env.VERSION), dataVersion=project.get('dataVersion', env.DATA_VERSION),
                    dimension=dimension, world=project.get('world', ''), seed=str(seed),
                    x=box[0], z=box[1], width=box[2], length=box[3], sampledAt=now())
        store_survey(work, survey_dir, meta)
        shutil.rmtree(work, ignore_errors=True)
    else:
        meta = json.loads((survey_dir / 'region.json').read_text())
    payload = analyze(survey_dir, window=window, top_n=top_n, step=step)
    project['survey'] = {
        'box': [meta['x'], meta['z'], meta['width'], meta['length']],
        'window': window,
        'sampledAt': meta.get('sampledAt'),
        'sitesFile': 'survey/sites.json',
        'report': 'survey/选址报告.md',
        'map': 'survey/地形图.png',
        'candidateCount': len(payload['sites']),
    }
    if project.get('stage') == 'created':
        project['stage'] = 'surveyed'
    P.save(project, folder)
    P.write_readme(folder, project)
    print(f"候选选址 {len(payload['sites'])} 个 → {survey_dir / '选址报告.md'}")
    for s in payload['sites']:
        print(f"  {s['letter']}  X {s['x']} / Z {s['z']}  Y {s['surfaceY']}  高差 {s['relief']}  评分 {s['score']}")
    return payload
