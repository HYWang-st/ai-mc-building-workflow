# Studio 3D · 离线交互沙盘

每个项目看稿用的 `projects/<id>/sandbox/沙盘.html` 由 `mc.py preview` 自动生成，**双击即可打开，不需要联网、不需要启动服务器**。本页说明沙盘里能做什么、工具怎么直接调用，以及它的边界。

## 一、沙盘里能做什么

| 操作 | 说明 |
|---|---|
| 左键拖动 / 右键拖动 / 滚轮 | 旋转 / 平移 / 缩放 |
| 单击模型 | 在左侧面板查看方块数、朝向、原点，并可改 X/Y/Z 或旋转 90° |
| 双击模型 / 「聚焦」 | 相机飞到该模型 |
| 底部机位下拉 / `⌂` | 切换预设机位 / 回到首个机位 |
| 「自由飞行」或 WASD | 按住左键转头，WASD 平移，Q / E 下降上升，Shift 加速，Esc 退出 |
| 水平剖切 | 只显示 Y ≤ 设定值的部分，用于看楼板、内部与基础 |
| 显示精度 | 流畅 / 均衡 / 精细，低配设备选流畅 |
| 夜景 | 切换日光 / 夜间光照 |
| 地平线 / 图层开关 | 逐个显隐模型 |
| ＋ 导入 / 拖入文件 | 载入额外 `.litematic` 或「保存布局」导出的 JSON |
| 保存布局 | 下载包含投影与当前机位、设置的布局 JSON，可再次导入或交给 `sandbox.py build --layout` |
| 拍摄 PNG | 以当前视角导出无界面截图 |
| `H` | 隐藏 / 显示全部界面 |
| `?` | 快捷键说明 |

## 二、查看与重新生成

```sh
python3 mc.py preview <项目>          # 生成 sandbox/沙盘.html、预览 PNG、材料清单.csv
```

生成器读取 `design/design.py` 的 `design()` 结果，把投影数据内嵌进单个 HTML（Three.js 0.180.0 本地打包，Three 许可见 `THREE-LICENSE.txt`）。看稿阶段投影只写 `.cache/preview/<id>/`，不会进入项目的 `litematic/`。

也可以直接调用底层工具：

```sh
# 平地单模型沙盘
python3 studio/sandbox.py build --out .cache/单体.html --name "我的建筑" \
    --add projects/<id>/litematic/<名称>.litematic 0 0 0 0

# 用布局文件打包多个投影（file 路径相对布局文件所在目录）
python3 studio/sandbox.py build --layout projects/<id>/sandbox/布局.json --out .cache/多件.html
```

布局 JSON（`schema: 1`、`terrain: "flat"`）：

```json
{
  "name": "示例布局",
  "terrain": "flat",
  "views": [{"name": "总览", "eye": [40, 30, 45], "target": [8, 4, 6]}],
  "items": [
    {"file": "../../litematic/雪岸听涛亭.litematic", "origin": [0, 0, 0], "rotation": 0, "name": "亭"}
  ]
}
```

`--add FILE X Y Z ROT` 可重复；`origin` 是投影西北最低角的世界坐标，`ROT` 为顺时针角度（90 的倍数）。

## 三、无头拍照（可选）

需要 Node.js、Chrome 与 `playwright-core`：

```sh
mkdir -p .cache/3d
cp studio/sandbox/package.json studio/sandbox/package-lock.json .cache/3d/
npm ci --prefix .cache/3d --no-audit --no-fund

python3 studio/sandbox.py shot .cache/预览.png --html projects/<id>/sandbox/沙盘.html \
    --width 1440 --height 900 --view 0
```

可用参数：`--view N`、`--eye X Y Z --target X Y Z`、`--night`、`--clip 54`、`--quality low|auto|high`、`--width/--height`（64～8192，最多 1677 万像素）。`STUDIO_CHROME` 可指定 Chrome 可执行文件；`photo.cjs` 也可直接被其他脚本调用。

## 四、结构与限制

| 文件 | 作用 |
|---|---|
| `page.html` | 页面骨架与内嵌占位符 |
| `style.css` | 界面样式 |
| `viewer.js` | 相机、图层、剖切、导入导出、飞行、拍照 |
| `blocks.js` | 读取 GZip NBT 的 Litematica 数据，按方块状态生成合批几何 |
| `terrain.js` | 平地底面 |
| `engine.min.js` / `engine.js` | Three.js 0.180.0 + OrbitControls 的本地打包（MIT） |
| `photo.cjs` | Playwright 无头截图脚本 |

- 单个投影资源上限 32 MB（压缩后），选区体积上限 2,000 万格；更大的建筑建议先在项目里分区或只保留看稿需要的部分。
- 几何按方块状态近似：楼梯、半砖、栅栏、活板门、珊瑚扇等有专门形状，未知方块按整块显示；贴图光照为近似，和游戏画面有差异。
- 投影中的容器内容、告示牌文字、实体不参与渲染。
- 沙盘是**近似看稿工具**，不替代游戏内验证；确认后的正式投影仍应按 `litematic/放置说明.md` 在游戏里试放。
