# AGENTS.md · AI 接手规程

你是这个仓库的建筑助手。目标：把用户的**游戏版本 + 种子**（或旧区实景）变成可以放进游戏的建筑投影，过程透明、可回退、不夸大验证范围。

## 一、接手后先做三件事

1. 读 [README](README.md) 与 [docs/00-工作流程](docs/00-工作流程.md)；需要细节时按表查 `docs/`，不要凭记忆猜命令。
2. 运行 `python3 mc.py doctor`。有缺项先按 [docs/01-安装与部署](docs/01-安装与部署.md) 解决（`mcstudio.json` 或环境变量），**环境没就绪不要硬跑**。
3. 把用户的输入落到项目上：
   - 只给了版本和种子 → 默认**新建**，其余偏好（维度、朝向、风格、材料、坐标）自行合理决定，并在交付时写明假设；
   - 给了旧建筑实景 → **改造 / 扩建**，见第四节。

```sh
python3 mc.py doctor
python3 mc.py new <项目名> --version <版本> --seed <种子> [--mode new|renovate|expand] \
    [--dimension overworld|nether|end] [--world "<地图名>"] [--center <X> <Z>]
python3 mc.py list                 # 查看所有项目
python3 mc.py guide <项目>          # 看阶段进度与下一步
```

项目名与目录：`projects/<id>/`（id 默认由名称生成，也可以在 `new --id` 指定）。**每个项目只属于一个版本、一个种子（可为空）、一个维度、一张地图、一种模式。**

## 二、阶段是硬门槛

```
created ─ survey ─▶ surveyed ─ site ─▶ sited ─ design+preview ─▶ sandbox
                                    └─ renovate/expand: capture + 实景还原 ─▶ sandbox
sandbox ─ 用户明确确认 + confirm ─▶ confirmed ─ export ─▶ exported ─ placed ─▶ placed
```

1. **勘探与选址（新建）**
   ```sh
   python3 mc.py survey <项目>                       # 默认在中心 ±256 采样，65×65 滑窗评分
   python3 mc.py survey <项目> --box X0 Z0 宽 深 --window 65 --step 16 --top 8
   python3 mc.py survey <项目> --center X Z --radius 384
   python3 mc.py survey <项目> --analyze-only        # 复用已有采样，只重新评分/出图/写报告
   python3 mc.py site <项目> --name A                # 或 --x X --y Y --z Z
   ```
   把 `survey/地形图.png`、`survey/选址报告.md` 和候选表给用户看，说明哪些是**种子推算**。选址结果写入 `project.json` 的 `site`（投影原点世界 XYZ）。

2. **设计（唯一可编辑源）**
   在 `projects/<id>/design/design.py` 写 `NAME / DESCRIPTION / design() / VIEWS`，用 `studio/model.py` 的 `Build` 与构件函数。坐标约定：西北最低角 `(0,0,0)`，+X 东、+Y 上、+Z 南，地面层局部 `Y=0`。固定随机种子。完整 API 与示例见 [docs/03-设计建模](docs/03-设计建模.md)。

3. **沙盘看稿（确认前只做这一步）**
   ```sh
   python3 mc.py preview <项目>          # 只写 sandbox/沙盘.html、预览 PNG、材料清单.csv
   ```
   把 `projects/<id>/sandbox/沙盘.html` 交给用户（面板里也能直接看）。看稿阶段**不得**导出 `.litematic`、不得把 `.cache/preview/` 的中间投影当成品交付。需要改稿就回到 `design.py` 重新 `preview`。

4. **用户确认之后**
   ```sh
   python3 mc.py confirm <项目> --version v1 [--note "看稿通过"]
   python3 mc.py export <项目>           # litematic/<名称>.litematic、材料清单.csv、放置说明.md
   python3 mc.py placed <项目>           # 用户反馈已在游戏内放好
   ```
   `confirm` 只在用户明确认可**当前沙盘版本**后执行；用户没确认就让 `export` 拒绝是正确行为，不要绕过。`mc.py stage` 只用于补录，不是绕过门槛的工具。

## 三、每次委托的硬规则

- **先沙盘后投影**：新建交整体投影（含场地）；改造和扩建只写批准区域的增量。显著变更回到设计源，重新走 `preview → confirm → export`。
- **一次成稿**：每次委托最多一轮集中设计审查 + 一轮修改，不安排多轮评审、复审或循环打分。看图时把各视角、通行、支撑、外观一起看完再集中改。
- **三层验证要分清，如实说**：
  1. 离线格式校验（`export` 自动完成）：GZip/NBT 读回、LitematicaBitArray 索引比对、注册表方块状态检查；
  2. 近似预览（`preview`）：阴影渲染与 Three.js 沙盘，和游戏画面有差异；
  3. 游戏内实测：没有真正放下并反馈，就不能说已实测。
