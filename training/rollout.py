"""基于单方观测的短推演。每个候选动作使用相同的随机局面。"""

import ctypes as ct
from functools import lru_cache
import threading
import time

import numpy as np
import torch

from . import clues, combos
from .data import C, L, POTS, se
from .draft import continuation_logits
from .memory import AIDS, Memory
from .ppo import forward, tensors


LIMITS = {
    "depth": (3, 1, 12),
    "worlds": (8, 1, 64),
    "choices": (4, 2, 6),
    "gap": (1.6, 0, 20),
    "low": (.05, 0, 1),
    "high": (.95, 0, 1),
    "prior": (.02, 0, 1),
    "margin": (.015, 0, 1),
    "potion": (.10, 0, 1),
    "seconds": (7.5, .1, 10),
}
RARE = {12, 13, 14}


def settings(options):
    if options is False:
        return None
    if options is True:
        options = {}
    if not isinstance(options, dict) or options.keys() - LIMITS.keys():
        raise ValueError("rollout 需要布尔值或有效的搜索参数对象")
    config = {}
    for key, (default, lo, hi) in LIMITS.items():
        value = options.get(key, default)
        valid = type(value) is int if type(default) is int else type(value) in (int, float)
        if not valid or not lo <= value <= hi:
            raise ValueError(f"rollout 参数 {key} 超出范围 {lo}～{hi} 或类型错误")
        config[key] = value
    if config["low"] >= config["high"]:
        raise ValueError("rollout 的 low 必须小于 high")
    return config


def bind(name, result, *args):
    method = getattr(L.lib, name, None)
    if method is not None:
        method.argtypes, method.restype = args, result
    return method


_rebuild = bind("seer_rebuild", None, *([ct.c_void_p] * 14))
_side_size = bind("seer_side_size", ct.c_int)
_get_side = bind("seer_side_get_at", None, ct.c_void_p, ct.c_int, ct.c_void_p)
_put_side = bind("seer_side_put", None, ct.c_void_p, ct.c_void_p)
AVAILABLE = all((_rebuild, _side_size, _get_side, _put_side))


_table = se.pet_table()
_top = np.ascontiguousarray(se.skill_table()[:, 4], np.int32)
_awake = set(se.implemented(awakened=True))
_skill = se.skill_table()[:, 0].astype(int)
_pp = dict(zip(_skill.tolist(), _top.tolist()))
_lack = {int(_skill[i]) for i in np.flatnonzero(clues.LACK[:, 0])}


@lru_cache(4096)
def build(idx, sm):
    """主流配置。sm 是看到的魂印（没见过为 -1），用来分辨是不是觉醒形态"""
    pet = int(_table[idx][0])
    if sm == 0:
        return se.loadout(pet, adv=2)
    return se.loadout(pet, adv=int(pet in _awake and (sm < 0 or sm == _table[idx][14])))


def batch(n):
    cfg = {**C["env"], **POTS, "auto_reset": False, "info": "seen", "foe_stats": False}
    return se.BatchEnv(n, threads=min(2, n), **cfg)


def memory(x, cand, slot, foe, n):
    """n 份假想局面各自的跨回合记忆，由己方的模型输入反推"""
    m = Memory(n)
    m.cand[:, 0], m.cand[:, 1], m.slot[:, 0], m.slot[:, 1] = cand, x['cand'][0], slot, foe
    m.pm[:], m.ps[:] = x['mem'][0], x['msk'][0]
    t = float(x['g'][0, 0])
    m.last_on[:] = np.where(m.pm[..., 3], np.maximum(1, t * 50 - 20 * m.pm[..., 2]), 0)
    m.ps[..., 3] = np.where(m.ps[..., 0], t - m.ps[..., 3] / 2.5, 0)
    m.en[:], m.ei[:], m.lp[:], m.lc[:] = x['ev'][0], x['ev_id'][0], x['pet'][0, ::-1], x['sm_cnt'][0, ::-1]
    ids = x['sk_id'][0, 1]
    m.spent[:, 1] = np.where(ids > 0, _top[ids] - 10 * x['pp'][0, ..., 1], 0)
    m.vague[:, 1] = (10 * x['pp'][0, ..., 2]) ** 2
    m.spent[:, 0] = m.ps[:, 0, ..., 0] * 5
    c = x['clue'][0].astype(float)
    m.body[:, 1, :, 0], m.body[:, 1, :, 1] = c[..., 0] * c[..., 1], c[..., 1]
    m.power[:, 1, ..., 1], m.power[:, 1, ..., 0] = c[..., 6:10] * 5, c[..., 2:6] * c[..., 6:10] * 5
    m.pace[:, 1], m.odd[:, 1] = c[..., 10:14], c[..., 14:18] * 5
    m.sync[:, 1, :, 0], m.sync[:, 1, :, 1] = c[..., 18], c[..., 19] * 10
    m.gap[:, 1, :, 0], m.gap[:, 1, :, 1] = c[..., 20] * 100, c[..., 21]
    return m


