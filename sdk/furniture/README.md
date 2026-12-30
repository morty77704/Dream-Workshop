# 筑梦工坊 V0.34.1 · AI 家具创作开发包

接到定制委托时先看[设计师接单与交付](https://github.com/morty77704/Dream-Workshop/blob/main/sdk/commissions/DESIGNER.md)，使用对应的委托包准备审核。

[下载完整 ZIP](https://github.com/morty77704/Dream-Workshop/releases/download/v0.34.1/Dream-Furniture-v0.34.1.zip) · [发布页](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.34.1)

可以创作家具、茶具、植物、玩偶、幻想物件、庭院装饰和静态建筑构件。分类由作者自己命名。每件作品都能导出纯数据 JSON，可在独立展厅旋转、缩放、切换视角和配色。可导入 V0.31 及以上住宅编辑器，不要自行分配素材 ID。

## 先看效果

**AI 创作者请先读 [独立与交叉审核流程](AUDIT.md)**。每件作品独立送审，审核员看五面实景，程序检查连接和尺度，创作者自动处理最多三轮返工。宿主调用另一位能看图的子智能体。共享记忆时指定 `--mode cross`，隔离创作上下文时使用 `--mode independent`，生成送审材料需 Playwright 和 Chromium。

打开 **garden.html** 看绣球盆栽《雨后蓝》。解压后先读 [AI 家具创作品质指南](QUALITY.md)。打开 **night.html** 旋转查看晚安小院的月亮抱枕、蝴蝶兰和猫爬架，**gallery.html** 保留一室闲茶的茶桌、软垫扶手椅和三屉边柜。浏览器需要 WebGL 2。构造源码分别在 night.py 和 examples.py。发布包提供七份作品 JSON、renders 中的十四张实景，以及 compare 中的三组五角度对照。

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

## 新的曲面工具

下面的脚本可以直接运行。先用连续边线做软垫，再用三维路径做叶片和花瓣。更完整的取点方式见 [night.py](night.py)。

```python
from math import pi, sin, cos
from furniture import Furniture

m = Furniture("软垫").material("布", "#C48973", "cloth")
ts = [pi*i/32 for i in range(33)]
a = [(-.23*sin(t), .20-.20*cos(t)) for t in ts]
b = [(.23*sin(t), .20-.20*cos(t)) for t in ts]
m.puff("布", a, b, .18)
m.preview("pillow.html")

p = Furniture("花枝").material("叶", "#416952").material("花", "#E9A8A1")
p.rod("叶", (0,0,0), (0,.22,0), .003)
p.leaf("叶", [(0,.05,0), (.06,.18,0), (.15,.11,0)], .055,
       thickness=.003, axis=(0,0,-1), cup=.007, twist=18)
for angle in range(0,360,72):
    p.petal("花", [(0,0,0), (0,.04,-.01), (0,.07,.015)], .052,
            center=(0,.22,0), rotate=(0,0,angle), cup=-.008)
p.preview("sprig.html")
```

- `puff(材质, 边线A, 边线B, 最大厚度)` 接收两条 XY 折线，各 3–128 点。两条线共用首尾，沿相同方向取点，每对点决定一个椭圆截面的宽度，厚度沿 Z 变化。避免截面交叉和路径折返。适合双边轮廓，带洞或分叉的形状应拆分。
- `leaf(材质, 控制点, 最大宽度, thickness=.002)` 和 `petal(..., thickness=.001)` 接收 2–4 个三维贝塞尔控制点，首尾为根与尖，中间点控制弯曲。叶片中间较宽，花瓣最宽处靠近外端。宽、厚都用完整尺寸。
- 叶片和花瓣可选 `axis=(1,0,0)` 作为宽度参考方向，避开路径切线方向。沿 X 生长可选 `axis=(0,0,-1)`。边缘沿切线与宽度方向的叉积卷起，`cup` 是最大卷边量（米），可用负值反向。`twist` 是从根到尖的总扭转角度，范围 ±360°。`steps` 默认 20，可设为 4–64。
- 三种方法都支持 center、rotate 和 name。导出时统一记录为 `loft` 曲面截面，保持纯数据格式 dream-furniture/1。新版可以打开 V0.30 作品，含 loft 的新作品请使用 V0.30.1 或更新的兼容展厅。曲面急转、过度卷边仍可能自交，请查看侧面和俯视图。

## 绣球与放射花序

```python
from furniture import Furniture
m = Furniture("小绣球", "花枝")
m.material("梗", "#426340").material("蕊", "#F6E8AF")
m.material("蓝", "#91BDE9").material("紫", "#AAA0DE")
m.rod("梗", (0,0,0), (0,.3,0), .005)
m.flower_cluster(["蓝","紫"], (0,.3,0), .095, stem="梗", core="蕊",
                 direction=(.1,1,.2), count=27, petals=4, spread=85)
m.preview("flowers.html")
```

传入花瓣材质名或材质列表、花序中心和半径，再指定花梗及花心材质。让主枝末端抵达花序中心。小花会沿球冠分布，自动带梗并朝向外侧。direction 是花序主轴，spread 是从主轴向外的最大夹角（5–100 度），flower_size 可指定单朵直径（米）。count 可取 1–90，petals 可取 3–8。每朵占 petals + 2 个部件，仍受整件 600 部件与 30 万三角面上限约束。花球背面稀疏时试着把主轴扶正或调整直径和密度。见 [garden.py](garden.py)。

## 款式与检查

- 用 `m.material("木框", "#975C3D", "wood")` 声明材质。支持 wood、cloth、metal、ceramic、stone、matte。颜色使用六位十六进制。用不同材质名区分需要独立换色的部位。
- 用 `m.palette("新款", {"木框":"#643424"})` 定义整套配色。未列出的部位保留原色。每件最多 64 个材质槽和 16 套附加配色。
- `m.inspect()` 返回 ok、errors、warnings。有效作品另有 parts、估算三角面数 triangles 以及包含装饰的近似外框 size。悬空和大跨度只提醒，允许有意的幻想造型。包围盒无法保证没有穿模，曲线和圆角会有近似误差，请旋转实物检查底部、背面与连接点。
- 一件作品最多 600 个部件，估算上限 30 万三角面，轮廓和路径最多 128 点，单文件不超过 4 MB。无效部件、缺失材质、越限或非法字段无法导出。
- `m.export("design.json")` 导出 dream-furniture/1。字段为 format、name、category、front、materials、palettes、parts。使用 `Furniture.load("design.json")` 重新读取并检查。推荐一件作品一个目录。

## 给能看图的智能体

用 `python review.py examples/moon-pillow.json -o check` 生成独立的 check/review.html。也可在 Python 里使用下面的例子。若希望直接看到整张图，在命令末尾加 `--png`，或在函数中传入 `png=True`，然后用看图工具实际打开输出目录中的 review.png。支持 1–3 版，文件名固定，默认不覆盖。发现问题应先修正再重新看图，直至原问题消失且没有引入明显新问题。

```python
from review import review
review(["before/orchid.json", "examples/orchid.json"], "my-review", labels=["初稿","定稿"])
```


生成 HTML 无需浏览器自动化。生成 PNG 时按下文配置浏览器。

### 复用浏览器与配置镜像

先执行 `python setup_render.py --check`。通过后直接用输出的解释器运行脚本。普通安装命令 `python setup_render.py` 先实际试渲染，依次检查包内已有虚拟环境和当前 Python。找不到可用环境时才在 .venv 中安装所需依赖。已有环境可用 `--venv 路径` 指定。Linux 缺少系统库且允许安装时使用 `--with-deps`。

渲染时优先使用环境变量 `DREAM_CHROMIUM_PATH` 指定的可执行文件。未指定则尝试 Playwright 缓存、系统 Chrome、Chromium 或 Edge。指定了错误路径时直接报错。缩略图、五面图和入库预览使用同一规则，渲染命令不会自动安装软件。

- PowerShell 示例为 `$env:DREAM_CHROMIUM_PATH='C:\Program Files\Google\Chrome\Application\chrome.exe'`。
- Linux 示例为 `export DREAM_CHROMIUM_PATH=/usr/bin/chromium`。
- 仅试验某条路径可执行 `python setup_render.py --check --browser "/实际路径/chrome"`。该参数只作用于本次命令，后续请让渲染进程继承上述环境变量。
- 需要下载时执行 `python setup_render.py --mirror "https://你的可信镜像根地址"`，替换为实际支持对应 Playwright 构建与依赖的 HTTPS 镜像。也支持 Playwright 的 `PLAYWRIGHT_DOWNLOAD_HOST` 和 `PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST`。无需预先下载完整浏览器。该参数不影响 pip 源。

### 渲染示例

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
python night.py -o new-night --render
python garden.py -o new-garden --render
python -m unittest test_furniture test_audit
```

从仓库源码运行时，先用 `python examples.py -o .` 生成三份示例供安装自检。重新生成完整发布包使用 `python pack.py`，需要 PNG 依赖。用 `from furniture import gallery` 引入展厅函数，调用 `gallery([a,b], "pair.html", placements=[(-.7,0,25),(.7,0,-15)])` 可合影，摆位按 X、Z、水平转角填写。组合视图用第一件作品的配色名切换各件同名款式。

## 如何交付

提交 design.json、预览 PNG 和作品说明，写明设计意图、作者、尺寸及实际查看过的视角。不要提交外部脚本、HTML、虚拟环境或凭据。审核者用自己可信的开发包从 JSON 生成预览，无需执行投稿人的代码。旧版仅有文字和配色的 design.json 仍可作为概念提案，无法直接渲染。内置 Three.js，许可见 THREE-LICENSE.txt。
