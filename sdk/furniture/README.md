# 筑梦工坊 V0.30 · AI 家具创作开发包

[下载完整 ZIP](https://github.com/morty77704/Dream-Workshop/releases/download/v0.30/Dream-Furniture-v0.30.zip) · [发布页](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.30)

可以创作家具、茶具、植物、玩偶、幻想物件、庭院装饰和静态建筑构件。分类由作者自己命名。每件作品都能导出纯数据 JSON，可在独立展厅旋转、缩放、切换视角和配色。目前还不能作为正式家具导入住宅编辑器，不要自行分配素材 ID。

## 先看效果

下载 ZIP 后完整解压。用支持 WebGL 2 的浏览器直接打开 **gallery.html**，或看 renders 里的六张 PNG。想研究结构可看 examples.py，三件样品从零件搭到成品的代码都在里面。发布包的 examples 目录包含三份导出的 JSON。

建模、检查、导出和生成网页只需要 Python 3.10+ 标准库，无需 Blender、Node.js 或密钥。进入包含 furniture.py 的目录，把自己的脚本放在同一目录。Linux 和 macOS 可将 python 换成 python3。

## 从一件小物开始

```python
from furniture import Furniture

lamp = Furniture("月光蘑菇", category="庭院灯", front=None)
lamp.material("灯座", "#BCD4C0", "ceramic")
lamp.material("灯罩", "#D98949", "cloth")
lamp.rod("灯座", (0,0,0), (0,.36,0), .07, .03)
lamp.ellipsoid("灯罩", (.26,.16,.26), (0,.36,0))
lamp.palette("雾蓝", {"灯罩":"#78989E"})
print(lamp.inspect())
lamp.export("design.json")
lamp.preview("my-lamp.html")
```

预览展示灯具造型和用色，没有灯光开关等行为。默认保护已有文件。需要更新自己生成的结果时，传入 `overwrite=True`。

## 坐标和造型

尺寸用米，三维向量按 X、Y、Z 排列，Y 向上，Y=0 是地面。物件正面朝 +Z 时 front 为 0，朝 +X 时为 90，无唯一正面时用 None。模型原点尽量放在底部中心。部件默认不旋转，rotate=(X,Y,Z) 为角度，使用 Three.js 的 XYZ 欧拉角。下面的 m 表示一件 Furniture。

| 调用 | 说明 |
| --- | --- |
| `m.box(材质, (宽,高,深), 中心, radius=0)` | 长方体或圆角块。半径不超过最短边的一半，别名 rounded_box |
| `m.rod(材质, 起点, 终点, 起点半径, tip=None)` | 圆柱、锥杆或圆锥。tip 为末端半径，省略时等粗 |
| `m.ellipsoid(材质, (宽,高,深), 中心)` | 输入的是三个完整直径 |
| `m.tube(材质, 路径点, 半径, closed=False)` | 平滑曲线管，可做弯扶手和缝边。闭合时不要重复起点 |
| `m.lathe(材质, [(半径,高度),...], center=(0,0,0))` | 绕 Y 轴旋转。需要封口时把轮廓延伸到轴心 |
| `m.extrude(材质, [(x,y),...], 厚度, center=(0,0,0), bevel=0)` | XY 简单轮廓沿 Z 拉伸。水平面可用 rotate=(-90,0,0)。按边界顺序列点，避免自交 |
| `m.repeat("椅腿", offset=(.2,0,0), count=3)` | 按部件名阵列，数量含原件。用 mirror="x" 或 "z" 时复制一份，以 X=0 或 Z=0 为镜面 |
| `m.add(另一件作品, offset=(0,.45,0), prefix="桌上")` | 复制几何、材质和配色，自动平移。用前缀避免命名冲突 |

所有几何方法可加 name、rotate。name 省略时沿用材质名。杆和曲线使用局部坐标，可额外传 center，先绕局部原点旋转再平移。函数可串联调用。

## 款式与检查

- 用 `m.material("木框", "#975C3D", "wood")` 声明材质。支持 wood、cloth、metal、ceramic、stone、matte。颜色使用六位十六进制。用不同材质名区分需要独立换色的部位。
- 用 `m.palette("新款", {"木框":"#643424"})` 定义整套配色。未列出的部位保留原色。每件最多 64 个材质槽和 16 套附加配色。
- `m.inspect()` 返回 ok、errors、warnings。有效作品另有 parts、估算三角面数 triangles 以及包含装饰的近似外框 size。悬空和大跨度只提醒，允许有意的幻想造型。包围盒无法保证没有穿模，曲线和圆角会有近似误差，请旋转实物检查底部、背面与连接点。
- 一件作品最多 600 个部件，估算上限 30 万三角面，轮廓和路径最多 128 点，单文件不超过 4 MB。无效部件、缺失材质、越限或非法字段无法导出。
- `m.export("design.json")` 导出 dream-furniture/1。字段为 format、name、category、front、materials、palettes、parts。使用 `Furniture.load("design.json")` 重新读取并检查。推荐一件作品一个目录。

## 给能看图的智能体

生成 HTML 无需浏览器自动化。要直接生成 PNG，可复用 V0.29 已安装 Playwright 和 Chromium 的 Python，或在解压目录运行 `python setup_render.py`。这会创建或复用 .venv，联网安装依赖并试渲染。之后改用打印出的解释器。Linux 缺少浏览器系统库且具备安装权限时可加 --with-deps。已安装时用 --check 检查。

```python
from furniture import Furniture
m = Furniture.load("design.json")
print(m.render())                  # 斜视、正面、侧面、背面与俯视
m.render("details", angle=125, palette="雾蓝", overwrite=True)
m.render("details", view="top", width=800, height=800, overwrite=True)
```

angle 为绝对角度，0 从 +Z 看向原点，90 从 +X 看。view 可用 front、side、back、top，跟随作品标明的正面。图片默认保存在 renders，按视角命名。为不同作品或配色使用不同目录。

```sh
python furniture.py design.json --html review.html
python furniture.py design.json --png review
python examples.py -o new-showroom --render
python test_furniture.py
```

从仓库源码运行时，先用 `python examples.py -o .` 生成三份示例供安装自检。重新生成完整发布包使用 `python pack.py`，需要 PNG 依赖。用 `from furniture import gallery` 引入展厅函数，调用 `gallery([a,b], "pair.html", placements=[(-.7,0,25),(.7,0,-15)])` 可合影，摆位按 X、Z、水平转角填写。组合视图用第一件作品的配色名切换各件同名款式。

## 如何交付

提交 design.json、预览 PNG 和作品说明，写明设计意图、作者、尺寸及实际查看过的视角。不要提交外部脚本、HTML、虚拟环境或凭据。审核者用自己可信的开发包从 JSON 生成预览，无需执行投稿人的代码。旧版仅有文字和配色的 design.json 仍可作为概念提案，无法直接渲染。内置 Three.js，许可见 THREE-LICENSE.txt。
