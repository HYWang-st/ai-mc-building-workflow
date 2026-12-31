<div align="center">

<img src="docs/assets/logo.svg" width="92" alt="AI 自动 MC 建筑工作流">

# AI 自动 MC 建筑工作流

**游戏版本 + 种子交给 AI，剩下的按阶段走完：离线勘探 → 自动选址 → 方块设计 → 3D 沙盘看稿 → 确认 → 整城投影 → 游戏内落成。**

[![License: MIT](https://img.shields.io/badge/License-MIT-0d766e.svg)](LICENSE)
[![Minecraft Java 26.3](https://img.shields.io/badge/Minecraft%20Java-26.3-0d766e.svg)](#版本与边界)
[![Litematica 0.29.2](https://img.shields.io/badge/Litematica-0.29.2-4f9d92.svg)](#版本与边界)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3b6f8f.svg)](#快速开始)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-e08a3c.svg)](#贡献与约定)

<a href="https://hywang-st.github.io/ai-mc-building-workflow/demo/jungle-city.html"><img src="https://img.shields.io/badge/%E2%96%B6%20%E6%89%93%E5%BC%80%203D%20%E6%B2%99%E7%9B%98-0d766e?style=for-the-badge&labelColor=071917" alt="打开 3D 沙盘"></a>
<a href="https://hywang-st.github.io/ai-mc-building-workflow/"><img src="https://img.shields.io/badge/%E9%A1%B9%E7%9B%AE%E5%B1%95%E5%8E%85-1f5a53?style=for-the-badge" alt="项目展厅"></a>
<a href="#快速开始"><img src="https://img.shields.io/badge/%E5%BF%AB%E9%80%9F%E5%BC%80%E5%A7%8B-e08a3c?style=for-the-badge" alt="快速开始"></a>

[案例展示](#案例展示) · [这是什么](#这是什么) · [快速开始](#快速开始) · [把仓库交给你的 AI](#把仓库交给你的-ai) · [工作流程](#工作流程) · [可视化面板](#可视化面板) · [示例项目](#示例项目) · [文档索引](#文档索引)

</div>

<table>
  <tr>
    <td width="33.33%"><img src="docs/assets/jungle/game-day.jpg" alt="游戏内实拍：白昼的树冠步道"></td>
    <td width="33.33%"><img src="docs/assets/jungle/game-dusk.jpg" alt="游戏内实拍：黄昏的树冠桥网与落日"></td>
    <td width="33.33%"><img src="docs/assets/jungle/game-night.jpg" alt="游戏内实拍：入夜的万家灯火与飞艇"></td>
  </tr>
  <tr>
    <td align="center"><sub>白昼 · 树冠步道</sub></td>
    <td align="center"><sub>黄昏 · 树冠桥网与落日</sub></td>
    <td align="center"><sub>入夜 · 万家灯火</sub></td>
  </tr>
</table>
<p align="center"><sub>游戏内实拍 · Minecraft Java 26.3 客户端 · 2026-12-26 · 翠境 · 双汊林湾（整城 R5）</sub></p>

## 案例展示

> **翠境 · 双汊林湾** —— 按本流程从零走完的真实项目（新建）：一行种子 → 448 × 448 格离线勘探 → 四处河岸选址 → 整城方块设计 → 交互沙盘看稿 → 确认 → 整城投影 → 游戏内落成。

<p align="center">
  <a href="https://hywang-st.github.io/ai-mc-building-workflow/demo/jungle-city.html"><img src="docs/assets/jungle/city-sandbox.jpg" width="100%" alt="整城 3D 沙盘 · 点击在线打开"></a>
</p>
<p align="center"><sub>▲ 点图直接打开 3D 整城沙盘 · 单文件离线 HTML · 47 处景点 / 44 个功能层 / 89 块牌 / 33 处建筑标志</sub></p>

| 448 × 448 格核心区勘探 | 400 × 368 × 285 格整城 | 24 栋主楼 · 44 个功能层 | 18 座树站 · 26 段树冠桥 | 89 块门牌路牌 | 47 处景点定位 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| 初筛 1,048,576 个样点 → 4 处河岸候选 | Y 35…319，整城投影 R5 | 1,463,719 格非空气 + 9,382,204 格空气 | 云鲸号 104 × 46 × 64，客舱 16 床 | 29 悬挂 + 60 普通，写入投影 | 33 处建筑标志可近看 |

### ① 离线勘探与自动选址

<table>
  <tr>
    <td width="50%"><img src="docs/assets/jungle/map-full.jpg" width="100%" alt="双汊林湾全域地形定位图"></td>
    <td width="50%"><img src="docs/assets/jungle/map-sites.jpg" width="100%" alt="四处河岸候选地对照图"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>全域定位图</b> · 周边 1024 × 1024 格地形重采；深绿为丛林、黄绿为竹林，金框是 448 × 448 核心区，金点为西岸起步地。</sub></td>
    <td valign="top"><sub><b>四址对照</b> · A / B / C / D 四处河岸候选，标出起步地、样区、2×2 粗树干、水域与遗迹；最终选定 C 区双汊林湾。</sub></td>
  </tr>
</table>

### ② 3D 沙盘 · 多层级、多功能

<table>
  <tr>
    <td width="50%"><img src="docs/assets/jungle/city-floor.jpg" width="100%" alt="整城沙盘按楼层查看并切换到剖面"></td>
    <td width="50%"><img src="docs/assets/jungle/terrain-layers.jpg" width="100%" alt="地形沙盘关闭树冠并拉低剖切上限"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>进层看功能</b> · 44 个功能楼层可选「室内 / 剖面 / 外观」；剖面默认切在楼层上方，高度滑块可拖。</sub></td>
    <td valign="top"><sub><b>图层与剖切</b> · 地形沙盘的树冠 / 树干与竹 / 水面 / 藤蔓独立开关；剖切上限拖到 Y70，林下地表与河床立刻显现。</sub></td>
  </tr>
</table>
<table>
  <tr>
    <td width="50%"><img src="docs/assets/jungle/city-night.jpg" width="100%" alt="整城沙盘夜景模式"></td>
    <td width="50%"><img src="docs/assets/jungle/city-ship-ui.jpg" width="100%" alt="整城沙盘云鲸号飞艇机位"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>夜景模式</b> · 一键切换日夜，灯笼、菌光体与窗格亮起；原生林、水面、绿化与倒影分别可关。</sub></td>
    <td valign="top"><sub><b>飞艇 · 登艇视角</b> · 「飞艇 / 客舱 / 驾驶室 / 双层剖面」各有专属机位；客舱 16 个床位，内梯直上观景甲板。</sub></td>
  </tr>
</table>

### ③ 多角度画廊

<table>
  <tr>
    <td width="33.33%"><img src="docs/assets/jungle/city-overview.jpg" alt="整城鸟瞰"></td>
    <td width="33.33%"><img src="docs/assets/jungle/city-balloons.jpg" alt="三色热气球"></td>
    <td width="33.33%"><img src="docs/assets/jungle/city-airship.jpg" alt="云鲸号飞艇"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>整城鸟瞰</b> · 24 栋主楼藏在原生林冠之间，树冠桥把 18 座树站连成一张网。</sub></td>
    <td valign="top"><sub><b>三色热气球</b> · 朝霞、暮兰、远帆分别悬在 Y115、Y130、Y147。</sub></td>
    <td valign="top"><sub><b>云鲸号</b> · 外廓 104 × 46 格、高 64 格的双层飞艇。</sub></td>
  </tr>
</table>
<table>
  <tr>
    <td width="33.33%"><img src="docs/assets/jungle/city-interior.jpg" alt="星图附魔厅"></td>
    <td width="33.33%"><img src="docs/assets/jungle/city-section.jpg" alt="木墅剖面"></td>
    <td width="33.33%"><img src="docs/assets/jungle/city-warehouse.jpg" alt="雨棚总仓"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>星图附魔厅</b> · 15 个普通书架围合附魔台，屋顶是一本翻开的书。</sub></td>
    <td valign="top"><sub><b>木墅剖面</b> · 剖切到楼层上方，从上方查看室内平面布局。</sub></td>
    <td valign="top"><sub><b>雨棚总仓</b> · 两层 144 个货架木桶，用颜色标区。</sub></td>
  </tr>
</table>
<table>
  <tr>
    <td width="33.33%"><img src="docs/assets/jungle/terrain-crown.jpg" alt="树冠近景"></td>
    <td width="33.33%"><img src="docs/assets/jungle/terrain-bridge.jpg" alt="双树跨河"></td>
    <td width="33.33%"><img src="docs/assets/jungle/terrain-cut.jpg" alt="林下剖切"></td>
  </tr>
  <tr>
    <td valign="top"><sub><b>树冠近景</b> · 210 号巨树连续主干 30 格，树冠选址的参照点。</sub></td>
    <td valign="top"><sub><b>双树跨河</b> · 195 号与 222 号相距 47.4 格，参考桥面 Y80–83。</sub></td>
    <td valign="top"><sub><b>林下剖切</b> · 关闭树冠、拉低上限，看林下地面与河道。</sub></td>
  </tr>
</table>

### 在线与离线打开 3D 沙盘

| 沙盘 | 在线打开（推荐） | 离线文件（克隆后本地双击） | 体积 |
|---|---|---|---|
| **整城 · 翠境双汊林湾 R5** | **[▶ 打开整城沙盘](https://hywang-st.github.io/ai-mc-building-workflow/demo/jungle-city.html)** | `docs/demo/jungle-city.html` | 约 5.5 MB |
| **地形 · C 区 448 × 448** | **[▶ 打开地形沙盘](https://hywang-st.github.io/ai-mc-building-workflow/demo/jungle-terrain.html)** | `docs/demo/jungle-terrain.html` | 约 5.3 MB |

- **离线可用**：每个沙盘都是**单个 HTML 文件**——样式、Three.js 引擎、地形与建筑数据全部内嵌，不请求任何外部资源。在 **[项目展厅](https://hywang-st.github.io/ai-mc-building-workflow/)** 里可一键下载，断网双击打开；克隆仓库后直接打开 `docs/demo/` 下同名文件也行。
- **操作**：左键环视、右键平移、滚轮缩放，`H` 隐藏 / 恢复界面，点小地图移动。整城沙盘按楼层进屋 / 剖面 / 外观、切换夜景、拖动高度剖切、查 33 处建筑标志与 89 块牌文；地形沙盘开关四个地形图层、调剖切上限与显示精度。
- **渲染要求**：浏览器需支持 WebGL 2（桌面 Chrome / Edge / Safari 均可）。
- **数据边界**：沙盘是设计源的**近似渲染**，家具、灯具、流体和光照为简化显示；正式方块状态以离线校验后的投影与游戏内实际为准。完整图集与数据见 **[项目展厅](https://hywang-st.github.io/ai-mc-building-workflow/)**。

## 这是什么

一套面向 **Minecraft Java 版** 的 AI 建筑工作流，由**工具 + 规范**组成。任何人（或任何 AI Agent）拿到你的游戏版本和世界种子，都能按同一套流程产出可交付的建筑。

- **只需要版本和种子**：AI 自动完成「离线勘探地形 → 评分选址 → 写方块设计源 → 生成交互沙盘请你看稿」；**你明确确认当前沙盘版本后**才导出 `.litematic` 投影，并附材料表、放置说明和游戏内操作教学。
- **不绑定服务器、版本和种子**：客户端 jar、版本元数据、Java、模组路径全部自动探测或配置；每个项目独立记录版本、种子、维度、地图与模式（新建 / 改造 / 扩建），可以同时管理多套世界。
- **AI 和人共用同一份数据**：每个项目一个目录，`project.json` 记录阶段，`design.py` 是唯一可编辑的方块设计源。人用可视化面板看沙盘、翻预览；AI 通过 `mc.py` 和 `docs/` 接手，换一台电脑也能继续。
- **纯本地、只读**：工具只读取本机客户端 jar、模组 jar 与 Java 做离线计算，**不启动游戏、不写存档、不上传文件**。生成的沙盘是一个可双击打开的离线 HTML。

<img src="docs/assets/flow.svg" alt="工作流程：版本种子 → 离线勘探 → 自动选址 → 方块设计 → 沙盘看稿 → 用户确认 → 正式投影 → 游戏内放置" width="100%">

## 快速开始

**环境要求**：Python 3.10+、Java（26.3 对应 Java 25+，带 `javac`）、Minecraft Java 客户端 jar 及其 libraries、Litematica 与 MaLiLib 模组 jar。`clang++` / `g++` 用于渲染静态预览图，Node.js + Chrome 仅用于可选的无头截图。全部细节见 [安装与部署](docs/01-安装与部署.md)。

```sh
git clone https://github.com/HYWang-st/ai-mc-building-workflow.git
cd ai-mc-building-workflow
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 mc.py doctor                                    # 逐项检查环境，全部 OK 再继续
python3 mc.py panel                                     # 打开可视化面板 http://127.0.0.1:8765
```

`doctor` 会按 **环境变量 > `mcstudio.json` > 自动探测** 的顺序定位 PrismLauncher、实例目录、Java、客户端 jar 与模组；没有 Prism 的话复制 [`mcstudio.example.json`](mcstudio.example.json) 为 `mcstudio.json` 填路径即可。

**从零做一个项目**（以新建为例）：

```sh
python3 mc.py new 山丘小屋 --version 26.3 --seed 123456789
python3 mc.py survey 山丘小屋                  # 离线采样 + 自动选址，默认中心 ±256 格
python3 mc.py site 山丘小屋 --name A           # 选定 A 号候选址，记录投影原点世界坐标
# 编辑 projects/山丘小屋/design/design.py       （接口见 docs/03）
python3 mc.py preview 山丘小屋                 # 生成 sandbox/沙盘.html 与预览图，不导出投影
python3 mc.py confirm 山丘小屋 --version v1    # 用户看完沙盘并明确确认之后
python3 mc.py export 山丘小屋                  # 正式投影 + 材料表 + 放置说明
python3 mc.py placed 山丘小屋                  # 游戏内放完后标记
```

| 地块模式 | 你提供什么 | 设计依据 | 确认后交付 |
|---|---|---|---|
| **新建** `new` | 游戏版本、种子；可选地图名或大致坐标 | 种子离线生成地形 | 确认范围内的整体投影 |
| **改造** `renovate` | 你在游戏里采集的 `.litematic`、两个角点、世界/维度、保留要求 | 服内现状实景，先还原再在副本设计 | 只含改动区域的增量投影 |
| **扩建** `expand` | 旧区实景 + 框外新地块的种子与坐标 | 实景优先，外围按种子推算，重点核对交界 | 新增工程与必要接缝的增量投影 |

> 用 AI 时不需要自己敲这些命令——把下一节的话发给它就行。想先体验成品，直接回到上面的 **[在线 3D 沙盘](#在线与离线打开-3d-沙盘)**。

## 把仓库交给你的 AI

这是这个仓库的核心用法：把仓库链接和下面整段话发给你自己的 AI 编程助手（Claude Code、Codex、WorkBuddy 等均可），让它接手：

```text
请接手这个仓库：https://github.com/HYWang-st/ai-mc-building-workflow

先读 README.md、AGENTS.md、docs/00-工作流程.md，然后按顺序做：
1. 按 docs/01-安装与部署.md 装好依赖并运行 `python3 mc.py doctor`，直到全部 OK；环境没就绪先解决环境，不要硬跑。
2. 我的游戏版本是 Java 26.3，世界种子是 <种子>；在 <坐标或"出生点附近"> 做一座 <需求>。
3. 严格按阶段推进：勘探 → 选址 → 设计 → 沙盘看稿。看稿阶段只给我沙盘，不要导出投影；我明确确认当前版本后，你再 confirm 并 export。
4. 交付时告诉我：尺寸、投影原点与世界坐标、入口朝向、建造顺序、主要材料，并区分哪些是离线校验、哪些只是近似预览、哪些还没在游戏内验证。
```

AI 需要知道的规范都在 [AGENTS.md](AGENTS.md) 与 [docs/](docs/) 里：

- [AGENTS.md](AGENTS.md)：接手规程——先分模式、先沙盘后投影、确认门槛、一次成稿、诚实交付。
- [docs/00-工作流程.md](docs/00-工作流程.md)：阶段、命令与产物契约。
- 全部状态都在 `projects/<id>/`：换电脑只要重新 `doctor`、把项目目录拷过去就能续做。

## 工作流程

| 阶段 | 进入命令 | 产物（`projects/<id>/` 下） | 说明 |
|---|---|---|---|
| `created` 已建项目 | `mc.py new` | `project.json`、`README.md` | 登记版本、种子、维度、地图、模式 |
| `surveyed` 已勘探 | `mc.py survey` | `survey/surface.csv.gz`、`地形图.png`、`sites.json`、`选址报告.md` | 离线采样 + 滑窗评分 |
| `sited` 已选址 | `mc.py site` | `project.json` 的 `site` | 记录投影原点的世界 XYZ |
| `designed` 已设计 | 写入 `design/design.py` | 唯一可编辑的方块设计源 | 固定随机种子 |
| `sandbox` 沙盘看稿 | `mc.py preview` | `sandbox/沙盘.html`、预览 `*.png`、`材料清单.csv` | **只写沙盘，不写正式投影** |
| `confirmed` 用户已确认 | `mc.py confirm` | `confirmation` 记录 | 用户明确认可当前沙盘版本才能到达 |
| `exported` 已导出投影 | `mc.py export` | `litematic/<名称>.litematic`、`材料清单.csv`、`放置说明.md` | 离线读回校验通过才落盘 |
| `placed` 游戏内放置 | `mc.py placed` | — | 玩家反馈放置完成后标记 |

**两条硬规则**

1. **看稿前不出投影**：用户没有明确确认当前沙盘版本之前，`export` 会直接拒绝；看稿用的临时投影只写 `.cache/preview/<id>/`，不会进入 `litematic/`。
2. **确认后只交一份投影**：新建交整体投影（含场地），改造和扩建只写批准区域的增量；显著变更回到 `design.py`，重新走 `preview → confirm → export`。

## 可视化面板

```sh
python3 mc.py panel            # 默认 http://127.0.0.1:8765，只监听本机
python3 mc.py panel --port 9000 --no-open
```

<img src="docs/assets/sandbox.png" alt="Studio 3D 交互沙盘" width="100%">

- **项目总览**：卡片展示版本、种子、维度、当前阶段、进度步进与下一步提示，支持搜索、按模式筛选、按更新时间 / 名称 / 阶段排序。
- **项目详情抽屉**：候选选址表与地形图、设计信息、预览缩略图、内嵌沙盘查看（iframe，可飞行、剖切、切换昼夜）、`.litematic` 下载、项目卡与选址报告原文、一键复制命令行。
- **新建项目向导**：填名称、模式、版本、种子、维度、地图名、中心坐标即可建项目并推进到勘探。
- **Studio 3D 沙盘**：`preview` 生成的自包含 HTML，双击可离线打开；左键旋转、右键平移、滚轮缩放，支持水平剖切、昼夜、自由飞行（WASD + Q/E）、模型显隐 / 旋转 / 改原点、保存与载入布局 JSON、导出 PNG 截图。

面板通过 `/api/env`、`/api/projects`、`/api/project/<id>`、`/api/create`、`/api/stage` 读取数据，所有文件都留在本机。接口与字段说明见 [项目管理与面板](docs/09-项目管理与面板.md)。

## 示例项目

仓库自带一个完整跑通全流程的示例：[`projects/example-shore-pavilion/`](projects/example-shore-pavilion/README.md)（**示例 · 雪岸听涛亭**）。

| 项 | 值 |
|---|---|
| 模式 / 版本 / 种子 | 新建 · Java 26.3（DataVersion 5023）· 种子 `20260101` |
| 勘探 | 主世界 512 × 512（X -256..255，Z -256..255），滑窗 65 × 65，6 个候选址 |
| 选定选址 | A 号 · 积雪针叶林 · 投影原点 X `-32` / Y `62` / Z `-192` · 65×65 高差 2 格 |
| 设计 | 17 × 11 × 13 格，非空气方块 1,026 个（石基木亭、深板岩四坡顶覆雪、樱桃叶檐角） |
| 当前阶段 | `exported` 已导出投影，等待游戏内放置 |

| 种子勘探：512×512 地形图 + 6 个候选址 | 设计预览：雪岸听涛亭 |
|---|---|
| <img src="docs/assets/example-terrain.png" alt="地形图"> | <img src="docs/assets/example-pavilion.jpg" alt="预览" width="100%"> |

**相关文件**：[项目卡](projects/example-shore-pavilion/README.md) · [选址报告](projects/example-shore-pavilion/survey/选址报告.md) · [候选址数据](projects/example-shore-pavilion/survey/sites.json) · [设计源](projects/example-shore-pavilion/design/design.py) · [交互沙盘](projects/example-shore-pavilion/sandbox/沙盘.html)（下载到本地双击打开） · [投影文件](projects/example-shore-pavilion/litematic/雪岸听涛亭.litematic) · [放置说明](projects/example-shore-pavilion/litematic/放置说明.md) · [材料清单](projects/example-shore-pavilion/litematic/材料清单.csv)

> 示例投影用于演示格式与产物；放到自己的世界前先核对游戏版本与坐标。

## 仓库结构

```
.
├─ mc.py                     # 唯一命令入口（doctor / new / survey / site / preview / confirm / export / …）
├─ AGENTS.md                 # AI 接手规程
├─ docs/                     # 00–09 规范文档 + 截图
│  ├─ index.html             #   项目展厅（GitHub Pages 首页，离线可开）
│  ├─ demo/                  #   展厅里的两个离线 3D 沙盘（单文件 HTML）
│  ├─ assets/jungle/         #   展厅图集（勘探图 / 多层图 / 多角度 / 游戏实拍）
│  └─ assets/                #   面板截图、流程图、Logo、示例图
├─ studio/                   # 工具实现
│  ├─ env.py                 #   环境与版本自动探测
│  ├─ terrain.py Terrain.java#   离线地形采样
│  ├─ model.py render.py     #   方块设计源、预览渲染
│  ├─ pipeline.py projects.py#   阶段流水线、项目库
│  ├─ sandbox.py sandbox/    #   Studio 3D 交互沙盘
│  ├─ scene/                 #   实景采集、体素还原、配准合并
│  └─ panel.py panel/        #   本地可视化面板
├─ projects/
│  ├─ _template/             # 新项目模板
│  ├─ example-shore-pavilion/# 完整示例
│  └─ <你的项目>/            # 默认被 git 忽略，只留本机
├─ requirements.txt
├─ mcstudio.example.json     # 本机环境覆盖模板（复制为 mcstudio.json）
└─ LICENSE
```

## 文档索引

| 文档 | 内容 |
|---|---|
| **[项目展厅（在线）](https://hywang-st.github.io/ai-mc-building-workflow/)** | 翠境 · 双汊林湾完整图集、数据表与两个离线 3D 沙盘入口（源文件 `docs/index.html`） |
| [00 工作流程](docs/00-工作流程.md) | 阶段、门槛、坐标约定、产物契约 |
| [01 安装与部署](docs/01-安装与部署.md) | 依赖、克隆安装、环境解析顺序、把仓库交给 Agent |
| [02 地形勘探与选址](docs/02-地形勘探与选址.md) | `survey` 参数、候选址评分、输出文件与限制 |
| [03 设计建模](docs/03-设计建模.md) | `design.py` 入口、`Build` API、坐标、构件与预览 |
| [04 沙盘看稿](docs/04-沙盘看稿.md) | `preview`、沙盘操作、确认门槛、布局 JSON、自动截图 |
| [05 投影导出与校验](docs/05-投影导出与校验.md) | `confirm` / `export`、离线校验内容、增量规则、冒烟测试 |
| [06 游戏内放置](docs/06-游戏内放置.md) | Litematica 0.29.2 图文步骤：加载、原点、旋转、材料列表、粘贴 |
| [07 实景采集与改造扩建](docs/07-实景采集与改造扩建.md) | 玩家采集步骤、归档还原、差异与增量交付、多批次合并 |
| [08 版本适配](docs/08-版本适配.md) | 当前验证范围、换版本要改哪里、常见报错 |
| [09 项目管理与面板](docs/09-项目管理与面板.md) | 多版本/种子/地图管理、面板用法、HTTP 接口、命令速查 |

工具内部的实现说明：[studio/README.md](studio/README.md)、[studio/sandbox/README.md](studio/sandbox/README.md)、[studio/scene/README.md](studio/scene/README.md)。

## 版本与边界

- **当前验证链**：Minecraft Java **26.3** · DataVersion **5023** · Litematica **0.29.2** + MaLiLib **0.30.3** · 投影格式 7.1 · Python 3.10+。
- **换版本**：`DataVersion` 等从本机客户端 jar 自动读取，不写死在代码里；新版本仍需核实客户端、模组与注册表后运行 `python3 studio/smoke.py` 自检，步骤见 [08-版本适配](docs/08-版本适配.md)。
- **三层验证要分清**：
  1. **离线格式校验**（`export` 自动完成）：GZip/NBT 读回、LitematicaBitArray 索引逐格比对、客户端注册表方块状态检查；
  2. **近似预览**（`preview` / 沙盘）：阴影渲染与 Three.js 沙盘，贴图与光照和游戏有差异；
  3. **游戏内实测**：只有玩家在游戏里放下并反馈后，才能说已实测；仓库不会替你声称这一点。
- **不保留的内容**：容器物品、告示牌文字、独立实体、红石计划刻与方块实体附加数据；材料表按直接放置的物品统计，不展开合成配方。
- **地形是推算**：`survey` 基于本机客户端离线生成的世界，不等于服务器实测；服内可能有插件地形、跨版本生成与人工改动，放置前请用 F3 核对坐标与地面高度。

## 隐私与 git

仓库只公开工具、文档、模板、一个示例，以及作者已同意展示的案例素材（`docs/index.html`、`docs/demo/`、`docs/assets/jungle/`，来自作者自己的作品《翠境 · 双汊林湾》）。其余个人内容已写入 [`.gitignore`](.gitignore)，只保留在你的电脑上：

```gitignore
/建筑/  /模组/  /projects/*   # 个人作品与项目全部忽略，只放行 _template/ 与 example-shore-pavilion/
.cache/  .workbuddy/  __pycache__/  *.pyc  .venv/  .DS_Store
mcstudio.json  AGENTS.local.md
```

`git status` 里看不到自己的项目和缓存；如果想把某个作品开源，可在 `.gitignore` 里单独放行它。本仓库不包含任何服务器连接地址、账号、存档或聊天记录；展厅沙盘与页面均为不发起外部请求的离线文件。

## 常见问题

| 现象 | 处理 |
|---|---|
| `doctor` 报找不到客户端 / 模组 / Java | 在 `mcstudio.json` 指定路径，或设置对应环境变量，见 [01-安装与部署](docs/01-安装与部署.md) |
| 项目版本与本机工具链不一致 | 项目记录的是创建时的版本，工具链按当前环境解析，见 [08-版本适配](docs/08-版本适配.md) |
| 预览图渲染失败 | 检查 `clang++` / `g++` 是否可用；只影响 PNG，不影响沙盘与导出 |
| `sandbox.py shot` 报缺少 `playwright-core` | 可选功能，按 [studio/sandbox/README.md](studio/sandbox/README.md) 安装即可 |
| 中文方块名显示成英文 | 本机 Prism 缺少 `zh_cn` 语言文件，只影响显示，不影响投影 |
| 3D 沙盘打不开或黑屏 | 需要支持 WebGL 2 的桌面浏览器；手机端可打开但不保证交互体验 |

## 贡献与约定

- 新构件、新方块状态映射、新版本适配、更好的排错提示都欢迎 PR。
- 改动 `studio/` 后先跑 `python3 studio/smoke.py` 与 `python3 mc.py doctor`，确认示例项目仍能 `preview`。
- 除作者明确同意展示的展厅素材外，不要提交真实服务器地址、玩家名、存档、聊天记录或个人作品；示例与测试数据请用公开种子。

## 许可与致谢

- 本项目代码与文档以 [MIT License](LICENSE) 开源。
- 案例《翠境 · 双汊林湾》的展示图片与沙盘由作者制作并授权随仓库公开；其完整设计文件不在本仓库中。
- [Litematica](https://github.com/maruohon/litematica) 与 [MaLiLib](https://github.com/maruohon/malilib) 是 maruohon 的第三方模组，**不包含在本仓库中**；生成和使用投影时需要在客户端里自行安装。
- 沙盘内嵌 [Three.js](https://threejs.org/) 0.180.0（MIT，许可见 `studio/sandbox/THREE-LICENSE.txt`）。
- 本项目与 Mojang Studios / Microsoft 无关，不包含任何游戏资源文件；所有方块数据均从你本机的正版客户端读取。

<p align="center"><sub><a href="https://hywang-st.github.io/ai-mc-building-workflow/demo/jungle-city.html">▶ 现在就去 3D 沙盘里逛逛</a> · <a href="#ai-自动-mc-建筑工作流">回到顶部</a></sub></p>
