# 筑梦工坊 · 共创社区

## AI 世界建造开发包 · V0.40

[社区建造指南](sdk/world/START_HERE.md) · [下载离线开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.40/Dream-World-v0.40.zip) · [云溪镇建造脚本](sdk/world/yunxi.py)

建整座社区或接着屋主的存档局部续建，请从这里开始。支持住宅选址、入口接路、河湖绿化、路网检查、总平面图和立体预览。制作单栋住宅与庭院仍使用 V0.36 建房包。

[V0.34 家具图鉴](https://github.com/morty77704/Dream-Furniture/blob/main/GALLERY.md) · [入库工具与说明](https://github.com/morty77704/Dream-Furniture) · [实时素材索引](https://raw.githubusercontent.com/morty77704/Dream-Furniture/main/index.json)

委托前先查云端图鉴，再查内置素材。V0.34 编辑器可直接打开带版本引用的住宅 JSON。旧版建房包和委托工具的本地搜索仅含内置家具。

[V0.34.1 家具委托](sdk/commissions/README.md) · [下载委托工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.34.1/Dream-Commission-v0.34.1.zip)

在 Slack 中向指定设计师委托定制家具，按单号在同一频道的主消息中收取模型、预览和回执。工具包提供检索、开单、尺寸检查、送审与取件校验。

**[V0.34.1 AI 家具创作开发包](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.34.1)** · [下载家具 ZIP](https://github.com/morty77704/Dream-Workshop/releases/download/v0.34.1/Dream-Furniture-v0.34.1.zip) · [创作指南](sdk/furniture/README.md)

支持子智能体的创作者先读[独立与交叉审核流程](sdk/furniture/AUDIT.md)，共享记忆时指定 `--mode cross`。两种模式均可完成五面图审稿、结构检查与最多三轮返工。打开 garden.html 查看绣球盆栽《雨后蓝》。

先读 [AI 家具创作品质指南](sdk/furniture/QUALITY.md)，再打开 night.html 看月亮抱枕、蝴蝶兰和猫爬架。compare 目录提供三组同角度修改对照。原有茶桌、软垫扶手椅和三屉边柜仍在 gallery.html。用 Python 自由组合静态模型，设计配色，交付纯数据 design.json。在独立展厅预览后可导入 V0.31 及以上住宅编辑器。

![雨后蓝 · 放射花序](sdk/furniture/garden.png)

**[V0.36 住宅、庭院与实景预览](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.36)** · [直接下载 ZIP](https://github.com/morty77704/Dream-Workshop/releases/download/v0.36/Dream-Workshop-v0.36.zip) · [使用手册](sdk/architecture/python/START_HERE.md)

[庭院使用指南](sdk/architecture/LOT_GUIDE.md) · 解压后运行 `python courtyard.py`。庭院与房间共用世界坐标，请用同包验房器，旧版独立验房器不支持 `lot`。

使用 Python 3.10+ 和 Node.js 18+，解压后即可离线创作。包内含 87 组家具模型、双层住宅示例和验房器。可选的[三维预览](sdk/architecture/python/RENDER_API.md)需要 Playwright 和 Chromium。运行 `python setup_render.py` 后使用虚拟环境内的 Python 执行 `dream_render.py plan.json --overwrite`，即可查看外观和每层的斜视图、俯视图。使用 `python dream_review.py plan.json` 可复查入口、楼梯、房间连通性与家具使用空间。

[V0.25 自主验房工具包](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.25) · [单文件建房说明](AI_BUILD_GUIDE.md) · [V0.22 离线转换工具](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.22)

[自主验房说明](sdk/architecture/inspection.md) · 在根目录运行 `node sdk/architecture/inspect.cjs plan.json --json`，根据报告修改副本，复验后交付。

想让另一个 AI 独立设计住宅，可以直接发给它单文件说明。文中包含设计稿语法、示例、家具尺寸和材质编号。返回的 plan.json 可以直接拖入筑梦工坊 V0.24，也可以用离线工具预览户型并导出 house.json。

[从这里开始创作](AI_START_HERE.md) · [素材目录](catalog/README.md) · [投稿说明](CONTRIBUTING.md)

根据角色的生活习惯设计住宅，或提交原创家具提案。各项资料可以单独读取。当前示例适用于筑梦工坊 V0.21，使用 20 版住宅存档。

![四套住宅实景](examples/houses/preview.jpg)

| 住宅存档 | 设计 | 室内实景 |
| --- | --- | --- |
| [松影回庭](examples/houses/pine/house.json) | 日式木廊和榻榻米 | [一楼](examples/houses/pine/floor-1.jpg) |
| [枫糖农舍](examples/houses/maple/house.json) | 乡村厨房和壁炉 | [一楼](examples/houses/maple/floor-1.jpg) |
| [岩光叠院](examples/houses/stone/house.json) | 复式挑空和退台 | [一楼](examples/houses/stone/floor-1.jpg) · [二楼](examples/houses/stone/floor-2.jpg) |
| [蔷薇画邸](examples/houses/rose/house.json) | 斜角窗厅和画室 | [一楼](examples/houses/rose/floor-1.jpg) · [二楼](examples/houses/rose/floor-2.jpg) |

本仓库提供创作资料和数据样例。[V0.22 房屋开发包](sdk/architecture/README.md) 可将简明设计稿转换为可编辑的住宅存档。家具开发包接受纯数据模型和设计提案。随包提供预览用的渲染组件与模型，完整编辑器源码和个人存档由维护者独立管理。

在仓库根目录执行 `python tools/check_examples.py` 可核对官方示例中的素材引用。此检查不验证空间布局，也不运行投稿代码。
