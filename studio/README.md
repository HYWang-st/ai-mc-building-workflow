# studio/ · 工具实现

命令入口在根目录 [`mc.py`](../mc.py)，本目录是按职责拆开的实现，供查阅、扩展与排错。下文命令都从仓库根目录执行。

| 文件 | 职责 | 对应文档 |
|---|---|---|
| `env.py` | 定位客户端 jar、版本元数据、Java、Litematica / MaLiLib 与依赖库；维护 `.cache/` | [01-安装与部署](../docs/01-安装与部署.md) |
| `projects.py` | 项目目录、`project.json`、阶段推进、项目卡 README | [09-项目管理与面板](../docs/09-项目管理与面板.md) |
| `terrain.py` + `Terrain.java` | 离线地形采样、滑窗评分选址、地形图与选址报告 | [02-地形勘探与选址](../docs/02-地形勘探与选址.md) |
| `model.py` | 方块设计源 `Build` 与构件函数，写出 Litematica 投影 | [03-设计建模](../docs/03-设计建模.md) |
| `render.py` + `light.cpp` | 由投影生成近似阴影预览图 | [03-设计建模](../docs/03-设计建模.md) |
| `pipeline.py` | `preview` / `confirm` / `export` / `placed` 流水线与放置说明 | [04](../docs/04-沙盘看稿.md) · [05](../docs/05-投影导出与校验.md) |
| `sandbox.py` + `sandbox/` | 编译 Studio 3D 交互沙盘 HTML、无头拍照 | [04-沙盘看稿](../docs/04-沙盘看稿.md) · [sandbox/README](sandbox/README.md) |
| `sparse.py` + `ReadSparse.java` | 稀疏/增量投影读写与校验（改造、扩建用） | [05-投影导出与校验](../docs/05-投影导出与校验.md) |
| `scene/` | 实景采集归档、体素导入、实景沙盘与配准 | [07-实景采集](../docs/07-实景采集与改造扩建.md) · [scene/README](scene/README.md) |
| `panel.py` + `panel/` | 本机可视化面板（只监听 127.0.0.1） | [09-项目管理与面板](../docs/09-项目管理与面板.md) |
| `nbt.py` + `Native.java` | GZip NBT 读写、从客户端注册表导出方块默认状态 | [05](../docs/05-投影导出与校验.md) · [08](../docs/08-版本适配.md) |
| `smoke.py` | 最小离线自检：编译并校验一件 9×4×7 测试投影到 `.cache/` | [05](../docs/05-投影导出与校验.md) |

## 环境解析顺序

`env.py` 按 **环境变量 > `mcstudio.json` > 自动探测** 定位本机环境：PrismLauncher 目录、实例目录、Java、客户端 jar、版本元数据、Litematica 与 MaLiLib jar。DataVersion 从客户端 jar 内 `version.json` 读取，不在代码里写死。

```sh
python3 mc.py doctor          # 查看解析结果与是否就绪
python3 mc.py doctor --json   # 机器可读
```

支持的覆盖项见根目录 [`mcstudio.example.json`](../mcstudio.example.json) 与 [docs/01](../docs/01-安装与部署.md)。路径可在 `mcstudio.json`（已被 git 忽略）里配置，也可用 `MC_VERSION`、`MC_GAME`、`MC_JAVA_BIN`、`MC_CLIENT_JAR`、`MC_META_JSON`、`MC_LITEMATICA_JAR`、`MC_MALILIB_JAR`、`PRISM_HOME` 环境变量。

## 设计源接口（`design.py`）

每个项目的唯一可编辑源是 `projects/<id>/design/design.py`，入口固定：

```python
from model import Build

NAME = '示例小屋'                      # 也是投影文件名
DESCRIPTION = '正面朝南，地面 Y=0'
def design():
    b = Build(9, 6, 9)                # X 宽、Y 高、Z 深
    b.box(0, 0, 0, 8, 0, 8, 'stone_bricks')
    b.put(1, 1, 4, 'spruce_log')
    b.stair(4, 1, 7, 'spruce', 'north')
    return b

VIEWS = [('全景', dict(az=30, el=28, width=1800, samples=12)),
         ('俯视', dict(az=0, el=90, width=1200, samples=5))]
```

- 坐标：西北最低角为 `(0, 0, 0)`，+X 东、+Y 上、+Z 南；范围两端均含，越界报错。
- 常用方法：`put` / `box` / `at` / `door` / `stair` / `connect` / `materials`，详见 [docs/03](../docs/03-设计建模.md) 与 `model.py` 源码。
- `VIEWS` 控制静态预览图的机位；沙盘与正式导出都读取同一份 `design()` 结果。
- 固定随机种子（使用 `random.Random(种子)`），保证重复生成得到逐格一致的设计。

## 离线校验说明了什么

- 已核对：GZip/NBT 读回、LitematicaBitArray 索引逐格比对、客户端注册表方块状态存在性与必需属性、文件内方块计数与尺寸。
- 未包含：容器内容、告示牌文字、独立实体、红石计划刻与方块实体附加数据。
- 材料表按**直接放置的物品**统计，不展开合成配方；水源、树叶等有专门说明列。
- 以上都属于离线检查，不等于游戏内实测；实际放置验证只能由玩家完成。

## 自检

```sh
python3 studio/smoke.py                 # 只写 .cache，不产生项目文件
python3 mc.py doctor
```
