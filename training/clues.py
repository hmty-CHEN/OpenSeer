"""从公开信息推算对手看不到的数值：剩余 PP、最大体力、攻防、速度。只用双方看得到的事件和观看者自己的面板，不读对手真值。

都是逐回合累积的依据，按“被观察的那一方”存，另一方是观看者：
spent、vague  每个技能比 PP 上限少了多少、这个数有多不确定（方差）。用过、喝药直接算；技能和魂印造成的增减查 data/pp_shift.json，随机的按期望算并记不确定
body          最大体力：受到的伤害 ÷ 掉的体力比例，相对图鉴标准面板的对数，按掉血比例加权；另一格是权重
power         物攻、物防、特攻、特防：实际伤害 ÷ 按标准面板算的伤害，对数，另一格是次数
odd           特性触发的痕迹，各记次数：该倒没倒只剩一丝血（顽强）、低血量突然回满（回神）、一击远超正常伤害直接打倒（瞬杀）、对面的攻击落空（回避、虚无）
sync          斯布林蒂主动下场把剩余 PP 同步给了这一只：是不是、同步后没亮过的技能大约各剩几点。高 PP 的技能会因此缺一大截
gap           一共缺多少 PP、是不是确切知道。“附加已损失 PP×N 伤害”的招打中一次，看伤害就能反推出总数，之后按用掉和补回的接着算
pace          速度的下界和上界（相对标准面板的对数）及是否有：同先制的两招谁先出手，再按我方速度折算
真正的估计由网络做（net.py 的 Belief），这里只给依据。
"""

import json
from pathlib import Path

import numpy as np

from .data import se

REFILL = {14: 5, 17: 20}  # 动作 → 在场精灵每个技能回多少 PP：龙的振奋药水、普通活力药剂
SHAPES = dict(spent=(5,), vague=(5,), body=(2,), power=(4, 2), pace=(4,), odd=(4,), sync=(2,), gap=(2,))
_skill, _pet = se.skill_table(), se.pet_table()
CAT, TYPE, POWER, FULL, PRIO = _skill[:, 1], _skill[:, 2], _skill[:, 3].astype(np.float32), _skill[:, 4].astype(np.float32), _skill[:, 7]
DEX = np.maximum(_pet[:, 2:8], 1).astype(np.float32)  # 体力 攻 防 特攻 特防 速
# 培养好的精灵比图鉴标准面板高多少（对数，自博弈队伍库的平均）：体力 攻 防 特攻 特防 速。下面各项依据都是相对它的偏差
PRIOR = np.array([0.743, 0.248, 0.396, 0.247, 0.391, 0.239], np.float32)
WIDE = 0.35  # 离常见值太远的多半是暴击、增减伤、回血混进来了，不当依据
CHART = se.type_chart().astype(np.float32)
SIBYL, LINK, XUANWU = 1806, 5019, 2144  # 斯布林蒂的魂印、未来链接（界面有图标）；玄武在场下时主动下场都算驱逐，不同步
UNSEEN, DOUBT, MOST = 5, 16, 40  # 斯布林蒂没亮过的技能按还剩 5 点猜（多数上限就是 5）、方差；没亮过的技能最多按 40 点算


def _lack():
    """按 PP 缺口加固定伤害的招：每缺 1 点加多少。返回 [技能, 2]：按自己缺的、按对面缺的。"""
    e = se.skill_effects()
    out = np.zeros((len(e), 2), np.float32)
    for k, own, foe in ((1737, 1, 0), (1668, 0, 1), (2261, 0, 1), (2024, 1, 1)):
        x = np.where(e[..., 0] == k, e[..., 1], 0).sum(1)
        out[:, 0] += own * x
        out[:, 1] += foe * x
    return out


LACK = _lack()


# 对手的技能石看不出是不是“完美”那一档，双方一律按同一档算（与引擎给对手视角的编号一致）
PUBLIC = np.where(_skill[:, 0] < -20000, np.arange(len(_skill)) - ((-20000 - _skill[:, 0]) & 7), np.arange(len(_skill)))
NIGHTMARE = 81  # 自己中了魇昧就看不到对手的能力等级，这一回合的攻防、速度不记


def _stab():
    part = [set(t[1].split("·")) if t else set() for t in se.TYPES]
    return np.array([[1.5 if a and a <= b else 1.0 for b in part] for a in part], np.float32)


