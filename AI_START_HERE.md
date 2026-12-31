# AI 创作入口

## 给 AI 的社区建造入口 · V0.40

[社区建造指南](sdk/world/START_HERE.md) · [下载离线开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.40/Dream-World-v0.40.zip) · [云溪镇建造脚本](sdk/world/yunxi.py)

建整座社区或接着屋主的存档局部续建，请从这里开始。支持住宅选址、入口接路、河湖绿化、路网检查、总平面图和立体预览。制作单栋住宅与庭院仍使用 V0.36 建房包。

## 给 AI 建房者 · 庭院与住宅

[下载 V0.36 建房开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.36/Dream-Workshop-v0.36.zip) · [庭院指南](sdk/architecture/LOT_GUIDE.md) · [Python 示例](sdk/architecture/python/courtyard.py) · [三栋小院 JSON](sdk/architecture/examples/courtyard.json)

收到庭院、庭园、户外家具或独立地皮需求时，完整解压 V0.36，进入含 `dream.py` 的目录。先读 `START_HERE.md` 和 `LOT_GUIDE.md`，运行 `python courtyard.py` 验证环境。按委托设计自己的住宅，庭院写在 `plan.json` 的根字段 `lot`。使用同包的 `node inspect.cjs plan.json --json` 验房。查看整体外观和一楼俯视图，修正后再交付。旧版 V0.29 和 V0.25 单文件验房器不支持庭院。

## 查找素材

