"""量各个技能、魂印平均会让双方 PP 变多少，写进 data/pp_shift.json，供 clues.py 推算对手剩余 PP。

用当前策略自博弈，逐回合对照引擎里的真实 PP。得到的是规则知识（“这招平均让对手少几点”），对局中不读对手真值。
引擎改了 PP 相关的效果后重跑一次即可。用法：python -m training.fit_pp 策略.pt 检查点.pt [局数] [种子]
"""

import json
import sys
from pathlib import Path

import numpy as np
import torch

from . import clues
from .data import C, INDEX, POTS, se
from .memory import Memory
from .ppo import forward, network, tensors
from .squads import Squads


def play(policy, bank, n, seed, dev="cuda"):
    """自博弈一批，逐回合回调 (记忆, 前帧, 后帧, 动作, 前后真实 PP, 仍在打的局)。"""
    net = network(dev)
    net.load_state_dict(torch.load(policy, map_location="cpu", weights_only=True)["model"])
    net.eval()
    lib = Squads.from_state(torch.load(bank, map_location="cpu", weights_only=True, mmap=True)["squads"])
    rng = np.random.default_rng(seed)
    env, mem = se.BatchEnv(n, threads=6, **C["env"], **POTS), Memory(n)
    for j in range(n):
        a, b = lib.draw(rng)["sides"]
        env.begin(j, (a["team"], 6), (b["team"], 6), host=j % 2, seed=int(rng.integers(2**60)))
        mem.begin(j, [[INDEX[int(k)] for k in x["cand"]] for x in (a, b)], [a["slot"], b["slot"]])
    left = lambda: np.rint(env.obs["sk"][:, :, 0, ..., 2].astype(np.float32) * 10)
    alive = np.ones(n, bool)
    with torch.no_grad():
        while alive.any():
            x, f = mem.observe(env.obs)
            lp, _ = forward(net, tensors(x, dev))
            a = (lp - torch.empty_like(lp).exponential_().log()).argmax(1).cpu().numpy().reshape(n, 2)
            p0 = left()
            yield "look", mem, x, f, p0, env, alive.copy()
            _, _, dn, _ = env.step(a)
            alive &= ~dn.astype(bool)
            g = mem.frame(env.obs)
            yield "step", f, g, a, p0, left(), alive.copy()
            mem.update(f, g, a)


def gather(*args):
    out = []
    for e in play(*args):
        if e[0] != "step":
            continue
        _, a, b, act, p0, p1, alive = e
        n, s = np.arange(len(act))[:, None], np.arange(2)[None]
        on = (n, s, a["act"])
        done = a["act_phase"][:, None] & (act < 5) & ((b["g"][..., 9] > 0) | (b["g"][..., 10] > 0))
        ids, soul = a["clue"]["ids"][on], a["clue"]["soul"][on] + 1
        k = np.where(done, np.maximum(ids[n, s, np.where(act < 5, act, 0)], 0), 0)
        top = clues.FULL[np.maximum(ids, 0)] * (ids > 0)
        base = p0[on] + sum(v * (act == i) for i, v in clues.REFILL.items())[..., None]
        used = done[..., None] & (np.arange(5) == act[..., None])
        base = np.clip(np.minimum(base, top) - used, 0, top)
        ok = alive[:, None, None] & a["act_phase"][:, None, None] & ~b["dead"][on][..., None] & (top > 0) & (ids == b["clue"]["ids"][on])
        keep = ok.any(-1)
        out.append([v[keep] for v in (np.stack((k, k[:, ::-1], soul, soul[:, ::-1]), -1), used, base, p1[on], top, ok)])
    return [np.concatenate(v) for v in zip(*out)]


def additive(at, y, w, sizes, rounds=20, shrink=6, only=None, least=0.1):
    """y ≈ 四个来源各一项之和，样本少的往 0 收；不够显著（3 倍标准误）或太小的来源整项去掉再拟合一遍。"""
    e = [np.zeros(m, np.float64) for m in sizes]
    fit = sum(v[at[:, i]] for i, v in enumerate(e))
    for _ in range(rounds):
        for i, v in enumerate(e):
            r = y - fit + v[at[:, i]]
            new = np.bincount(at[:, i], r * w, len(v)) / (np.bincount(at[:, i], w, len(v)) + shrink)
            if i < 2:
                new[0] = 0  # 没出手
            if only:
                new *= only[i]
            fit += new[at[:, i]] - v[at[:, i]]
            e[i] = new
    if only:
        return e
    r2 = w * (y - fit) ** 2
    keep = []
    for i, v in enumerate(e):
        c = np.bincount(at[:, i], w, len(v))
        se_ = np.sqrt(np.bincount(at[:, i], r2, len(v)) + 0.05) / np.maximum(c, 1)
        keep.append((c >= 8) & (np.abs(v) > 3 * se_) & (np.abs(v) >= least))
    return additive(at, y, w, sizes, rounds, shrink, keep)


def fit(at, used, base, now, top, ok, sizes):
    zero = ok & (now == 0) & (base >= 2)
    full = (((now == top) | ~ok).all(-1) & (((top - base) * ok).sum(-1) >= 4))[:, None] & ok
    calm = ok & ~zero & ~full
    d = now - base
    cols = []
    for part in (used, ~used):
        w = (calm & part).sum(-1).astype(np.float64)
        y = (d * (calm & part)).sum(-1) / np.maximum(w, 1)
        w = np.minimum(w, 1)
        m = additive(at, y, w, sizes)
        r = np.where(calm & part, (d - sum(v[at[:, i]] for i, v in enumerate(m))[:, None]) ** 2, 0).sum(-1) / np.maximum((calm & part).sum(-1), 1)
        v = additive(at, r, w, sizes)
        w = (ok & part & (base >= 2)).sum(-1).astype(np.float64)
        z = additive(at, (zero & part).sum(-1) / np.maximum(w, 1), np.minimum(w, 1), sizes)
        cols += [m, [x.clip(0) for x in v], [x.clip(0, 1) for x in z]]
    w = (((top - base) * ok).sum(-1) >= 4).astype(np.float64)
    cols.append([x.clip(0, 1) for x in additive(at, full.any(-1) * 1.0, w, sizes)])
    return [np.stack([c[i] for c in cols], -1) for i in range(4)]


def main():
    n, seed = int(sys.argv[3]) if len(sys.argv) > 3 else 512, int(sys.argv[4]) if len(sys.argv) > 4 else 1
    data = gather(sys.argv[1], sys.argv[2], n, seed)
    if len(sys.argv) > 5:  # 只存数据，分几个进程采时用
        return np.savez(sys.argv[5], *data)
    save(data)


def save(data):
    sizes = (len(clues.PUBLIC),) * 2 + (clues.SHIFT[1].shape[1],) * 2
    e = fit(*data, sizes)
    name = [clues._skill[:, 0]] * 2 + [np.arange(sizes[2]) - 1] * 2
    pack = lambda v, k: {str(int(k[i])): np.round(v[i], 2).tolist() for i in np.flatnonzero((np.abs(v) >= 0.05).any(-1))}
    rows = [pack(v, k) for v, k in zip(e, name)]
    (Path(__file__).parent / "data/pp_shift.json").write_text(json.dumps(dict(skill=rows[:2], soul=rows[2:]), separators=(",", ":")))
    print("样本", len(data[0]), "条目", [len(r) for r in rows])


if __name__ == "__main__":
    main()
