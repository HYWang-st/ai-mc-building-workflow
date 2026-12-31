# 项目模板 · _template

`python3 mc.py new` 会按这里生成项目。本模板目录本身不会被面板当作项目显示（以下划线开头）。

```
projects/<id>/
├─ project.json     # 项目登记：版本 / 种子 / 维度 / 模式 / 阶段 / 选址 / 投影
├─ README.md        # 项目卡（由工具自动维护）
├─ survey/          # 地形采样、sites.json、地形图.png、选址报告.md
├─ design/          # design.py 方块设计源
├─ sandbox/         # 沙盘.html、预览图 *.png、材料清单.csv
├─ litematic/       # 用户确认后导出的 *.litematic、材料清单.csv、放置说明.md
└─ scene/           # 实景采集批次（改造/扩建）
```

## 阶段

`created → surveyed → sited → designed → sandbox → confirmed → exported → placed`

- `created`：已建项目。
- `surveyed`：完成离线采样与自动选址（`mc.py survey`）。
- `sited`：已选定选址，记录投影原点世界坐标（`mc.py site`）。
- `designed`：设计稿已就绪（可选，通常与 sandbox 一起到达）。
- `sandbox`：看稿沙盘和预览已生成（`mc.py preview`）。
- `confirmed`：用户明确确认了当前沙盘版本（`mc.py confirm --version v1`）。
- `exported`：已导出正式投影、材料表与放置说明（`mc.py export`）。
- `placed`：游戏内已完成放置（`mc.py placed`）。

改造 / 扩建项目不强制走勘探：建项目时用 `--mode renovate` 或 `--mode expand`，可以先 `mc.py capture` 导入实景，再写设计稿并 `mc.py preview`，阶段会直接推进到 `sandbox`。
