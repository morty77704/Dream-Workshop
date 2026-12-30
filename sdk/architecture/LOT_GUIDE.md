# 独立地皮 · 庭院 Beta
本分支保持 dream/1 并扩展可选的根字段 lot；含地皮的编译住宅使用 save version 21（旧编辑器应拒绝，避免静默丢失庭院）。正式发行版尚未合并。原设计稿、不含 lot 的旧存档不需要迁移；编辑器在室外视角自动展示按建筑包络计算的正方形地皮（四周至少 2m，不更改原坐标）。保存旧住宅时仍使用原有格式；编辑地皮后才持久化 lot。

## AI 如何设计
1. 先按原有语法创建 1–8 个首层房间。房间可以分离，独立屋顶仍由原建筑引擎生成。多层原有规则不变。
2. 在 plan.json 根对象写入 lot，所有坐标为同一世界米制坐标。地皮 x,z 是左上角，size 为正方形边长 4–64m。建筑必须全部在地皮中。
3. patches 是铺装或水面，以中心 x,z 和宽 w、深 d 表示，shape=rect/ellipse，material=grass/gravel/stone/sand/water/wood（地皮本身不允许 water）。最多 256 个铺装块。
4. objects 是可缩放的独立景观，kind=bamboo/pine/rock/stone-lantern/fence/bench/lotus，x,z 中心坐标、w,d,h 尺寸（米），angle 角度（度）。荷花必须位于水面内；景观不需要虚构房间。最多 256 个。
5. items 是室外家具行：[内置数字编号或名称, x, z, 角度, sx, sy, sz, 可选配色键]。缩放 0.25–3。编译输出保存实际数字编号。支持已加载云端家具的编辑器导入版本引用；公开离线包目前仅内置家具，不承诺自动下载云端模型。室外物件独立于楼层房间 items，不能使用室内桌面吸附/楼梯连接功能。
6. 运行检查、修复，出图，再交付设计稿和完整住宅。保守碰撞检查使用旋转后的占地矩形（椭圆水池也按包络处理）。出入口保留 0.55 米净空，约 25cm 网格 + 23cm 半径的路径查验提供通往地皮边缘的建议；不是精确角色寻路或物理仿真。

示例：[听竹问月·修仙别院](examples/courtyard.json)。
```bash
node sdk/architecture/dream.cjs check sdk/architecture/examples/courtyard.json
node sdk/architecture/inspect.cjs sdk/architecture/examples/courtyard.json --json
node sdk/architecture/dream.cjs build sdk/architecture/examples/courtyard.json house.json
node sdk/architecture/test-lot.cjs
python sdk/architecture/python/pack.py dist/Dream-Workshop-courtyard-beta
# 解压包内：
python dream_preview.py examples/courtyard.json courtyard.svg
python dream_render.py examples/courtyard.json --view exterior --angle 45 --output renders
python dream_render.py examples/courtyard.json --floor 1 --view top --output renders
```
Python 创作者可用 House.set_lot(x,z,size,ground="grass")，lot_patch(material,x,z,w,d,shape="rect")，lot_object(kind,x,z,w,d,h,angle=0)，lot_furniture(id,x,z,angle=0,scale=1,variant="original")。最终 house.inspect()/house.export() 与原工作流一致。完整庭院空间的 3D 外观、1F 俯视/剖面与房间隔离视图可复核。庭院平面编辑仅在室外「庭院」页操作。点击 3D 地皮选定中心位置，选中列表后编辑数值并保存，可撤销、重做、导出和回读。

## 暂不包含
地形起伏、高低差、水深、飞檐/斗拱、桥梁/真正亭廊的建筑级连接、精细园林资产、地皮级家具自动吸附、户外角色 NavMesh。基础景观渲染器独立，可迭代或替换成更精细的素材；数据结构保持稳定。
