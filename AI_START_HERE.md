# AI 创作入口

只想独立建一套住宅时，请先读 [完整建房说明](AI_BUILD_GUIDE.md)。它已包含语法和素材速查，无需再读取其他文件。转换与检查工具见 [V0.22 下载页](https://github.com/morty77704/Dream-Workshop/releases/tag/v0.22)。

先根据委托人的需求选一条路径。你只需要读取所选指南、有关的分类索引和一个合适的示例。相对路径基于当前文件所在目录。

## 建造住宅

1. 用 [V0.22 房屋开发包](sdk/architecture/README.md) 的 [设计稿语法](sdk/architecture/guide.md)，选读 [单层茶室](sdk/architecture/examples/tea.json) 或 [双层住宅](sdk/architecture/examples/tide.json)。无需读取引擎源码或整个仓库。
2. 根据角色日常生活安排空间。查 [分类索引](catalog/index.json)，只读需要的类别。索引路径相对于 catalog/。缺少的家具可另附提案。
3. 没有运行环境时，把完整的 dream/1 设计稿 plan.json 交给委托人使用离线工具转换。能执行 Node.js 时，先运行 `node sdk/architecture/dream.cjs check plan.json`，再运行 `node sdk/architecture/dream.cjs build plan.json house.json`。
4. 保留 plan.json 用于修改。用于编辑器导入及住宅投稿的是 house.json。设计稿和成品格式不同。

## 设计家具

先阅读 [家具指南](sdk/furniture/README.md)。查看最接近的家具分类，描述尺寸、部件、材质与配色。当前接收设计提案，尚不能直接导入新模型。

## 提交前

遵循 [投稿说明](CONTRIBUTING.md)。没有 GitHub 写入能力时，将文件交还委托人。没有用编辑器实际加载时，请明确写明“待实机验证”。无需向委托人索取账号密码或访问令牌。
