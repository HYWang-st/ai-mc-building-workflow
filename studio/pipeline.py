"""项目流水线：设计稿 → 预览沙盘 → 用户确认 → 正式投影 → 放置说明。

看稿阶段只写 sandbox/；只有项目阶段到达 confirmed 之后才允许写 litematic/。
"""
import csv
import hashlib
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402
import projects as P  # noqa: E402
from projects import now  # noqa: E402
from render import Preview  # noqa: E402
from sandbox import compile_flat  # noqa: E402


def load_design(folder):
    folder = Path(folder)
    entry = folder / 'design' / 'design.py'
    if not entry.is_file():
        raise FileNotFoundError(f'缺少设计源 {entry}')
    module = runpy.run_path(str(entry))
    for key in ('NAME', 'DESCRIPTION', 'design'):
        if key not in module:
            raise ValueError(f'design.py 缺少入口 {key}')
    name = module['NAME']
    if not name or '/' in name or '\\' in name:
        raise ValueError('NAME 应是无路径的投影名称')
    return module


def preview(folder, *, images=True):
    """从 design.py 生成看稿沙盘与预览图，只写 sandbox/（投影只进 .cache 预览区）。"""
    folder = Path(folder)
    project = P.load(folder)
    module = load_design(folder)
    name = module['NAME']
    description = module.get('DESCRIPTION', '')
    b = module['design']()
    cache = env.CACHE / 'preview' / project['id']
    cache.mkdir(parents=True, exist_ok=True)
    target = b.export(name, description, out=cache)
    out_dir = folder / 'sandbox'
    out_dir.mkdir(exist_ok=True)
    b.materials(out_dir / '材料清单.csv')
    compile_flat(out_dir / '沙盘.html', [{'file': target, 'origin': [0, 0, 0], 'rotation': 0, 'name': name}],
                 name=f"{project['name']} · {name}")
    if images:
        renderer = Preview(target)
        views = module.get('VIEWS') or [('全景', dict(az=30, el=28, width=1800, samples=12))]
        for view_name, options in views:
            renderer.view(out_dir / f'{view_name}.png', **options)
            print('预览', view_name, flush=True)
    project['design'] = {'entry': 'design/design.py', 'name': name, 'description': description,
                         'size': list(b.size), 'blocks': len(b.grid)}
    if P.STAGES.index(project.get('stage', 'created')) < P.STAGES.index('sandbox'):
        project['stage'] = 'sandbox'
    P.save(project, folder)
    P.write_readme(folder, project)
    return project


def confirm_project(folder, version='v1', note=''):
    folder = Path(folder)
    project = P.load(folder)
    if not (folder / 'sandbox' / '沙盘.html').is_file():
        raise RuntimeError('还没有看稿沙盘：先运行 python3 mc.py preview <项目> 并让用户看稿')
    project['confirmation'] = {'at': now(), 'version': version, 'note': note}
    P.set_stage(project, 'confirmed')
    P.save(project, folder)
    P.write_readme(folder, project)
    return project


def _materials_top(path, limit=10):
    rows = []
    if Path(path).is_file():
        with Path(path).open(encoding='utf-8-sig') as fp:
            for row in csv.reader(fp):
                rows.append(row)
    if not rows:
        return []
    out = []
    for row in rows[1:limit + 1]:
        if len(row) >= 3:
            note = row[3] if len(row) > 3 else ''
            out.append((row[0], row[2], note))
    return out


