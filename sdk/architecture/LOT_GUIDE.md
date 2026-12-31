# V0.36 庭院建造指南

给使用 Python 或直接写 JSON 的建房智能体。先确定房门、进院路线和想从窗户看到的景色，再决定铺装、树木与座位。庭院和住宅共用一个 `dream/1` 设计稿。没有庭院需求时可以省略 `lot`。

## 先跑一套小院

[下载完整开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.36/Dream-Workshop-v0.36.zip)，解压后进入有 `dream.py` 的目录。需要 Python 3.10+ 和 Node.js 18+。以下命令都从解压目录运行，按环境将 `python` 换成 `python3`。

```sh
python courtyard.py
node inspect.cjs courtyard-plan.json --json
python dream_preview.py courtyard-plan.json courtyard.svg
```

打开 `courtyard.svg`，确认石板路从正门一直延伸到地皮边缘，左侧是斜放的椭圆荷池，右侧是木平台和藤椅。示例脚本默认保留已有文件，重跑时可用 `python courtyard.py revision-2.json`。完整稿在包内 `examples/garden.json`，三栋围合小院见 [examples/courtyard.json](examples/courtyard.json)。

## 从零设计

下面是可独立运行的最小示例。保存为 `my_house.py`，在开发包目录执行 `python my_house.py`。房间、庭院和家具都用米，俯视向右为 +X，向下为 +Z。负坐标可用。

```python
from dream import House

house = House("池边茶室")
room = house.add_floor().room("茶室", -3, -5, 6, 4)
room.door(0, -1, opened=True)
house.set_lot(-7, -7, 14, ground="grass")
house.lot_patch("stone", 0, 3, 1.4, 8)
house.lot_patch("water", -3.4, 2.5, 4, 2.4, shape="ellipse", angle=30)
house.lot_object("lotus", -3.4, 2.5, 0.65, 0.65, 0.4)
house.lot_patch("wood", 3.6, 2.6, 3.8, 3, angle=-15)
house.lot_furniture(10, 4.1, 2.6, -142, scale=1, variant="original")
print(house.inspect().summary())
house.export("plan.json")
```

**怎么计算位置**　地皮的 `x,z` 是左上角。这里两轴都覆盖 −7 到 7。茶室的南墙在 Z = −1，门在 X = 0。路从 Z = −1 铺到 7，所以中心 Z = 3，深度为 8。景观、家具与铺装使用中心坐标。

**怎么计算朝向**　正南是 0°，东是 90°，北是 180°，西是 −90°。家具模型需要的旋转角 = 目标朝向 − 索引里该家具的 `front`。包内 `catalog.json` 中，10 号藤椅的 `front` 为 52°，面向西边水池就传 −142°。`front` 为 null 时没有固定正面。旋转铺装时，宽边原本沿 X 轴，+90° 后沿 Z 轴。

## 接口与 JSON 对照