def guess(x, member, n, rng):
    """对手六只在 9 只候选里的位置 [n,6]：亮相过的照实，开局就公开在队里的必选，其余按网络的预测不重复地抽"""
    known, cand = x['cmap'][0].astype(int), x['cand'][0]
    rank = member[0] + rng.gumbel(size=(n, 9))
    public = (x["aid"][0, :, 0] > 0) & (cand > 0) & ~np.isin(np.arange(len(cand)), known)
    if np.count_nonzero(public) > np.count_nonzero(known < 0):
        raise ValueError("公开支援成员超过剩余出战位置")
    rank[:, public] += 1e6
    rank[:, known[known >= 0]] = -np.inf
    rank[:, cand <= 0] = -np.inf            # 没有选人信息时名单是用 0 补的
    hide = np.flatnonzero(known < 0)
    if (np.isfinite(rank[0]).sum()) < len(hide): raise ValueError('对手候选不足')
    slot = np.tile(known, (n, 1))
    slot[:, hide] = np.argsort(-rank, axis=1)[:, :len(hide)]
    return slot


def refit(row, shown, clue, known, both, rng):
    """猜对手一只没亮过的那几招。row 是主流配装（就地改技能），shown 是 5 格里亮过的技能编号（没亮过为 0），clue 是这只的推算依据，
    known 是亮过的招一共缺多少 PP，both 是名单里凑齐的套路给这一只的配招（没有为 None）。返回没亮过的格子各剩几点 {格: 点数}。
    缺口确切知道的，挑加起来最接近的一组；只知道被斯布林蒂同步过、又学得会按缺口加伤害的招，多半是故意带了高 PP 技能。"""
    free, have = [k for k in range(5) if not shown[k]], [int(k) for k in shown if k]
    synced, sure = clue[18] > 0, clue[21] > 0
    cap, rest = clue[19] * 10 if synced else 99, clue[20] * 100 - known
    top = lambda t: [_pp.get(int(t[k]), 0) for k in free]
    want = combos.moves(both, rng, have) if both and rng.random() < .7 else None
    row[1:6] = place(want or row[1:6], shown)
    four, five = se.learnable(int(row[0]), int(row[20]) & 1)
    four = [k for k in four if k not in have]
    if len(four) >= len(free) and (sure or (synced and not want and _lack.intersection(four + five + have) and rng.random() < .7)):
        pick = lambda: place([*rng.permutation(four), five[rng.integers(len(five))] if five else 0], shown)
        miss = lambda t: sum(max(v - cap, 0) for v in top(t))
        if sure: row[1:6] = min((pick() for _ in range(200)), key=lambda t: abs(miss(t) - rest) if synced else 0)
        else: row[1:6] = max((pick() for _ in range(12)), key=miss)
    full = top(row[1:6]); left = [min(v, round(cap)) for v in full]
    need = rest - sum(full) + sum(left) if sure else 0
    for i in np.argsort([-v for v in left], kind='stable'):      # 还差的从剩得多的格子里扣
        d = min(max(round(need), 0), left[i]); left[i] -= d; need -= d
    return dict(zip(free, left))


def place(want, shown):
    """把想带的招填进没亮过的格子，亮过的原位不动。want 末一个是第五技能，前面可以多给。"""
    out, four = [int(k) for k in shown], [int(k) for k in want[:-1] if k and k not in shown]
    for k in range(4):
        if not out[k]: out[k] = four.pop(0) if four else 0
    if not out[4]: out[4] = int(want[-1])
    return out