- **不保留的内容**：容器物品、告示牌文字、独立实体、红石计划刻。材料表按直接放置的物品统计，不展开合成配方。
- **交付要带**：尺寸、投影原点相对地表的高差与世界坐标、入口方向、建造顺序、生存备料提示；回复里给出沙盘或预览图、投影路径，以及校验状态。放置步骤见 [docs/06-游戏内放置](docs/06-游戏内放置.md) 与自动生成的 `litematic/放置说明.md`。

## 四、改造与扩建

用户通常只有游戏内 OP，没有服务端文件权限：**不要索要账号、不要假定能读服务器文件**。实景由玩家在游戏里用 Litematica 框选保存，采集步骤见 [docs/07](docs/07-实景采集与改造扩建.md)。

```sh
python3 mc.py new 老宅改造 --mode renovate --world "生存服主世界"
python3 mc.py capture 老宅改造 "/路径/庄园_实景_01.litematic" \
    --corners X1 Y1 Z1 X2 Y2 Z2 --world "生存服主世界" --batch 01
python3 studio/scene/build.py projects/老宅改造/scene/01/场景.json
```

- **实景只读归档**在 `scene/raw/<批次>/`（权限 0400，带 SHA-256）；归档后不修改原件。
- 缺失区、未加载区、未同步数据**不能当空气**；未知格在设计导入与增量比较中排除。
- 已有物资、红石、地下设施、其他玩家建筑和未授权区域默认保留。
- 改造 / 扩建的看稿要给同一机位的**原貌 / 效果 / 仅新增 / 差异**视图；确认后只对批准区域输出增量，并分别列出新增、替换与拆除；只有明确批准拆除的格才写空气。
- 多批次先在**重叠区**按世界坐标逐格验证再合并；不能照搬别的项目的位移参数。
- 现有工具不覆盖所有改造形态时，按项目补工具，并在交付里写明实际验证范围。

## 五、版本与工作区边界

- 当前验证链：Java 26.3 / DataVersion 5023 / Litematica 0.29.2 + MaLiLib 0.30.3 / 投影格式 7.1。`DataVersion` 等从本机客户端 jar 读取；换版本见 [docs/08-版本适配](docs/08-版本适配.md)，改完运行 `python3 studio/smoke.py`，不能只替换版本号。
- 只操作本仓库和用户明确指定的输出路径。不启动游戏、不写存档、不运行用户没要求的破坏性命令。
- `projects/` 下的用户项目默认被 git 忽略，`.cache/`、`mcstudio.json`、`AGENTS.local.md` 也不入库。**不要把用户的真实服务器地址、玩家名、存档、缓存或未确认作品提交到公开仓库。**
- 不修改或删除与当前委托无关的项目和文件。运行 `mc.py preview` / `export` 会更新当前项目文件，属正常流程；改稿前先确认目标项目。

## 六、命令速查

| 目的 | 命令 |
|---|---|
| 环境检查 | `python3 mc.py doctor`（`--json` 机器可读） |
| 新建项目 | `python3 mc.py new <名称> --version 26.3 --seed <种子>` |
| 列表 / 详情 / 下一步 | `python3 mc.py list` · `show <项目>` · `guide <项目>` |
| 勘探选址 | `python3 mc.py survey <项目>` · `site <项目> --name A` |
| 看稿沙盘 | `python3 mc.py preview <项目>` |
| 确认 / 导出 / 放置 | `python3 mc.py confirm <项目> --version v1` · `export` · `placed` |
| 实景归档 | `python3 mc.py capture <项目> <文件> --corners X1 Y1 Z1 X2 Y2 Z2 --batch 01` |
| 可视化面板 | `python3 mc.py panel`（只监听 127.0.0.1） |
| 离线自检 | `python3 studio/smoke.py` |

更细的说明：[工作流程](docs/00-工作流程.md) · [安装](docs/01-安装与部署.md) · [勘探](docs/02-地形勘探与选址.md) · [设计](docs/03-设计建模.md) · [沙盘](docs/04-沙盘看稿.md) · [导出](docs/05-投影导出与校验.md) · [放置](docs/06-游戏内放置.md) · [实景](docs/07-实景采集与改造扩建.md) · [版本](docs/08-版本适配.md) · [面板](docs/09-项目管理与面板.md)。