STAB = _stab()
KEYS = 7  # 用的那招：变化期望、方差、归零概率；其余各招：变化期望、方差、归零概率；回满概率


def _shift():
    """技能、魂印对 PP 的影响，按编号存，换引擎也能用。返回四张表：自己用的招、对手用的招、自己的魂印、对手的魂印。"""
    skill, soul = np.zeros((2, len(_skill), KEYS), np.float32), np.zeros((2, 2401, KEYS), np.float32)
    p = Path(__file__).parent / "data/pp_shift.json"
    if p.exists():
        at = {int(k): i for i, k in enumerate(_skill[:, 0])}
        d = json.loads(p.read_text())
        for s in (0, 1):
            for k, v in d["skill"][s].items():
                if int(k) in at:
                    skill[s, at[int(k)]] = v
            for k, v in d["soul"][s].items():
                soul[s, int(k) + 1] = v
    return skill, soul


SHIFT = _shift()


def stage(x):
    return np.where(x >= 0, (2 + x) / 2, 2 / (2 - np.minimum(x, 0)))


def frame(obs):
    """推算要用的公开量，外加各方自己的面板（只在推算对手时当“观看者自己的面板”用）。"""
    own = obs["pet"][:, :, 0]
    ids = np.where(obs["sk_id"][:, :, 0] < 0, -1, PUBLIC[obs["sk_id"][:, :, 0]])
    link = np.zeros(own.shape[:3], bool)
    n, s, k = np.nonzero(obs["fx_id"][:, :, 0] == LINK)
    if len(n):
        at = np.rint(obs["fx"][n, s, 0, k, 16].astype(np.float32) * 6).astype(np.int64) - 1
        link[n, s, np.where(at < 0, own[n, s, :, 2].argmax(-1), at)] = True
    left = np.rint(obs["sk"][:, :, 0, ..., 2].astype(np.float32) * 10)
    return dict(
        base=own[..., 18:23].astype(np.float32) * 500,
        level=np.rint(own[..., 12:17].astype(np.float32) * 6),
        type=obs["pet_id"][:, :, 0, :, 1].copy(),
        soul=obs["pet_id"][:, :, 0, :, 2].copy(),
        ids=ids,
        link=link,
        seen=obs["sk"][:, ::-1, 1, ..., 0] > 0,  # 这一招对面见过没有
        gap=np.where(ids > 0, np.maximum(FULL[np.maximum(ids, 0)] - left, 0), 0).sum(-1),
        blind=own[..., NIGHTMARE] > 0,
    )


