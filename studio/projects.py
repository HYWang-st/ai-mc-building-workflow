"""项目库：每个项目一个目录 projects/<id>/project.json。

项目把「游戏版本 + 种子 + 地图/世界 + 维度 + 模式 + 阶段」登记在一起，
所有产物（勘探、设计、沙盘、投影、实景）都落在项目目录内，便于面板与 AI 接手。
"""
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402

PROJECTS = ROOT / 'projects'
TEMPLATE = PROJECTS / '_template'

MODES = {'new': '新建', 'renovate': '改造', 'expand': '扩建'}
DIMENSIONS = {'overworld': '主世界', 'nether': '下界', 'end': '末地'}
STAGES = ['created', 'surveyed', 'sited', 'designed', 'sandbox', 'confirmed', 'exported', 'placed']
STAGE_LABEL = {
    'created': '已建项目',
    'surveyed': '已勘探',
    'sited': '已选址',
    'designed': '已设计',
    'sandbox': '沙盘看稿',
    'confirmed': '用户已确认',
    'exported': '已导出投影',
    'placed': '游戏内放置',
}

DIRS = ['survey', 'design', 'sandbox', 'litematic', 'scene']


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def slugify(text, fallback='project'):
    text = text.strip().lower()
    text = re.sub(r'[\\/:*?"<>|\s]+', '-', text)
    text = re.sub(r'-+', '-', text).strip('-._')
    return text[:48] or fallback


def stages_after(stage):
    return STAGES[STAGES.index(stage) + 1:] if stage in STAGES else STAGES[:]


def project_paths(folder):
    folder = Path(folder)
    return {
        'root': folder,
        'survey': folder / 'survey',
        'design': folder / 'design',
        'sandbox': folder / 'sandbox',
        'litematic': folder / 'litematic',
        'scene': folder / 'scene',
    }


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'project.json').read_text())
    meta['_dir'] = str(folder)
    return meta


def save(project, folder=None):
    folder = Path(folder or project.get('_dir'))
    data = {k: v for k, v in project.items() if not k.startswith('_')}
    data['updatedAt'] = now()
    tmp = folder / 'project.json.tmp'
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(folder / 'project.json')
    return data


def find(ref):
    """按项目 id 或路径定位项目目录。"""
    if not ref:
        raise ValueError('需要项目名')
    candidate = Path(ref).expanduser()
    if (candidate / 'project.json').is_file():
        return candidate.resolve()
    for base in (PROJECTS, ROOT / 'examples'):
        folder = base / ref
        if (folder / 'project.json').is_file():
            return folder.resolve()
    raise FileNotFoundError(f'找不到项目 {ref}。现有项目见 python3 mc.py list')


def create(name, *, version=None, seed=None, mode='new', dimension='overworld',
           world=None, coords=None, ident=None, example=False):
    if not name or not name.strip():
        raise ValueError('项目名称不能为空')
    if mode not in MODES:
        raise ValueError(f'模式只能是 {"/".join(MODES)}')
    if dimension not in DIMENSIONS:
        raise ValueError(f'维度只能是 {"/".join(DIMENSIONS)}')
    version = str(version or env.VERSION)
    if version != env.VERSION:
        raise ValueError(f'本机当前适配 Java {env.VERSION}，不能直接建 {version} 项目。换版本见 docs/08-版本适配.md')
    if seed is None or str(seed).strip() == '':
        if mode == 'new':
            raise ValueError('新建项目必须提供种子（--seed）')
        seed = ''
    try:
        seed_text = str(int(str(seed).strip()))
    except ValueError:
        if seed:
            raise ValueError('种子应为 64 位整数')
        seed_text = ''
    pid = slugify(ident or name)
    folder = PROJECTS / pid
    if folder.exists():
        raise FileExistsError(f'项目已存在：{pid}')
    for sub in DIRS:
        (folder / sub).mkdir(parents=True, exist_ok=True)
        (folder / sub / '.gitkeep').touch()
    stamp = now()
    project = {
        'schema': 1,
        'id': pid,
        'name': name.strip(),
        'mode': mode,
        'version': version,
        'dataVersion': env.DATA_VERSION,
        'seed': seed_text,
        'dimension': dimension,
        'world': world or ('默认主世界' if dimension == 'overworld' else DIMENSIONS[dimension]),
        'coords': coords,
        'stage': 'created',
        'createdAt': stamp,
        'updatedAt': stamp,
        'example': bool(example),
        'survey': None,
        'site': None,
        'design': None,
        'confirmation': None,
        'exports': [],
        'notes': [],
    }
    save(project, folder)
    write_readme(folder, project)
    return folder


def touch_stage(project, stage):
    if stage not in STAGES:
        raise ValueError(f'阶段只能是 {", ".join(STAGES)}')
    if STAGES.index(stage) > STAGES.index(project.get('stage', 'created')):
        project['stage'] = stage
    return project


def set_stage(project, stage):
    if stage not in STAGES:
        raise ValueError(f'阶段只能是 {", ".join(STAGES)}')
    project['stage'] = stage
    return project


