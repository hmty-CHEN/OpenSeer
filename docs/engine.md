# 模拟器与规则范围

版本 1.3.34 使用 264 只手写规则精灵和 1,689 只扩展精灵。扩展部分通过 [soul_ir.py](../tools/soul_ir.py) 和 [fx_ir.cpp](../engine/src/fx_ir.cpp) 从文字中提取条件与动作。解析不完整、节点先后和特殊例外都可能造成偏差。手写部分也不能保证与每个游戏版本一致。

自 1.3.16 起补齐了龙神哈莫、梦魇塔奇拉顿和恶鬼·图伽的专属规则，修正了连击与变威力、阵亡后锁切换、强化清除的生效时点及体力上限的跨换人保留。1.3.23 增加单方观测重建，并补齐己方魂印计数。1.3.24 修正了能力等级复制、铃熙的护盾护罩、威力为零的攻击技能镶嵌威力宝石时的伤害，以及西曼德妮的凝滞触发。精灵和技能下标、观测与动作维度沿用 1.3.16。[短推演接口](decision.md#短推演)

1.3.25 至 1.3.34 补齐了护盾护罩的同源刷新与异源叠加，修正了异常和 PP 效果的回合时点、斯布林蒂链接的扣级目标和魂帝·天循道阵亡当击的反制。配装 `adv` 新增卸下魂印的标志，可与觉醒标志同时使用。[配装字段](decision.md#阵容与状态)

## 最小对局

完成 [本地构建](../README.md) 后在项目根目录运行。脚本同时推进 32 局，每个动作都从当前合法掩码中抽取。

```bash
PYTHONPATH=engine/python python - <<'PY'
import numpy as np
from seer_env import BatchEnv, random_teams

rng = np.random.default_rng(42)
env = BatchEnv(32, threads=2, teams=random_teams(128, seed=7))
obs = env.reset(42)
finished = 0
for _ in range(100):
    obs, reward, done, info = env.step(env.random_actions(rng))
    finished += int(done.sum())
assert env.check() == (0, 0) and env.illegal == 0
print("完成局数", finished)
PY
```

`step` 接受形状为 `[并行局数, 2]` 的动作。技能是 0～4，换人为 5～10，11 表示不出手，12～14 为特殊药剂，15 为撤退，16～17 为普通药剂。可用性以 `obs["mask"]` 为准。默认自动重开，结束局的胜负在 `info[:, 0]`，0 和 1 表示胜方，2 是平局。观测为复用的 NumPy 视图，需要保留的数组应立即复制。

| 要查的内容 | 文件 |
| --- | --- |
| 先手、伤害、异常、死亡判定 | [core.cpp](../engine/src/core.cpp) |
| 动作、观测维度和返回值 | [batch.py](../engine/python/seer_env/batch.py) 与 [capi.cpp](../engine/src/capi.cpp) |
| 组队合法性与整场流程 | [rules.py](../engine/python/seer_env/rules.py) 与 [match.py](../engine/python/seer_env/match.py) |
| 规则来源与适用日期 | [来源与致谢](../SOURCES.md) 与 [逐篇引用索引](references.md) |

仅修改 C++ 后可运行 `engine/build.sh`。默认最多同时编译四个文件，用 `JOBS` 调整。改变外部输入后运行 `tools/prepare.sh` 并重新生成队伍库。使用 `engine/check.sh` 运行场景测试和三组随机状态检查。需要检查内存错误时可选 `engine/check.sh asan`。