def restore(net, x, own, side, n, rng, rebuild):
    """n 份假想局面，0 号方是己方。返回 (环境, 对手位置)"""
    aux = forward(net, tensors(x, "cpu"), aux=True)
    stat = clues.DEX[x['pet_id'][0, 1, :, 0]] * np.exp(clues.PRIOR + np.clip(aux[8].numpy()[0, ..., :6], -.8, .8))
    slot = guess(x, aux[3].numpy(), n, rng)
    ids, sm = x['cand'][0][slot], x['pet_id'][0, 1, :, 2]
    seen = x['cmap'][0] >= 0
    if (ids[:, seen] != x['pet_id'][0, 1, seen, 0]).any(): raise ValueError('亮相的精灵和候选名单对不上')
    foe = np.stack([[build(int(i), int(m)) for i, m in zip(row, sm)] for row in ids]).astype(np.int32)
    foe[:, :, 21:23] = x['suit_id'][0, 1]
    confirmed_support = x["aid"][0, slot, 0] > 0
    may_strip = ~seen[None, :] & ~confirmed_support
    foe[may_strip] = combos.strip(foe[may_strip], rng)      # 没亮相的按常见比例猜带不带魂印，亮相后以看到的为准
    shown = np.where(x['sk_id'][0, 1] > 0, _skill[np.maximum(x['sk_id'][0, 1], 0)], 0)
    clue, spare = x['clue'][0].astype(float), {}
    known = np.where(shown != 0, _top[np.maximum(x['sk_id'][0, 1], 0)] - 10. * x['pp'][0, ..., 1], 0).clip(0).sum(-1)
    for k in range(n):
        have = combos.held(_table[ids[k], 0])
        for j in range(6):
            both = have.get(int(foe[k, j, 0]))
            if both or clue[j, 18] > 0 or clue[j, 21] > 0: spare[k, j] = refit(foe[k, j], shown[j], clue[j], known[j], both, rng)
    env = batch(n)
    env.begin_all(np.stack([np.tile(own, (n, 1, 1)), foe], 1).astype(np.int32), np.full((n, 2), 6, np.int32),
                  np.full(n, int(1 - x['g'][0, 4])), int(rng.integers(1 << 32)))
    f, i = np.float32, np.int32
    a = [(x['g'][0], f), (x['pet'][0], f), (x['pet_id'][0], i), (x['sk'][0], f), (x['sk_id'][0], i), (x['msk'][0], f), (x['mem'][0], f), (_top, i),
         (x['fx'][0], f), (x['fx_id'][0], i), (stat, f), (aux[9].numpy()[0, ..., 0], f), (x['sm_cnt'][0], f)]
    a = [np.ascontiguousarray(v, t) for v, t in a]
    for k in range(n):
        s = env.save(k); rebuild(s, *[v.ctypes.data for v in a]); _put_side(s, side); env.load(k, s)
        for j in np.flatnonzero(~seen):         # 没亮相但图标上看得到剩余次数的
            soul, left = int(env.obs['pet_id'][k, 1, 0, j, 2]), x['aid'][0, slot[k, j], 1]
            if confirmed_support[k, j] and soul in AIDS: at, top = AIDS[soul]; L.lib.seer_poke(env._h, k, b'v', 1, int(j), at, top - round(float(left) * top))
        for j in np.flatnonzero(seen):          # 没亮过的招剩几点
            for i, v in spare.get((k, j), {}).items(): L.lib.seer_poke(env._h, k, b'pp', 1, int(j), int(i), int(v))
    if env.check() != (0, 0): raise ValueError('重建的局面没通过引擎自检')
    return env, slot


