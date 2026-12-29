"""断点续训：存盘再读回后，后续选人、对局、样本和参数更新与不中断时逐位一致（CPU 小规模）。"""

import io
import sys

import numpy as np
import torch

from training.arena import Arena
from training.data import BASE, C
from training.draft import Drafter
from training.league import League
from training.ppo import Learner
from training.squads import Squads

torch.set_num_threads(4)
N, T = 12, 40
C["draft"].update(least=2, d=32, layers=1, heads=2)


def build(state):
    lib = Squads.from_state(state["squads"])
    agent, league = Learner("cpu", 256), League("cpu")
    drafter = Drafter("cpu", agent.avg)
    if "agent" in state:
        agent.load(state["agent"])
        league.data = state["league"]
        drafter.load(state["draft"])
    arena = Arena(lib, league, N, 9, drafter)
    if "arena" in state:
        arena.load(state["arena"])
        torch.set_rng_state(state["rng"])
    return lib, agent, league, arena, drafter


def step(agent, arena, drafter, k):
    rec, last, games = arena.collect(agent, T, k)
    m = agent.update(rec, last, 0)
    m["draft"] = drafter.update(k)
    return rec, last, games, m


torch.manual_seed(4)
lib, agent, league, arena, drafter = build(dict(squads=torch.load(sys.argv[1] if len(sys.argv) > 1 else BASE / "training/data/squads-v6.pt", map_location="cpu", weights_only=True)))
step(agent, arena, drafter, 0)
league.admit(1000, agent.net, drafter.avg)
step(agent, arena, drafter, 1)
league.admit(2000, agent.net, drafter.avg)
league.admit(4000, agent.net)
lib.evolve(arena.rng)
buf = io.BytesIO()
torch.save(dict(squads=lib.state(), agent=agent.state(), league=league.data, arena=arena.state(), draft=drafter.state(), rng=torch.get_rng_state()), buf)
buf.seek(0)
saved = torch.load(buf, weights_only=True)
r1, l1, g1, m1 = step(agent, arena, drafter, 2)
lib2, agent2, league2, arena2, drafter2 = build(saved)
r2, l2, g2, m2 = step(agent2, arena2, drafter2, 2)
for t, (a, b) in enumerate(zip(r1["x"], r2["x"])):
    for k in a:
        d = a[k] != b[k]
        assert not d.any(), (t, k, torch.nonzero(d)[:6].tolist(), a[k][d][:6].tolist(), b[k][d][:6].tolist())
assert all(np.array_equal(a, b) for a, b in zip(r1["action"], r2["action"]))
assert all(np.array_equal(l1[k], l2[k]) for k in l1) and g1 == g2 and m1 == m2, (m1, m2)
assert all(torch.equal(a, b) for a, b in zip(agent.net.parameters(), agent2.net.parameters()))
assert m1["draft"] and all(torch.equal(a, b) for a, b in zip(drafter.net.parameters(), drafter2.net.parameters()))
assert np.array_equal(lib.rating, lib2.rating)
print("续训测试通过", len(g1), "局", {m["opp"] for m in arena.matches}, m1["draft"])
