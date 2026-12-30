# 单卡与单机多卡训练

先按 [项目说明](../README.md) 准备引擎和 PyTorch，然后在根目录运行以下命令。生成队伍库需要先完成数十万局离线模拟，首次训练还会生成评测集。CPU 线程紧张时可降低 `SQUAD_THREADS`。

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m training.squads
GPUS=0 training/launch.sh --out runs/check --quick-eval --envs 16 --steps 16 --batch 128 --target 1
```

`--target` 按累计有效决策数计算，在批次结束时检查，设为 1 可完整跑完首批。首次编译 GPU 计算图也需要时间。`--quick-eval` 将每类留出集缩至两对阵容，适合验证流程。正式实验请另建输出目录，去掉该参数。

## 选择设备

| 场景 | 从根目录运行 | 分工 |
| --- | --- | --- |
| 单卡短跑 | `GPUS=1 training/launch.sh --out runs/check-gpu --quick-eval --envs 16 --steps 16 --batch 128 --target 1` | 一次更新并保存 |
| 单卡训练 | `CUDA_VISIBLE_DEVICES=0 GPUS=1 training/launch.sh --out runs/single` | 单进程采样和更新 |
| 双卡 | `CUDA_VISIBLE_DEVICES=0,1 GPUS=2 training/launch.sh --out runs/dual` | 每卡一个进程，跨卡平均梯度 |
| 四卡，每卡四个进程 | `GPUS=4 SEER_PER_CARD=4 training/launch.sh --out runs/shared` | 共 16 个进程，每卡第一个负责更新，同卡其他进程参与采样 |
| 四卡，采样与更新并行 | `GPUS=4 SEER_PER_CARD=5 SEER_PIPE=1 training/launch.sh --out runs/pipeline` | 每卡一个进程更新，其余进程同时采样下一批 |

- 单卡和多卡共享 [training/run.py](../training/run.py)、[PPO](../training/ppo.py) 与[选人训练](../training/draft.py)。[启动脚本](../training/launch.sh)按卡数和每卡进程数选择普通 Python 或单机 torchrun。加上 `DRY_RUN=1` 可检查将执行的命令。
- GPU 模式需要支持 BF16 的 CUDA 显卡、匹配的 PyTorch 和本机编译工具链。每卡一个进程时启动检查要求空闲显存大于 8 GiB，多进程时每次检查要求大于 4 GiB。检查值不保证能容纳全部对手和图缓存。显存不足先用每卡一个进程，再减小 `--envs` 和 `--batch`。
- [进程通信](../training/dist.py)使用 Gloo 汇总统计，NCCL 平均各卡学习进程的梯度。同卡多进程通过 CUDA IPC 共享样本与模型参数。仅支持同一台可信机器上的进程，不需要远程服务。多进程会启动本机分布式通信。
- `--envs` 是每进程并行局数，需为正偶数。`--steps` 是每批采样长度。`--batch` 是每张卡的更新批量，默认 4,096，四卡合计约 16,384。默认参数在 [config.json](../training/config.json)。
- 训练开始时的对手来自两种规则策略。随后引入当前策略和近期、历史版本。终局胜、平、负的奖励为 +1、0、−1。对手尚未公开的动作与配招可作为辅助训练标签，输入由 [memory.py](../training/memory.py) 统一屏蔽。

## 对手状态估计

[clues.py](../training/clues.py) 从公开技能、用药、行动顺序、伤害和体力变化中提取线索。模型用这些线索推算对手的剩余 PP、面板和特性。训练时可查看 `pp_err`、`body_err`、`trait_hit` 和 `kit_bce`，分别衡量 PP 误差、面板对数误差、特性命中率和配招预测损失。

已附上模拟得到的 [PP 变化统计](../training/data/pp_shift.json)。修改引擎的 PP 规则后，可以用 CUDA 运行 `python -m training.fit_pp 策略快照.pt 完整检查点.pt` 重新拟合。请先备份该 JSON，此命令会写回结果。输入分别使用训练生成的 `policy-*.pt` 和包含队伍库的 `latest.pt`。

新版还编码公开的出战支援、技能 PP 同步和总缺口。训练会从[配合阵容配置](../training/data/combos.json)抽样，变更只用于当前对局。旧版 NPZ 的新增输入列按零初始化，可在新版策略接口中加载。

## 保存和恢复

```bash
touch runs/single/STOP
# 等待训练退出，再使用同一份引擎、配置和运行目录
GPUS=1 training/launch.sh --out runs/single --resume
```

进度见 `status.json`。按批次保存的 `latest.pt` 包含优化器、模型、对手池、随机状态和进行中的环境。正常训练每 80 次更新保存一次，收到停止请求后在批次边界保存，默认磁盘剩余不足 30 GiB 时也会停止。可用 `SEER_SPARE_GB` 调整。不要同时向同一目录启动两个任务。

恢复前保持引擎动态库和网络结构不变。改变进程总数或并行环境数会舍弃未完成的对局。短跑目录续训时保持 `--quick-eval` 及原训练参数，并提高或取消 `--target`。只恢复自己创建并可信的目录，评测缓存使用 Python pickle。

## 训练期间调整

训练在批次边界读取参数更新。可用以下命令查看支持的键、修改当前熵权重和撤销修改。已应用的覆盖项存入检查点，可在 `hot-applied.json` 中核对。

```bash
python -m training.hot show runs/single
python -m training.hot set runs/single ppo.now.entropy=0.006
python -m training.hot reset runs/single ppo.now.entropy
```

启动时添加 `SEER_MANAGED=1` 可把引擎固定到本次运行目录。第一次存盘后，可在另一终端提交独立构建的新引擎目录。训练会在批次边界存盘，迁移脚本比较新旧模型对同一批局面的输出，通过后切换并续训。需要支持原子交换目录的 Linux 文件系统。旧运行目录保存在同级的 `.swap-` 归档中。

```bash
GPUS=1 SEER_MANAGED=1 training/launch.sh --out runs/managed
python -m training.hot engine runs/managed /path/to/updated/engine
```

## 导出与验证

阶段结束或入池时生成 `policy-*.pt`，使用策略的短期滑动平均。训练还滚动保存长期滑动平均 `live-*.pt`。把下面的路径换成实际产生的文件名。导出使用独立 NPZ，只接受与引擎和网络配置匹配的策略。

```bash
python -m training.policy export runs/single/policy-1000000.pt policy.npz
python -m training.policy eval policy.npz --pairs 4
```

引擎和模型数据准备好后，可分别运行这些测试。分组测试在回环接口上使用四个 CPU 进程，不覆盖物理多卡的 NCCL 和 CUDA IPC。

```bash
set -e
for test in ppo sort blind leak memory draft resume predictions squads dist; do
    python -m "training.tests.test_$test"
done
```
