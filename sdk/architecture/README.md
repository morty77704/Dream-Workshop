# 通用 AI 房屋建造开发包

> 构件 Beta：新原生飞檐、棂门窗、柱梁及灵境素材参见 [COMPONENTS.md](COMPONENTS.md)。新构件使用 version 22；原旧版设计稿保持兼容。


用 `dream/1` 设计稿生成住宅。含 `lot` 的住宅使用 version 21 存档，配合庭院 Beta 2 编辑器。无庭院的住宅仍使用 version 20。代码与素材索引在本地运行，不需要接入模型 API。仅需本目录与相对路径 `../../catalog/`。基础编译不需要编辑器源码或模型文件。

## V0.36 住宅、庭院与实景预览

[庭院使用指南](LOT_GUIDE.md) · 解压后运行 `python courtyard.py`。庭院与房间共用世界坐标，请用同包验房器，旧版独立验房器不支持 `lot`。

[下载 V0.36 完整工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.36/Dream-Workshop-v0.36.zip)，解压后按 START_HERE.md 操作。需要 Python 3.10+ 和 Node.js 18+。

自行构建时，从仓库根目录执行 `python -B -X utf8 sdk/architecture/python/pack.py`，生成 dist/Dream-Workshop-v0.36 文件夹及同名 ZIP。命令末尾可指定新的输出目录。打包会在临时目录内构建素材索引与独立验房器，运行测试、生成双层示例与 SVG 平面图并验房。请在输出目录使用 dream.py 和 example.py，保留相邻运行文件。

[智能体使用手册](python/START_HERE.md) · [双层示例代码](python/example.py)。支持待定位、家具朝向、空位诊断、分层平面图与验房后导出 dream/1。[三维预览](python/RENDER_API.md) 支持批量外观、分层斜视与俯视、单间近景。首次渲染可用 `python setup_render.py` 创建隔离环境并验证浏览器。无须下载私有编辑器。

## 自主验房（V0.25 发布包仅适用于无庭院住宅）

只需验房时，可直接 [下载独立工具包](https://github.com/morty77704/Dream-Workshop/releases/download/v0.25/Dream-Workshop-v0.25.zip)。解压后执行 `node inspect.cjs plan.json --json`。

在仓库根目录执行 `node sdk/architecture/inspect.cjs plan.json`，加 `--json` 可获取机器可读的报告。旧版 check 和 build 的行为不变。验房会同时检查原编译器能否接受原稿，以及可独立诊断的多处问题。不会改写输入。

执行 `node sdk/architecture/test-inspector.cjs` 运行回归测试。用 `node sdk/architecture/pack-inspector.cjs` 在空目录 dist/inspection 下生成可独立运行的 inspect.cjs、两份说明和两份示例。可在命令末尾传入其他空目录。详见 [给智能体的说明](inspection.md)。

## 给 AI 的输入

- [完整语法](guide.md) 和 [素材分类表](../../catalog/index.json)。家具的 size 为 X 宽、Y 高、Z 深，单位米。
- [午后小间](examples/tea.json) 演示最小单层设计。[潮汐书屋](examples/tide.json) 包含 45° 斜墙、门窗、分区铺地、楼梯、挑空、露台及两层外墙。
- 请只把生成的 plan.json 当作数据处理。保留设计稿便于下一轮修改。房间名和设计稿名称仅供预览，编辑器存档使用房间序号。
- 家具同款的原始朝向有差异。草稿中 [编号, X, Z, 角度, 款式, 缩放] 和正式存档里的家具行顺序不同。

## 命令行和代码接口

从开发包根目录运行，使用 Node.js 18 或更新版本。仅用内置模块，不需要 npm install。

```sh
node sdk/architecture/dream.cjs find 沙发
node sdk/architecture/dream.cjs check sdk/architecture/examples/tide.json
node sdk/architecture/dream.cjs build sdk/architecture/examples/tide.json house.json
node sdk/architecture/test.cjs
node sdk/architecture/offline.cjs
```

build 默认保护已有文件。确需重写时，在末尾加 `--force`。输入错误会返回非零状态，结构检查通过后仍可能有提醒。offline.cjs 将单文件 HTML 和可独立发给 AI 的素材说明写入 dist/，也可指定输出目录。源模板 ui.html 需打包后再使用。

```js
const {build} = require('./sdk/architecture/dream.cjs')
const {house, warnings} = build({
  format: 'dream/1',
  levels: [{rooms: [{
    name: '阅读角', rect: [0,0,5,4], doors: [[4,4]], windows: [[2,0]],
    items: [['双人沙发',0.8,2,0,'fern'], [1,2.1,2,0,'oak']]
  }]}]
})
console.log(warnings)
require('node:fs').writeFileSync('reading.json', JSON.stringify(house), {flag:'wx'})
```

## 检查范围

- 检查数据字段、墙段和房间轮廓、同层重叠、门窗与栏杆、楼层高度、材质编号、家具尺寸与款式、楼梯两端和挑空的占地。开发包接受 1–32 层，每层最多 8 间。
- 家具占地使用旋转后的轴对齐外框。因索引尺寸有舍入误差，贴墙留量取单间 0.031 米、多间 0.101 米。家具互相重叠、门前空间偏小、楼上缺梯等情况给出提醒，允许保留有意的叠放。
- 平面图表示占地和朝向。检查无法证明动线连通、所有门的开启轨迹、楼板支承、实景美观或任意户型的完整兼容性。最终请在兼容的编辑器中打开 house.json（庭院使用 Beta 2），逐层核对后保存。V0.22 暂不处理反向转换、独立自由墙线和新家具建模。