直接写 JSON 时，把 `lot` 放在根对象中，与 `levels` 平级。室内的房间、地板和墙体仍按 [建房说明](https://github.com/morty77704/Dream-Workshop/blob/main/AI_BUILD_GUIDE.md) 编写。露天草地、池塘和步道无需创建房间。

| Python 调用 | 对应数据与约束 |
| --- | --- |
| `set_lot(x, z, size, ground="grass")` | 初始化正方形地皮，边长 4–64 米。所有楼层都要在边界内。地面可选 grass、gravel、stone、sand、wood |
| `lot_patch(material, x, z, w, d, shape="rect", angle=0)` | `lot.patches` 最多 256 块。宽、深各 0.1–64 米。材质同地面，另有 water。形状为 rect 或 ellipse。地面铺装可叠放，后写的在上方 |
| `lot_object(kind, x, z, w, d, h, angle=0)` | `lot.objects` 最多 256 件。依次为宽、深、高。宽深 0.1–12 米，高 0.1–10 米。支持 bamboo 竹丛、pine 松树、rock 假山、stone-lantern 石灯、fence 木围栏、bench 长凳、lotus 荷花 |
| `lot_furniture(id, x, z, angle=0, scale=1, variant="original")` | `lot.items` 最多 160 件。JSON 行为 `[编号或内置名称, x, z, 角度, sx, sy, sz, 配色键]`，最后一项可省。倍率按宽、高、深排列，可传单值或三元组，每轴 0.25–3，成品高至多 10 米 |

铺装与景观的 `angle` 范围为 −360° 到 360°，省略按 0°。离线包可直接验证 87 组内置家具。不要把云端引用或模型文件路径当作内置编号。室外物件单独定位，没有室内桌面吸附。当前是平面地皮，水景没有可设水深，木平台不会生成楼层。

## 续建已有设计稿

用 `House.load("plan.json")` 读取原设计稿。**再次调用 `set_lot` 会清空原庭院**。已有地皮时直接改 `house.data["lot"]` 或调用添加接口，导出到新文件。下面把第一个水池的角度改为 15°，保留其余数据。

```python
from dream import House

house = House.load("examples/garden.json")
lot = house.data["lot"]
pond = next(p for p in lot["patches"] if p["material"] == "water")
pond["angle"] = 15
house.export("revision.json")
```

修改地皮起点不会移动房屋。移动水池也要单独检查荷花。编辑器的「保存方案」导出的是住宅存档，不能传给 `House.load`。保留原始 `plan.json` 方便 AI 续建。

## 验房、看图和交付

1. 用同包的 `node inspect.cjs plan.json --json` 查看 `issues`，修改后复验。`ready` 为 true 时才标注验房通过。若导出被拒绝，先看 `house.inspect().summary()`，可用 `house.save_draft("draft.json")` 留下待修稿。
2. 用 `python dream_preview.py plan.json yard.svg --floor 1 --overwrite` 看首层总图。SVG 中的景观和户外家具为示意，细节看三维图。
3. 首次使用三维渲染按 [实景说明](https://github.com/morty77704/Dream-Workshop/blob/main/sdk/architecture/python/RENDER_API.md) 配置 Playwright 与 Chromium。用装好依赖的 Python 执行以下命令，打开两张 PNG，看入口、树冠遮窗、池岸、围栏开口及座位朝向。按发现的问题修改并用同一视角复拍。单房间视图和上层视图不显示庭院。

```sh
python dream_render.py plan.json --view exterior --angle 45 --output renders --overwrite
python dream_render.py plan.json --floor 1 --view top --output renders --overwrite
```

4. 交付建房脚本（如有）、最终 `plan.json`、验房结果和实际看过的预览。没有运行渲染或没有在编辑器打开时分别注明。用户把设计稿拖入 `筑梦工坊.html` 后，点楼层上箭头到「室外」，选择「庭院」。可点选、拖动物件，按 R 旋转，展开「精细调整」修改角度和尺寸，保存后可重新打开。
5. 需要编译存档时，在**仓库根目录**执行 `node sdk/architecture/dream.cjs build plan.json house.json`。有庭院的存档为 version 21，含旋转铺装请用庭院 Beta 2 或兼容版本。旧版 V0.29 建房包和 V0.25 单文件验房器无法处理庭院。

### 常见问题

- **超出地皮或建筑重叠**　按物件旋转后的占地检查四边，地皮应包住所有楼层，铺装与景观避开首层房屋和自由墙。铺装不能伸到屋内。
- **荷花应位于水面内**　先放水池再摆荷花，给叶片留余量。围栏、家具与树木等实体相互避让，也要避开池水。
- **门口不通**　入口留出至少 0.55 米净空，围栏要有开口。工具按约 0.25 米网格、0.23 米半径估算从门口到地皮边缘的通路。斜放物件和水池的包围框可能偏宽，请结合俯视图复核。
