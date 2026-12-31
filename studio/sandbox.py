"""Studio 3D：离线交互沙盘编译器与无头拍照（通用版）。

沙盘是一个自包含 HTML（内嵌 Three.js、投影与布局数据），双击即可打开。
build 只写 HTML，不导出投影；投影必须来自项目 litematic/ 或预览缓存。
"""
import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402
from render import COLORS, PREFIX  # noqa: E402

SRC = Path(__file__).resolve().with_suffix('')
CACHE = env.CACHE
MAX_ASSET = 32_000_000


def _b64_file(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def compile_flat(output, items, *, name='平地 · 建筑沙盘', views=None, terrain='flat'):
    """把若干投影实例编成一个平地交互沙盘 HTML。

    items: [{'file': litematic 路径, 'origin': [x,y,z], 'rotation': 0/90/180/270, 'name': ...}]
    """
    output = Path(output)
    if output.suffix.lower() != '.html':
        raise ValueError('沙盘输出必须是 .html')
    cfg = {
        'schema': 1,
        'terrain': terrain,
        'name': name,
        'phase': 0,
        'items': [],
        'assets': {},
        'views': views or [{'name': '总览', 'eye': [88, 74, 108], 'target': [0, 5, 0]}],
    }
    assets = cfg['assets']
    for index, item in enumerate(items):
        path = Path(item['file']).resolve()
        if path.suffix.lower() != '.litematic':
            raise ValueError(f'只支持 .litematic 投影：{path}')
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.stat().st_size > MAX_ASSET:
            raise ValueError(f'投影超过 32 MB，请先分区：{path.name}')
        origin = [int(v) for v in item.get('origin', (0, 0, 0))]
        if len(origin) != 3 or any(abs(v) >= 30_000_000 for v in origin):
            raise ValueError(f'原点需要三个整数：{path.name}')
        rotation = int(item.get('rotation', 0))
        if rotation % 90:
            raise ValueError('旋转角必须是 90 的倍数')
        payload = _b64_file(path)
        key = path.name
        while key in assets and assets[key] != payload:
            key = f'{index}-{key}'
        assets[key] = payload
        entry = {'asset': key, 'name': item.get('name') or path.stem, 'origin': origin, 'rotation': rotation % 360}
        if item.get('id'):
            entry['id'] = item['id']
        cfg['items'].append(entry)
    data = {'cfg': cfg, 'colors': COLORS, 'prefix': PREFIX}
    html = (SRC / 'page.html').read_text()
    for key in ('style.css', 'engine.min.js', 'blocks.js', 'terrain.js', 'viewer.js', 'THREE-LICENSE.txt'):
        html = html.replace('@@' + key + '@@', (SRC / key).read_text())
    html = html.replace('@@DATA@@', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False, mode='w', encoding='utf8') as temp:
        temp.write(html)
    Path(temp.name).chmod(0o644)
    Path(temp.name).replace(output)
    print(f'{output}  {output.stat().st_size / 1048576:.2f} MiB，{len(cfg["items"])} 个投影实例')
    return output


def build_layout(layout_path, output):
    """从 layout.json 打包：file 相对 layout 所在目录。"""
    layout_path = Path(layout_path).resolve()
    layout = json.loads(layout_path.read_text())
    if layout.get('terrain') != 'flat':
        raise ValueError('通用沙盘目前只支持 terrain=flat 的布局')
    items = []
    for item in layout.get('items', []):
        entry = dict(item)
        entry['file'] = str((layout_path.parent / entry.pop('file')).resolve())
        items.append(entry)
    return compile_flat(output, items, name=layout.get('name', '建筑沙盘'), views=layout.get('views'))


def capture(args):
    from PIL import Image
    chrome = (os.environ.get('STUDIO_CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
              or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    if not (64 <= args.width <= 8192 and 64 <= args.height <= 8192 and args.width * args.height <= 16777216):
        raise ValueError('截图边长 64～8192，最多 1677 万像素')
    if not args.html.is_file():
        raise FileNotFoundError(args.html)
    query = dict(photo='1', quality=args.quality)
    if args.view is not None:
        query['view'] = args.view
    if args.night:
        query['night'] = 1
    if args.water is not None:
        query['water'] = args.water
    if args.eye or args.target:
        if not (args.eye and args.target) or args.eye == args.target:
            raise ValueError('自定义机位需提供不同的 --eye 与 --target')
        query['eye'] = ','.join(map(str, args.eye))
        query['target'] = ','.join(map(str, args.target))
    if args.clip is not None:
        query['clip'] = args.clip
    url = args.html.resolve().as_uri() + '?' + urlencode(query)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        tmp = Path(tmp)
        node_env = os.environ.copy()
        node_env['NODE_PATH'] = os.pathsep.join([str(CACHE / '3d/node_modules'), node_env.get('NODE_PATH', '')])
        if not (CACHE / '3d/node_modules/playwright-core').exists() and not (SRC / 'node_modules/playwright-core').exists():
            print('自动拍照需要 playwright-core，安装命令见 studio/sandbox/README.md')
        cmd = ['node', str(SRC / 'photo.cjs'), chrome, url, str(args.width), str(args.height), str(tmp / 'frame.png')]
        subprocess.run(cmd, check=True, env=node_env, timeout=110)
        with Image.open(tmp / 'frame.png') as im:
            if im.size != (args.width, args.height) or all(u == v for u, v in im.getextrema()):
                raise ValueError(f'截图尺寸或内容异常 {im.size} {im.getextrema()}')
        args.png.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tmp / 'frame.png', args.png)
        print(args.png)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='op', required=True)
    build = sub.add_parser('build', help='编译沙盘 HTML')
    build.add_argument('--layout', type=Path, help='layout.json（file 相对布局文件）')
    build.add_argument('--out', type=Path, required=True)
    build.add_argument('--flat', action='store_true', help='平地场景（默认即平地）')
    build.add_argument('--add', nargs=5, metavar=('FILE', 'X', 'Y', 'Z', 'ROT'), action='append', default=[])
    build.add_argument('--name', default='平地 · 建筑沙盘')
    photo = sub.add_parser('shot', help='无头浏览器拍 PNG')
    photo.add_argument('png', type=Path)
    photo.add_argument('--html', type=Path, required=True)
    photo.add_argument('--eye', nargs=3, type=float)
    photo.add_argument('--target', nargs=3, type=float)
    photo.add_argument('--view', type=int)
    photo.add_argument('--water', type=int, choices=range(101), metavar='0..100')
    photo.add_argument('--night', action='store_true')
    photo.add_argument('--clip', type=int)
    photo.add_argument('--quality', choices=['low', 'auto', 'high'], default='high')
    photo.add_argument('--width', type=int, default=1920)
    photo.add_argument('--height', type=int, default=1080)
    args = cli.parse_args()
    if args.op == 'build':
        if args.layout:
            build_layout(args.layout, args.out)
            return
        items = []
        for file, x, y, z, rot in args.add:
            items.append({'file': file, 'origin': [int(x), int(y), int(z)], 'rotation': int(rot)})
        if not items:
            cli.error('请用 --add 指定至少一个投影，或用 --layout 指定布局文件')
        compile_flat(args.out, items, name=args.name)
    else:
        if args.png.suffix.lower() != '.png':
            cli.error('需要 .png 输出')
        capture(args)


if __name__ == '__main__':
    main()
