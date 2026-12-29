# 来源与致谢

感谢长期记录赛尔号对战细节的作者、维护资料表的玩家，以及整理配置的开发者。文档区分官方资料、社区对机制的解释和本项目的实现选择。引用只说明依据，不代表原作者认可本项目或为模拟结果背书。

[逐篇引用索引](docs/references.md)按署名和日期列出 335 条公开资料记录，其中包含同一作品的不同发布形式。可搜索源码中的 `cv`、`opus` 或 `rpid` 编号。索引为 82 条能对应到原帖的作者答疑提供了定位链接，不转载问答正文。

## 游戏配置与官方修订

| 来源 | 版本与用途 |
| --- | --- |
| [淘米《赛尔号》](https://seer.61.com/) | 游戏名称、角色、技能、魂印、属性关系、配装和赛制数据归相应权利人。依据 2026-12-25 配置快照，Unity 包版本 `20261225161810`，并用 HTML5 数据补充核对。 |
| [赛尔号官方账号](https://space.bilibili.com/1310714247) | 每周《版本更新指引》用于按日期核对技能修正，例如 [12 月 4 日](https://www.bilibili.com/opus/1277912831159697447)和 [12 月 25 日](https://www.bilibili.com/read/cv54556283/)。对应 [修复回归测试](engine/tests/test_official.py)。 |
| [SeerAPI/config-sources](https://github.com/SeerAPI/config-sources) 与 [patch-sources](https://github.com/SeerAPI/patch-sources) | 官方配置的社区镜像和修订资料，提供本地建库输入。对应 [数据库构建](tools/build_db.py) 和 [装备与赛制整理](tools/gen_meta.py)。 |
| [SeerAPI/seerapi · Solaris](https://github.com/SeerAPI/seerapi/tree/793003e3cb83c9a8a1d1e1d1d153dccd56f28228/packages/solaris) | 参考效果参数切片和模板文本代入规则。感谢 SeerAPI 维护者整理各端字段与补丁。 |

外部输入的精确提交、目录和分发范围见[数据说明](ASSET_AUDIT.md)。如较新的官方修复明确改变旧规则，本项目优先参考修复后的行为。

[竞技限制表](data/meta/pvp_pools.json)取自上述配置镜像的 [Unity 竞技名单](https://github.com/SeerAPI/config-sources/blob/c7a4b0b74afe69c342004e6db39cda0afedd3b2a/unity/pvpBan.json)。感谢 SeerAPI 维护者保存可核对的版本。

## 神流前瞻

感谢赛尔号官方公开的神流前瞻资料。[《版本更新指引——2026.12.25》](https://www.bilibili.com/read/cv54556283/)的下周预告提到神流即将登场。种族值、技能、魂印和元素机制依据同月的神流官方前瞻长图整理。长图的独立发布链接尚未核实，未转载原图。预告仅用于确认登场背景。模拟编号、系别克制推算和有歧义的结算顺序均为本项目的实验设定，详见[神流机制说明](docs/shenliu.md)。

## 机制解析、流程表和养成

特别感谢 **[新萌小山东](https://space.bilibili.com/375750254)** 的专栏、图文动态与公开答疑。其针对结算先后、异常、免死、魂印和具体精灵的研究，是本项目拆分规则和设计回归测试的主要依据之一。索引收录了该作者的 267 条资料记录。建议从以下几篇读起。

| 资料 | 用于核对 |
| --- | --- |
| [《赛学必修 1 — 基础知识》](https://www.bilibili.com/read/cv34339526/) 和 [《赛学必修 2 — 时点》](https://www.bilibili.com/read/cv34338437/) | [回合主循环](engine/src/core.cpp)和常规时点 |
| [《赛学必修 7 — 辨别挑战方》](https://www.bilibili.com/read/cv24514750/) 和 [《官方名词解释 — 1》](https://www.bilibili.com/opus/1156292190671994916) | 房主、挑战方和同时点的先后 |
| [《机制解析 — 死或生》](https://www.bilibili.com/opus/866772495396503575) | 体力归零与死亡判定的时间差，见[胜天套装测试](engine/tests/test_check_gear.py) |
| [《机制解析 — 粉转真（修复后）》](https://www.bilibili.com/read/cv53904653/) | 固定与百分比伤害转为真实伤害的边界，见[伤害处理](engine/src/seer.h) |

感谢下列资料的整理者、复测者和维护者。

- 云猫猫等维护的[《赛尔号回合流程表》](https://docs.qq.com/sheet/DQk5WYlZ4cFBud2JB?tab=vnc1jv)，参考 2026-11-24 版本，用于梳理操作、命中、伤害及后回合的节点顺序。感谢原表前言列出的早期探索者和贡献者。
- 新萌小山东的[《判定流程表》](https://docs.qq.com/sheet/DTmpma0FZWXhGUE9H?tab=BB08J2)，参考 2025-09-22 版本，用于交叉核对免断、必先与必中。感谢晶蓝研究室 lsy 提供原表注明的图示资料。
- [《赛尔号伤害流程先后顺序表》](https://docs.qq.com/sheet/DZEJIQ0NPcUlhaWxE?tab=BB08J2)，2024-03-03 旧版，仅作历史顺序参考，原表主编署名尚未核实。
- [烟花噫冷丶](https://space.bilibili.com/498524059)的《配置记录》[第 64 期](https://www.bilibili.com/read/cv44543802/)、[65 期](https://www.bilibili.com/read/cv46605764/)、[66 期](https://www.bilibili.com/read/cv51065745/)、[67 期](https://www.bilibili.com/read/cv53727096/)和[68 期](https://www.bilibili.com/read/cv54177347/)，用于理解学习力、性格、刻印、抗性与宝石的常见组合。
- [赛尔号 BWIKI](https://wiki.biligame.com/seer/) 的编辑者，特别是[对战机制](https://wiki.biligame.com/seer/对战机制)、[巅峰圣战](https://wiki.biligame.com/seer/巅峰圣战?oldid=393112)和[培养机制](https://wiki.biligame.com/seer/培养机制?oldid=393113)的维护者。分别用于核对状态、组队限制与面板公式。
- 感谢长夜之主-艾希丝、摸鱼的异域华尔兹、摸鱼的橙汁、绒化你的心、云端少女莫妮卡、流风天啸、果酱kilro、我要飞的更高111、李很过等作者对伤害、特性、能力等级与先手判定的整理。[逐篇索引](docs/references.md)列出了对应作品。
- [摸鱼的橙汁《赛尔号技能石全面解析，你想知道的内容都在这里！》](https://www.bilibili.com/opus/367907821998507878)用于核对技能石安装与隐藏效果。
- 另参考[赛尔号计算器](https://seer-calculator.onrender.com/)、[面板取整示例](https://www.taptap.cn/moment/152213006107807564)及[套装百分比资料](https://phb.dianxiaowei.com/gamenews/dxw_36597.html)。最后一项仅据摘要作线索。

## 公开项目与方法

- [Yozakur4/seer-pvp-ai](https://github.com/Yozakur4/seer-pvp-ai) 的巅峰榜单用于[计算抽样热度](tools/build_priority.py)。这里的上场率和禁用率来自统计快照，不能代表全部玩家。
- [deepdiver-997/simulation-battle-system](https://github.com/deepdiver-997/simulation-battle-system/tree/78049265b49cda9c0df2e118c035fb1fbd2f0e2b) 与 [waterfast/seer-battle](https://github.com/waterfast/seer-battle/tree/9c99732e2001bf04e14629f89d02bdbd8e9bbb3b) 为时点、事件处理和模拟器结构提供了调研参考。
- [twangrbag/DeepSeer](https://github.com/twangrbag/DeepSeer) 的模型说明、数据范围和许可声明为本项目的发布文档提供了参考。
- 强化学习方法参考 Schulman 等的 [《近端策略优化算法》](https://arxiv.org/abs/1707.06347)，注意力结构参考 Vaswani 等的 [《注意力机制就是你所需要的一切》](https://arxiv.org/abs/1706.03762)。感谢 [PyTorch](https://pytorch.org/) 与 [NumPy](https://numpy.org/) 社区。

## 尚待核实的署名

[基础篇一](https://www.bilibili.com/read/cv12647887/)与[基础篇二](https://www.bilibili.com/read/cv12753609/)用于核对性格与技能石。保留原始链接，作者署名待核实。

2026 年 12 月的 222 只精灵社区强度榜用于补充收录范围和冷门精灵的采样热度估计。原始发布地址和制作者尚未核实，故不附原图，不以榜单作为评测依据。若需修正署名、来源或授权范围，请提供公开出处和相关文件名。