def next_step(project):
    """根据模式与阶段给出下一阶段提示（面板与 CLI 用）。"""
    stage = project.get('stage', 'created')
    mode = project.get('mode', 'new')
    if stage == 'created':
        if mode == 'new':
            return '运行 `python3 mc.py survey <项目>` 做地形勘探与自动选址'
        return '用 `python3 mc.py capture <项目> <实景.litematic> --corners ...` 导入实景，或直接写设计稿'
    if stage == 'surveyed':
        return '查看 survey/选址报告.md，选一个址后运行 `python3 mc.py site <项目> --name A 号`'
    if stage == 'sited':
        return '在 design/design.py 写设计稿，再运行 `python3 mc.py preview <项目>` 生成沙盘与预览'
    if stage == 'designed':
        return '运行 `python3 mc.py preview <项目>` 生成可交互沙盘与预览图'
    if stage == 'sandbox':
        return '把沙盘交给用户看稿；用户明确确认后运行 `python3 mc.py confirm <项目>`'
    if stage == 'confirmed':
        return '运行 `python3 mc.py export <项目>` 导出正式投影与放置说明'
    if stage == 'exported':
        return '按 litematic/放置说明.md 在游戏内放置，完成后运行 `python3 mc.py placed <项目>`'
    return '项目已完成；改稿请回到设计源重新 preview，再确认导出新版本'


def list_folders():
    folders = []
    if PROJECTS.is_dir():
        for child in sorted(PROJECTS.iterdir()):
            if (child / 'project.json').is_file() and not child.name.startswith('_'):
                folders.append(child)
    return folders


def summary(folder):
    project = load(folder)
    paths = project_paths(folder)
    sandboxes = sorted(p.name for p in paths['sandbox'].glob('*.html'))
    previews = sorted(p.name for p in paths['sandbox'].glob('*.png')) + sorted(p.name for p in paths['sandbox'].glob('*.jpg'))
    litematics = sorted(p.name for p in paths['litematic'].glob('*.litematic'))
    survey_map = next(iter(sorted(paths['survey'].glob('*.png'))), None)
    sites = []
    sites_file = paths['survey'] / 'sites.json'
    if sites_file.is_file():
        try:
            sites = json.loads(sites_file.read_text()).get('sites', [])
        except ValueError:
            sites = []
    scenes = sorted(p.name for p in paths['scene'].iterdir() if p.is_dir() and p.name != 'raw') if paths['scene'].is_dir() else []
    project.pop('_dir', None)
    project['files'] = {
        'sandboxes': sandboxes,
        'previews': previews,
        'litematics': litematics,
        'surveyMap': survey_map.name if survey_map else None,
        'scenes': scenes,
    }
    project['sites'] = sites
    project['nextStep'] = next_step(project)
    return project


def write_readme(folder, project=None):
    """写项目首页：当前阶段、字段与下一步。AI 或人打开目录先看到它。"""
    folder = Path(folder)
    project = project or load(folder)
    lines = [
        f"# {project['name']}",
        '',
        '| 项 | 值 |',
        '|---|---|',
        f"| 项目 ID | `{project['id']}` |",
        f"| 模式 | {MODES.get(project['mode'], project['mode'])} |",
        f"| 游戏版本 | Java {project['version']}（DataVersion {project.get('dataVersion')}） |",
        f"| 种子 | `{project.get('seed') or '—'}` |",
        f"| 维度 / 地图 | {DIMENSIONS.get(project.get('dimension'), project.get('dimension'))} · {project.get('world')} |",
        f"| 当前阶段 | **{STAGE_LABEL.get(project.get('stage'), project.get('stage'))}**（`{project.get('stage')}`） |",
        f"| 更新时间 | {project.get('updatedAt')} |",
        '',
    ]
    if project.get('coords'):
        x, z = project['coords']
        lines += [f"参考坐标：X {x} / Z {z}", '']
    if project.get('site'):
        s = project['site']
        lines += [f"选定选址：**{s.get('name', '')}** · 投影原点 X {s['x']} / Y {s['y']} / Z {s['z']}（西北角，设计 (0,0,0) 对齐此处）", '']
    if project.get('confirmation'):
        c = project['confirmation']
        lines += [f"用户确认：{c.get('version', '')} · {c.get('at', '')} · {c.get('note', '')}", '']
    if project.get('exports'):
        lines += ['## 已导出投影', '', '| 文件 | 方块 | 尺寸 | SHA-256 |', '|---|---:|---|---|']
        for e in project['exports']:
            lines.append(f"| `{e['file']}` | {e.get('blocks', '')} | {'×'.join(map(str, e.get('size', [])))} | `{e.get('sha256', '')[:16]}…` |")
        lines.append('')
    lines += ['## 目录', '', '| 目录 | 内容 |', '|---|---|',
              '| `survey/` | 地形采样、`sites.json` 候选选址、`地形图.png`、`选址报告.md` |',
              '| `design/` | `design.py` 方块设计源（唯一可编辑源） |',
              '| `sandbox/` | 交互沙盘 HTML 与预览图 |',
              '| `litematic/` | 确认后导出的正式投影与放置说明 |',
              '| `scene/` | 实景采集归档与还原（改造/扩建） |', '']
    lines += ['## 下一步', '', f"- {next_step(project)}", '']
    (folder / 'README.md').write_text('\n'.join(lines))


def copy_template(folder):
    """把 projects/_template 中的附加说明复制到新项目（如果存在）。"""
    if TEMPLATE.is_dir():
        for child in TEMPLATE.iterdir():
            if child.name in DIRS or child.name in ('project.json', 'README.md'):
                continue
            target = Path(folder) / child.name
            if not target.exists():
                if child.is_dir():
                    shutil.copytree(child, target)
                else:
                    shutil.copy2(child, target)
