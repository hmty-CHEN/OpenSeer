"""训练目标的几处约定：双方估值平均后互为镜像、每个样本都被学到且几乎不重复、防零项只推合法动作、学习率上限按步数降。"""

import numpy as np
import torch

from training import ppo
from training.data import C, P
from training.league import League

torch.manual_seed(0)
raw = torch.randn(5, 8, 3)
prob = ((raw + raw.unflatten(1, (-1, 2)).flip(2, 3).flatten(1, 2)) / 2).softmax(-1)
assert torch.allclose(prob[:, ::2], prob[:, 1::2].flip(-1)) and torch.allclose(ppo.expected(prob[:, 0]), -ppo.expected(prob[:, 1]))

agent = ppo.Learner("cpu", 8192)
for n in (91976, 90120, 8192 * 11 + 1, 2049, 700):
    blocks = agent.batches(torch.randperm(n), agent.micro)
    k = max(1, round(n / agent.batch))
    parts = np.array_split(np.arange(len(blocks)), min(k, len(blocks)))
    used = torch.cat([blocks[j] for part in parts for j in part])
    assert len(used.unique()) == n and len(used) - n < agent.micro and all(1 <= len(q) <= 6 for q in parts), n

logit = torch.tensor([[3.0, -9.0, 0.0, -1e9]], requires_grad=True)
ok = torch.tensor([[True, True, True, False]])
lp = logit.log_softmax(-1)
cold = (-lp.masked_fill(~ok, 0).sum(1) / 3 - np.log(3)).sum()
cold.backward()
assert cold > 0 and torch.allclose(logit.grad[0], torch.where(ok, lp.exp() - 1 / 3, 0.0)[0], atol=1e-6)

top = lambda s: max(P["lr_late"], P["lr_max"] * min(1.0, (P["lr_hold"] / max(1, s)) ** 0.5))
assert top(0) == top(P["lr_hold"]) == P["lr_max"] and top(10**12) == P["lr_late"]

C["league"]["limit"] = 10  # 按 10 个名额核对留存规则
lg = League("cpu")
net = torch.nn.Linear(1, 1)
for s in (2, 3, 5, 9, 14, 30, 60, 90, 120, 150, 180, 200):
    lg.admit(s * 10**6, net)
at = [lg.data["steps"][k] for k in lg.data["active"]]
assert len(at) == 10 and at == sorted(at) and at[0] == 2 * 10**6 and at[-1] == 2 * 10**8 and sum(a < at[-1] / 10 for a in at) <= 3, at
print("训练目标测试通过", at)
