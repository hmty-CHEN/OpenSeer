# OpenSeer

## 永久停更与模型使用声明

> [!IMPORTANT]
> **自 2026 年 12 月 31 日起，OpenSeer 仓库永久停止更新。**
>
> **本仓库发布的所有模型，以及下游开发者基于本项目的代码、模拟器或模型权重训练、微调或开发的模型，均不得用于游戏实时辅助。** 实时辅助包括在实际对局中提供禁选、出招等实时建议，以及自动操作游戏客户端。请将模型用于离线模拟、研究和赛后复盘。

赛尔号官方已明确禁止在巅峰实时竞技中使用第三方 AI 工具进行实时决策辅助或自动化操作。[赛尔号官方公告](https://www.bilibili.com/opus/1287965867784536068)

> 模拟结果以对应发布版本收录的规则和数据为准。

[下载模型权重](https://github.com/hmty-CHEN/OpenSeer/releases/download/v1.1.0/OpenSeer-EMA-8515516136.npz) · [版本与校验值](https://github.com/hmty-CHEN/OpenSeer/releases/tag/v1.1.0) · [训练指南](docs/training.md) · [来源与致谢](SOURCES.md)

OpenSeer 提供赛尔号 6v6 对战模拟器、禁选与对战策略模型，以及自博弈训练代码。选人网络从双方各 12 只精灵的名单开始，完成禁用、首发和出阵排序。对战网络根据当前可见信息和之前的回合选择技能、换人或用药。

| 组件 | 内容 |
| --- | --- |
| [引擎 1.3.34](docs/engine.md) | C++20 内核、NumPy 批量环境、规则测试和两个最小训练示例 |
| [单局策略查询](docs/decision.md) | 通过 Python 或逐行 JSON 输入精灵名称或编号、动作和回合结果，获取中文建议与动作概率 |
| [训练代码](docs/training.md) | PyTorch、PPO、历史对手池和断点续训，支持 CPU 小规模验证、单卡和单机多卡 |
| [模型卡](MODEL_CARD.md) | 选人和对战网络共 1,362 万个导出参数，FP32，权重与源码分开发行 |
| [数据说明](ASSET_AUDIT.md) | 固定数据版本、竞技限制表、离线数据包和许可范围 |
| [来源与致谢](SOURCES.md) | 官方数据、新萌小山东等作者的专栏、社区判定表和[逐篇索引](docs/references.md) |

[神流实验分支](https://github.com/hmty-CHEN/OpenSeer/tree/shenliu)单独收录根据官方前瞻推演的神流机制和专项训练代码。主分支及其配套权重不包含神流。

## 第一次运行

使用 Linux x86-64、Python 3.12、Git、Bash 和支持 C++20 的 g++。已有源码时，跳过前两行，从仓库根目录执行。已有同一分支和版本的离线数据包时，按[数据说明](ASSET_AUDIT.md)还原并编译，跳过下载步骤。

```bash
git clone https://github.com/hmty-CHEN/OpenSeer.git
cd OpenSeer
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==1.26.4
tools/prepare.sh --fetch
python engine/examples/linear_pg.py --iters 5
```

`tools/prepare.sh --fetch` 补齐缺少的上游数据，生成静态表并编译引擎。若 `refs/` 中已有对应版本，运行 `tools/prepare.sh` 即可。线性策略示例只依赖 NumPy，完整引擎自检用 `engine/check.sh`。

## 使用模型

先按 [PyTorch 安装说明](https://pytorch.org/get-started/locally/)选好对应 CPU 或 CUDA 的版本，把[配套权重](https://github.com/hmty-CHEN/OpenSeer/releases/download/v1.1.0/OpenSeer-EMA-8515516136.npz)放在项目根目录。以下命令运行配对评测。

```bash
python -m pip install -r requirements.txt
python -m training.policy eval OpenSeer-EMA-8515516136.npz --pairs 16
```

单局查询运行 `python -m training.decision OpenSeer-EMA-8515516136.npz`，每行输入一个 JSON 对象。加上 `--rollout` 可对候选动作做短推演。查询和评测均无需生成训练队伍库。[请求示例与参数](docs/decision.md)

把已有精灵整理成 JSON 名单，即可在本地筛选 12 只竞技背包。支持必带、不带、对手名单和当前背包对比。[阵容筛选与 Agent 提示词](docs/lineup.md)

v1.1.0 发布由 10 份检查点组成的 EMA 权重，最新检查点为 8,515,516,136 步。配套引擎为 1.3.34。[选取方法与校验值](MODEL_CARD.md)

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
