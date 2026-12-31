#!/usr/bin/env python3
"""AI 自动 MC 建筑工作流 · 统一命令行入口。

典型流程（新建）：
  python3 mc.py doctor
  python3 mc.py new 我的住宅 --version 26.3 --seed 123456789
  python3 mc.py survey 我的住宅                 # 勘探 + 自动选址
  python3 mc.py site 我的住宅 --name "A 号"     # 选定候选址
  # 在 projects/我的住宅/design/design.py 写设计稿
  python3 mc.py preview 我的住宅                # 生成看稿沙盘与预览图
  python3 mc.py confirm 我的住宅 --version v1   # 用户看稿确认后
  python3 mc.py export 我的住宅                 # 正式投影 + 材料表 + 放置说明
  python3 mc.py placed 我的住宅                 # 游戏内放置完成后

其它：list / show / guide / capture / panel / stage
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STUDIO = ROOT / 'studio'
if str(STUDIO) not in sys.path:
    sys.path.insert(0, str(STUDIO))

import env  # noqa: E402
import pipeline  # noqa: E402
import projects as P  # noqa: E402
import terrain  # noqa: E402


def _print_status(pairs):
    for ok, label, detail in pairs:
        mark = '[ OK ]' if ok else '[ 缺少 ]'
        print(f'{mark} {label:<22} {detail}')


def cmd_doctor(args):
    status = env.status()
    pairs = []
    py_ok = sys.version_info >= (3, 10)
    pairs.append((py_ok, 'Python', f'{sys.version.split()[0]}（需要 ≥ 3.10）'))
    for module, label in (('PIL', 'Pillow'), ('numpy', 'NumPy')):
        try:
            mod = __import__(module)
            pairs.append((True, label, getattr(mod, '__version__', '已安装')))
        except ImportError:
            pairs.append((False, label, 'pip install -r requirements.txt'))
    pairs.append((bool(shutil.which('clang++') or shutil.which('g++')), 'C++ 编译器', shutil.which('clang++') or shutil.which('g++') or '渲染预览需要 clang++'))
    pairs.append((bool(shutil.which('node')), 'Node.js（可选）', shutil.which('node') or '仅自动截图/浏览器测试需要'))
    pairs.append((bool(status['game']), '游戏目录', status['game'] or '在 mcstudio.json 设置 game，或设置环境变量 MC_GAME'))
    pairs.append((bool(status['java']), 'Java (javac)', status['java'] or '设置 java_bin / MC_JAVA_BIN'))
    pairs.append((bool(status['client']), f"Minecraft {status['version']} 客户端", status['client'] or '需要该版本 client jar；见 docs/08-版本适配.md'))
    pairs.append((bool(status['meta']), '版本元数据 json', status['meta'] or '设置 meta'))
    pairs.append((bool(status['litematica']), 'Litematica 模组', status['litematica'] or '在 mods 目录放置 litematica-fabric-*.jar'))
    pairs.append((bool(status['malilib']), 'MaLiLib 模组', status['malilib'] or '在 mods 目录放置 malilib-fabric-*.jar'))
    pairs.append((status['dataVersion'] is not None, 'DataVersion', str(status['dataVersion'])))
    pairs.append((len(env._fabric_jars()) > 0, 'Fabric 依赖（可选）', f"{len(env._fabric_jars())} 个 jar，增量投影校验用"))
    _print_status(pairs)
    print()
    print(json.dumps(status, ensure_ascii=False, indent=2) if args.json else
          ('环境就绪：可以开始 python3 mc.py new ...' if status['ready'] else
           '环境未就绪：请按上面提示补齐，或参考 docs/01-安装与部署.md / docs/08-版本适配.md'))
    return 0 if status['ready'] else 1


def cmd_new(args):
    coords = list(args.center) if args.center else None
    folder = P.create(args.name, version=args.version, seed=args.seed, mode=args.mode,
                      dimension=args.dimension, world=args.world, coords=coords, ident=args.id)
    project = P.load(folder)
    P.write_readme(folder, project)
    print(f"已创建项目 {project['id']} → {folder}")
    print(f"  Java {project['version']} · 种子 {project['seed']} · {P.DIMENSIONS[project['dimension']]} · {P.MODES[project['mode']]}")
    print('下一步：', P.next_step(project))
    return 0


def cmd_list(args):
    rows = []
    for folder in P.list_folders():
        rows.append(P.summary(folder))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print('还没有项目。运行 python3 mc.py new <名称> --seed <种子> 开始。')
        return 0
    print(f"{'项目':<24}{'模式':<6}{'阶段':<12}{'版本':<7}{'种子':<22}{'沙盘/投影'}")
    for r in rows:
        files = r['files']
        print(f"{r['id']:<24}{P.MODES.get(r['mode'], r['mode']):<6}{P.STAGE_LABEL.get(r['stage'], r['stage']):<12}"
              f"{r['version']:<7}{r['seed'] or '—':<22}{len(files['sandboxes'])} / {len(files['litematics'])}")
    return 0


def cmd_show(args):
    folder = P.find(args.project)
    data = P.summary(folder)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def cmd_guide(args):
    folder = P.find(args.project)
    project = P.load(folder)
    print(f"项目 {project['id']}（{project['name']}）· {P.MODES[project['mode']]} · Java {project['version']} · 种子 {project['seed']}")
    print('阶段：', ' → '.join(
        ('● ' if P.STAGES.index(s) <= P.STAGES.index(project['stage']) else '○ ') + P.STAGE_LABEL[s] for s in P.STAGES))
    print('下一步：', P.next_step(project))
    if project.get('site'):
        s = project['site']
        print(f"选址：{s.get('name', '')} · 原点 X {s['x']} / Y {s['y']} / Z {s['z']}")
    for e in project.get('exports', []):
        print(f"投影：{e['file']} · {e['blocks']} 方块 · {e.get('size')}")
    return 0


def cmd_survey(args):
    folder = P.find(args.project)
    project = P.load(folder)
    if args.analyze_only:
        if not (folder / 'survey/region.json').is_file():
            raise FileNotFoundError('还没有采样数据，不能只分析')
        box = None
    elif args.box:
        box = args.box
    else:
        center = args.center or project.get('coords') or [0, 0]
        radius = args.radius or 256
        if radius <= 0:
            raise ValueError('--radius 必须为正')
        cx, cz = int(center[0]), int(center[1])
        r = int(radius)
        x = (cx - r) // 16 * 16
        z = (cz - r) // 16 * 16
        w = ((cx + r) - x + 15) // 16 * 16
        d = ((cz + r) - z + 15) // 16 * 16
        box = [x, z, max(16, w), max(16, d)]
    terrain.survey(folder, box, window=args.window, top_n=args.top, step=args.step, analyze_only=args.analyze_only)
    return 0


def cmd_site(args):
    folder = P.find(args.project)
    project = P.load(folder)
    sites_file = folder / 'survey' / 'sites.json'
    site = None
    if args.name and sites_file.is_file():
        sites = json.loads(sites_file.read_text()).get('sites', [])
        key = args.name.strip()
        for s in sites:
            if key == s['letter'] or key == s['name'] or key.rstrip('号').strip() == s['letter'] or key in s['name']:
                site = {'letter': s['letter'], 'name': s['name'], 'x': s['x'], 'y': s['surfaceY'], 'z': s['z'],
                        'window': s.get('window'), 'relief': s.get('relief'), 'biome': s.get('biome'),
                        'score': s.get('score'), 'summary': s.get('summary')}
                break
        if site is None and not (args.x is not None and args.y is not None and args.z is not None):
            raise ValueError(f'找不到候选选址 {args.name}；可选：' + '、'.join(f"{s['letter']}({s['name']})" for s in sites))
    if site is None:
        if args.x is None or args.y is None or args.z is None:
            raise ValueError('请用 --name 选择候选址，或同时给出 --x --y --z')
        site = {'letter': '?', 'name': args.name or '自选选址', 'x': args.x, 'y': args.y, 'z': args.z}
    if args.x is not None:
        site['x'] = args.x
    if args.y is not None:
        site['y'] = args.y
    if args.z is not None:
        site['z'] = args.z
    if args.name and site.get('letter') == '?':
        site['name'] = args.name
    project['site'] = site
    P.touch_stage(project, 'sited')
    P.save(project, folder)
    P.write_readme(folder, project)
    print(f"已选定：{site.get('name', '')} · 投影原点 X {site['x']} / Y {site['y']} / Z {site['z']}")
    print('下一步：', P.next_step(project))
    return 0


def cmd_preview(args):
    folder = P.find(args.project)
    pipeline.preview(folder, images=not args.no_images)
    project = P.load(folder)
    print('下一步：', P.next_step(project))
    return 0


def cmd_confirm(args):
    folder = P.find(args.project)
    project = pipeline.confirm_project(folder, version=args.version, note=args.note or '')
    print(f"已确认 {project['confirmation']['version']}：{project['confirmation']['at']}")
    print('下一步：', P.next_step(project))
    return 0


def cmd_export(args):
    folder = P.find(args.project)
    record = pipeline.export_project(folder)
    print(f"已导出 {record['file']} · {record['blocks']:,} 方块 · 尺寸 {'×'.join(map(str, record['size']))} · sha256 {record['sha256'][:16]}…")
    print('下一步：', P.next_step(P.load(folder)))
    return 0


def cmd_placed(args):
    folder = P.find(args.project)
    pipeline.mark_placed(folder)
    print('已标记游戏内放置完成。')
    return 0


def cmd_stage(args):
    folder = P.find(args.project)
    project = P.load(folder)
    P.set_stage(project, args.stage)
    P.save(project, folder)
    P.write_readme(folder, project)
    print(f"阶段已设为 {P.STAGE_LABEL[args.stage]}")
    return 0


def cmd_capture(args):
    folder = P.find(args.project)
    project = P.load(folder)
    script = STUDIO / 'scene' / 'capture.py'
    batch = args.batch or '01'
    cmd = [sys.executable, str(script), str(Path(args.file).expanduser()), project['id'], batch,
           *map(str, args.corners), '--world', args.world or '未提供', '--dir', str(folder / 'scene')]
    print(' '.join(cmd))
    subprocess.run(cmd, check=True)
    if not project.get('scene'):
        project['scene'] = []
    project.setdefault('scene', []).append({'batch': batch, 'file': Path(args.file).name, 'at': P.now(),
                                             'corners': args.corners, 'world': args.world or '未提供'})
    P.save(project, folder)
    print('实景批次已归档到', folder / 'scene' / batch)
    print('继续：python3 studio/scene/build.py', folder / 'scene' / batch / '场景.json')
    return 0


def cmd_panel(args):
    import panel
    panel.serve(port=args.port, open_browser=not args.no_open)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog='mc.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('doctor', help='检查本机环境（Java、客户端、模组、Python 依赖）')
    p.add_argument('--json', action='store_true')
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser('new', help='新建项目（版本、种子、模式、维度、地图名）')
    p.add_argument('name')
    p.add_argument('--id', help='项目目录 ID（默认由名称生成）')
    p.add_argument('--version', default=env.VERSION, help=f'Java 版版本号（当前工具链 {env.VERSION}）')
    p.add_argument('--seed', help='世界种子（整数）；新建必填')
    p.add_argument('--mode', default='new', choices=list(P.MODES), help='new 新建 / renovate 改造 / expand 扩建')
    p.add_argument('--dimension', default='overworld', choices=list(P.DIMENSIONS))
    p.add_argument('--world', help='地图/世界备注名，如 生存服主世界')
    p.add_argument('--center', nargs=2, type=int, metavar=('X', 'Z'), help='期望的勘探中心坐标')
    p.set_defaults(func=cmd_new)

    p = sub.add_parser('list', help='列出所有项目')
    p.add_argument('--json', action='store_true')
    p.set_defaults(func=cmd_list)

    p = sub.add_parser('show', help='输出项目 JSON 摘要')
    p.add_argument('project')
    p.set_defaults(func=cmd_show)

    p = sub.add_parser('guide', help='显示项目阶段进度与下一步')
    p.add_argument('project')
    p.set_defaults(func=cmd_guide)

    p = sub.add_parser('survey', help='离线地形勘探与自动选址')
    p.add_argument('project')
    p.add_argument('--box', nargs=4, type=int, metavar=('X', 'Z', 'W', 'D'), help='采样范围（16 对齐）')
    p.add_argument('--center', nargs=2, type=int, metavar=('X', 'Z'))
    p.add_argument('--radius', type=int, help='以中心向四周采样半径（默认 256）')
    p.add_argument('--window', type=int, default=65, help='候选选址窗口边长（默认 65）')
    p.add_argument('--step', type=int, default=16, help='滑窗步长（默认 16）')
    p.add_argument('--top', type=int, default=8, help='输出候选数量（默认 8）')
    p.add_argument('--analyze-only', action='store_true', help='复用已有采样，只重新评分与出图')
    p.set_defaults(func=cmd_survey)

    p = sub.add_parser('site', help='选定选址（记录投影原点世界坐标）')
    p.add_argument('project')
    p.add_argument('--name', help='候选选址名或字母（A/B/C…）')
    p.add_argument('--x', type=int)
    p.add_argument('--y', type=int)
    p.add_argument('--z', type=int)
    p.set_defaults(func=cmd_site)

    p = sub.add_parser('preview', help='从 design.py 生成看稿沙盘与预览（不导出正式投影）')
    p.add_argument('project')
    p.add_argument('--no-images', action='store_true')
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser('confirm', help='记录用户已确认当前沙盘版本（之后才允许导出）')
    p.add_argument('project')
    p.add_argument('--version', default='v1', help='确认的版本标签，如 v1')
    p.add_argument('--note', help='确认说明')
    p.set_defaults(func=cmd_confirm)

    p = sub.add_parser('export', help='正式导出投影、材料表与放置说明')
    p.add_argument('project')
    p.set_defaults(func=cmd_export)

    p = sub.add_parser('placed', help='标记游戏内放置完成')
    p.add_argument('project')
    p.set_defaults(func=cmd_placed)

    p = sub.add_parser('stage', help='手动设置项目阶段（高级）')
    p.add_argument('project')
    p.add_argument('stage', choices=P.STAGES)
    p.set_defaults(func=cmd_stage)

    p = sub.add_parser('capture', help='导入玩家采集的实景 .litematic（改造/扩建）')
    p.add_argument('project')
    p.add_argument('file')
    p.add_argument('--corners', nargs=6, type=int, required=True, metavar=('X1', 'Y1', 'Z1', 'X2', 'Y2', 'Z2'))
    p.add_argument('--world', help='世界/维度说明')
    p.add_argument('--batch', default='01', help='批次号（默认 01）')
    p.set_defaults(func=cmd_capture)

    p = sub.add_parser('panel', help='启动本地可视化项目面板')
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--no-open', action='store_true', help='不自动打开浏览器')
    p.set_defaults(func=cmd_panel)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except (ValueError, FileNotFoundError, FileExistsError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'错误：{exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