def write_placement_guide(folder, project, module, block_count, size):
    folder = Path(folder)
    name = module['NAME']
    description = module.get('DESCRIPTION', '')
    w, h, d = size
    lines = [
        f'# 放置说明 · {name}',
        '',
        f"- 项目：{project['name']}（`{project['id']}`）",
        f"- 适配版本：Java {project['version']} · DataVersion {project.get('dataVersion')} · Litematica 投影格式 7.1",
        f"- 尺寸（X 东 × Y 高 × Z 南）：{w} × {h} × {d} 格 · 非空气方块 {block_count:,} 个",
        f"- 设计说明：{description or '—'}",
        f'- 材料表：`材料清单.csv`（按直接放置物品统计，不展开合成配方）',
        '',
        '## 世界位置',
        '',
    ]
    site = project.get('site')
    if site:
        lines += [
            f"- **投影原点（西北最低角）放到世界 X {site['x']} / Y {site['y']} / Z {site['z']}**。",
            f"- 选址窗口：{site.get('window', '—')}×{site.get('window', '—')} 格，窗口内地表中位高度 Y{site['y']}，高差 {site.get('relief', '—')} 格；设计以局部 Y=0 为地面层。",
            f"- 世界坐标换算：世界 X = {site['x']} + 局部 X，世界 Y = {site['y']} + 局部 Y，世界 Z = {site['z']} + 局部 Z。",
            f"- 选址来源：种子 `{project.get('seed')}` 离线推算（非服务器实测）。若现场有出入，以游戏内 F3 读到的实际坐标与地面高度为准。",
            '',
        ]
    else:
        lines += [
            '- 项目尚未记录选址。放置原点由玩家自选；放置前先用 F3 确认地面高度与朝向。',
            '',
        ]
    lines += ['## 建造顺序建议', '',
              '1. 用 Litematica 的「放置原点」把投影对到上面的世界坐标，开启「渲染」核对轮廓与朝向。',
              '2. 先放地面层和承重墙柱的起始角，确认位置无误后再铺开。',
              '3. 由下到上、由主体到装饰推进；地形有起伏时先垫基或回填到设计地面 Y=0。',
              '4. 生存备料见材料表；可开启 Litematica 的「材料列表」查看放置进度。',
              '']
    top = _materials_top(folder / 'litematic' / '材料清单.csv')
    if top:
        lines += ['### 主要材料（前 10 项）', '', '| 材料 | 数量 | 说明 |', '|---|---:|---|']
        for label, count, note in top:
            lines.append(f'| {label} | {count} | {note} |')
        lines.append('')
    lines += [
        '## 游戏内操作',
        '',
        '完整图文步骤见仓库 `docs/06-游戏内放置.md`。要点：把 `.litematic` 放进 `schematics/` → 游戏内按 M 打开 Litematica 主菜单 → 「加载原理图」→ 选中文件并「创建放置」→ 在「原理图放置列表」里配置放置原点与旋转 → 按需开启渲染或执行粘贴。',
        '',
        '## 校验状态',
        '',
        '- 已通过：GZip/NBT 读回、LitematicaBitArray 索引比对、客户端注册表方块状态检查（离线，本机）。',
        '- 未做：游戏内实际放置。首次放置建议在创造模式副本或备份存档中试放，确认无误后再用于生存服。',
        '',
    ]
    (folder / 'litematic' / '放置说明.md').write_text('\n'.join(lines))


def export_project(folder, *, force=False):
    """正式导出：写 projects/<id>/litematic/、材料表与放置说明。"""
    folder = Path(folder)
    project = P.load(folder)
    stage = project.get('stage', 'created')
    if P.STAGES.index(stage) < P.STAGES.index('confirmed') and not force:
        raise RuntimeError('用户尚未确认当前沙盘，不能导出投影。先运行 python3 mc.py preview，再把沙盘给用户看稿，'
                           '用户明确确认后运行 python3 mc.py confirm <项目> --version v1，然后重新执行导出。')
    module = load_design(folder)
    name = module['NAME']
    description = module.get('DESCRIPTION', '')
    b = module['design']()
    dest = folder / 'litematic'
    dest.mkdir(exist_ok=True)
    target = b.export(name, description, out=dest)
    b.materials(dest / '材料清单.csv')
    sha = hashlib.sha256(target.read_bytes()).hexdigest()
    record = {'file': f'litematic/{target.name}', 'at': now(), 'sha256': sha,
              'blocks': len(b.grid), 'size': list(b.size), 'version': project.get('version')}
    exports = [e for e in project.get('exports', []) if e.get('file') != record['file']]
    exports.append(record)
    project['exports'] = exports
    project['design'] = {'entry': 'design/design.py', 'name': name, 'description': description,
                         'size': list(b.size), 'blocks': len(b.grid)}
    P.set_stage(project, 'exported')
    write_placement_guide(folder, project, module, len(b.grid), b.size)
    P.save(project, folder)
    P.write_readme(folder, project)
    print(target, sha)
    return record


def mark_placed(folder):
    folder = Path(folder)
    project = P.load(folder)
    if project.get('stage') != 'exported':
        raise RuntimeError('只有已导出投影的项目才能标记为已放置（先 mc.py export）')
    P.set_stage(project, 'placed')
    P.save(project, folder)
    P.write_readme(folder, project)
    return project
