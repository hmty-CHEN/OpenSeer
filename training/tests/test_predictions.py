"""配招标签、换人预测、增量参数与历史策略采样的 CPU 回归测试。"""
import copy
from pathlib import Path

import numpy as np
import torch

from training import run
from training.arena import Arena
from training.data import C, INDEX, se
from training.draft import Drafter, index
from training.league import League
from training.net import EXTRA, LATER, POOL, Net, kit_bits
from training.ppo import Learner
from training.squads import Squads

torch.set_num_threads(4)
torch.manual_seed(3)
C["net"].update(d=48, layers=1, heads=2)
C["draft"].update(least=2, d=32, layers=1, heads=2)

# 标签：按位还原出来就是真实配招里在技能池内的那些
pets = [int(k) for k in se.pet_table()[50:1500:97, 0] if k in se.PETS]
kits = np.array([se.default_moves(k) for k in pets])
bits = kit_bits(index("pet", np.array(pets)), index("skill", kits))
ids = se.skill_table()[:, 0]
for p, ks, b in zip(pets, kits, bits):
    row = POOL[INDEX[p] + 1]
    assert {int(ids[row[j] - 1]) for j in range(len(row)) if b >> j & 1} == {int(k) for k in ks if k}, p

# 旧检查点：没有预测头、优化器少几个参数，照样能接，旧参数的动量原样
agent = Learner("cpu", 256)
for p in agent.net.parameters():
    p.grad = torch.ones_like(p)
agent.opt.step()
old = copy.deepcopy(agent.state())
n = len(old["opt"]["param_groups"][0]["params"]) - sum(k.split(".")[0] in LATER for k, _ in agent.net.named_parameters())
old["opt"]["param_groups"][0]["params"] = list(range(n))
old["opt"]["state"] = {k: v for k, v in old["opt"]["state"].items() if k < n}
for k in ("model", "avg"):
    old[k] = {a: b for a, b in old[k].items() if a.split(".")[0] not in LATER}
assert set(run.lean_state(agent.net)) == {k for k in agent.net.state_dict() if k.split(".")[0] not in EXTRA}
fresh = Learner("cpu", 256)
fresh.load(old)
ps = list(fresh.net.parameters())
assert all(torch.equal(fresh.opt.state[ps[i]]["exp_avg"], v["exp_avg"]) for i, v in old["opt"]["state"].items()) and len(fresh.opt.state) == n
for p in ps:
    p.grad = torch.ones_like(p)
fresh.opt.step()
assert len(fresh.opt.state) == len(ps)

bank = Path(__file__).resolve().parents[1] / "data/squads-v6.pt"
lib = Squads.from_state(torch.load(bank, map_location="cpu", weights_only=True))
agent = Learner("cpu", 256)
league = League("cpu")
drafter = Drafter("cpu", agent.avg)
arena = Arena(lib, league, 12, 3, drafter)
rec, last, _ = arena.collect(agent, 40, 0)
x = {k: torch.cat([o[k] for o in rec["x"]]) for k in rec["x"][0]}
kit = torch.from_numpy(np.stack(rec["kit"])).flatten(0, 1)
with torch.no_grad():
    logit, rest = agent.net(x, True)[6:8]
n = len(logit)
assert ((kit >= 0).sum(1) == 6).all(), "每个视角应有 6 只对手有标签"
# 对手已亮出的技能都在它的真实配招里，而且不再作预测对象
seen = 0
for i in range(0, n, 7):
    for s in range(6):
        c, pet = int(x["cmap"][i, s]), x["pet_id"][i, 1, s, 0] + 1
        for k in x["sk_id"][i, 1, s] + 1 if c >= 0 and pet > 0 else ():
            j = np.flatnonzero(POOL[int(x["cand"][i, c]) + 1] == int(k)) if k > 0 else ()
            for j in j:
                seen += 1
                assert kit[i, c] >> int(j) & 1 and not rest[i, c, j], (i, s, int(k))
assert seen > 20, seen
# 换人标签：对手换上的那只，下一步就在场上（没有被随即换走或击倒时）
swap, act, keep = (np.stack(rec[k]) for k in ("swap", "action", "keep"))
hits = tries = 0
for t, j in zip(*np.nonzero(swap[:-1] >= 0)):
    assert 5 <= act[t, j ^ 1] <= 10
    o = rec["x"][t + 1]
    on = [int(o["cmap"][j, s]) for s in range(6) if o["pet"][j, 1, s, 2] > 0]
    if keep[t, j] and on:
        tries, hits = tries + 1, hits + (on[0] == swap[t, j])
assert tries > 30 and hits / tries > 0.85, (hits, tries)
agent.update(rec, last, 0)
Net(**C["net"]).load_state_dict(run.lean_state(agent.avg))

for steps in (1000, 2000, 3000, 4000, 5000):
    league.admit(steps, agent.avg, drafter.avg)
rng = np.random.default_rng(42)
league.rotate(rng)
turn = league.data["turn"]
assert len(set(turn)) == 3 and set(turn) <= set(league.data["active"][:-1])
picked = {league.choose(rng) for _ in range(500)}
assert picked == {"self", league.data["active"][-1], *turn}
print("配招、换人预测和历史策略采样通过")