def update(m, a, b, action, done, atk, deal, on):
    """m 是 Memory。done 真的出了手，atk 打出了攻击，deal 攻击伤害，on 行动时在场的是谁。"""
    n, s = m.ix
    fa, g = a["clue"], b["g"]
    phase = a["act_phase"][:, None]
    alive = phase & ~b["dead"][on]
    k = np.where(done, fa["ids"][on + (np.where(action < 5, action, 0),)], 0)
    k = np.maximum(k, 0)
    pet = np.maximum(a["pid"][on], 0)
    other = lambda x: x[:, ::-1]
    clear = ~a["clue"]["blind"][on]  # 看得见对面的能力等级
    level, base, kind = fa["level"][on], fa["base"][on], fa["type"][on]

    # PP
    ids = fa["ids"][on]
    top = FULL[np.maximum(ids, 0)]
    for act, v in REFILL.items():
        m.spent[on] -= v * (phase & (action == act))[..., None]
    m.spent[on] = np.clip(m.spent[on], 0, top)
    for act, v in REFILL.items():
        x = v * (phase & (action == act))
        m.gap[on + (0,)] = np.maximum(m.gap[on + (0,)] - 5 * x, 0)
        m.sync[on + (1,)] = np.minimum(m.sync[on + (1,)] + x, MOST)
    used = done[..., None] & (np.arange(5) == action[..., None])
    _hop(m, a, b, action, phase, on)
    m.spent[on] += used
    # 打出了按缺口算的伤害：缺多少已经摆在明面上。取的是出手那一刻的真值，和从伤害反推的一致
    told = done & (LACK[k, 0] > 0) & (g[..., 11] > 0) & (other(g[..., 7] + g[..., 8]) > 0)
    m.gap[on + (0,)] = np.where(told, fa["gap"][on] + 1, m.gap[on + (0,)] + done)
    m.gap[on + (1,)] = np.where(told, 1, m.gap[on + (1,)])
    skill, soul = SHIFT
    e = skill[0][k] * done[..., None] + skill[1][other(k)] * other(done)[..., None]
    sm = fa["soul"][on] + 1
    e = (e + (soul[0][sm] + soul[1][other(sm)]) * phase[..., None])[..., None, :]
    pick = lambda i: np.where(used, e[..., i], e[..., i + 3])
    mean, var, zero, full = pick(0), pick(1), pick(2).clip(0, 1), e[..., 6].clip(0, 1)
    left = np.clip(top - m.spent[on] + mean, 0, top)
    m.vague[on] = np.minimum((m.vague[on] + var) * (1 - zero) * (1 - full) + left**2 * zero * (1 - zero) + (top - left) ** 2 * full * (1 - full), 400)
    m.spent[on] = top - np.clip(left * (1 - zero) * (1 - full) + top * full, 0, top)
    m.gap[on + (0,)] = np.maximum(m.gap[on + (0,)] - mean.sum(-1), 0) * (1 - full[..., 0])
    m.gap[on + (1,)] *= 1 - full[..., 0]
    m.sync[on + (1,)] = np.clip((m.sync[on + (1,)] + e[..., 0, 3]) * (1 - e[..., 0, 5].clip(0, 1)), 0, MOST) * (1 - full[..., 0]) + MOST * full[..., 0]

    # 最大体力
    taken = other(deal) + g[..., 7] + g[..., 8]
    drop = a["ratio"][on] - b["ratio"][on]
    ok = alive & (drop > 0.03) & (taken > 0.02)
    x = np.log(np.maximum(taken, 1e-3) * 1000 / np.maximum(drop, 1e-3) / DEX[pet, 0]) - PRIOR[0]
    ok &= np.abs(x) < WIDE
    m.body[on] += np.stack((x, np.ones_like(x)), -1) * np.where(ok, drop, 0)[..., None]

    # 攻防：同一次攻击，既说明打的一方攻击多高，也说明挨的一方防御多高
    phys = CAT[k] == 0
    hit = atk & (deal > 0.005) & (deal < 2.99) & (POWER[k] > 0)
    ai, di = np.where(phys, 0, 2), np.where(phys, 1, 3)
    row = lambda x, i: np.take_along_axis(x, i[..., None], -1)[..., 0]
    A = row(base, ai) * stage(row(level, ai))
    lvl = level[:, ::-1]
    D = row(base[:, ::-1], di) * stage(row(lvl, di))
    A0 = DEX[pet, 1 + ai] * stage(row(level, ai))
    D0 = DEX[other(pet), 1 + di] * stage(row(lvl, di))
    mult = STAB[TYPE[k], np.maximum(kind, 0)] * CHART[TYPE[k], np.maximum(other(kind), 0)] * 0.925
    expect = lambda x, y: np.maximum((0.84 * POWER[k] * x / np.maximum(y, 1) + 2) * mult, 1)
    hit &= mult > 0
    seen_by_foe, seen_by_me = other(clear), clear  # 打的一方由对面推，挨的一方由打的那方推
    r = np.log(np.maximum(deal * 1000, 1) / expect(A0, D)) - PRIOR[1 + ai]  # 打的一方：用挨打方自己的真防御
    np.add.at(m.power, on + (ai,), np.stack((r, np.ones_like(r)), -1) * (hit & seen_by_foe & (np.abs(r) < WIDE))[..., None])
    r = -np.log(np.maximum(deal * 1000, 1) / expect(A, D0)) - PRIOR[1 + di]  # 挨的一方：用打的那方自己的真攻击
    np.add.at(m.power, (n, 1 - s, other(on[2]), di), np.stack((r, np.ones_like(r)), -1) * (hit & seen_by_me & (np.abs(r) < WIDE))[..., None])

    # 特性触发的痕迹
    was, now = a["ratio"][on], b["ratio"][on]
    hurt = phase & (other(deal) > 0)
    slay = hit & other(phase & b["dead"][on]) & (deal * 1000 > 4 * expect(A0 * np.exp(PRIOR[1 + ai]), D)) & seen_by_foe
    miss = other(done & (CAT[k] < 2) & (g[..., 11] == 0))
    m.odd[on] += np.stack((hurt & (now > 0) & (now < 0.004) & (was > 0.02), hurt & (was < 0.6) & (now > 0.99), slay, miss & phase), -1)

    # 速度
    first = g[..., 9] > 0
    ok = done & other(done) & (PRIO[k] == PRIO[other(k)]) & (first != other(first)) & other(clear)
    mine = other(base[..., 4] * stage(level[..., 4]))  # 观看者这回合的实际速度
    x = np.log(np.maximum(mine, 1) / stage(level[..., 4]) / DEX[pet, 5]) - PRIOR[5]
    ok &= np.abs(x) < WIDE
    p = m.pace[on]
    lo, hi, has_lo, has_hi = np.moveaxis(p, -1, 0)
    up, down = ok & first, ok & ~first
    lo = np.where(up, np.where(has_lo > 0, np.maximum(lo, x), x), lo)
    has_lo = np.where(up, 1, has_lo)
    hi = np.where(down, np.where(has_hi > 0, np.minimum(hi, x), x), hi)
    has_hi = np.where(down, 1, has_hi)
    clash = (has_lo > 0) & (has_hi > 0) & (lo > hi)  # 有先制类效果掺进来才会矛盾：信最近一次
    has_lo, has_hi = np.where(clash & down, 0, has_lo), np.where(clash & up, 0, has_hi)
    m.pace[on] = np.stack((lo * has_lo, hi * has_hi, has_lo, has_hi), -1)


