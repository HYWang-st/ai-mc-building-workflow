"""本机只读依赖解析：环境变量 > mcstudio.json > 自动探测。

这里只定位工具链（Java、客户端 jar、Litematica 模组），不启动游戏、不写存档。
旧代码继续使用 PRISM / GAME / JAVA / CLIENT / native / defaults 这些名字。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache'
try:
    CACHE.mkdir(exist_ok=True)
except FileExistsError:
    pass


def _config():
    path = ROOT / 'mcstudio.json'
    if path.is_file():
        try:
            data = json.loads(path.read_text())
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}
    return {}


CONFIG = _config()


def _path(value):
    return Path(value).expanduser().resolve() if value else None


def _default_prism():
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/PrismLauncher'
    if os.name == 'nt':
        base = os.environ.get('APPDATA') or (Path.home() / 'AppData/Roaming')
        return Path(base) / 'PrismLauncher'
    return Path.home() / '.local/share/PrismLauncher'


def _natural(name):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', name)]


def _detect_version(prism):
    want = os.environ.get('MC_VERSION') or CONFIG.get('version')
    if want:
        return str(want)
    meta = prism / 'meta/net.minecraft'
    names = []
    if meta.is_dir():
        for f in meta.glob('*.json'):
            if re.match(r'^\d+(\.\d+)+', f.stem):
                names.append(f.stem)
    if names:
        return sorted(names, key=_natural)[-1]
    return '26.3'


def _detect_game(prism, version):
    explicit = _path(os.environ.get('MC_GAME') or CONFIG.get('game'))
    if explicit:
        return explicit
    instances = prism / 'instances'
    if not instances.is_dir():
        return None
    found = []
    for mine in sorted(instances.glob('*/minecraft')):
        if not mine.is_dir():
            continue
        mods = list((mine / 'mods').glob('litematica-*.jar')) if (mine / 'mods').is_dir() else []
        score = (2 if version in mine.parent.name else 0) + (1 if mods else 0)
        found.append((score, mine))
    if not found:
        return None
    found.sort(key=lambda item: item[0], reverse=True)
    return found[0][1]


def _runtime_major(runtime):
    release = runtime / 'release'
    if release.is_file():
        match = re.search(r'JAVA_VERSION="(\d+)', release.read_text(errors='replace'))
        if match:
            return int(match.group(1))
    return 0


def _detect_java(prism, game, version=None, meta=None):
    explicit = os.environ.get('MC_JAVA_BIN') or CONFIG.get('java_bin')
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.name in ('java', 'java.exe', 'javac'):
            candidate = candidate.parent
        return candidate.resolve()
    required = None
    if meta and Path(meta).is_file():
        try:
            required = json.loads(Path(meta).read_text()).get('javaVersion', {}).get('majorVersion')
        except ValueError:
            required = None
    runtimes = []
    roots = []
    if prism.is_dir():
        roots.append(prism / 'java')
    if game and (game / 'runtime').is_dir():
        roots.append(game / 'runtime')
    for root in roots:
        for runtime in root.glob('*'):
            bin_dir = runtime / 'bin'
            if (bin_dir / 'javac').exists() or (bin_dir / 'javac.exe').exists():
                runtimes.append((_runtime_major(runtime), bin_dir))
    if runtimes:
        if required:
            exact = [item for item in runtimes if item[0] == required]
            if exact:
                return exact[0][1]
            newer = sorted([item for item in runtimes if item[0] >= required], key=lambda item: item[0])
            if newer:
                return newer[0][1]
        return sorted(runtimes, key=lambda item: item[0], reverse=True)[0][1]
    if os.environ.get('JAVA_HOME'):
        return Path(os.environ['JAVA_HOME']) / 'bin'
    found = shutil.which('javac')
    return Path(found).parent if found else None


def _detect_client(prism, version):
    explicit = os.environ.get('MC_CLIENT_JAR') or CONFIG.get('client_jar')
    if explicit:
        return _path(explicit)
    candidates = [
        prism / 'libraries/com/mojang/minecraft' / version / f'minecraft-{version}-client.jar',
        Path.home() / '.minecraft/versions' / version / f'{version}.jar',
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _detect_meta(prism, version):
    explicit = os.environ.get('MC_META_JSON') or CONFIG.get('meta')
    if explicit:
        return _path(explicit)
    for candidate in (prism / 'meta/net.minecraft' / f'{version}.json', prism / 'meta' / f'{version}.json'):
        if candidate.is_file():
            return candidate
    return None


def _find_mod(game, stem):
    if not game:
        return None
    mods = game / 'mods'
    if not mods.is_dir():
        return None
    jars = sorted(mods.glob(f'{stem}-*.jar'), key=lambda p: p.name)
    plain = [p for p in jars if p.name.startswith(stem + '-')]
    return (plain or jars or [None])[0]


PRISM = _path(os.environ.get('PRISM_HOME') or CONFIG.get('prism_home')) or _default_prism()
VERSION = _detect_version(PRISM)
GAME = _detect_game(PRISM, VERSION)
META = _detect_meta(PRISM, VERSION)
JAVA = _detect_java(PRISM, GAME, VERSION, META)
CLIENT = _detect_client(PRISM, VERSION)
LITEMATICA = _path(os.environ.get('MC_LITEMATICA_JAR') or CONFIG.get('litematica_jar')) or _find_mod(GAME, 'litematica')
MALILIB = _path(os.environ.get('MC_MALILIB_JAR') or CONFIG.get('malilib_jar')) or _find_mod(GAME, 'malilib')
AUTHOR = os.environ.get('MC_AUTHOR') or CONFIG.get('author') or 'AI MC Building Workflow'


def _client_version(client):
    """读取客户端 jar 里的 version.json：id 与 world_version（DataVersion）。"""
    if not client or not Path(client).is_file():
        return None, None
    try:
        with zipfile.ZipFile(client) as jar:
            info = json.loads(jar.read('version.json'))
        return info.get('id'), info.get('world_version')
    except (KeyError, ValueError, zipfile.BadZipFile, FileNotFoundError):
        return None, None


VERSION_ID, _WORLD_VERSION = _client_version(CLIENT)
DATA_VERSION = _WORLD_VERSION or CONFIG.get('data_version')
if DATA_VERSION is not None:
    DATA_VERSION = int(DATA_VERSION)


def _meta_libraries():
    if not META or not Path(META).is_file():
        return []
    try:
        data = json.loads(Path(META).read_text())
    except ValueError:
        return []
    jars = []
    for lib in data.get('libraries', []):
        artifact = (lib.get('downloads') or {}).get('artifact') or {}
        url = artifact.get('url')
        if not url:
            continue
        if 'libraries.minecraft.net' not in url:
            continue
        jar = PRISM / 'libraries' / urlparse(url).path.lstrip('/')
        if jar.is_file():
            jars.append(jar)
    return jars


LIBRARIES = _meta_libraries()


def _fabric_jars():
    """ReadSparse 需要 fabric-loader / mixin / asm，用于离线 stub 客户端环境。"""
    jars = []
    if not PRISM.is_dir():
        return jars
    for pattern in ('libraries/net/fabricmc/fabric-loader/*/*.jar',
                    'libraries/net/fabricmc/sponge-mixin/*/*.jar',
                    'libraries/org/ow2/asm/*/*/*.jar'):
        jars += sorted(PRISM.glob(pattern))
    return jars


def classpath(extra=(), *, mods=True, fabric=False, work=None):
    """组装 Java 类路径。work 为临时编译输出目录。"""
    parts = []
    if work:
        parts.append(str(work))
    parts += [str(p) for p in extra]
    for required, label in ((CLIENT, 'Minecraft 客户端 jar'), (JAVA, 'Java (javac)')):
        if not required:
            raise RuntimeError(f'未找到{label}。请编辑 mcstudio.json 或运行 python3 mc.py doctor 查看配置方法')
    parts.append(str(CLIENT))
    if mods:
        for jar, label in ((LITEMATICA, 'Litematica 模组'), (MALILIB, 'MaLiLib 模组')):
            if not jar:
                raise RuntimeError(f'未找到{label}。请在 mcstudio.json 配置 litematica_jar / malilib_jar')
            parts.append(str(jar))
    parts += [str(p) for p in LIBRARIES]
    if fabric:
        parts += [str(p) for p in _fabric_jars()]
    return os.pathsep.join(parts)


def _java_tool(name):
    if not JAVA:
        raise RuntimeError('未找到 Java。请配置 mcstudio.json 的 java_bin 或环境变量 MC_JAVA_BIN')
    exe = Path(JAVA) / (name + ('.exe' if os.name == 'nt' else ''))
    return str(exe) if exe.exists() else name


JAVA_OPTS = ['--sun-misc-unsafe-memory-access=allow']


def native(*args):
    cp = classpath(work=CACHE)
    source = ROOT / 'studio/Native.java'
    target = CACHE / 'Native.class'
    if not target.exists() or target.stat().st_mtime < source.stat().st_mtime:
        subprocess.run([_java_tool('javac'), '-cp', cp, '-d', str(CACHE), str(source)], cwd=CACHE, check=True)
    subprocess.run([_java_tool('java'), '-Xmx768m', *JAVA_OPTS, '-cp', cp, 'Native', *args], cwd=CACHE, check=True)


def defaults():
    path = CACHE / f'blocks-{DATA_VERSION or "unknown"}.tsv'
    if not path.exists() or path.stat().st_size == 0:
        temp = path.with_suffix('.tmp')
        native(temp)
        temp.replace(path)
    return {name.removeprefix('minecraft:'): dict(kv.split('=', 1) for kv in pairs)
            for name, *pairs in (line.split('\t') for line in path.read_text().splitlines()) if name}


def lang_zh():
    """从 Prism 资源索引里找 zh_cn 语言文件，找不到返回空字典。"""
    if not PRISM.is_dir():
        return {}
    for index in sorted((PRISM / 'assets/indexes').glob('*.json'), reverse=True):
        try:
            objects = json.loads(index.read_text()).get('objects', {})
        except ValueError:
            continue
        entry = objects.get('minecraft/lang/zh_cn.json')
        if not entry:
            continue
        file = PRISM / 'assets/objects' / entry['hash'][:2] / entry['hash']
        if file.is_file():
            try:
                return json.loads(file.read_text())
            except ValueError:
                return {}
    return {}


def status():
    """给 doctor 与面板使用的环境快照。"""
    def ok(p):
        return bool(p) and Path(p).exists()

    return {
        'root': str(ROOT),
        'version': VERSION,
        'clientVersion': VERSION_ID,
        'dataVersion': DATA_VERSION,
        'prism': str(PRISM),
        'game': str(GAME) if GAME else None,
        'java': str(JAVA) if JAVA else None,
        'client': str(CLIENT) if CLIENT else None,
        'meta': str(META) if META else None,
        'litematica': str(LITEMATICA) if LITEMATICA else None,
        'malilib': str(MALILIB) if MALILIB else None,
        'libraries': len(LIBRARIES),
        'ready': all([ok(GAME), ok(JAVA), ok(CLIENT), ok(META), ok(LITEMATICA), ok(MALILIB)]),
    }


if __name__ == '__main__':
    print(len(defaults()), 'blocks')
