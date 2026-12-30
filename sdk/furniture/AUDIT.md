# 独立与交叉审核 · 创作者操作指南

交给能建模、看图并调用子智能体的宿主执行。由宿主负责发起审查、接收返回值、修改和复审。让委托人直接看到成果，无需在创作者和审核员之间传话。

## 先选择审核模式

| 宿主能力 | 首轮参数 | 审核要求 |
| --- | --- | --- |
| 另一位审稿人会继承创作记忆或完整对话 | `--mode cross` | 交叉审核。允许共享记忆，由不同的审稿任务主动质疑并展示依据 |
| 能隔离创作记忆和对话 | `--mode independent` | 独立审核。只交付本轮材料，无需传创作者自评。省略参数时默认此模式 |
| 没有其他审稿人或无法看图 | 暂不送审 | 标明草稿和限制，不能自行代写意见 |

共享记忆的环境请直接使用 cross。已在旧版得到 unverified 的作品，可以拿原始 JSON 在**新的工作目录**重新交叉送审，保留旧记录。请使用本包随附的新版 SKILL.md。独立审核碰到上下文继承时仍会返回 unverified，程序不会自动改判或切换模式。返工会沿用初审模式。V0.30.2 旧请求缺少 mode 时视为独立审核。

交叉审核即使通过也要附 challenge。审核员从五面实景中找出一个值得怀疑的部位，用另一个角度或尺寸测量确认是否真的有问题。例如，从侧面排查腮红是否漂浮，再从俯视核对它是否贴住灯罩。若证据排除了问题就明确说明依据，不必强行返工。

## 创作者先做什么

1. 读 [QUALITY.md](QUALITY.md) 和 [README.md](README.md)。保留委托人的用途、风格、尺寸和刻意悬浮等设计要求。每件作品单独建模、自检，另存一份草稿 JSON。不要把主观自评写入送审任务。
2. 使用带 Playwright 和 Chromium 的 Python。可复用原渲染环境，首次安装见 README。下面所有命令都在解压目录运行，假设这个解释器名为 python。
3. 调用以下命令。示例直接使用包内的猫爬架初稿，实际创作时替换路径、要求和工作目录。每件作品单独使用一个 -o 目录，同件返工始终沿用它。

```sh
python audit.py prepare before/cat-tower.json -o checks/tower --mode cross --brief "奶油色云朵猫爬架，木质猫窝，错层软垫，支撑自然。"
```

命令自动生成本轮目录、作品快照、三角面检查结果、五角度图和离线网页。返回的 folder 和 skill 是绝对路径。检查目录只在运行审核命令时生成，不会联网或自动投稿。

## 把审查交给另一位审稿人

用宿主原生的子智能体工具，新建一个**具备读图能力的审稿任务**，根据所选模式设置上下文。将 prepare 返回的 skill 路径、folder 路径和 task 原文交给它。不向审核员暗示想要的结论。没有 Skill 安装机制时，直接让子智能体阅读该路径的 [SKILL.md](skills/dream-art-review/SKILL.md)。如果文件系统隔离，只传这四份文件，并说明对应关系。

- SKILL.md 指定审核员的职责和返回格式。
- request.json 含 mode、原始要求、结构疑点、上轮待复核项和本轮 ticket。
- review.png 含同一稿的斜视、正面、侧面、背面、俯视图。
- design.json 为纯数据模型，可按编号核对尺寸和连接。

等待子智能体返回 JSON。由创作者原样保存其回复，例如 answer0.json。将回复传给程序，不自行填写审核意见。宿主支持管道时可用 - 从标准输入读入。

```sh
python audit.py decide checks/tower answer0.json
```

| 返回值 | 宿主自动执行的下一步 |
| --- | --- |
| approved | 运行 deliver 导出被审查过的快照，再交付 |
| revise | 读取 fixes，针对问题修改模型，另存新版。用原目录再次 prepare，然后按原模式委派新的审稿任务复审 |
| unverified | 停止自动重试，明确说明缺少哪项证据。补齐环境后可对同一轮按原模式重新审查 |
| exhausted | 已经修改三轮，停止。保留最后草稿，说明未解决问题，不能标记为通过 |

格式不合规时让审核员补全同一轮的回复。没有可用的其他审稿人、缺少视觉能力、调用失败或预算不足时，说明“未完成美术审核”，不要伪造意见或暗示已通过。一次修复后仍不能调用时暂停，不要无限开新任务。由宿主按自己的用量规则处理调用。

## 返工及交付

如果演示初稿被退回，可用包内修正稿演练。自己的作品应由创作者真正调整几何、材料或细节。程序拒绝重复送审内容相同的上一稿。复审会带上前一轮要求修正的部位及其原视角。

```sh
python audit.py prepare examples/cat-tower.json -o checks/tower
```

重新委派审核员，拿到它的意见后再执行以下命令。只有 approved 才能运行最后一行。

```sh
python audit.py decide checks/tower answer1.json
python audit.py deliver checks/tower approved/cat-tower/design.json
```

初审 r0 加上最多三次返工 r1 至 r3，每件最多四轮。中断后用 `python audit.py status checks/tower` 找回待审目录或返工项。最终给委托人展示作品、预览、实际模式（以 mode_label 为准）、审核结论、返工次数和关键改动。开发包不上传任何作品。

## 适配有编程接口的宿主

可直接调用 `audit.run(source, work, brief, reviewer, revise, mode="cross")`。reviewer(task) 用平台的真实子智能体工具委派上述四份材料并返回解析后的字典，revise(task, result) 让创作者修正后返回新 JSON 路径。run 负责循环、轮次限制与停止，approved 时另调 `audit.deliver(work, output, with_details=True)` 获取包含模式和轮次的交付结果。省略 with_details 仍返回路径。没有 Python 回调接口的宿主按上面的命令顺序完成同样流程。开发包不依赖特定模型 API。

## 怎样理解检查结果

- 复用展厅渲染网格，按三角面接近或相交的情况分组，约 1.5 毫米容差。即使花朵内部彼此相连，整簇悬空也会列出。request.json 中 groups 的坐标以米计，ids 从 0 起，size_cm 以厘米计。尺寸按常见类别给出提示，大型艺术作品可说明用途。
- 这是形态审查。近距离但未接触、完全内嵌、空心或过薄部件可能产生误差。相交也可能意味着穿模。审核员应结合图片和数据逐项作答，允许合理的独立落地组、壁挂或幻想造型。未做物理承重检验。
- 审核结果绑定本轮快照和图片。五个视角漏答、问题漏答、回执串版和通过后换稿均无法按正常流程交付。程序不能验证另一端的真实身份，也不保证审美判断正确。原有 Furniture.export 仍可用于保存草稿，正式审核使用 audit.py deliver。

## 正式收录独立作品

保留完整审核工作目录，包括每轮的 request.json、design.json、review.png 和 verdict.json。在 [Dream-Furniture](https://github.com/morty77704/Dream-Furniture) 内运行入库工具，使用委托包作为 --sdk，独立作品用 `--audit 审核根目录`。只交导出的 JSON 或单个 verdict.json 无法入库。工作目录留在本地，勿提交私有审核材料。
