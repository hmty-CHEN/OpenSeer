"""六项单项异常抗性＋5% 全抗：升级预算、配置补齐，以及引擎里看单项抗性的效果。"""
import numpy as np
from seer_env import GEMS, TRAITS, Battle, PETS, ST, ST_CLASS, custom_skill, default_build, default_moves, full_res, loadout, random_build, random_gems, random_res, res_cost, spec
from seer_env.gear import RES_CTRL, RES_FACE, RES_WEAK, _GEM_W, _builds

SIX = {'害怕': 55, '睡眠': 18, '疲惫': 10, '烧伤': 10, '冻伤': 10, '中毒': 10}
N = 11


def attr(k, eff=(), **kw): return custom_skill(k, '属性', 0, eff, **kw)


def test_budget():
    assert [res_cost(v) for v in (10, 18, 55)] == [0, 20, 180] and res_cost(39) + res_cost(37) == 200            # 55/18/10 和记录里的 39/37 都正好花光 200
    assert RES_FACE[0] == 10 and RES_FACE[-1] == 55 and len(RES_FACE) == 31
    assert full_res({'害怕': 55, '睡眠': 18}) == {'害怕': 55, '睡眠': 18, '疲惫': 10, '烧伤': 10, '冻伤': 10, '中毒': 10}
    assert list(full_res({'麻痹': 55}).values()) == [55, 18, 10, 10, 10, 10] and full_res(SIX) == SIX
    assert list(full_res({'害怕': 39, '睡眠': 37}).values()) == [39, 37, 10, 10, 10, 10]
    assert set(k for k, _ in RES_CTRL) <= {k for k, c in ST_CLASS.items() if c == '控制'} and set(k for k, _ in RES_WEAK) <= {k for k, c in ST_CLASS.items() if c == '弱化'}


def test_random_res():
    r = np.random.default_rng(3); xs = [random_res(r) for _ in range(3000)]
    for x in xs:
        c = [ST_CLASS[k] for k in x]; assert c == ['控制'] * 3 + ['弱化'] * 3 and min(x.values()) >= 10 and 180 <= sum(res_cost(v) for v in x.values()) <= 200
    top = sum(max(x.values()) == 55 for x in xs) / len(xs); assert .75 < top < .85
    assert sum(ST_CLASS[max(x, key=x.get)] == '控制' for x in xs) > .7 * len(xs)


def test_builds_are_full():
    r = np.random.default_rng(0)
    for p in list(PETS)[1:40] + list(_builds()):
        for b in (default_build(p), random_build(p, r, vary=1.)):
            x = b['status_res']; assert len(x) == 6 and sum(res_cost(v) for v in x.values()) <= 200, (p, x)
    s = loadout(4930); assert s[17] == 5 and all(s[28:34])


def test_single_roll():
    for name, stay in (('害怕', True), ('石化', False)):                          # 单独列出的只看自己的数值；没列出的看全抗
        b = Battle([spec(0, status_res=SIX, res=(0, 0, 0, 0, 0, 100))], [spec(0)]); b.op('inflict', 0, ST[name], 2); assert bool(b.status(0, name)) == stay
    hit = 0
    for s in range(400):
        b = Battle([spec(0, status_res=SIX, res=(0, 0, 0, 0, 0, 5))], [spec(0)], det=False, seed=s); b.op('inflict', 0, ST['害怕'], 2); hit += b.status(0, '害怕') == 0
    assert 190 < hit < 250


def test_gem_ignores_small_resist():
    def land(gem, name, rs, all_):
        n = 0
        for s in range(60):
            b = Battle([spec(0, skills=[attr(0, [(936, 80, 0, 1)] if name == '麻痹' else [])], gems=[gem], stats=[2000, 300, 300, 300, 300, 400])], [spec(0, skills=[attr(1)], status_res=rs, res=(0, 0, 0, 0, 0, all_), stats=[2000, 300, 300, 300, 300, 100])], det=False, seed=s)
            b.step(0, N); n += b.status(1, name) > 0
        return n
    assert land('秘咒', '麻痹', {'麻痹': 18}, 5) == 60 and land('秘咒', '麻痹', {'害怕': 55}, 25) == 60     # 单项 18% 和全抗都忽略
    assert land('秘咒', '麻痹', {'麻痹': 55}, 5) < 50


def test_fire_mark_top_only():
    for name, stay in (('害怕', False), ('睡眠', True), ('烧伤', True)):
        b = Battle([spec(0, status_res=SIX)], [spec(0)]); b.op('turns_fx', 0, 4123, 5); b.op('inflict', 0, ST[name], 2); assert bool(b.status(0, name)) == stay
    b = Battle([spec(0, status_res=SIX | {'睡眠': 55})], [spec(0)]); b.op('turns_fx', 0, 4123, 5); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕')     # 并列：没有唯一最高


def test_2344_top_to_full():
    b = Battle([spec(0, skills=[attr(0, [(2344,)])]), spec(3311, status_res=SIX, res=(0, 0, 0, 0, 0, 5))], [spec(0)]); b.step(0, N)
    assert [b.get('rs_v', 0, 1, k) for k in range(6)] == [100, 18, 10, 10, 10, 10] and [b.get(k, 0, 1) for k in ('r_ctl', 'r_weak', 'r_all')] == [0, 0, 0]


def test_bao_cuts_singles():
    b = Battle([spec(0, skills=[attr(0)]), spec(4853)], [spec(0, skills=[custom_skill(1, '物理', 20, [(968, 20, 0)])], status_res=SIX, res=(0, 0, 0, 0, 0, 5))]); b.step(N, 0)
    assert b.fx(1, 4426) and [b.get('rs_v', 1, -1, k) for k in range(6)] == [55, 0, 0, 0, 0, 0] and b.get('r_all', 1) == 0


def test_ward_hits_right_slot():
    seen = 0
    for s in range(200):
        b = Battle([spec(3791, skills=[attr(0, [(2463,)]), attr(1, [(14, 100)])], stats=[2000, 300, 300, 300, 300, 400])], [spec(0, skills=[attr(2)], stats=[2000, 300, 300, 300, 300, 100], status_res=SIX, res=(0, 0, 0, 0, 0, 5))], det=False, seed=s)
        b.step(1, 0); v = [b.get('rs_v', 1, -1, k) for k in range(6)]
        if b.status(1, '诅咒'): seen += 1; assert v == [55, 18, 10, 10, 0, 10], v             # 冻伤那一项扣，不是第一个 10%
        else: assert v == list(SIX.values())
    assert 5 < seen < 45


def test_random_gems_and_traits():
    r = np.random.default_rng(5); seen, traits = {}, {}
    assert {n for w in _GEM_W for n, _ in w} - {'主攻'} <= set(GEMS) and all(len(b['gems'] or {}) <= 3 for b in _builds().values())
    for p in list(PETS)[1:]:
        for _ in range(12):
            g = random_gems(p, default_moves(p), r); assert 1 <= len(g) <= 3 and set(g.values()) <= set(GEMS)
            for x in g.values(): seen[x] = seen.get(x, 0) + 1
            b = random_build(p, r, vary=.5); traits[b['trait']] = traits.get(b['trait'], 0) + 1; loadout(p, b)
    n = sum(seen.values()); assert len(seen) >= 34 and .25 < seen['威力'] / n < .5 and seen['真伤'] / n > .06, seen
    n = sum(traits.values()); assert len(traits) > 25 and .5 < traits['坚硬'] / n < .75 and set(traits) <= set(TRAITS), traits
