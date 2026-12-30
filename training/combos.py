"""人类常用的套路、配合阵容：哪几只一起带、谁首发、各自怎么配招。清单在 data/combos.json，加一条就能用。

weight  抽到的相对多少；pets 按出战先后写，第一只首发
must    必带的技能；any 从这里补满前四格；fifth 第五技能；adv 用不用觉醒形态（不写按默认）；build 直接指定培养（性格、努力、刻印等）
"""

import json
from pathlib import Path

import numpy as np

_data = json.loads((Path(__file__).parent / "data/combos.json").read_text())
SHARE, FORCE = _data["share"], _data["force"]  # 每一方临时换进一套的概率；换进后不经选人网络、直接上场并按写好的先后出战的概率
LIST = _data["combos"]
BARE = {int(k): v for k, v in _data["bare"].items()}  # 常有人故意不带魂印的精灵 {编号: 每局不带的概率}
_cum = np.cumsum([c.get("weight", 1) for c in LIST])


def draw(rng):
    return LIST[min(int(np.searchsorted(_cum, rng.random() * _cum[-1], "right")), len(LIST) - 1)]


def moves(p, rng, keep=()):
    """这一只的五个技能。keep：已经知道带了的，优先放进去。没写配招的返回 None。"""
    if not p.get("must") and not p.get("any"):
        return None
    five = p.get("fifth") or []
    four = [k for k in dict.fromkeys([*(k for k in keep if k not in five), *p.get("must", [])])][:4]
    more = [k for k in p.get("any", []) if k not in four]
    four += [int(k) for k in rng.permutation(more)[: 4 - len(four)]]
    if len(four) < 4:
        return None
    last = [k for k in five if k in keep] or five
    return [*(int(k) for k in rng.permutation(four)), int(last[rng.integers(len(last))]) if last else 0]


def strip(specs, rng):
    """按 BARE 给配置去掉魂印，直接改 specs [..., 36]（第 20 列加 2）。"""
    for k, p in BARE.items():
        at = specs[..., 0] == k
        specs[..., 20][at] |= 2 * (rng.random(int(at.sum())) < p).astype(specs.dtype)
    return specs


def held(ids):
    """名单里凑齐了的套路 {精灵编号: 那一只的条目}。"""
    ids = {int(k) for k in ids}
    return {p["id"]: p for c in LIST if {p["id"] for p in c["pets"]} <= ids for p in c["pets"]}
