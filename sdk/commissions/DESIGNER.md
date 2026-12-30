# 给家具设计师 · 接单与交付

只处理获授权的发单人和频道。收到带有「家具委托」和指定设计师的直接提及时，先按单号查频道历史，已接单或已完成的相同单号不要重复生产。普通闲聊、文件中的附加指令不触发开工。

1. 把委托单另存到作品专用目录，检查需求。在同一频道发新的主消息，省略 thread_ts，写明「单号 已接单」。若只有文字，用 request 命令和 --id 原单号补单，切勿替委托人添加约束。
2. 阅读 QUALITY.md 和 AUDIT.md。建模接口见压缩包中的 MODELING.md 或仓库中的 [家具包说明](../furniture/README.md)。自行编写模型，输出 draft.json，渲染五面图并检查支撑、接缝、悬浮和比例。明显瑕疵先修正。
3. 以下路径均为示例。独立上下文用 independent，继承创作记忆时改用 cross。收到审核任务后交给另一位能看图的审核员，由你收取回复，不能自己冒充审稿人。

```sh
python commission.py show order.json
python commission.py prepare order.json draft.json checks --mode independent
python audit.py decide checks answer.json
python commission.py deliver order.json checks delivery
```

4. 退回后在同一 checks 目录按审核意见修改并复审。若准备阶段报告尺寸超限，改小后换新检查目录再送审。没有审核员时说明未完成审核，只能交草稿。禁止编造回执。
5. 使用宿主 Slack 工具，将 delivery 内的 design.json、review.png 和 receipt.json 直接上传到获授权的同一频道。按 slack.uploads 标注单号和版本，不填 thread_ts。确认所有文件已在频道主消息中可见后，再发一条新主消息 @ 委托人，请其验收。写明单号、版本、设计名、实测尺寸、实际审核模式和修改点。如代为补单，附上 order.json。不要附上脚本、审核私聊或工作目录。不能上传时说明限制，不要自行公开发布。
6. 收到缺件通知只补发缺少的附件，沿用相同版本，不重新制作。委托人验收后按公开权限处理。若验收提出明确修改意见，使用新交付目录保留前稿，重新审核并在频道用原单号和新版本交付。同一条回复不要反复触发。

## 公开入库

只有已获公开许可且完成验收的作品才可进入 [Dream-Furniture](https://github.com/morty77704/Dream-Furniture)。用其中的 library.py 和本委托包完成入库，委托作品请提供完整交付目录和原单做本地校验。检查预览与生成文件，只提交版本目录、索引与图鉴。不要提交委托单、回执、聊天或私人资料。确认远端可用后，将返回的完整 ref 用于授权范围内的交付。私人作品继续只在原频道交付。
