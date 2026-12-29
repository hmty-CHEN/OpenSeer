"""固定留出对局的配对评测。同一对队伍打四局：交换操作者、交换房主，抵消队伍强弱。"""

import numpy as np
import torch

from . import dist
from .data import C, INDEX, L, POTS, decide, require, se
from .draft import play as choose
from .memory import Memory
from .ppo import forward, tensors
from .squads import KINDS, Squads


def cand(side):
    return [INDEX[int(k)] for k in side["cand"]]


@torch.no_grad()
def match(net, opponent, games, seed):
    dev = next(net.parameters()).device
    n = 4 * len(games)
    env = se.BatchEnv(n, threads=4, **C["env"], **POTS)
    mem = Memory(n)
    for j in range(n):
        a, b = games[j // 4]["sides"]
        env.begin(j, (a["team"], 6), (b["team"], 6), host=j % 2, seed=seed + j // 4)
        mem.begin(j, [cand(a), cand(b)], [a["slot"], b["slot"]])
    who = np.arange(n) // 2 % 2
    mine = np.arange(n) * 2 + who
    done = np.zeros(n, bool)
    rng = np.random.default_rng(seed)
    for t in range(160):
        a = np.zeros(2 * n, np.int64)
        noise = rng.gumbel(size=(2 * n, L.N_ACT)).astype(np.float32)
        x, f = mem.observe(env.obs)
        lp, v = forward(net, tensors(x, dev, mine))
        a[mine] = (lp.cpu().numpy() + noise[mine]).argmax(1)
        if t == 0:
            first = v.softmax(1).cpu().numpy()
        foe = mine ^ 1
        if isinstance(opponent, str):
            a[foe] = decide(opponent, x["mask"][foe], x["sk"][foe, 0], x["pet"][foe, 0], rng)
        else:
            a[foe] = (forward(opponent, tensors(x, dev, foe))[0].cpu().numpy() + noise[foe]).argmax(1)
        _, _, dn, info = env.step(a.reshape(n, 2))
        done |= dn.astype(bool)
        require(not env.illegal, "评测出现非法动作")
        if done.all():
            break
        mem.update(f, mem.frame(env.obs), a.reshape(n, 2))
    require(done.all() and env.check() == (0, 0), "评测对局没有正常结束")
    out = np.where(info[:, 0] == 2, 1, np.where(info[:, 0] == who, 0, 2))
    return dict(
        blocks=(1 - out / 2).reshape(-1, 4).mean(1),
        left=np.array([1, 0, 0.5])[info[:, 0]].reshape(-1, 4).mean(1),  # 0 号方得分，不管谁操作
        wdl=np.bincount(out, minlength=3),
        brier=float(np.square(first - np.eye(3)[out]).sum(1).mean()),
        turn50=float((info[:, 1] >= C["env"]["max_turn"]).mean()),
    )


def elo(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(1000 + 400 * np.log10(p / (1 - p)))


def interval(blocks):
    """以一对队伍的四局为一组重采样，95% 区间。"""
    b, rng = np.array(blocks), np.random.default_rng(1)
    return np.quantile(b[rng.integers(len(b), size=(C["eval"]["resamples"], len(b)))].mean(1), [0.025, 0.975]).tolist()


def versus_draft(net, mine, other, book, seed):
    """只比选人：同一个对战网络打双方，每对背包两边各由 mine 选一次。other=None 是旧规则选人。"""
    lib = Squads(book)
    rows = np.arange(len(lib.specs)).reshape(-1, 2).repeat(2, 0)
    who = [[mine, other], [other, mine]] * (len(rows) // 2)
    sides, _ = choose(lib, rows, who, np.random.default_rng(seed))
    left = match(net, net, [dict(sides=x) for x in sides], seed)["left"].reshape(-1, 2)
    b = (left[:, 0] + 1 - left[:, 1]) / 2
    kind = lib.kind[::2]
    return dict(score=float(b.mean()), ci=interval(b), kinds={k: float(b[kind == i].mean()) for i, k in enumerate(KINDS)})


def share(jobs):
    """评测任务轮流分给各卡，结果收齐后人人一份。jobs: 名字 → 无参函数。"""
    mine = {k: f() for i, (k, f) in enumerate(jobs.items()) if i % dist.WORLD == dist.RANK}
    return {k: v for part in dist.gather(mine) for k, v in part.items()}


def evaluate(net, games, extra, rivals, drafts):
    """和自己的历史版本比。rivals: base 固定基准、half 约一半步数的自己、anchor2 旧标尺 → (步数, 网络)；drafts: 名字 → 选人对照的无参函数。
    extra 是另外计分、不进总分的对局：future 换期后的阵容，fresh 带新精灵的阵容。"""
    seed, order = C["eval"]["seed"], [KINDS[g["pair"][0]] for g in games]
    sets = {"": (games, seed), **{k: (g, seed + 1 + i) for i, (k, g) in enumerate(extra.items())}}
    jobs = {(n, k): (lambda o=o, g=g, s=s: match(net, o, g, s)) for k, (g, s) in sets.items() for n, (_, o) in rivals.items()}
    r = share({**jobs, **{("draft", k): f for k, f in drafts.items()}})
    kinds, detail, out = {k: {} for k in [*KINDS, *extra]}, {}, {}
    for n, (steps, _) in rivals.items():
        m = r[n, ""]
        b = m["blocks"]
        detail[n] = dict(wdl=m["wdl"].tolist(), brier=m["brier"], turn50=m["turn50"], blocks=b.tolist())
        for k in KINDS:
            kinds[k][n] = float(b[[o == k for o in order]].mean())
        for k in extra:
            kinds[k][n] = float(r[n, k]["blocks"].mean())
        out[n] = dict(steps=steps, score=float(np.mean(b)), ci=interval(b), wdl=detail[n]["wdl"])
    return dict(**out, kinds=kinds, details=detail, drafts={k: r["draft", k] for k in drafts})
