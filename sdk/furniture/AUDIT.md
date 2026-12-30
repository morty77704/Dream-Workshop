# 独立美术审核 · 创作者操作指南

交给能建模、看图并调用子智能体的宿主执行。由宿主负责发起审查、接收返回值、修改和复审。让委托人直接看到成果，无需在创作者和审核员之间传话。

## 创作者先做什么

1. 读 [QUALITY.md](QUALITY.md) 和 [README.md](README.md)。保留委托人的用途、风格、尺寸和刻意悬浮等设计要求。每件作品单独建模、自检，另存一份草稿 JSON。不要把主观自评写入送审任务。
2. 使用带 Playwright 和 Chromium 的 Python。可复用原渲染环境，首次安装见 README。下面所有命令都在解压目录运行，假设这个解释器名为 python。
3. 调用以下命令。示例直接使用包内的猫爬架初稿，实际创作时替换路径、要求和工作目录。每件作品单独使用一个 -o 目录，同件返工始终沿用它。

```sh
python audit.py prepare before/cat-tower.json -o checks/tower --brief "奶油色云朵猫爬架，木质猫窝，错层软垫，支撑自然。"
```

命令自动生成本轮目录、作品快照、三角面检查结果、五角度图和离线网页。返回的 folder 和 skill 是绝对路径。检查目录只在运行审核命令时生成，不会联网或自动投稿。

## 把审查交给独立角色

用宿主原生的子智能体工具，新建一个**独立上下文、具备读图能力**的任务。将 prepare 返回的 skill 路径、folder 路径和 task 原文交给它。不要继承创作对话或发送本人的通过建议。没有 Skill 安装机制时，直接让子智能体阅读该路径的 [SKILL.md](skills/dream-art-review/SKILL.md)。如果文件系统隔离，只传这四份文件，并说明对应关系。

- SKILL.md 指定独立审核员的职责和返回格式。
- request.json 含原始要求、结构疑点、上轮待复核项和本轮 ticket。
- review.png 含同一稿的斜视、正面、侧面、背面、俯视图。
- design.json 为纯数据模型，可按编号核对尺寸和连接。

等待子智能体返回 JSON。由创作者原样保存其回复，例如 answer0.json。将回复传给程序，不自行填写审核意见。宿主支持管道时可用 - 从标准输入读入。

```sh
python audit.py decide checks/tower answer0.json
```

| 返回值 | 宿主自动执行的下一步 |
| --- | --- |
| approved | 运行 deliver 导出被审查过的快照，再交付 |
| revise | 读取 fixes，针对问题修改模型，另存新版。用原目录再次 prepare，然后调用新的独立上下文复审 |
| unverified | 停止自动重试，明确说明缺少哪项证据。补齐环境后可对同一轮重新独立审查 |
| exhausted | 已经修改三轮，停止。保留最后草稿，说明未解决问题，不能标记为通过 |

格式不合规时让审核员补全同一轮的回复。没有独立子智能体、缺少视觉能力、调用失败或预算不足时，说明“未完成独立审核”，不要伪造意见或暗示已通过。一次修复后仍不能调用时暂停，不要无限开新任务。由宿主按自己的用量规则处理调用。

## 返工及交付

如果演示初稿被退回，可用包内修正稿演练。自己的作品应由创作者真正调整几何、材料或细节。程序拒绝重复送审内容相同的上一稿。复审会带上前一轮要求修正的部位及其原视角。

```sh
python audit.py prepare examples/cat-tower.json -o checks/tower
```

重新委派独立审核员，拿到它的意见后再执行以下命令。只有 approved 才能运行最后一行。

```sh
python audit.py decide checks/tower answer1.json
python audit.py deliver checks/tower approved/cat-tower/design.json
```

初审 r0 加上最多三次返工 r1 至 r3，每件最多四轮。中断后用 `python audit.py status checks/tower` 找回待审目录或返工项。最终给委托人展示作品、预览、审核结论、返工次数和关键改动。开发包不上传任何作品。

## 适配有编程接口的宿主

可直接调用 `audit.run(source, work, brief, reviewer, revise)`。reviewer(task) 用平台的真实子智能体工具委派上述四份材料并返回解析后的字典，revise(task, result) 让创作者修正后返回新 JSON 路径。run 负责循环、轮次限制与停止，approved 时另调 `audit.deliver(work, output)`。没有 Python 回调接口的宿主按上面的命令顺序完成同样流程。开发包不依赖特定模型 API。

## 怎样理解检查结果

- 复用展厅渲染网格，按三角面接近或相交的情况分组，约 1.5 毫米容差。即使花朵内部彼此相连，整簇悬空也会列出。request.json 中 groups 的坐标以米计，ids 从 0 起，size_cm 以厘米计。尺寸按常见类别给出提示，大型艺术作品可说明用途。
- 这是形态审查。近距离但未接触、完全内嵌、空心或过薄部件可能产生误差。相交也可能意味着穿模。审核员应结合图片和数据逐项作答，允许合理的独立落地组、壁挂或幻想造型。未做物理承重检验。
- 审核结果绑定本轮快照和图片。五个视角漏答、问题漏答、回执串版和通过后换稿均无法按正常流程交付。程序不能验证另一端的真实身份，也不保证审美判断正确。原有 Furniture.export 仍可用于保存草稿，正式审核使用 audit.py deliver。
