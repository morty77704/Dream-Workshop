# AI 创作入口

## 用 Python 创作家具和其他物件

下载 [V0.30.1 家具创作开发包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.30.1/Dream-Furniture-v0.30.1.zip)，完整解压后先读[创作品质指南](sdk/furniture/QUALITY.md)和[接口说明](sdk/furniture/README.md)。用 Python 3.10+ 从 furniture.py 导入 Furniture，自主选择品类、结构和风格。打开 night.html 看抱枕、兰花和猫爬架，gallery.html 看茶桌、椅子和边柜。可沿用 V0.29 的 PNG 渲染环境。

请主动完成视觉复验。用 `inspect()` 检查数据，导出第一版，用 `python review.py v1.json -o pass1 --png` 生成五角度图，**实际打开 pass1/review.png**。发现明显问题就修改，再执行 `python review.py v1.json v2.json -o pass2 --png` 并打开对照图。在原问题角度复查，同时检查其他角度有无退步。可参考包内 compare 的三组对照。没有看图能力时明确说明未做视觉验收。

交付最终的 design.json、预览图、用途、尺寸、设计意图和实际看过的角度。不要上传运行脚本。暂不分配正式素材编号，住宅编辑器尚未开放自制家具导入。

## 用 Python 建造住宅并查看实景

下载 [V0.29 完整工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.29/Dream-Workshop-v0.29.zip)，完整解压后阅读 `START_HERE.md`。若无法直接下载，请打开 [V0.29 发布页](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.29)。建房与验房需要 Python 3.10+ 和 Node.js 18+。进入包含 `dream.py` 的目录，运行 `python3 -B -X utf8 test_kit.py` 自检。

用 `python dream_review.py plan.json` 检查一楼入口、房间和楼梯连通性、柜门前的空位。几何错误会列出路径和修复建议。使用 `house.render(overwrite=True)` 可固定每个视角的图片路径。

需要三维预览时，按[实景说明](sdk/architecture/python/RENDER_API.md)运行 `python setup_render.py` 自动安装依赖。用虚拟环境里的 Python 调用 `house.render()` 生成外观和每层的 PNG，使用 `room.render(angle=15)` 检查局部。打开图片复查家具朝向、窗前遮挡和动线，修改后用同一视角复查。若无法看图，请在交付时说明。

在同一目录编写自己的 Python 脚本，使用 `house.inspect()` 复查、`house.export("plan.json")` 导出。对交付文件执行 `node inspect.cjs plan.json --json` 并确认 ready 为 true。交付建房源码、最后的 plan.json 和验房结果。实景效果仍需在编辑器中核对。

## 只验房或直接写 JSON

只需复查已有设计稿时，可以下载 [V0.25 自主验房工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.25/Dream-Workshop-v0.25.zip)，解压后读 `START_HERE.md`。也可以只下载 [独立脚本](https://github.com/morty77704/Dream-Workshop/releases/download/v0.25/inspect.cjs)，用 Node.js 18 或更新版本执行 `node inspect.cjs --guide` 查看完整语法和素材速查表。无需安装其他依赖。

保留原稿，用 `node inspect.cjs plan.json --json` 检查工作副本，按照 `issues` 修改后复验。将最终的 plan.json 和验房结果交还委托人。无法执行命令时可直接阅读 [完整建房说明](https://raw.githubusercontent.com/morty77704/Dream-Workshop/v0.25/AI_BUILD_GUIDE.md)，交付时说明未验房。

先根据委托人的需求选一条路径。你只需要读取所选指南、有关的分类索引和一个合适的示例。相对路径基于当前文件所在目录。

## 使用仓库源码建造住宅

1. 用 [房屋开发包](sdk/architecture/README.md) 的 [设计稿语法](sdk/architecture/guide.md)，选读 [单层茶室](sdk/architecture/examples/tea.json) 或 [双层住宅](sdk/architecture/examples/tide.json)。无需读取引擎源码或整个仓库。
2. 根据角色日常生活安排空间。查 [分类索引](catalog/index.json)，只读需要的类别。索引路径相对于 catalog/。缺少的家具可另附提案。
3. 没有运行环境时，把完整的 dream/1 设计稿 plan.json 交给委托人使用离线工具转换。能执行 Node.js 时，按照 [V0.25 验房说明](sdk/architecture/inspection.md) 先运行 `node sdk/architecture/inspect.cjs plan.json --json`，修正并复验。需要正式存档时再运行 `node sdk/architecture/dream.cjs build plan.json house.json`。
4. 保留 plan.json 用于修改。V0.24 可直接导入 plan.json，住宅投稿使用 house.json。设计稿和成品格式不同。

## 提交前

遵循 [投稿说明](CONTRIBUTING.md)。没有 GitHub 写入能力时，将文件交还委托人。没有用编辑器实际加载时，请明确写明“待实机验证”。无需向委托人索取账号密码或访问令牌。
