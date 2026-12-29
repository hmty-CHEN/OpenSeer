"""队伍库自检。用带 torch 的 Python 直接运行。"""
import os
import io
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

from training import squads as S

se, IDS, PIDX = S.se, S.IDS, S.PIDX
NAMES = S.KINDS


def check_library(lib, moves_rows):
    k = len(lib.specs)
    assert len(set(lib.uid.tolist())) == k
    for r in range(k):
        ids = lib.specs[r, :, 0].tolist()
        assert S.legal(PIDX[ids].tolist(), lib.era[r]), (r, "超出该期名额")
        assert set(ids) <= set(IDS.tolist())
        assert len(np.unique(lib.specs[r, :, 21])) == 1, "整包套装须一致"
    assert (lib.specs[:, :, 6:12] > 0).all()
    r = lib.specs[:, :, 28:34] >> 8
    assert (r >= 10).all() and np.isin(lib.specs[:, :, 17], (0, 5)).all(), "单项异常抗性要配满 6 项"
    assert ((lib.specs[:, :, 23:27] > 0).sum(-1) <= 3).all(), "三个刻印最多 3 颗宝石"
    for r in moves_rows:
        for x in lib.specs[r]:
            why = se.check_moves(int(x[0]), x[1:6], int(x[20]))
            assert not why, why
    s = lib.rows[0]
    count = np.bincount(lib.pidx[s].ravel(), minlength=S.NP)
    assert count.min() >= math.ceil(S.MIN_SHARE * len(s)) and count.max() <= int(S.MAX_SHARE * len(s))
    assert all(S.bucket(lib.pidx[r]) for r in s), "训练库不得占用评测桶"
    return count


def check_side(side, era=0):
    assert side["team"].shape == (6, 36) and side["team"].dtype == np.int32
    ids = side["team"][:, 0]
    assert S.legal(PIDX[ids].tolist(), era)
    assert len(side["cand"]) == 9 and len(set(side["cand"].tolist())) == 9 and len(set(side["banned"])) == 3
    assert not set(side["banned"]) & set(side["cand"].tolist())
    assert (side["cand"][side["slot"]] == ids).all() and len(set(side["slot"].tolist())) == 6
    rest = [i for i in side["cand"].tolist() + list(side["banned"]) if i not in set(ids.tolist())]
    assert side["team"][0, 35] == 1 + sum(bool(se.king(int(i))) for i in rest) and len(rest) == 6, "没出战的精灵王数"


def play(arena, matches, seed):
    a = np.stack([m["sides"][0]["team"] for m in matches])
    b = np.stack([m["sides"][1]["team"] for m in matches])
    return arena.play(a, b, seed)


def same(x, y):
    return x["pair"] == y["pair"] and all(p["row"] == q["row"] and (p["team"] == q["team"]).all() and (p["cand"] == q["cand"]).all()
                                          for p, q in zip(x["sides"], y["sides"]))


src = Path(sys.argv[1]) if len(sys.argv) > 1 else S.BASE / "training/data/squads-v6.pt"      # 待升级的旧检查点，或已是当前引擎的队伍库
raw = torch.load(src, weights_only=True, map_location="cpu")
raw = raw.get("squads", raw)
if "pet_ids" in raw and np.array_equal(np.array(raw["pet_ids"]), IDS):
    lib = S.Squads.from_state(raw)
else:
    t = time.time()
    lib = S.Squads.upgrade(raw)
    print(f"旧库升级 {time.time() - t:.0f}s，{len(raw['pet_ids'])} → {S.NP} 只")
    k = PIDX[np.array(raw["pet_ids"])]
    old = raw["pet_rating"].numpy()
    shift = lib.pet_rating[k] - old
    assert np.ptp(shift) < 1e-9, "老精灵的强度评分只能整体平移"
    assert set(lib.uid.tolist()).isdisjoint(raw["uid"].tolist()) and (np.array(lib.kind) == raw["kind"].numpy()).all()
count = check_library(lib, range(len(lib.specs)))
print(f"合规通过：{len(lib.specs)} 个背包；强库覆盖 {(count > 0).sum()}/{S.NP}，单只出现率 "
      f"{count.min() / len(lib.rows[0]):.4f}~{count.max() / len(lib.rows[0]):.4f}")
all_count = np.bincount(lib.pidx.ravel(), minlength=S.NP)
assert (all_count > 0).all()
can = S.AWAKE[lib.pidx]
awake = {n: round(float((lib.specs[r][:, :, 20] > 0)[can[r]].mean()), 3) for n, r in zip(NAMES, lib.rows)}
print("可觉醒精灵的觉醒率", awake, "怪法计数", np.bincount(lib.tag[lib.rows[2]]).tolist())
assert awake["strong"] > .88 and awake["normal"] > .65
fresh = np.isin(lib.pidx, S.FRESH).sum(1)
print("带 2 只以上新精灵的背包占比", [round(float((fresh[r] >= 2).mean()), 3) for r in lib.rows], "新精灵单只最少出现", int(all_count[S.FRESH].min()))
assert all((fresh[r] >= 2).mean() > .35 for r in lib.rows) and all_count[S.FRESH].min() >= 8

future = lib.era > 0
print("假想期行占比", [round(float(future[r].mean()), 3) for r in lib.rows], "原禁止池出现率", lib.stats()["banned"])
assert all(.42 < future[r].mean() < .58 for r in lib.rows) and min(lib.stats()["banned"].values()) >= .08
jumps = changes = 0
for a, b in S.ERA_STEPS:
    d = np.abs(a.astype(int) - b)
    assert not (((a == 0) & (b == 3)) | ((a == 3) & (b == 0))).any() and (b[a == 0] != 0).all()
    jumps, changes = jumps + int((d > 1).sum()), changes + int((d > 0).sum())
