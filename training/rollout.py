"""基于单方观测的短推演。每个候选动作使用相同的随机局面。"""

import ctypes as ct
from functools import lru_cache
import threading
import time

import numpy as np
import torch

from . import clues
from .data import C, L, POTS, se
from .draft import continuation_logits
from .memory import Memory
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
    m.pace[:, 1], m.odd[:, 1] = c[..., 10:14], c[..., 14:] * 5
    return m


def guess(x, member, n, rng):
    """对手六只在 9 只候选里的位置 [n,6]：亮相过的照实，其余按网络的预测不重复地抽"""
    known, cand = x['cmap'][0].astype(int), x['cand'][0]
    rank = member[0] + rng.gumbel(size=(n, 9))
    rank[:, known[known >= 0]] = -np.inf
    rank[:, cand <= 0] = -np.inf            # 没有选人信息时名单是用 0 补的
    hide = np.flatnonzero(known < 0)
    if (np.isfinite(rank[0]).sum()) < len(hide): raise ValueError('对手候选不足')
    slot = np.tile(known, (n, 1))
    slot[:, hide] = np.argsort(-rank, axis=1)[:, :len(hide)]
    return slot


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
    env = batch(n)
    env.begin_all(np.stack([np.tile(own, (n, 1, 1)), foe], 1).astype(np.int32), np.full((n, 2), 6, np.int32),
                  np.full(n, int(1 - x['g'][0, 4])), int(rng.integers(1 << 32)))
    f, i = np.float32, np.int32
    a = [(x['g'][0], f), (x['pet'][0], f), (x['pet_id'][0], i), (x['sk'][0], f), (x['sk_id'][0], i), (x['msk'][0], f), (x['mem'][0], f), (_top, i),
         (x['fx'][0], f), (x['fx_id'][0], i), (stat, f), (aux[9].numpy()[0, ..., 0], f), (x['sm_cnt'][0], f)]
    a = [np.ascontiguousarray(v, t) for v, t in a]
    for k in range(n):
        s = env.save(k); rebuild(s, *[v.ctypes.data for v in a]); _put_side(s, side); env.load(k, s)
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
