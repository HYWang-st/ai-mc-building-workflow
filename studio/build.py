"""正式导出投影：python3 studio/build.py <项目名|项目路径> [--no-images]

项目模式：调用 pipeline.export_project（项目必须先经用户确认，阶段 ≥ confirmed）。
旧布局兼容：设计在 建筑/设计/<作品>/design.py 时，导出到 建筑/投影文件/ 并渲染预览。
"""
import argparse
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402
import pipeline  # noqa: E402
import projects as P  # noqa: E402
from render import Preview  # noqa: E402
from sandbox import compile_flat  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project')
    parser.add_argument('--no-images', action='store_true', help='旧布局：只导出投影与材料表')
    parser.add_argument('--sandbox', action='store_true', help='旧布局：额外生成平地单体沙盘')
    args = parser.parse_args()
    try:
        folder = P.find(args.project)
    except FileNotFoundError:
        folder = None
    if folder is not None:
        record = pipeline.export_project(folder)
        print('已导出', record['file'])
        return
    design_root = env.ROOT / '建筑/设计'
    legacy = (design_root / args.project).resolve()
    if not (legacy / 'design.py').is_file():
        parser.error('找不到项目或旧布局设计目录 ' + args.project)
    relative = legacy.relative_to(design_root)
    module = runpy.run_path(str(legacy / 'design.py'))
    name = module['NAME']
    if not name or '/' in name or '\\' in name:
        raise ValueError('NAME 应是无路径的投影名称')
    b = module['design']()
    destination = env.ROOT / '建筑/投影文件' / relative.parent
    destination.mkdir(parents=True, exist_ok=True)
    target = b.export(name, module.get('DESCRIPTION', ''), out=destination)
    b.materials(legacy / '材料清单.csv')
    if args.sandbox:
        compile_flat(legacy / '单体沙盘.html', [{'file': target, 'origin': [0, 0, 0], 'rotation': 0, 'name': name}], name=name)
    if not args.no_images:
        renderer = Preview(target)
        for view, options in module['VIEWS']:
            renderer.view(legacy / (view + '.png'), **options)
            print(view, flush=True)


if __name__ == '__main__':
    main()
