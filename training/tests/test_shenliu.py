"""检查专项训练的替换、禁选名单、背包评分及真实对局。需要本分支的队伍库。"""
import numpy as np
import torch

from training.arena import Arena, force
from training.data import BASE, C, se
from training.draft import Drafter
from training.league import League
from training.ppo import Learner
from training.squads import FRESH, IDS, Squads

torch.set_num_threads(2)
torch.manual_seed(7)
rng = np.random.default_rng(42)
pet = C["focus"]["pet"]
assert pet == 9999 and pet in IDS[FRESH]
bank = torch.load(BASE / "training/data/squads-v6.pt", map_location="cpu", weights_only=True)
lib = Squads.from_state(bank)
a, b = lib.pair(rng)
while pet in lib.specs[a, :, 0]:
    a, b = lib.pair(rng)
suit = int(lib.suit[a])
original = lib._side(a, b, rng)
for case in ("缺席", "被禁", "候选"):
    side = {**original, "cand": original["cand"].copy(), "banned": list(original["banned"])}
    if case == "被禁":
        side["banned"][0] = pet
    if case == "候选":
        j = min(set(range(9)) - set(side["slot"]))
        side["cand"][j] = pet
    result = force(side, pet, suit, rng)
    active = result["team"][:, 0]
    full = set(result["cand"]) | set(result["banned"])
    assert len(full) == 12 and len(set(active)) == 6 and pet in active
    assert np.array_equal(result["cand"][result["slot"]], active)
    assert result["team"][0, 35] == 1 + sum(se.king(i) for i in full - set(active))
    assert pet not in side["team"][:, 0]
    assert force(result, pet, suit, rng) is result

C["net"].update(d=48, layers=1, heads=2)
C["draft"].update(d=32, layers=1, heads=2)
C["focus"].update(share=1., both=1.)
C["league"]["bootstrap"] = {"self": 1.}
agent = Learner("cpu", 128)
arena = Arena(lib, League("cpu"), 8, 11, Drafter("cpu", agent.avg))
for game in arena.matches:
    assert game["rare"] and game["draft"] == [None, None]
    assert all(pet in side["pets"] for side in game["sides"])
rec, last, games = arena.collect(agent, 64, 0)
assert games and not arena.invalid
assert all(sides is None for _, _, sides, _ in arena.log)
agent.update(rec, last, 0)
print("神流专项训练通过，完成对局", len(games))
