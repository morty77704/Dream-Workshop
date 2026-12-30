# 实景预览 · V0.29

从同一份 dream/1 生成三维 PNG。房屋、门窗、楼梯、材质和家具都取自设计稿及随包提供的筑梦工坊渲染组件。不会修改设计稿、上传图片或调用生图 API。创作者需要具备读取本地图片的能力才能自行判断画面。

## 第一次使用

需要 Python 3.10+、Node.js 18+ 和支持 WebGL2 的 Chromium。在解压后的工具包目录执行 `python setup_render.py`，首次需要联网。脚本在工具包目录创建或复用 .venv，安装固定版本的 Playwright 和配套 Chromium，然后渲染示例验证环境。不会往系统 Python 安装包。Linux 或 macOS 上可把 python 换成 python3。

| 使用场景 | 命令 |
| --- | --- |
| Windows | `.venv\Scripts\python.exe dream_render.py examples/tea.json --floor 1` |
| Linux 或 macOS | `.venv/bin/python dream_render.py examples/tea.json --floor 1` |
| 只验证安装，不下载 | `python setup_render.py --check` |
| 在其他目录创建环境 | `python setup_render.py --venv ../dream-env` |

脚本最后打印解释器路径。下文中的 python 用这个解释器替换即可。中断后用相同参数重试。Linux 缺少 venv 时先安装对应 Python 的 venv 组件。如果确实缺少浏览器系统依赖且有系统安装权限，可执行 `python setup_render.py --with-deps`。此选项可能安装系统库。也可以直接使用已有且装好 Playwright 与 Chromium 的环境。

打开输出的 `renders/F01-floor-45deg.png`。没有浏览器或受限环境禁用 WebGL2 时，仍可使用平面图、定位、验房和导出。无需启动 HTTP 服务、安装 Blender、下载私有编辑器或配置密钥。

## 建造中看图

```python
from dream import House

house = House.load("examples/studio.json")
paths = house.render()                              # 四面外观，每层一张斜视、一张俯视
print(*paths, sep="\n")
house.render(view="exterior", angle=135)            # 指定参数时只出一张
house.render(floor=1, angle=45)
house.render(floor=2, angle=180)
house.render(floor=2, view="top")                   # 正北朝上
room = house.floors[1].rooms[0]
room.render(angle=90, zoom=1.5, output="details")
```

默认返回 `list[Path]`。只传 output、width、height、overwrite 时仍然整组出图。默认目录为当前工作目录下的 renders，宽高默认 1280 × 960 像素，每边可设 256 到 4096。重名时保留原图，新文件追加 -2、-3 等序号。需要固定路径时使用 `house.render(overwrite=True)`、`room.render(angle=15, overwrite=True)` 或命令行 `--overwrite`。同一目录同一镜头会替换原图，已带编号的历史图片保留。请为不同住宅指定不同目录。所有视角渲染成功后才逐个替换文件。渲染失败不会写入半张图片。可直接用返回的路径列表或命令行输出定位本次结果。

批量模式共用一个浏览器。内存紧张时优先选一层或一间，降低输出分辨率。

- 外观保留屋顶、透明窗和室内家具。四张视角依次为 45°、135°、225°、315°。
- 楼层斜视隐藏近墙，降低内隔墙。俯视保留墙顶，方便检查家具占地。单间只展示该房间，保留边界上的门窗和栏杆。需要判断相邻房间的关系时请查看整层。
- 角度指相机所在方向。0° 从南向北，90° 从东向西，180° 从北向南。斜视默认为 45°，俯视默认为 0°。zoom 为正数，1 自动取景，放大可能裁掉边缘。
- 预览要求家具已定位且设计稿可以编译。有提醒也能出图，便于修正。渲染不等于通过验房。导出仍要零错误、零提醒。

## 命令行

```sh
python dream_render.py plan.json -o review
python dream_render.py plan.json --view exterior --angle 225
python dream_render.py plan.json --floor 1 --view top
python dream_render.py plan.json --floor 1 --room 0 --angle 15 --zoom 1.1
```

楼层从 1 开始，房间编号是该层 rooms 的数组下标，从 0 开始。直接传入下节的请求文件也能生成单图，不能再用命令行更改镜头。

## 兼容 V0.27 的请求

```python
import json
from pathlib import Path
from dream_render import render

req = room.render_request(angle=90, zoom=1.5)
Path("request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf8")
paths = render(req, output="review")
assert room.render(renderer=lambda q: q, angle=90, zoom=1.5) == req
```

| 字段 | 含义 |
| --- | --- |
| format | dream-render/1 |
| plan | 完整 dream/1 快照，无模型、路径或代码 |
| camera.view | exterior、floor、room，V0.28 新增 top |
| camera.floor | 从 1 开始，外观为 null |
| camera.roomIndex | 从 0 开始，仅单间填写，其他为 null |
| camera.angle | 角度归一化到 [0, 360) |
| camera.zoom | 正数 |

显式传入 renderer 时只调用一次，传入请求并原样返回该函数的结果。路径和尺寸由接收方管理。只执行可信脚本，外部设计稿按 JSON 数据读取。

## 实景复查建议

打开输出 PNG 后，先看外观和俯视，再检查主要房间的家具正面、窗前高柜、门口、楼梯落点和公共动线。发现问题时回到脚本调整，用同一角度重新出图核对。若只生成了图片、尚未读取画面，请在交付时写明。离线取景和阴影可能与编辑器交互视图有差异。

随包 renderer 目录包含 Three.js 及其许可文件 THREE-LICENSE.txt。请保留整个目录。运行 `python test_render.py` 可检查接口和素材，设置环境变量 DREAM_TEST_WEBGL=1 后还会实际渲染双层住宅与单间。