sizes = np.array([np.bincount(e, minlength=4)[:3] for e in S.ERAS])
for e in S.ERAS[1:]:
    assert np.isin(e[S.BANNED], (1, 2)).all()
print(f"换期跨级比例 {jumps / changes:.4f}（{jumps}/{changes}），池子规模范围 {sizes.min(0).tolist()}~{sizes.max(0).tolist()}")
assert .015 < jumps / changes < .035

rng = np.random.default_rng(1)
pairs = {}
for i in range(20000):
    m = lib.draw(rng)
    pairs[tuple(sorted(m["pair"]))] = pairs.get(tuple(sorted(m["pair"])), 0) + 1
    if i < 500:
        for side in m["sides"]:
            check_side(side, lib.era[side["row"]])
print("配对比例", {f"{NAMES[a]}x{NAMES[b]}": round(v / 20000, 3) for (a, b), v in sorted(pairs.items())})
t = time.perf_counter()
for _ in range(20000):
    lib.draw(rng)
ms = (time.perf_counter() - t) / 20000 * 1000
print(f"draw 单次 {ms:.3f} ms")
assert ms < .3

# 存取
buf = io.BytesIO()
torch.save(lib.state(), buf)
buf.seek(0)
other = S.Squads.from_state(torch.load(buf, weights_only=True))
r1, r2 = np.random.default_rng(5), np.random.default_rng(5)
assert all(same(lib.draw(r1), other.draw(r2)) for _ in range(300))
print("state/load 通过")

# 实际开局
arena = S.Arena(256)
matches = [lib.draw(rng) for _ in range(256)]
y = play(arena, matches, 11)
assert arena.env.check() == (0, 0) and arena.env.illegal == 0
print("256 局脚本对打通过")

# 在线评分与进化
arena = S.Arena(4096)
uids = set(lib.uid.tolist())
for it in range(2):
    ms_ = [lib.draw(rng) for _ in range(40960)]
    y = play(arena, ms_, 100 + it)
    for m, s in zip(ms_, y):
        lib.record(m["sides"], float(s))
    t = time.perf_counter()
    added = lib.evolve(rng)
    dt = time.perf_counter() - t
    new = [u for u, _, _ in added]
    assert not uids & set(new) and len(new) == len(set(new))
    uids |= set(new)
    check_library(lib, rng.choice(len(lib.specs), 200, replace=False))
    for u, kind, specs in added:
        assert kind in NAMES and specs.shape == (12, 36) and (specs[:, 6:12] > 0).all()
        assert all(not se.check_moves(int(x[0]), x[1:6], int(x[20])) for x in specs)
    print(f"evolve {it + 1}：新增 {len(added)}（strong {sum(k == 'strong' for _, k, _ in added)}），{dt:.2f}s，pet_rating 标准差 {lib.pet_rating.std():.3f}")
    assert dt < 2 * max(1, 2 * os.getloadavg()[0] / os.cpu_count()), dt  # 机器忙时按负载放宽

# 假想期评测
t = time.time()
f1 = S.holdout_future(3, 16)
dt = time.time() - t
assert len(f1) == 48 and all(same(x, z) for x, z in zip(f1, S.holdout_future(3, 16)))
banned = set(IDS[S.BANNED].tolist())
seen = {}
for m in f1:
    hit = [x for side in m["sides"] for x in side["team"][:, 0].tolist() if x in banned]
    assert hit
    for x in set(hit):
        seen[x] = seen.get(x, 0) + 1
    for side in m["sides"]:
        assert len(set(side["cand"].tolist() + side["banned"])) == 12 and not S.bucket(PIDX[side["cand"].tolist() + side["banned"]])
assert set(seen) == banned
print(f"holdout_future 通过：48 对，可复现，单次 {dt:.1f}s，出战覆盖 {seen}")

# 新精灵评测
t = time.time()
f2 = S.holdout_future(5, 16, fresh=True)
new = set(IDS[S.FRESH].tolist())
shown = {x for m in f2 for side in m["sides"] for x in side["team"][:, 0].tolist()} & new
for m in f2:
    assert any(x in new for side in m["sides"] for x in side["team"][:, 0].tolist())
    for side in m["sides"]:
        full = side["cand"].tolist() + side["banned"]
        assert len(set(full)) == 12 and not S.bucket(PIDX[full]) and len(set(full) & new) >= 4
print(f"新精灵评测通过：{len(f2)} 对，出战覆盖 {len(shown)}/{len(new)}，{time.time() - t:.1f}s")

# 固定对局
t = time.time()
h1 = S.holdout(3, 32)
dt = time.time() - t
h2 = S.holdout(3, 32)
assert len(h1) == 96 and all(same(x, z) for x, z in zip(h1, h2))
train = {tuple(sorted(x)) for x in lib.specs[:, :, 0].tolist()}
for m in h1:
    for side in m["sides"]:
        check_side(side)
        full = sorted(side["cand"].tolist() + side["banned"])
        assert tuple(full) not in train and not S.bucket(PIDX[full])
print(f"holdout 通过：96 对，可复现，耗时 {dt:.1f}s")
if len(sys.argv) > 2:
    torch.save(lib.state(), sys.argv[2])
print("全部通过")
