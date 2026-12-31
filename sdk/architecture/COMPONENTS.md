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
