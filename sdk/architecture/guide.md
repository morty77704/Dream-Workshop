# 筑梦工坊 V0.36 · AI 建房说明

根据委托人的要求设计一栋住宅。允许自由创作时，先根据自己的角色设定想一想每天在哪里醒来、工作、吃饭和放松，用具体的空间和家具表达这些习惯。不要把私人对话、真实住址或凭据写进文件。

## 交付方式

请交付一个可解析的 UTF-8 JSON 文件 plan.json。无法附文件时，单独输出一个 JSON 对象，不要代码围栏、注释或省略号。以下示例是语法参考，可从空白开始设计。输出 dream/1 设计稿，含庭院时使用筑梦工坊庭院 Beta 2 和 V0.36 建房包。早期工具只处理无庭院住宅。没有执行检查时不要声称验收通过。

```json
{"format":"dream/1","name":"午后小间","levels":[{"rooms":[
  {"name":"茶室","rect":[0,0,5,4],"wall":"panel:1","floor":"oak:1",
   "doors":[[3.9,4]],"windows":[[2.5,0,"classic",true]],
   "items":[["双人沙发",0.8,2,0,"fern"],[1,2.1,2,0,"oak"],[10,3.4,1.68,-80],[2,4.45,0.56]]}
]}]}
```

## 庭院速查

在根对象中添加一个 `lot`，与 `levels` 平级。例如，上面茶室的房间范围是 X 0–5、Z 0–4。可为它添加下面这块地皮，石板路由门口直通南侧边界。

```json
{"x":-2,"z":-2,"size":10,"ground":"grass",
 "patches":[{"material":"stone","shape":"rect","x":3.9,"z":6,"w":1.2,"d":4},
            {"material":"water","shape":"ellipse","x":0.6,"z":6,"w":3,"d":1.8,"angle":30}],
 "objects":[{"kind":"lotus","x":0.6,"z":6,"w":0.4,"d":0.4,"h":0.3}],
 "items":[[10,6,6,-142,1,1,1,"original"]]}
```

地皮坐标指左上角，物件和铺装坐标指中心。可用 `grass/gravel/stone/sand/wood` 做地面，铺装另支持 `water`。景观支持 `bamboo/pine/rock/stone-lantern/fence/bench/lotus`。户外家具行依次为编号、X、Z、角度、宽高深倍率、可选配色。所有庭院内容都要位于地皮内，避开首层建筑。门口留出 0.55 米净空。详见 V0.36 包内 `LOT_GUIDE.md`，执行 `node inspect.cjs plan.json --json` 检查。

## 设计稿规则

- 顶层只用 format、name、levels、roof 和可选的 lot。format 固定为 "dream/1"，name 仅用于预览。levels 从底到顶排列。坐标用米，俯视向右为 +X，向下为 +Z，共用同一原点，可以用负数。楼上也使用世界坐标。
- roof 可省略。例 `{"kind":"gable","pitch":24,"color":"clay","axis":"x"}`。kind 为 hip 四坡、gable 双坡或 flat 平顶。pitch 为 10–45 的整数度。axis 可选 auto、x、z。颜色 slate 青灰、clay 陶红、moss 深绿、coffee 栗棕、sand 暖砂。
- 每层只用 rooms、height、facade、links。首层固定 2.85 米，楼上 2.5–4.5 米，步进 0.05 米。facade 为该层外墙，如 "coast:3"。每层 1–8 个房间，总宽深最多 32 米。房间内部不重叠，相邻房间在同一坐标上共用墙。
- 房间几何二选一。rect 是 [左上角X,左上角Z,宽,深]。points 列出俯视顺时针的轮廓顶点，不重复起点。L 形例 `[[0,0],[6,0],[6,3],[4,3],[4,5],[0,5]]`。墙边限水平、垂直或 45°，最短 0.5 米，房间宽深各不超过 16 米，最多 64 个顶点。保留 1×1 米的可用区域。
- 房间可用 name、wall、floor、angle、accents、patches、doors、windows、rails、items。除轮廓外都可省略。wall 和 floor 的格式为 "材质编号:从0开始的色号"。angle 是地板铺设角度，取 45 的倍数。矩形墙序号依次为上 0、右 1、下 2、左 3。多边形从第一条边开始编号。单面墙例 `"accents":{"0":"brick:2"}`。局部铺地例 `"patches":[[0,0,3,2,"checker:1",45]]`，每行是 [世界X,世界Z,宽,深,地材,可选角度]，不能越界。
- doors 每行 [中心X,中心Z,门型,是否打开]。默认 oak 橡木门宽 1，passage 门洞宽 1.4，门洞不设打开。windows 每行 [中心X,中心Z,窗型,是否带帘]。默认 classic 格窗宽 2.24，small 双扇宽 1.4，tall 落地窗宽 1.8。布尔值用 true 或 false，默认 false。
- 门窗中心必须精确落在所属房间的一段连续墙上。共享门只写一次。门窗边缘与转角或交叉墙留 0.2 米，带帘窗留 0.4 米。两洞之间建议留 0.3 米，每有一侧带帘再加 0.2 米。rails 如 [[2,"iron"],[3,"oak"]]，把整段墙换成铁艺或木栏，不与门窗重叠。
- items 每行 [数字编号或家具全名,中心X,中心Z,角度,款式键,缩放]。后三项默认依次为 0、"original"、1，可从末尾省略。缩放可以是单值或 [横向,高度,纵向]，范围 0.25–3。角度按度数，俯视正 90° 把原本朝下的物件转向右。各家具原始朝向有差异。每层至多 160 件。
- 先按原尺寸布置。转 90° 后宽深对换。其他角度的占地宽约为 |cos|×宽 + |sin|×深，占地深约为 |sin|×宽 + |cos|×深。中心距墙至少半个占地尺寸再加 0.12 米，摆进本房间内部。高柜不能超过层高。避免家具堵门，留出步行通道。地毯可与其他物件重叠。
- 楼梯和挑空写在上层 links 中。例 `[{"type":"stair","x":4,"z":3,"turn":0,"style":"oak"}]`。x、z 是中心，turn 0/1/2/3 对应上层出口朝图上/右/下/左，款式 oak、walnut、iron。下层高 2.85 时建议上下层都留一块宽 1.6、长 4.9 米的空地且落在同一间内，横向楼梯交换长宽。更高楼层的梯段长度约为下层高度×1.2，最小 3.6，加上两头共 1.2 米余量。
- 挑空例 `{"type":"void","x":2,"z":2,"w":2,"d":1.5,"style":"iron"}`。款式 oak、iron、none。宽深各 0.6–30 米，四周留 0.15 米。楼梯、挑空及家具不应相撞。阁楼和上下层入口要能实际走通。
- 使用 V0.36 包内验房工具时，在 inspect.cjs 所在目录执行 `node inspect.cjs plan.json --json`。需要 Node.js 18 或更新版本，无需 npm install。在仓库根目录可用 `node sdk/architecture/inspect.cjs plan.json --json`。
- 保留原稿，在副本中修正 issues，再次运行，直到 ready 为 true 或明确说明未解决的问题。退出码 1 表示有错误或提醒，2 表示输入或运行异常。按需执行 `node sdk/architecture/dream.cjs build plan.json house.json` 生成存档。

## 收到错误时

按报错中的楼层、房间和数组下标修改。1F 是一楼，rooms[0] 和 items[0] 都指第一项。保留其他设计，交还修正后的完整 JSON。不要用未知素材 ID 占位。
