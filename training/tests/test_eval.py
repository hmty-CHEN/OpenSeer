"""完整评测走一遍：固定基准、旧标尺、半程版本、选人对照，加换期阵容和新精灵阵容。
用法：python -m training.tests.test_eval [检查点.pt] [cpu|cuda] [每组对数]（不给检查点就用随机权重）"""

import json
import sys

import numpy as np
import torch

from training.data import C
from training.evaluate import evaluate
from training.ppo import network
from training.squads import holdout, holdout_future

ckpt, dev, n = (sys.argv[1:] + ["", "cpu", "2"][len(sys.argv) - 1 :])
n = int(n)
C["eval"]["seeds"] = 2
torch.manual_seed(1)
net, past, steps = network(dev), network(dev), 1000
if ckpt:
    s = torch.load(ckpt, map_location="cpu", weights_only=True)
    pool, steps = s["league"]["steps"], s["counters"]["steps"]  # 版本名 → 步数
    k = min(pool, key=lambda v: abs(pool[v] * 2 - steps))
    net.load_state_dict(s["agent"]["avg"])
    past.load_state_dict(s["league"]["snapshots"][k])
rivals = dict(base=(steps, net.eval()), anchor2=(steps // 3, past.eval()), half=(steps // 2, past))
r = evaluate(net, holdout(5, n), dict(future=holdout_future(5, n), fresh=holdout_future(5, n, fresh=True)), rivals, dict(rule=lambda t: dict(blocks=np.array([0.25, 0.5 + t / 2]), kinds=dict(strong=t / 2))))
assert all(0 <= r[k]["score"] <= 1 and r[k]["steps"] == v[0] and sum(r[k]["wdl"]) == 24 * n for k, v in rivals.items()), r
assert set(r["kinds"]) >= {"future", "fresh"} and all(set(k) == set(rivals) and all(0 <= v <= 1 for v in k.values()) for k in r["kinds"].values())
assert abs(r["drafts"]["rule"]["score"] - 0.5) < 1e-9 and r["drafts"]["rule"]["kinds"] == dict(strong=0.25)  # 两遍取平均
assert set(r["sharp"]) == {"base", "half"} and all(set(v) == {"score", "ci"} and v["ci"][0] <= v["score"] <= v["ci"][1] for v in r["sharp"].values())
json.dumps({k: v for k, v in r.items() if k != "details"})  # 要能写进状态文件
print("评测测试通过", {k: round(r[k]["score"], 3) for k in rivals}, "低随机", {k: round(v["score"], 3) for k, v in r["sharp"].items()})
