# 数据准备与离线数据包

[v1.1.0 发行页](https://github.com/hmty-CHEN/OpenSeer/releases/tag/v1.1.0)提供源码、NPZ 推理权重和校验文件。源码与权重分开下载。离线数据包是本地构建后可复用的静态表集合，发行页没有单独提供下载。

| 已有材料 | 在项目根目录执行 |
| --- | --- |
| 只有源码 | `tools/prepare.sh --fetch` 下载固定版本的外部数据并构建 |
| 源码和三个指定版本的 Git 工作树 | `tools/prepare.sh` 在本地生成数据并编译 |
| 源码和同一版本的离线数据包 | 按下文还原文件，运行 `engine/build.sh` |

## 离线复用

在已经完成构建的目录中，用以下命令保存静态表和竞技限制表。包内没有模型权重、Python 依赖、训练队伍库或机器相关的动态库。

```bash
tar -czf OpenSeer-data.tar.gz engine/gen/data.inc engine/gen/ir.inc engine/gen/roster.json engine/gen/gear.json engine/gen/ir.json data/meta/pvp_pools.json
sha256sum OpenSeer-data.tar.gz > OpenSeer-data.tar.gz.sha256
```

在另一份**同分支、同版本**的干净源码目录中放入这两个文件。准备好编译器和 Python 依赖后执行以下命令。静态表中的编号顺序会影响模型输入，不能仅凭数组尺寸判断兼容性。

```bash
sha256sum -c OpenSeer-data.tar.gz.sha256
tar -xzf OpenSeer-data.tar.gz
engine/build.sh
PYTHONPATH=engine/python python - <<'PY'
from seer_env import POOLS, schema
assert {k: (q, len(ids)) for k, (q, ids) in POOLS.items()} == {1: (2, 12), 2: (3, 25), 3: (0, 3)}
print("引擎版本", schema()["version"], "数据签名", schema()["sign"])
PY
```

`data.inc` 与 `ir.inc` 用于编译。`roster.json`、`gear.json` 和 `ir.json` 分别提供名单与技能、装备和效果特征。完成还原后可运行[模拟器示例](docs/engine.md)。[单局策略查询](docs/decision.md)另需对应的 NPZ 权重。

## 竞技限制表

源码附带 [pvp_pools.json](data/meta/pvp_pools.json)。[生成脚本](tools/gen_meta.py)从[官方配置的社区镜像](https://github.com/SeerAPI/config-sources/blob/c7a4b0b74afe69c342004e6db39cda0afedd3b2a/unity/pvpBan.json)提取池类型、数量上限和精灵编号。完整构建会从同一来源重新生成这张表。竞技模式按下表检查名单，狂野模式不使用这些限制。

| 类型 | 池内精灵数 | 每份名单上限 |
| --- | ---: | ---: |
| 1 · 限制池 | 12 | 2 |
| 2 · 准限制池 | 25 | 3 |
| 3 · 禁止池 | 3 | 0 |

## 外部数据版本

准备脚本在 `refs/` 下按下表查找三个 Git 工作树。外部数据适用各自来源的许可和使用条款，项目的 Apache 许可证不覆盖这些资料。具体引用与致谢见[来源与致谢](SOURCES.md)。

| 本地目录与上游 | 固定提交 | 用途 |
| --- | --- | --- |
| [SeerAPI__config-sources](https://github.com/SeerAPI/config-sources/tree/c7a4b0b74afe69c342004e6db39cda0afedd3b2a) | `c7a4b0b` | Unity 和 HTML5 配置、技能石、装备、竞技限制 |
| [SeerAPI__patch-sources](https://github.com/SeerAPI/patch-sources/tree/c6477623288e3fb7a310a0cc8fe4b83f2f913f31) | `c647762` | 效果描述和参数修订，遵循上游 MIT 许可 |
| [Yozakur4__seer-pvp-ai](https://github.com/Yozakur4/seer-pvp-ai/tree/a1a55f81da8cfe057d17ce876b12851ef59fd92f) | `a1a55f8` | 仅读取巅峰榜单下的全段位双榜合并 CSV |

`tools/prepare.sh --fetch` 仅在目录缺失时下载，不覆盖已有工作树。遇到版本不符或已跟踪的改动会停止。准备过程只解析上述数据文件，不运行上游程序。已有本地副本时，目录中需要保留 Git 元数据，以便核对提交版本。

## 随源码保留的数值

- `training/data/cores.json` 只含模拟资格赛筛选出的 342 个六人组合，每行六个精灵编号，用于初始阵容采样。
- `tier.json` 是依据社区强度榜整理的索引和新增精灵集合，用来估计抽样热度。没有用榜单名次直接定义胜负。
- `fx_sort.json` 和 `hidden_counters.json` 是训练代码使用的特征类别和屏蔽规则。
- `pp_shift.json` 保存模拟自博弈中按技能和魂印编号汇总的 PP 变化估计，不含单局记录。
- `combos.json` 保存训练用阵容模板的精灵编号、技能编号、配装标志与抽样权重。
- 注释里的 cv、opus、rpid 等数字指向公开机制资料。文中引用的游戏名称、术语及资料均归各自权利人所有。

## 本地生成的其他文件

完整构建还会生成 `data/seer.db` 等中间数据和 `engine/build/` 下的编译产物。训练队伍库保存在 `training/data/squads-v6.pt`，训练示例将运行结果保存在 `runs/` 下的子目录中。这些文件均不随源码分发。
