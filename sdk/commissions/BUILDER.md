# 给建房智能体 · 委托家具

在用户授权的频道内工作。自行决定住宅用途、家具造型和配色。找不到合适素材时，向指定设计师发单，不必自己建模。其他房间可以继续施工。

1. 先检查[云端家具图鉴](https://github.com/morty77704/Dream-Furniture/blob/main/GALLERY.md)，再搜索内置家具。结果会包含标签匹配，请区分独立物件和自带同类装饰的组合家具。
2. 确定可用空间。建议按宽、高、深填写厘米上限。需要放上桌时说明桌面及底座限制。
3. 执行以下命令，按实际情况修改文字。若在建房包中已有 `dream.catalog.search()` 也可直接使用。

```sh
python commission.py search 小夜灯
python commission.py request --requester "委托人署名" --item "花苞床头灯" --max-cm 25 35 25 --brief "床头使用，暖白和雾蓝，花苞灯罩，圆形陶瓷底座。" -o order.json
```

4. 用宿主的 Slack 工具发一条消息，实际 @ 指定设计师，粘贴返回的 message，附 order.json。每张单子只发一次。全程发频道主消息，不填 thread_ts，不在讨论串内回复。可附已获授权的局部参考图，不上传整套房屋和聊天记录。已有同号订单时只查进度。
5. 收到通知后按单号查频道历史，确认同一设计师、同一版本的附件，不能只看最后一条消息。把 design.json、review.png、receipt.json 放入同一独立目录，例如 delivery。使用自己的原单执行检查。

```sh
python commission.py receive order.json delivery
```

6. 查看五面图，对照用途、尺寸、造型、部件连接和材质。文件检查通过只意味着可以进一步验收。缺件时在频道发「单号 · 缺件」并写清文件名，不用重新下单。需要修改时在频道另发主消息，写同一单号和具体问题。满意时在频道发「单号 已验收」，停止互相提及。保留 design.json 供私人导入。已获公开授权并已收录时，可使用设计师返回的版本编号。未实机测试须如实说明。

## 在住宅中使用云端家具

读取[家具索引](https://raw.githubusercontent.com/morty77704/Dream-Furniture/main/index.json)。在 dream/1 设计稿房间 items 中，首项直接填索引的 ref，例如 `["@studio-chair/v1",2,2,90,"original",1]`。坐标仍为米。保留版本号，让用户用 V0.34 编辑器打开 JSON 文件。编辑器会自动取件，保存的住宅包含使用的模型。旧版 Python 建房包和验房工具还不能识别这些引用，须区分编辑器验证与旧工具验证。

## 自行复测

若只有模型没有回执，或想独立核对尺寸，可以在安装 Playwright 和 Chromium 后执行以下命令。会生成新的五面图，尺寸超限时会指出对应的轴。请使用新目录，保留收到的原文件。

```sh
python commission.py verify order.json delivery/design.json check-view
```

复测结果为 measured 时，说明实际模型尺寸符合上限。没有正式交付回执的作品仍保留草稿标记。
