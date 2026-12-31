# 筑梦工坊 V0.36 · Python 编程建房工具包

> 构件 Beta：新原生飞檐、棂门窗、柱梁及灵境素材参见 [COMPONENTS.md](COMPONENTS.md)。新构件使用 version 22；原旧版设计稿保持兼容。


**需要庭院时先读 [庭院指南](https://github.com/morty77704/Dream-Workshop/blob/main/sdk/architecture/LOT_GUIDE.md)。** 在本目录执行 `python courtyard.py`，得到 `courtyard-plan.json`。对照 `examples/garden.svg` 检查旋转铺装。多栋小院参考 `examples/courtyard.json`。在自己的脚本里构造 `House` 并调用 `set_lot`、`lot_patch`、`lot_object`、`lot_furniture`。已有庭院不可重复初始化。

需要定制家具时，先在内置库检索，再阅读[家具委托指南](https://github.com/morty77704/Dream-Workshop/blob/main/sdk/commissions/BUILDER.md)。设计稿中保留位置，使用住宅编辑器导入交付文件。

给能在虚拟机里执行代码的创作者。自行决定户型、生活动线、家具款式和摆放意图。可以从空地开始，也可以继续编辑已有的 `dream/1` 设计稿。交付的文件仍叫 `plan.json`，含庭院时请用筑梦工坊庭院 Beta 2 或兼容版本。

## 先跑通示例

完整解压到新目录，进入包含本说明的目录。需要 Python 3.10+ 和 Node.js 18+，建房、平面图、验房和导出只使用标准库。可选的三维预览需要 Playwright 和 Chromium。Windows 可以把 python3 换成 python。

```sh
python3 --version
node --version
python3 -B -X utf8 test_kit.py
python3 -B -X utf8 test_preview.py
python3 -B -X utf8 example.py
node inspect.cjs plan.json --json
```

`example.py` 生成双层《雨后画舍》。如果工作目录已有 plan.json，示例会拒绝覆盖。也可以直接验收 `examples/studio.json`。请把自己的 Python 脚本放在 dream.py 同目录，使用不同的工作文件名。文件路径相对运行命令时的目录。

## 先查动线，再看实景

```sh
python3 dream_review.py examples/studio.json
python3 setup_render.py
.venv/bin/python dream_render.py examples/tea.json --floor 1 --overwrite
```

Windows 下第三条改用 `.venv\Scripts\python.exe dream_render.py examples/tea.json --floor 1 --overwrite`。第一条只需 Python 和 Node.js。第二条在工具包目录创建或复用 .venv，安装 Playwright 和 Chromium 并自动试渲染。后续直接使用虚拟环境中的 Python，无需每次安装。安装失败时可重试，详见[安装与实景预览](RENDER_API.md)。

`python3 dream_review.py plan.json` 返回 JSON 数组，可加 `--floor 2`。脚本里调用 `house.visual_checks()`。每条保留 floor、room、item、path、tags，另有 code、message、hint、severity。房屋级问题可能没有对应家具，item 为空字符串。几何错误优先按 path 和 hint 修复，相关楼层无法分析时暂缓整屋连通性判断，修复后再检查。命令行发现 error 时退出码为 1，仅有 advice 时为 0。最终交付仍须执行验房。

| 代码 | 怎么判断 |
| --- | --- |
| NO_ENTRANCE | 一楼没有只在一侧连接房间的门或门洞。共墙门连接两间房，窗和栏杆不能通行 |
| NO_STAIR | 相邻楼层没有可用楼梯。挑空不连通楼层 |
| ISOLATED_ROOM / UNREACHABLE_ROOM | 孤立房间或从任一一楼入口都到不了的区域。整屋没有入口时，按最大连通区域比较 |
| FRONT_SPACE | 检查柜门抽屉类家具、黑胶柜、双列高书柜和部分洗手台。按模型正面中心保留深 0.60 米、宽不超过 0.60 米的区域，blockers 列出边界、其他家具或楼梯与挑空预留区。忽略地毯 |
| ITEM_REVIEW | 遮窗、朝墙等家具标记，详见 tags |

这是设计建议，不改变原来的验房和导出条件。连通性只检查房间、门与楼梯之间的关系。通往天井的门也可能被视为入口。未模拟人行路线、柜门转动或实际人体尺寸。房屋用途不同，可自行取舍。

```python
from dream import House
house = House.load("examples/studio.json")
for issue in house.visual_checks():
    print(issue["code"], issue["path"], issue["message"], issue["hint"])
# 使用已安装渲染环境的 Python 运行
paths = house.render(output="review", overwrite=True)
print(*paths, sep="\n")
```

## 平面预览与布局

建造过程中就可以看平面图，检查动线后再导出。可直接打开包内 [一楼](examples/studio-1F.svg) 和 [二楼](examples/studio-2F.svg) 的成图。要预览已有的 JSON，在工具包目录运行以下命令。

```sh
python3 -B -X utf8 dream_preview.py examples/studio.json review.svg
python3 -B -X utf8 dream_preview.py examples/studio.json upper.svg --floor 2
```

多层自动写入 `review-1F.svg`、`review-2F.svg` 等文件。单层或指定楼层时使用原文件名。用浏览器打开 SVG，或交给能看图的智能体。如需替换已有图纸，显式添加 `--overwrite`。没有看图能力时，Python 的 `house.visual_checks()` 也会返回带有路径、房间、家具和原因的清单。

```python
from dream import House

house = House("北窗书房")
room = house.add_floor().room("书房", 0, 0, 6, 5)
room.door(3, 5).window(4.5, 0, "small")
shelf = room.add(25).against("west").face("east")
desk = room.add(26, 4.3, 1.15).face("south")
chair = room.add(27).in_front_of(desk, gap=.3).face(desk)
print("书柜模型旋转和实际正面", shelf.angle, shelf.facing)
print(house.visual_checks())
print(house.preview_2d("study.svg"))
print(house.inspect().summary())
```

### 家具正面与待定位

- `catalog.get(25).front` 是零旋转下的朝向，`direction_role` 解释参照面。87 组中 60 组有使用方向，包含座椅坐向、柜门、桌子的使用侧、床尾和运动器械的运动方向。部分斜放模型取近似角度。另 27 组无唯一正面，front 为 None，按造型需要用 rotate()。朝向不等于美观或可通行。
- `item.face("south")` 也支持 north、east、west、角度、(x,z) 或同层已摆好的另一件家具。先靠墙再指定罗盘方向会保持墙距。面向具体目标时锁定当前位置，旋转后请复查越界。模型原始旋转角为 `item.angle`，当前正面为 `item.facing`，背面相反。
- **V0.26 迁移**　加载旧 plan.json 不会自动改动任何角度。重新执行旧 Python 脚本时，`in_front_of` 现在沿参考家具实际正面摆放，无固定正面时沿模型角度摆放。要保持旧版逻辑，可显式传 `facing=other.angle`。
- 不给坐标的 `room.add(25)` 将进入待定位，暂不出现在 room.items、图中家具和碰撞占地里。可检查 `room.pending`、`item.pending` 或 `house.pending_items()`。完成 move_to、center、corner、against、left_of、right_of、in_front_of、distribute 或 avoid 后计入布置，按完成定位的顺序保存。只执行 face、rotate 或 style 仍会等待定位。
- 旧脚本如需放房间中心，请显式写 `room.add(25).center()`。取消待定位用 `item.discard()`。剩余未定位家具会触发 PENDING 提示并阻止保存和导出，以免丢失设计。

### 平面图与风险提示

- `house.preview_2d("review.svg", floor=1)` 返回写入路径列表。每层编号从 1 开始。图上按米绘制外框、房间尺寸、窗、共享门、栏杆、楼梯与挑空。编号对应侧栏中的本层家具清单。彩色小三角指示使用方向，侧栏箭头近似到八个方向。旋转框按模型宽深绘制，虚线框为碰撞检测包围框。狭小房间名称见侧栏。
- 房间外形和门窗须先符合几何规则。可在有家具重叠、挡门或待定位时出图。对无效房间几何先调用 house.inspect()。超出图幅很远的家具请按验房报告坐标检查。
- 红色为验房中需要复核的物件。琥珀色是额外风险，**不阻止导出**。朝墙表示从使用侧沿正面再留约 0.4 米就出了房间。遮窗依据外框距窗小于 0.55 米且家具高于窗台估算，细腿、灯罩与植物也可能触发。后续请结合实景判断。这些规则不负责自动寻路。
- 如果要核对机读结果，使用 `house.visual_checks(floor=1)`。它不修改 JSON。室内动线和庭院的门口通路分别检查。

## 从零建房

把下面代码存为 `my_house.py`，运行 `python3 my_house.py`。这里只演示放置方法，实际设计可自由发挥。

```python
from dream import House, catalog

house = House("晴窗客厅")
floor = house.add_floor(facade="lime")
room = floor.room("起居室", x=0, z=0, width=6, depth=5)
room.door(3, 5).window(1.5, 0, "small", True)
room.wallpaper("panel", 1).flooring("oak", 2)

sofa = room.add(100, variant="sage").against("north", gap=0.2)
table = room.add(102, variant="walnut").in_front_of(sofa, gap=0.45)
room.add(160, table.x, table.z, variant="coast")
lamp = room.place(166, near=(5.5, 0.6))
print(table.bounds(), lamp.collisions(), room.free_area())
print(house.inspect().summary())
house.export("sunny.json")
```

## 修改已有房子

先把原稿放在独立位置，工作副本另存。设计稿的 floors、rooms、items 在 Python 中都从 0 开始索引。验房报告中 levels[0] 对应 house.floors[0]。

```python
from dream import House
house = House.load("examples/tea.json")
room = house.floors[0].rooms[0]
item = room.items[-1]
print(item.model, item.bounds(), item.collisions())
pos = room.find_space(item, near=(4.5, 1), angles=[item.angle, 90])
if pos is not None:
    item.move_to(*pos)
report = house.inspect()
print(report.summary())
if report.ready:
    house.export("edited.json")
else:
    house.save_draft("working.json")
```

## 查询与定位

- `catalog.search("复古", category="书房")` 检索编号、名称、风格、分类、标签和配色。空参数列出全部 87 组模型。用 `catalog.get(25)` 或完整中文名查看模型。属性有 id、name、category、style、tags、size、variants。size 为宽、高、深，variants 把款式键映射到中文名。
- `catalog.materials["walls"]`、`["floors"]`、`["facades"]` 查询材质与色号。`catalog.fixtures` 查询门窗尺寸和栏杆。速查表及格式细节见 [AI_BUILD_GUIDE.md](AI_BUILD_GUIDE.md)。
- 米制世界坐标，X 向右，Z 向下。房间矩形用左上角，家具用中心。角度为度，0° 的逻辑前方朝南，90° 朝东。模型原始正面不同，用 face 指定世界朝向。
- `room.add(10, x=2, z=3, angle=-35, variant="original", scale=1)` 精确放置并返回家具。省略 X、Z 时先进入待定位。缩放可显式给单值或三个方向的系数。用 `item.style("clay")` 换款，`item.rotate(90)` 设置绝对角度，`item.move_to(x,z,angle)` 移动，角度可省略。
- `item.against("north", gap=.15, fraction=.5)` 沿墙靠齐。矩形可用 north/east/south/west，或从 0 开始的墙序号。多边形使用墙序号。fraction 沿墙起点到终点增加。贴墙不改变朝向，先旋转再靠墙。
- `item.corner("southeast")` 放到矩形房间角落。四角可选 northwest、northeast、southwest、southeast。`item.center()` 在最近靠齐的墙上居中，否则在外框中居中。
- `item.left_of(bed, gap=.12).align(bed, "north")` 按平面图向左摆，并与床的北边对齐。right_of 向右。align 可按四边或中心轴 x/z 对齐。`in_front_of(sofa, gap=.45)` 跟随参照物实际正面，可用 facing 参数指定方向。间距基于旋转后的轴对齐占地框。斜向按投影留距。
- `room.distribute([a,b,c], axis="x", gap=.2, center=(3,2))` 让不同宽度的物件按给定顺序等间距排列，可选 z 轴。
- 以上定位是一次性计算。移动参照物后，要重新执行依赖它的摆放语句。精确摆放和对齐允许临时碰撞，不自动改动其他物件。

## 找空位和避让

先画完墙、门窗与楼层连接，再搜索空位。每次查询都读取最新布置。

| 调用 | 结果 |
| --- | --- |
| `item.bounds()` | 旋转和缩放后的占地框，依次为最小 X、最小 Z、最大 X、最大 Z |
| `item.distance_to(other)` 或 `item.distance_to("west")` | 到同层另一件家具占地框或指定墙段的最短距离 |
| `item.collisions(avoid_windows=True)` | 返回越界、层高、挡门、相撞、楼梯和挑空等问题列表，空列表表示未发现问题 |
| `room.free_area()` | 室内面积扣除非地毯家具与楼层连接预留框的并集，单位平方米。未扣除通道，不能等同可用动线 |
| `room.find_space(item, near=(2,3), angles=[0,90])` | 只查询，返回 Placement(x,z,angle) 或 None。也可传模型编号 |
| `item.avoid()` | 尝试在原位置附近避让，成功时只移动这一件。默认保留角度 |
| `room.place(25, near=(2,1), angles=[-90,90])` | 查找到空位后才添加，可传 variant 和 scale |

后三个方法接受 near、angles、gap、step、avoid_windows。默认优先靠近原点位或房间外框中心，家具之间留 0.04 米，网格步长 0.1 米，可选 0.025–1 米。沿墙和家具边界也会尝试候选位置。避开门口 0.55 米、楼梯两端和挑空，默认尽量不让高于窗台的家具靠近窗前 0.55 米。地毯允许与家具叠放。静态查询 collisions 默认不启用额外遮窗限制。

找不到合适位置时，avoid 和 place 抛出 ValueError，原布置保持不变。可以换方向、调整目标或减小步长。有限采样无法保证找到每一个可行位置。不会自动缩放、删除、改款、挪动旁边家具或重画户型。

### 找不到位置时

```python
from dream import House, SpaceError
h = House("放置练习")
room = h.add_floor().room("长屋", 0, 0, 2, 5)
report = room.explain_space(7, angles=[0])
print(report["message"])
try:
    sink = room.place(7)
except SpaceError as exc:
    print(exc.report["attempts"])
    sink = room.place(7, angles=[90])
```

- `find_space` 保持原返回值，失败时为 None。最近一次查询的明细在 `room.last_space_report`。直接调用 `explain_space` 也可获取同一份结果。place 和 avoid 失败会抛出 SpaceError，兼容捕获 ValueError，详情见异常的 report。
- attempts 按方向列出含墙距的 needX、needZ 及 shortX、shortZ，heightShort 为高度差，单位均为米。shortX 和 shortZ 比较的是房间外框。对凹形房间和已摆家具的复杂空间，外框足够不等于能放下。
- blockers 指意向点与首个角度处的障碍。suggestion 可给出实际试算的其他角度，或在一个可行点估算能保留的间隔。结果是供选择的建议，不会自动执行。找不到候选时为 None。布局改变后须重新查询。

## 房屋与装修

- `house.add_floor(height=3, facade="cedar", variant=0)` 从下往上建层。首层固定 2.85 米，楼上 2.5–4.5 米，步进 0.05 米。用 `House("屋名", roof={"kind":"hip","color":"moss","pitch":23})` 指定屋顶。
- `floor.room("折角", points=[(0,0),(6,0),(6,2),(2,6),(0,6)])` 从俯视图顺时针列顶点，支持凹角和 45° 斜墙。每层最多 8 间。
- `room.on_wall(2,.5)` 取得第 2 号墙中点。可用 `room.window(*room.on_wall(2), "small", True)` 安装带帘窗。`room.door(x,z,"passage")` 为门洞，共享门只写一次。`room.railing("south","iron")` 整面改栏杆。
- `room.wallpaper("brick",2,side="east")` 单面墙装修。`room.flooring("oak",1,45)` 整屋铺地。`room.patch(x,z,w,d,"checker",1)` 局部铺地。
- `upper.stair(x,z,turn=0,style="oak")` 与 `upper.void(x,z,width,depth)` 由上层声明。楼梯 turn 依次为 0 北、1 东、2 南、3 西。先确认上下层都有足够空间。

## 验房与交付

1. `report = house.inspect()` 调用内置的 V0.25 验房器。用 report.ready、report.issues 和 report.summary() 读取结果。结构无效时，先修复房间和门窗再查找空位。越界严重、跨墙时，可用面积没有可靠含义。
2. `house.export("plan.json")` 会再次验房，只有零错误、零提醒才写入。失败抛出 InspectionError，可从异常的 report 属性查看细节。需要保留未完成设计时使用 `house.save_draft("draft.json")`。两种保存都默认拒绝覆盖文件，明确替换自己的工作副本时可传 overwrite=True。
3. 对实际要交付的文件执行 `node inspect.cjs plan.json --json`，确认 ready 为 true。详见 [验房说明](INSPECTION.md)。交付这份 JSON 和最后一次验房结果。不要把示例冒充原创作品。
4. 通过验房不代表已检查家具正面、所有窗景、完整动线或美观程度。请注明已实际看过哪些实景图，区分工具包预览与编辑器验收。
