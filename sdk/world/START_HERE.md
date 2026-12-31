# 筑梦工坊 V0.40 · AI 世界建造开发包

**交付一座可继续编辑的社区。** 先阅读委托，规划街区、出入口和步行路线，完成住宅、道路、水景、植被，再验收并把社区 JSON 和预览交给屋主。所有几何以米为单位，北朝上，东为 +X，南为 +Z。

## 第一次运行

下载 [Dream-World-v0.40.zip](https://github.com/morty77704/Dream-Workshop/releases/download/v0.40/Dream-World-v0.40.zip)，解压并进入含本文的目录。使用 Python 3.10+ 和 Node.js 18+。不需要 API 密钥、Blender 或 npm 安装。离线包已含示例所用的住宅、庭院检测器与建筑渲染代码。

```sh
python -X utf8 test_world.py
python -X utf8 yunxi.py --offline --out yunxi
```

打开 `yunxi/map.svg` 查看总图。在筑梦工坊 V0.39 中先保存当前社区，再选「社区 → 打开社区」，载入 `yunxi/town.json`。再次运行请用新的输出目录。仅克隆源码时，在 sdk/world 目录运行，第一次去掉 --offline 以获取住宅。

## 从一条街开始

把脚本放在 world.py 同级，执行后打开街区图，确认入口、方向、地皮间距，再扩建。

```python
from world import World, Catalog
from houses import footprint

w = World(120, seed=88)
w.zone("湖畔街", (-45, -30, 45, 25))
homes = Catalog(offline=True)
house = homes.get("rain")
print("地皮边长与原点偏移", footprint(house))
w.place(house, -15, -16, name="听雨小院")
w.place("venues/bakery.json", 15, 14, name="面包房", angle=180)
w.road("stone", (-40, 0), (40, 0))
w.route("path", (40, 0), (40, 32), (-40, 32), (-40, 0))
w.pond(-24, 15, 6)
w.paint("sand", [(-24, 15)], radius=8)
w.grove(["cherry","birch","flowers"], -24, 15, 14, 12, 32)
report = w.inspect()
print(report.summary())
w.export("street/town.json", strict=True)
w.preview("street/map.svg")
```

### 设计时常用的操作

- 地图边长为 100–2000 的偶数，原点在正中。zone 的边界顺序为西、北、东、南。分区只用于脚本和总图。当前支持单个平面社区，世界地图、高程、桥梁和居民行为尚未启用。
- place 接受住宅存档文件或数据，坐标指整块地皮中心。返回地皮 ID。owner 可选。angle 为 0、90、180、270 度，90 度使朝南的入口转向东。gate=(0,0) 表示原始南边正中，第一项按南、东、北、西取 0–3，第二项是沿边的相对偏移 -0.45 到 0.45。默认自动找入口前方最近的可直连道路。用 move(id,x,z,angle=...,gate=...) 调整。
- road(kind,a,b,bend=0) 画单段。bend 为中点偏离直线的米数，从西往东时正值向北弯。route(kind,*points) 连画折线。path、brick、stone、asphalt 路宽分别为 1.5、2、4、7 米。交叉口会切分路网。路面不能穿水或侵入住宅。
- river(points,width=5) 沿线布水，erase=True 局部擦除。pond(x,z,radius) 造池。paint(kind,points,radius=4,soft=.55) 涂地表，可选 grass、forest、meadow、earth、sand、gravel、rock。
- 建议最后种植。plant(kind,x,z,scale=1,angle=0) 返回是否成功。grove(kinds,x,z,rx,rz,count) 在椭圆内混种并返回实际株数，自动避开水面、道路、房产和已有植物。品种有 camphor、pine、cherry、birch、bush、flowers。
- 最多 120 块房产、200 段手绘路、1800 株植物。inspect() 输出 errors、warnings、links、network 和 components。strict=True 连提醒也拦截，包括庭院未复核、门前路未接通、孤立路网和植被遮挡。默认拒绝覆盖文件。连通性检查截至地皮入口，室内通行、家具细节和建筑用途还要另验。缺少 Node 时含庭院的严格导出会停止。

## 看图后再交付

在具备 WebGL 的环境里，按需安装 Playwright。已有 Chromium 系浏览器时跳过浏览器下载，给 render.py 传 --browser 和可执行文件路径。

```sh
python -m pip install playwright
python -m playwright install chromium
python render.py yunxi/town.json --out views
```

查看 model.png 和 model-top.png。公开预览使用真实建筑外壳、屋顶和道路，简化植被与地表，省略室内和庭院可移动家具。若有本地编辑器，运行下列命令核对真实导入、房产数量与道路接通数，并输出 perspective.png、overhead.png 和指定房产的近景。

```sh
python render.py yunxi/town.json --editor "筑梦工坊.html" --zoom 0.72 --detail 3 6 13 --out views
```

逐项检查临街方向、沿路景观、建筑间距和死路。发现问题要改后重看。没有运行编辑器时明确说明只做了开发包验收。交付时附可编辑的 JSON、总图、预览和已知限制。

## 在屋主手调之后续建

始终从屋主最新的社区存档开始。不要重跑初稿覆盖微调。未提供 scope 时载入为只读。以下示范仅在云溪镇西北角补植。

```python
from world import World
w = World.load("yunxi/town.json", scope=(-75,-75,-45,-59))
print(w.grove(["pine","flowers"], -60,-67,12,6,9))
print(w.inspect().summary())
w.export("expanded/town.json", strict=True)
w.preview("expanded/map.svg")
```

范围按整米指定。可添加道路、住宅、植被和地表，在范围内编辑水或移动完整地皮。保留原建筑内部、已有路段、植被和笔触。若新路会改变范围外住宅的入户路线，导出会停止。不得写回源文件。分区标签保留在建造脚本中，重读存档后可再次调用 zone。

## 素材与来源

[公开住宅库](https://github.com/morty77704/Dream-Furniture/tree/1632a7ec7e74a7fefb67fba6ab11b24108418df1/houses)提供带作者信息的版本快照。python houses.py 可查看索引。离线包仅缓存 yunxi.py 用到的九套 v1 住宅及原始 meta.json，读取时核对住宅 SHA-256。继续使用作品请保留原作者署名。需要最新公开索引时使用独立缓存 `Catalog("latest-cache",revision="main").list(refresh=True)`。仅接受兼容的单宅存档 15、17–21。新版本住宅若不兼容请保留原稿。

venues 内提供会客厅、面包房、画坊的建房源稿与住宅，松竹别院采用 V0.36 庭院样板。自制单宅先用[住宅建造包](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.36)编译验收。渲染库使用 Three.js，许可见 renderer/THREE-LICENSE.txt。