def _hop(m, a, b, action, phase, on):
    """斯布林蒂主动换下：换上的那只每一格 PP 压到不超过斯布林蒂同一格剩的。对面没见过的格子只按常见值猜。"""
    n, s = m.ix
    fa = a["clue"]
    to = np.where((action >= 5) & (action <= 10), action - 5, 0)
    now = n, s, to
    hop = phase & (action >= 5) & (action <= 10) & (b["act"] == to) & (fa["soul"][on] == SIBYL) & fa["link"][now] & ~a["dead"][now]
    hop &= ~((fa["soul"] == XUANWU) & ~a["dead"]).any((1, 2))[:, None]
    if not hop.any():
        return
    src, seen = fa["ids"][on], fa["seen"][on]
    rest = np.where(seen, np.maximum(FULL[np.maximum(src, 0)] - m.spent[on], 0), UNSEEN)
    doubt = np.where(seen, m.vague[on], DOUBT)
    top = FULL[np.maximum(fa["ids"][now], 0)]
    at = hop[..., None]
    m.spent[now] = np.where(at, np.maximum(top - rest, 0), m.spent[now])
    m.vague[now] = np.where(at, np.where(rest < top, doubt, 0), m.vague[now])
    m.sync[now] = np.where(at, np.stack((np.ones_like(rest[..., 0]), rest.mean(-1)), -1), m.sync[now])
    m.gap[now] = np.where(at, 0, m.gap[now])


def show(m, ids, seen, known):
    """给网络的样子，对手一侧。pp [N,2,6,5,3]：剩余比例、点数/10、误差/10；clue [N,2,6,22]。没亮过的为 0。
    clue 末 4 格：PP 被斯布林蒂同步过、没亮过的技能大约各剩几点/10、一共缺多少 PP/100（不确切时只数亮过的）、缺口是否确切。"""
    foe = lambda x: x[:, ::-1]
    top = np.where(seen, FULL[np.maximum(ids, 0)], 0)
    rest = np.maximum(top - foe(m.spent), 0)
    pp = np.stack((rest / np.maximum(top, 1), rest / 10, np.sqrt(foe(m.vague)) / 10 * seen), -1)
    w, c = foe(m.body), foe(m.power)
    clue = np.concatenate(
        (w[..., :1] / np.maximum(w[..., 1:], 1e-3), np.minimum(w[..., 1:], 2), c[..., 0] / np.maximum(c[..., 1], 1), np.minimum(c[..., 1], 5) / 5, foe(m.pace), np.minimum(foe(m.odd), 5) / 5), -1
    )
    y, q = foe(m.sync), foe(m.gap)
    lack = np.where(q[..., 1] > 0, q[..., 0], (top - rest).sum(-1))
    clue = np.concatenate((clue, np.stack((y[..., 0], y[..., 1] / 10, np.minimum(lack, 200) / 100, q[..., 1]), -1)), -1) * known[..., None]
    return pp.astype(np.float16), clue.astype(np.float16)
