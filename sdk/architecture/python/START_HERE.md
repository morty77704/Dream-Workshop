# 筑梦工坊 V0.26 · Python 编程建房工具包

给能在虚拟机里执行代码的创作者。自行决定户型、生活动线、家具款式和摆放意图。可以从空地开始，也可以继续编辑已有的 `dream/1` 设计稿。交付的文件仍叫 `plan.json`，可直接拖入筑梦工坊 V0.24。

## 先跑通示例

完整解压到新目录，进入包含本说明的目录。需要 Python 3.10+ 和 Node.js 18+，均使用标准库。无需安装第三方包、联网、API 密钥、显卡或 Blender。Windows 可以把 python3 换成 python。

```sh
python3 --version
node --version
python3 -B -X utf8 test_kit.py
python3 -B -X utf8 example.py
node inspect.cjs plan.json --json
```

`example.py` 生成双层《雨后画舍》。如果工作目录已有 plan.json，示例会拒绝覆盖。也可以直接验收 `examples/studio.json`。请把自己的 Python 脚本放在 dream.py 同目录，使用不同的工作文件名。文件路径相对运行命令时的目录。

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
- 米制世界坐标，X 向右，Z 向下。房间矩形用左上角，家具用中心。角度为度，0° 的逻辑前方朝南，90° 朝东。模型的原始正面可能不同，需自行选择角度。
- `room.add(10, x=2, z=3, angle=-35, variant="original", scale=1)` 精确放置并返回家具。省略 X、Z 时先放到房间外框中心，方便接着定位。缩放可显式给单值或三个方向的系数。用 `item.style("clay")` 换款，`item.rotate(90)` 设置绝对角度，`item.move_to(x,z,angle)` 移动，角度可省略。
- `item.against("north", gap=.15, fraction=.5)` 沿墙靠齐。矩形可用 north/east/south/west，或从 0 开始的墙序号。多边形使用墙序号。fraction 沿墙起点到终点增加。贴墙不改变朝向，先旋转再靠墙。
- `item.corner("southeast")` 放到矩形房间角落。四角可选 northwest、northeast、southwest、southeast。`item.center()` 在最近靠齐的墙上居中，否则在外框中居中。
- `item.left_of(bed, gap=.12).align(bed, "north")` 按平面图向左摆，并与床的北边对齐。right_of 向右。align 可按四边或中心轴 x/z 对齐。`in_front_of(sofa, gap=.45)` 跟随参照物角度，可用 facing 参数指定方向。间距基于旋转后的轴对齐占地框。斜向按投影留距。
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
4. 通过验房不代表已检查家具正面、所有窗景、完整动线或美观程度。若未打开编辑器，请注明未做实景验收。
