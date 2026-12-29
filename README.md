# OpenSeer · 神流实验分支

> **维护说明**　本仓库为一次性发布，预计不会持续适配后续游戏更新。模拟结果以本仓库收录的规则和数据版本为准。

[神流机制与训练设置](docs/shenliu.md) · [训练指南](docs/training.md) · [来源与致谢](SOURCES.md) · [返回主分支](https://github.com/hmty-CHEN/OpenSeer/tree/main)

本分支按 2026 年 12 月官方前瞻推演神流的五个技能、魂印、三种神代元素和仪式。具体规则可能与正式服不同。默认有一半训练对局指定神流出战。本分支只发布实现和测试，主分支的权重不适用于此处新增的精灵、技能和系别表。

OpenSeer 提供赛尔号 6v6 对战模拟器、禁选与对战策略模型，以及自博弈训练代码。选人网络从双方各 12 只精灵的名单开始，完成禁用、首发和出阵排序。对战网络根据当前可见信息和之前的回合选择技能、换人或用药。

| 组件 | 内容 |
| --- | --- |
| [引擎 1.3.16](docs/engine.md) | C++20 内核、NumPy 批量环境、规则测试和两个最小训练示例 |
| [单局策略查询](docs/decision.md) | 通过 Python 或逐行 JSON 输入精灵名称或编号、动作和回合结果，获取中文建议与动作概率 |
| [训练代码](docs/training.md) | PyTorch、PPO、历史对手池和断点续训，支持 CPU 小规模验证、单卡和单机多卡 |
| [神流](docs/shenliu.md) | 前瞻规则、技能效果、出战概率与专项测试 |
| [数据说明](ASSET_AUDIT.md) | 固定数据版本、竞技限制表、离线数据包和许可范围 |
| [来源与致谢](SOURCES.md) | 官方数据、新萌小山东等作者的专栏、社区判定表和[逐篇索引](docs/references.md) |

## 第一次运行

使用 Linux x86-64、Python 3.12、Git、Bash 和支持 C++20 的 g++。已有源码时，跳过前两行，从仓库根目录执行。已有同一分支和版本的离线数据包时，按[数据说明](ASSET_AUDIT.md)还原并编译，跳过下载步骤。

```bash
git clone --branch shenliu https://github.com/hmty-CHEN/OpenSeer.git OpenSeer-shenliu
cd OpenSeer-shenliu
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==1.26.4
tools/prepare.sh --fetch
python engine/examples/linear_pg.py --iters 5
```

`tools/prepare.sh --fetch` 补齐缺少的上游数据，生成静态表并编译引擎。若 `refs/` 中已有对应版本，运行 `tools/prepare.sh` 即可。线性策略示例只依赖 NumPy，完整引擎自检用 `engine/check.sh`。

## 验证神流

在项目根目录运行 `python engine/tests/run.py shenliu`，可单独验证神流的技能和魂印。训练前先按 [PyTorch 安装说明](https://pytorch.org/get-started/locally/)安装对应版本，再运行 `python -m pip install -r requirements.txt`。

## 从头训练

先运行一次 `python -m training.squads` 生成 4,096 组背包。之后按设备选择下列一条命令。训练默认持续运行，执行 `touch runs/single/STOP` 可让单卡示例在批次边界保存退出。其他示例请使用对应输出目录。

```bash
GPUS=1 training/launch.sh --out runs/single
GPUS=4 training/launch.sh --out runs/multi
GPUS=4 SEER_PER_CARD=4 training/launch.sh --out runs/shared
```

[训练指南](docs/training.md)包含短跑验证、显存要求、各进程职责、保存与恢复方法。

## 许可与致谢

原创代码和配套策略参数采用 Apache 许可证 2.0 版（[中文参考译文](docs/license-zh.md) · [正式原文](LICENSE)）。感谢 [DeepSeer](https://github.com/twangrbag/DeepSeer)、[SeerAPI](https://github.com/SeerAPI) 和 [seer-pvp-ai](https://github.com/Yozakur4/seer-pvp-ai) 的公开资料。项目独立维护，游戏及第三方资料的权利归各自权利人。详见 [NOTICE](NOTICE)。