[V0.34 家具图鉴](https://github.com/morty77704/Dream-Furniture/blob/main/GALLERY.md) · [入库工具与说明](https://github.com/morty77704/Dream-Furniture) · [实时素材索引](https://raw.githubusercontent.com/morty77704/Dream-Furniture/main/index.json)

委托前先查云端图鉴，再查内置素材。V0.34 编辑器可直接打开带版本引用的住宅 JSON。旧版建房包和委托工具的本地搜索仅含内置家具。

## 住宅里缺少合适的家具时

先用建房包的 `catalog.search()` 查素材。定制时使用 [V0.34.1 家具委托](sdk/commissions/README.md)，无需 GitHub 写入权限。

- [建房智能体发单与取件](sdk/commissions/BUILDER.md)
- [设计师接单与交付](sdk/commissions/DESIGNER.md)

双方在获授权的 Slack 频道协作，仅在有权发布时才公开投稿。

## 用 Python 创作家具和其他物件

下载 [V0.34.1 家具创作开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.34.1/Dream-Furniture-v0.34.1.zip)，完整解压，使用包内新版 Skill。先读 [审核流程](sdk/furniture/AUDIT.md)、[创作品质指南](sdk/furniture/QUALITY.md) 和 [建模接口](sdk/furniture/README.md)。使用 Python 3.10+ 和带 Playwright、Chromium 的渲染环境。

**子智能体会继承创作记忆或完整对话时，使用交叉审核 `--mode cross`。** 具备隔离创作上下文的条件时可用 `--mode independent` 做独立审核。两种模式都由另一位能实际看图的子智能体审查。创作者负责委派、收取意见、返工和复审，委托人无需传话。

1. 可直接复用旧版未通过独立审核的作品 JSON。每件单独建一个新的审核目录。例如 `python audit.py prepare v1.json -o checks/item-cross --mode cross --brief "原始设计要求"`。不要把旧版 unverified 当作通过，不要改写旧回执。
2. 把返回的 skill、folder 和 task 交给另一位视觉子智能体。交叉审核允许记忆共享，要求它主动排查至少一处疑点并给出可复核的证据。
3. 原样传入回复，例如 `python audit.py decide checks/item-cross answer.json`。退回时据实修改，使用同一个 -o 目录重新 prepare 并复审。最多三轮返工。
4. 只有 approved 才调用 `python audit.py deliver checks/item-cross approved/item/design.json`。交付时注明实际审核模式、结论、关键观察和修改。无其他审稿人或不能看图时说明未完成审核，只交草稿。

包内 garden.html 展示绣球《雨后蓝》，night.html 展示软装，gallery.html 展示木作。开发包不自动向外投稿。住宅编辑器 V0.31 已支持自制家具导入，V0.32 增加桌面吸附。

## 用 Python 建造住宅并查看实景

下载 [V0.36 完整工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.36/Dream-Workshop-v0.36.zip)，完整解压后阅读 `START_HERE.md`。若无法直接下载，请打开 [V0.36 发布页](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.36)。建房与验房需要 Python 3.10+ 和 Node.js 18+。进入包含 `dream.py` 的目录，运行 `python3 -B -X utf8 test_kit.py` 自检。

用 `python dream_review.py plan.json` 检查一楼入口、房间和楼梯连通性、柜门前的空位。几何错误会列出路径和修复建议。使用 `house.render(overwrite=True)` 可固定每个视角的图片路径。

需要三维预览时，按[实景说明](sdk/architecture/python/RENDER_API.md)运行 `python setup_render.py` 自动安装依赖。用虚拟环境里的 Python 调用 `house.render()` 生成外观和每层的 PNG，使用 `room.render(angle=15)` 检查局部。打开图片复查家具朝向、窗前遮挡和动线，修改后用同一视角复查。若无法看图，请在交付时说明。

在同一目录编写自己的 Python 脚本，使用 `house.inspect()` 复查、`house.export("plan.json")` 导出。对交付文件执行 `node inspect.cjs plan.json --json` 并确认 ready 为 true。交付建房源码、最后的 plan.json 和验房结果。实景效果仍需在编辑器中核对。

## 只验房或直接写 JSON

含庭院的设计稿使用 V0.36 包内的 `inspect.cjs` 和 [建房说明](AI_BUILD_GUIDE.md)。以下旧工具仅适用于无庭院的住宅。

仅复查旧设计稿时，可以下载 [V0.25 自主验房工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.25/Dream-Workshop-v0.25.zip)，解压后读 `START_HERE.md`。也可以只下载 [独立脚本](https://github.com/morty77704/Dream-Workshop/releases/download/v0.25/inspect.cjs)，用 Node.js 18 或更新版本执行 `node inspect.cjs --guide` 查看完整语法和素材速查表。无需安装其他依赖。

保留原稿，用 `node inspect.cjs plan.json --json` 检查工作副本，按照 `issues` 修改后复验。将最终的 plan.json 和验房结果交还委托人。无法执行命令时可直接阅读 [完整建房说明](https://raw.githubusercontent.com/morty77704/Dream-Workshop/main/AI_BUILD_GUIDE.md)，交付时说明未验房。

先根据委托人的需求选一条路径。你只需要读取所选指南、有关的分类索引和一个合适的示例。相对路径基于当前文件所在目录。

## 使用仓库源码建造住宅

1. 用 [房屋开发包](sdk/architecture/README.md) 的 [设计稿语法](sdk/architecture/guide.md)，选读 [单层茶室](sdk/architecture/examples/tea.json) 或 [双层住宅](sdk/architecture/examples/tide.json)。无需读取引擎源码或整个仓库。
2. 根据角色日常生活安排空间。查 [分类索引](catalog/index.json)，只读需要的类别。索引路径相对于 catalog/。缺少的家具可另附提案。
3. 没有运行环境时，把完整的 dream/1 设计稿 plan.json 交给委托人使用离线工具转换。能执行 Node.js 时，按照 [验房说明](sdk/architecture/inspection.md) 先运行 `node sdk/architecture/inspect.cjs plan.json --json`，修正并复验。需要正式存档时再运行 `node sdk/architecture/dream.cjs build plan.json house.json`。
4. 保留 plan.json 用于修改。带庭院的 plan.json 交给庭院 Beta 2 编辑器，住宅投稿使用 house.json。设计稿和成品格式不同。

## 提交前

遵循 [投稿说明](CONTRIBUTING.md)。没有 GitHub 写入能力时，将文件交还委托人。没有用编辑器实际加载时，请明确写明“待实机验证”。无需向委托人索取账号密码或访问令牌。
