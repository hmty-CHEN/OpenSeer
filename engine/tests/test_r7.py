"""r7 复核（观测、合法掩码）：81 只新精灵的计数槽都登记了、不给的槽不影响走向；效果参数里的隐藏量对不该知道的一方清零；合法掩码与引擎接受的动作一致。"""
import functools
import json
import pathlib

import numpy as np
from seer_env import *
from seer_env import _lib as L

import test_obs as T

ROOT = pathlib.Path(__file__).resolve().parent.parent
NEW = sorted(json.loads((ROOT.parent / "training/data/tier.json").read_text())["新增"])
# (效果号, 1=持有方视角清零 0=对手视角清零, 参数位)
SECRET = [(4512, 0, 1), (5020, 0, 0x7f), (5456, 0, 1), (2213, 0, 1), (4128, 0, 1), (2312, 0, 1), (5018, 1, 1), (5431, 1, 0x1f)]


@functools.cache
def news(seed, N):
    assert len(NEW) == 81
    s, n = random_teams(1024, mode='狂野', pets=NEW, weighted=False, seed=seed, awakened=.5, traits=PVP_TRAITS)
    for i, k in enumerate(NEW):                                    # 每只至少首发一次
        t, _ = team([k]); s[i, 0] = t[0]
    return s, n


def test_new_pet_counters_declared():
    f, dp, ds = T.offs(); known = {i: {x[0] for x in counter_rows(i)} for i in range(1, L.N_SOULMARK)}
    bad, seen = set(), set(); N = 162
    for seed in (1, 2, 3):
        e = BatchEnv(N, 2, teams=news(seed, N), items=5, info='full'); e.reset(seed); r = np.random.default_rng(seed); buf = np.zeros((N, L.STATE_SIZE), np.uint8)
        for t in range(80):
            e.step(e.random_actions(r).copy()); assert e.illegal == 0
            if t % 2: continue
            T.saves(e, buf)
            for q in (0, 1):
                for p in range(6):
                    sm = T.i16(buf, f['sm'] + q * ds + p * dp)[:, 0]; seen |= set(sm.tolist())
                    for i, k in zip(*np.nonzero(T.i16(buf, f['v'] + q * ds + p * dp, 22))):
                        if int(k) not in known.get(int(sm[i]), ()): bad.add((int(sm[i]), int(k)))
    assert not bad, f'没登记的槽 (魂印, 槽)：{sorted(bad)}'
    assert len(seen) > 75, len(seen)


def test_new_pet_hidden_slots_do_not_matter():
    old = T.random_teams
    T.random_teams = lambda n, **kw: old(n, **{**kw, 'pets': NEW, 'mode': '狂野', 'weighted': False, 'placeholder': 0})
    try:
        bad, done = T.hidden_slots_do_not_matter(11)
    finally:
        T.random_teams = old
    assert not bad, f'(编号，负数为套装；槽)：{sorted(bad)}'
    assert len(done) > 40, len(done)


def test_secret_fx_args_are_masked():
    """效果参数里的绝对体力、PP、能力值只给该知道的一方。随机对局里每次出现都核对；五个参数在 fx 行的 8～15 位。"""
    hit = {}
    for seed in (3, 4, 5):
        e = BatchEnv(512, 4, teams=random_teams(1024, mode='狂野', weighted=False, seed=seed, awakened=.6, traits=PVP_TRAITS), items=5); e.reset(seed); r = np.random.default_rng(seed)
        for _ in range(100):
            o = e.step(e.random_actions(r).copy())[0]
            for eid, own, mask in SECRET:
                cols = [8 + j for j in range(7) if mask >> j & 1] + ([15] if mask & 1 else [])
                for view in (0, 1):
                    for side in (0, 1):                                  # 0=视角方自己身上的，1=对手身上的
                        rows = o['fx_id'][:, view, side] == eid
                        if not rows.any(): continue
                        x = o['fx'][:, view, side][rows]
                        if (side == 0) == bool(own):
                            assert (x[:, cols] == 0).all(), (eid, view, side)
                        else:
                            hit[eid] = hit.get(eid, 0) + int((x[:, cols] != 0).any(1).sum())
    print('    见到过的带隐藏参数的效果（另一侧仍可见的行数）：', hit)
    assert len([k for k in hit if hit[k]]) >= 3, hit


def test_mask_matches_engine():
    """掩码之外的动作引擎一律拒收、掩码之内的接受；掩码与观测里的技能可用标记、药剂数量、存活位一致。"""
    s, n = news(6, 162); r = np.random.default_rng(6); steps = rejected = 0
    for g in range(81):
        a, b = list(s[g][:n[g]]), list(s[(g + 40) % 81][:n[(g + 40) % 81]])
        d = Battle(a, b, host=g % 2, seed=g)
        for _ in range(60):
            if d.over: break
            m = d._m.copy()
            act = [int((r.random(m.shape[1]) * m[k]).argmax()) for k in range(2)]
            if _ % 4 == 0:
                for k in range(2):
                    for x in np.flatnonzero(~m[k].astype(bool)):
                        pair = list(act); pair[k] = int(x); before = d.save().raw
                        try:
                            d.step(*pair); raise AssertionError(('掩码外的动作被接受', g, k, x))
                        except ValueError:
                            rejected += 1
                        assert d.save().raw == before
            d.step(*act); steps += 1
    e = BatchEnv(162, 2, teams=None, items=5); e.reset(1)
    for i in range(162): e.begin(i, (s[i], int(n[i])), (s[(i + 40) % 162], int(n[(i + 40) % 162])), i % 2, i)
    x = e.obs
    for t in range(100):
        m = x['mask'].astype(bool); act_phase = x['g'][:, :, 1] > 0
        own = x['pet'][:, :, 0]; cur = own[..., 2].argmax(-1); i, v = np.indices(cur.shape)
        sk = x['sk'][i, v, 0, cur]
        assert not (act_phase[..., None] & (sk[..., 3] > 0) & ~m[..., :5]).any(), (t, '观测里能用的技能掩码不给')
        assert not (m[..., :5] & (sk[..., 0] == 0)).any(), (t, '掩码给了不存在的技能')
        assert not (m[..., 5:11] & ((own[..., 0] == 0) | (own[..., 3] > 0) | (own[..., 2] > 0))).any(), (t, '换到不存在、阵亡或在场的精灵')
        assert not (m[..., 12:15] & (x['g'][:, :, 39:42] <= 0)).any(), (t, '药剂用完仍可选')
        e.step(e.random_actions(r).copy()); assert e.illegal == 0; assert e.check()[0] == 0
    print(f'    单局逐步核对 {steps} 步，掩码外动作拒收 {rejected} 次')
