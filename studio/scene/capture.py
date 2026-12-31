"""Create a fresh project and a byte-identical read-only archived snapshot.

旧布局：建筑/实景采集/<项目>/<批次> 与 建筑/设计/<项目>/<批次>
项目布局：传入 --dir <项目>/scene 时写入 <dir>/raw/<批次> 与 <dir>/<批次>
"""
import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
import env
import nbt
from importer import write_json, import_box

ROOT = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('project')
    p.add_argument('batch')
    p.add_argument('corners', nargs=6, type=int, metavar='XYZ')
    p.add_argument('--world', default='未提供')
    p.add_argument('--dir', type=Path, help='项目实景目录（projects/<id>/scene）')
    a = p.parse_args()
    if any(not x.strip() or Path(x).name != x or x in ('.', '..') for x in (a.project, a.batch)):
        p.error('作品名与批次必须为单层目录名')
    if a.source.suffix.lower() != '.litematic':
        p.error('请选择 .litematic')
    corners = [a.corners[:3], a.corners[3:]]
    expected = tuple(abs(i - j) + 1 for i, j in zip(*corners))
    root = nbt.decode(a.source)
    if root.get('MinecraftDataVersion') != env.DATA_VERSION or len(root['Regions']) != 1 or nbt.xyz(root['Metadata']['EnclosingSize']) != expected:
        p.error(f'仅适用 Java {env.VERSION}（DataVersion {env.DATA_VERSION}）单框，检查坐标、维度与选区')
    if a.dir:
        base = a.dir.expanduser().resolve()
        raw = base / 'raw' / a.batch
        app = base / a.batch
    else:
        raw = ROOT / '建筑/实景采集' / a.project / a.batch
        app = ROOT / '建筑/设计' / a.project / a.batch
    if raw.exists() or app.exists():
        p.error('批次已存在，请换新批次或直接复用原配置')
    raw.mkdir(parents=True)
    app.mkdir(parents=True)
    dst = raw / a.source.name
    with a.source.open('rb') as src, dst.open('xb') as out:
        shutil.copyfileobj(src, out)
    dst.chmod(0o400)
    sha = hashlib.sha256(dst.read_bytes()).hexdigest()
    if sha != hashlib.sha256(a.source.read_bytes()).hexdigest():
        raise ValueError('复制期间源文件发生变化')
    cfg = app / '场景.json'
    write_json(cfg, dict(name=a.project, edition=f'Java {env.VERSION}', world=a.world,
                         input=os.path.relpath(dst, app), sha256=sha, corners=corners, views=[]))
    print(cfg)
    import_box(cfg)


if __name__ == '__main__':
    main()
