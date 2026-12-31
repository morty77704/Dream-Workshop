# V0.37 构件 Beta · 原生建筑与灵境素材

这一阶段不增加家具编号。独立图鉴为 [catalog/components/index.json](../../catalog/components/index.json)，通过 `catalog.component_search()` 按 architecture / landscape / fantasy 检索。固定 ID 表示原生构件类型，保存原有物理位置和造型参数；不把组件包装成家具 JSON。

| 构件 | ID | 安装位置 |
|---|---|---|
| 青檐 · 中式飞檐四坡顶 | roof.xianxia | 整栋屋顶；矩形屋顶分区沿实际墙边生成曲面瓦、檐角、檐梁和脊饰 |
| 朱阙 · 双扇棂门 | door.lattice | 真实墙体门洞，1.4 m × 2.2 m，双扇开合及换向 |
| 映云 · 回纹棂窗 | window.lattice | 真实窗洞，宽 2.24 m，窗台 0.86 m、高 1.64 m，可选束帘 |
| 回廊 · 朱木柱梁 | wall.colonnade | 连续墙段替换为通透柱梁，按层高伸展，可恢复实墙 |
| 疏影 · 梅树 | landscape.plum | 庭院独立物件 |
| 青岫 · 叠石假山 | landscape.rockery | 庭院独立物件 |
| 黛瓦 · 白墙景墙 | landscape.courtyard-wall | 景观墙，不是室内房间边界 |
| 灵萤 · 灵晶石簇 | fantasy.spirit-crystal | 庭院静态发光材质的景观 |
| 聚灵 · 修炼阵纹 | fantasy.formation | 庭院地表；0.015–0.15 m 高，允许与非水铺装叠放、不占通行空间 |

## 建造入口

解压 V0.37 构件 Beta，运行 `python native_courtyard.py`；用 `node inspect.cjs native-plan.json --json` 验房，`python dream_render.py native-plan.json --view exterior --angle 315` 查看真正的屋顶与柱梁实景。

```python
from dream import House, catalog
print(catalog.component_search(family="architecture"))
house=House("灵庭")
house.roof_component("roof.xianxia",pitch=32,color="slate")
room=house.add_floor(facade="hill").room("正堂",-4,-6,8,6)
room.component("door.lattice",x=0,z=0,opened=False)
room.component("window.lattice",x=0,z=-6)
room.component("wall.colonnade",side="west")
house.set_lot(-10,-10,20)
house.lot_component("landscape.plum",-6,4)
house.lot_component("fantasy.formation",4,7)
print(house.inspect().summary())
house.export("plan.json")
```

JSON 保持 dream/1，`roof.kind="xianxia"`，`doors: [[x,z,"lattice",open]]`、`windows: [[x,z,"lattice",curtains]]`、`rails: [[sideIndex,"colonnade"]]`；lot.objects 的 kind 新增五种原生景观。只要使用新构件，编译为 version 22；无新构件的传统住宅继续导出 v20 或 v21。旧版编辑器不能打开 v22，需使用构件 Beta。原生新门窗、柱梁沿用现有编辑器安装、移动、换款、恢复实墙、撤销与重做；户外“灵境”独立于景观/铺装/家具。

## 边界

- 飞檐暂支持矩形屋顶群，每座独立屋顶按外轮廓生成。复杂凹形或斜边分块保留原四坡屋面作为兼容回退；界面提示，不伪装为完整仿古瓦顶。多栋间距自动限制挑檐，防止相交。
- 柱梁是现有墙段的原生开敞式替换，不是物理承重模拟；独立庭院景墙是固体景观，不能当房间墙。庭院通路仍是门口保守网格检查，不承诺真实人物导航。
- 灵晶和阵纹有静态 emissive 材质，无动态粒子、真实光源或玩法系统；阵纹不能位于水面。没有烟雾、悬浮岛、通行石桥。
- 此 Beta 不提供任意第三方模型的结构化安装 SDK；后续新增类型需要同一组件契约、编辑器和渲染器测试。旧家具编号和旧房屋不变。

## 饰面、栏杆与风格分类（扩展）

| 构件 | ID | 安装位置 |
|---|---|---|
| 青石铺面 | floor.bluestone | 地板，三种配色 |
| 紫檀拼木 | floor.rosewood | 地板，三种配色 |
| 朱木护墙 | wall.chinese-panel | 内墙，三种配色 |
| 墨韵粉墙 | wall.ink-plaster | 内墙，三种配色 |
| 庭院粉墙 | facade.courtyard-plaster | 全层外墙，三种配色 |
| 玉石雕栏 | railing.jade-railing | 真实房间边缘栏杆 |
| 朱木回纹栏 | railing.red-lattice-railing | 真实房间边缘栏杆 |

每项原生构件拥有 family、category、styleTags 三个分类维度。预置风格包括 Chinese classical（chinese-classical）、仙侠（xianxia）、现代（modern）、日式（japanese）、欧式（european）、田园（rustic）。同一素材可以属于多种风格；未制作的风格返回空列表。

```python
catalog.component_search(family="surface", style="chinese-classical")
catalog.component_search(family="architecture", style="xianxia")
room.component("floor.bluestone", variant=0)
room.component("wall.ink-plaster", variant=1)
room.component("railing.jade-railing", side="east")
```

完整 ID 和配色请查看 catalog/components/index.json。原生构件图鉴和家具图鉴互相独立，样例 native-courtyard.json 包含两栋建筑及所有类别。

## 欧式经典「白石公馆」扩展

新增 7 个原生构件，仍沿用 dream-components/1 和住宅 V22。使用含此增量的欧式构件 Beta 编辑器；较早 Beta 不识别这些新增 ID。

| ID | 造型与安装 |
|---|---|
| door.euro-panel | 1.4 m 双扇墨绿门，石质山花门楣，开启/换向 |
| window.euro-arch | 1.8 m 矩形墙洞内的石质拱形填角、拱形玻璃、扇形窗格；可选束帘 |
| wall.euro-colonnade | 原生开放墙段，爱奥尼凹槽石柱、涡卷柱头、齿饰檐口 |
| railing.euro-balustrade | 1.05 m 车旋瓶形石栏杆，沿房间边自适应重复 |
| floor.euro-marble | 真正可刷地板，棋盘大理石三色 |
| wall.euro-boiserie | 真正可刷内墙，法式线框护墙三色 |
| facade.euro-limestone | 真正可刷外墙，浅色石砌及墙脚三色 |

饰面为米制程序纹理，并非独立家具或实体浮雕。窗的墙洞仍使用现有矩形包围盒，填角是实际三维石材几何。屋顶使用原有四坡屋面。柱廊不代表物理承重计算。

```python
from dream import House, catalog
print(catalog.component_search(style="european"))
home = House("白石公馆")
floor = home.add_floor().facade_component("facade.euro-limestone", variant=0)
room = floor.room("前厅", -4.5, -5.5, 9, 6)
room.component("door.euro-panel", x=0, z=.5)
room.component("window.euro-arch", x=-2.65, z=.5)
room.component("window.euro-arch", x=2.65, z=.5)
room.component("wall.euro-colonnade", side="west")
room.component("floor.euro-marble", variant=0)
room.component("wall.euro-boiserie", variant=0)
home.export("euro.json")
```

工具包内运行 `python european_courtyard.py euro-plan.json` 可生成双栋构件样屋，再运行 `node inspect.cjs euro-plan.json` 与 `python dream_render.py euro-plan.json --view exterior --angle 315`。
