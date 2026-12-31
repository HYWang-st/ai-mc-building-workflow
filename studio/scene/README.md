# scene/ · 实景采集与三维还原

改造和扩建以服内现状为准。这套工具把玩家在游戏里用 Litematica 框选保存的 `.litematic` 归档、解码成体素，并生成离线可交互的实景沙盘。**只读已有文件，不生成投影、不启动游戏、不写存档。**

适用前提：单长方体选区、DataVersion 与本机客户端一致（当前适配 Java 26.3 / DataVersion 5023）。多区域或带其他版本方块的文件需要先适配。

玩家侧采集步骤见 [docs/07-实景采集与改造扩建](../../docs/07-实景采集与改造扩建.md)。

## 一、归档一个批次

从仓库根目录运行。两个角点是**方块坐标、包含端点**，顺序不限；未提供世界名可省略 `--world`，不要臆测服务器配置。

```sh
python3 mc.py capture 老宅改造 "/实际路径/庄园_实景_01.litematic" \
    --corners -560 43 312 679 208 -308 --world "生存服主世界" --batch 01
```

`mc.py capture` 调用 `capture.py --dir projects/<id>/scene`：

- 原件复制到 `projects/<id>/scene/raw/01/<文件名>`，权限 0400，计算 SHA-256 并与源文件核对；
- 同一批次已存在即停止，避免误覆盖；
- 生成 `scene/01/场景.json`（输入相对路径、摘要、角点、世界名、机位）与 `scene/01/体素.npz`、`采集记录.json`；
- 校验 DataVersion、单区域、`EnclosingSize` 与两角点推算尺寸一致，不一致直接报错。

底层脚本也可单独使用：

```sh
python3 studio/scene/capture.py <file.litematic> <项目名> 02 <x1> <y1> <z1> <x2> <y2> <z2> --world "..." --dir projects/<id>/scene
```

## 二、生成实景沙盘与验证

```sh
python3 studio/scene/build.py projects/老宅改造/scene/01/场景.json     # 写 实景沙盘.html、北向图.png、统计 CSV
python3 studio/scene/check.py projects/老宅改造/scene/01/场景.json     # Java 独立读回（可选）
python3 studio/scene/verify.py projects/老宅改造/scene/01/场景.json    # 与原 NBT 逐项比对
python3 studio/scene/importer.py projects/老宅改造/scene/01/体素.npz 100 70 200   # 单点查询某格状态
python3 studio/scene/smoke.py projects/老宅改造/scene/01/场景.json     # 临时目录复现 + 重复批次拒绝测试
```

需要浏览器自动测试时（Node + Chrome，依赖安装见 [sandbox/README](../sandbox/README.md)）：

```sh
NODE_PATH="$PWD/.cache/3d/node_modules" node studio/scene/test.cjs projects/老宅改造/scene/01
```

`build.py` 输出：

| 文件 | 内容 |
|---|---|
| `实景沙盘.html` | 离线交互，内嵌体素与方块状态，不含容器、牌文、实体等附加 NBT |
| `北向图.png` | 俯视正交图 |
| `区块覆盖.csv` | 每区块有效格数与缺失提示 |
| `方块实体定位.csv` | 箱子、告示牌等方块实体坐标（只列位置，不含内容） |
| `方块状态.csv` | 调色板与逐状态计数 |

场景配置 `场景.json` 的 `views` 留空时自动给一个全域视角。每个机位为 `[按钮名, 标题, [目标X,Y,Z], [相机X,Y,Z]]`，使用世界坐标；首个机位为打开时的视角。可选 `cutView` 为 `[[目标X,Y,Z],[相机X,Y,Z],保留最高Y]`。改完机位重新运行 `build.py` 即可。

## 三、需要保留的实现细节

1. **区域锚点**：区域 `Position` 指向角点 1。每轴最小相对位置为 `Position + min(Size + 1, 0)`，放置原点 = 用户最小世界角 − 这个偏移。负尺寸表示框选方向，存储仍从小坐标开始，不翻转。两角坐标只能验证尺寸，世界锚点必须由玩家提供（截图或同选区记录）。
2. **位数组**：每格位数取 `max(2, (len(palette)-1).bit_length())`。用 `studio/nbt.py` 的 `raw_longs` 保留原始大端长数组，连续低位在前且可跨字，不套用 Anvil 位布局。每 64 格重复一次偏移模式，分组向量化，尾部按目标长度裁切。解码后重新组装逐字比较。`ReadScene.java` 用本机原版注册表核对调色板，LitematicaBitArray 再读全部索引并比对 SHA-256。文件头方块数不符时如实保留差异，不增删凑数。
3. **体素格式**：`体素.npz` 是建模输入。`origin` 按 XYZ 存世界最小角，读取 `grid[y-y0, z-z0, x-x0]`，使用前检查边界，不用 Python 负索引绕回。`palette` 每项为方块标识及制表符分隔属性，原版省略 `minecraft:` 前缀。`top[z,x]` 是实际最高非空气 Y（无则 y0−1），`nonair[z,x]` 是采集段内非空气格数。**未载入、底界外和未同步的内容不能由体素推知为空气。**
4. **外观近似**：`materials.py` 把常见楼梯、上下半砖、栏杆、活板门等映射为 1/16 格显示盒，未知外观用近似整块，不改变原始 ID。网页按 48 格分片构建可见面、计算方向明暗并裁除视野外分片；剖切时补齐被上一层遮挡的顶面。网格只是底界参考，不进入拾取。
5. **多批次**：重叠区先按世界坐标逐格比对，再确认配准，不能照搬别的项目的位移参数。

## 四、多批次合并（`merge.py`）

`merge.py` 只适用于 **XZ 范围相同、上下快照有重叠、配准规则经实测验证** 的情况：

- 合并配置的 `sha256` 为 `hashlib.sha256(json.dumps(rule, sort_keys=True).encode()).hexdigest()`，`rule` 为配置里 `merge` 字段的内容；
- 每个分区差异超过 0.1% 默认停止，不能靠放宽阈值掩盖错位；
- 无法确认的上部记为 `studio:unknown`，设计导入与增量比较必须排除未知格，不能当作空气；
- 生成体素新增 `joinY` 与 `upperSource[z,x]`：`y <= joinY` 用新下层；之上 `1` 采用旧上层、`2` 为经验证的索引换算、`0` 为未知。

具体配准参数应以当次实测为准，写进该项目的 `场景.json` 与合并配置，不复用到其他文件。

## 五、边界

- 只做现状还原，不在本目录生成新建筑投影。
- 浏览器自动测试默认用本机 Chrome，可用 `CHROME`、`NODE_PATH` 环境变量调整。
- 实景文件可能含玩家私有数据（箱子库存、告示牌文字、实体），归档保留在本机，不进入公开页面与仓库。