@torch.inference_mode()
def values(net, x, own, side, cand, slot, choices, worlds, depth, rng, rebuild, alive):
    """每招推 worlds 份、depth 步后的平均赢面（胜 1、平 0.5）[k]，做不出其中一招时返回 None。各招共用同一组对手、随机数和抽样噪声。"""
    k, n = len(choices), worlds
    root, foe = restore(net, x, own, side, n, rng, rebuild); alive()
    sim, seed = batch(n * k), int(rng.integers(1, 2 ** 60))
    for j in range(k): sim.copy_from(root, np.arange(n), np.arange(n) + j * n, seed=seed)
    m = memory(x, cand, slot, np.tile(foe, (k, 1)), n * k)
    obs, f = m.observe(sim.obs)
    first = np.repeat(np.asarray(choices), n)
    if not sim.mask[np.arange(n * k), 0, first].all(): return None
    def policy(rows=None):
        lp, v = forward(net, tensors(obs, "cpu", rows)); alive()
        return continuation_logits(lp, v).numpy()
    p = policy(np.arange(1, 2 * n, 2))          # 对手这一步按猜的配置和看得见的历史作答，各招面对同一个动作
    act = np.stack([first, np.tile((p + rng.gumbel(size=p.shape)).argmax(1), k)], 1)
    for step in range(depth):
        sim.step(act)
        if sim.illegal or sim.check() != (0, 0): raise ValueError('推演中的局面没通过引擎自检')
        m.update(f, m.frame(sim.obs), act); obs, f = m.observe(sim.obs)
        if step + 1 == depth or sim.done.all(): break
        p = policy()
        act = (p + np.tile(rng.gumbel(size=(2 * n, p.shape[1])), (k, 1))).argmax(1).reshape(-1, 2)
    _, v = forward(net, tensors(obs, "cpu", np.arange(0, 2 * n * k, 2))); v = v.softmax(1).numpy()
    q = np.where(sim.done, (sim.info[:, 0] == 0) + .5 * (sim.info[:, 0] == 2), v[:, 0] + .5 * v[:, 1])
    alive()
    if not np.isfinite(q).all(): raise ValueError('推演的赢面不是数')
    return q.reshape(k, n).mean(1)

def snapshot(pos, side, x):
    own = ct.create_string_buffer(_side_size())
    _get_side(pos.env.save(0), side, own)
    return (
        {key: value.numpy().copy() for key, value in x.items()},
        pos.teams[side].copy(), own,
        pos.mem.cand[0, side].copy(), pos.mem.slot[0, side].copy(),
    )


def shortlist(probabilities, base, win, config):
    if not config["low"] < win < config["high"]:
        return []
    order = np.argsort(-probabilities, kind="stable")[:config["choices"]]
    return [
        int(action)
        for action in order
        if probabilities[action] > 1e-6
        and np.log(probabilities[base] / probabilities[action]) < config["gap"]
    ]


def select(choices, q, probabilities, base, config):
    prior = config["prior"] * np.log(probabilities[choices])
    scores = q + prior
    normal = max((value for action, value in zip(choices, q) if action not in RARE), default=np.inf)
    for i, action in enumerate(choices):
        if action in RARE and action != base and q[i] < normal + config["potion"] - 1e-9:
            scores[i] = -np.inf
    first = choices.index(base)
    best = int(scores.argmax())
    return choices[best] if scores[best] - scores[first] > config["margin"] else base


class Deadline(Exception):
    pass


class Rollout:
    """每个策略实例最多保留一项搜索。超时后立即返回原动作。"""

    def __init__(self):
        self.worker = None

    def search(self, net, pos, side, x, output, config):
        base = output["best"]
        report = {"status": "skipped", "policy_best": base}
        if pos.mem.late[0, side] or pos.assumed[side]:
            return report
        probabilities = np.asarray(output["probabilities"])
        choices = shortlist(probabilities, base, output["wdl"][0], config)
        if base not in choices or len(choices) < 2:
            return report
        if self.worker is not None and self.worker.is_alive():
            return report | {"status": "busy"}
        if not AVAILABLE:
            return report | {"status": "unavailable"}
        deadline = time.monotonic() + config["seconds"]
        cancel = threading.Event()
        args = snapshot(pos, side, x)
        rng = np.random.default_rng([pos.seed, pos.turns, side])
        result = []

        def alive():
            if cancel.is_set() or time.monotonic() >= deadline:
                raise Deadline

        def run():
            try:
                q = values(net, *args, choices, config["worlds"], config["depth"], rng, _rebuild, alive)
                result.append(("used", q) if q is not None else ("unavailable", None))
            except Deadline:
                result.append(("timeout", None))
            except Exception:
                result.append(("unavailable", None))

        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()
        self.worker.join(max(0, deadline - time.monotonic()))
        if self.worker.is_alive():
            cancel.set()
            return report | {"status": "timeout"}
        status, q = result[0]
        if q is not None:
            action = select(choices, q, probabilities, base, config)
            output.update(best=action, choice=output["labels"][action])
            report["scores"] = dict(zip(choices, q.tolist()))
        return report | {"status": status}
