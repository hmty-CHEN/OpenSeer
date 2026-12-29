"""配招与技能石：可学名单、合法性检查、随机换招、技能石的威力/PP/命中/本系加成/完美效果。规则依据：BWIKI 对战机制、opus367907821998507878、cv12753609、cv34855856、moveStones.json。"""
import numpy as np
from seer_env import *
from seer_env import custom_skill
from seer_env.data import SKILL_INDEX, skill_table, ROSTER
from seer_env.moves import is_stone
from test_g1 import N, FAST, SLOW, TY
REAL = [i for i in PETS if i and not PETS[i].get('tail')]
def why(pet, ks, adv=0): return check_moves(pet, ks, adv)
def raises(f, *a, **k):
    try: f(*a, **k)
    except AssertionError as e: return str(e)
    raise RuntimeError('没有报错')


def test_defaults_and_lists():
    st = skill_table(); awk = set(implemented(awakened=True))
    for i in REAL:
        assert why(i, PETS[i]['skills']) == '', i
        if i in awk: assert why(i, PETS[i]['skills_adv'], 1) == '', i
        four, five = learnable(i, 1); assert not set(four) & set(five) and all(k in SKILL_INDEX for k in four + five); assert set(PETS[i]['alts'] + PETS[i]['alts_adv']) <= set(four)
        for k in four + five: r = st[SKILL_INDEX[k]]; assert r[10] == r[20], (PETS[i]['name'], move_name(k))          # 全部可学技能的每个效果都有代码


def test_check():
    p = 4186; d = PETS[p]['skills']; adv = PETS[p]['learn_adv'][0]; s = stone('火')
    assert '不能放第 1 位' in why(p, [d[4], *d[1:4], 0]) and '不能放第 5 位' in why(p, d[:3] + [0, d[3]]) and '重复' in why(p, [d[0], d[0], *d[2:]])
    assert '学不会' in why(p, [27047, *d[1:]]) and '没有收录' in why(p, [999999, *d[1:]]) and '进阶' in why(p, [adv, *d[1:]]) and why(p, [adv, *d[1:]], 1) == ''
    assert why(p, [s, *d[1:]]) == '' and '前四位' in why(p, d[:4] + [s]) and '最多一颗' in why(p, [s, stone('水'), *d[2:]]) and why(p, [d[0], 0, 0, 0, 0]) == '' and '最多 5 个' in why(p, d + [d[0]])
    assert '学不会' in raises(loadout, p, skills=[27047, *d[1:]]) and '没有收录' in raises(spec, p, skills=[999999]) and raises(stone, '草火')
    assert loadout(p, {'skills': ['王·真龙贯云', '火石-S-特殊-速度', *d[1:3], '王·荒合归心']})[1:6].tolist() == [34899, stone('火', 'S', '特殊', '速度'), *d[1:3], 37295]
    assert '进阶' in raises(loadout, p, {'skills': [adv, *d[1:]]}) and loadout(p, {'skills_adv': [adv, *d[1:]]}, adv=1)[1] == adv


def test_random_moves():
    r = np.random.default_rng(0); st = skill_table(); cat = lambda k: st[SKILL_INDEX[k]][1]
    for i in REAL:
        for adv in {0, int(bool(PETS[i]['skills_adv']))}:
            for kw in ({}, {'swap': 1, 'fifth': 1, 'stones': 1}, {'wild': 1}):
                for _ in range(4):
                    k = random_moves(i, r, adv, **kw); assert why(i, k, adv) == '', (i, k, why(i, k, adv))
                    if any(x and cat(x) < 2 for x in PETS[i]['skills_adv' if adv and PETS[i]['skills_adv'] else 'skills'][:4]): assert any(x and cat(x) < 2 for x in k[:4])
    b = Box(variants=4, tiers=(1, 1, 1), awakened=True, moves=1, wild=.2); assert len({tuple(b.specs(k)[1:6]) for k in np.flatnonzero(b.group == b.group[0])}) >= 3
    for k in range(0, b.K, 7): v = b.specs(k); assert why(int(v[0]), v[1:6] if v[1:6].any() else default_moves(int(v[0]), v[20]), int(v[20])) == '' and len(b.moves(k)) == 5
    s, n = random_teams(300, extras=.6, stones=.3, wild=.1, awakened=.3); assert all(why(int(v[0]), v[1:6], int(v[20])) == '' for v in s.reshape(-1, 36)); assert .15 < np.mean([(v[1:6] < -20000).any() for v in s.reshape(-1, 36)]) < .4
    g, _ = geared_teams(*random_teams(20), moves=1); assert len({tuple(v[1:6]) for v in g.reshape(-1, 36)}) > 20


def test_stone_table():                                             # 105 种：21 系 × D C B A S
    st = skill_table(); assert len(ROSTER['stones']) == 105 and len(STONE_TYPES) == 21
    for t in STONE_TYPES:
        for lv, pw, pp in zip('DCBAS', (40, 60, 90, 120, 160), (30, 25, 15, 5, 2)):
            for c in ('物理', '特殊'):
                for e in range(8):
                    r = st[SKILL_INDEX[stone(t, lv, c, e)]]; assert (r[1], r[3], r[4], r[5], r[6], r[7], r[8], r[10]) == (['物理', '特殊'].index(c), pw, pp, 100, 0, 0, 1, (e > 0) + (e == 1 and t == '机械')) and TYPES[r[2]][1] == t
    assert move_name(stone('火', 'S', '特殊', '速度')) == '火石之力-S（特殊·完美速度）' and move_name(stone('水')) == '水石之力-S（物理）'


def use(k, me=0, foe=0, n=1, det=True, seed=1, pre=None):
    b = Battle([spec(me, skills=[k, -1], stats=FAST)], [spec(foe, stats=(3000, 300, 200, 300, 200, 50))], det=det, seed=seed)
    if pre: pre(b)
    for _ in range(n): b.step(0, N)
    return b


def test_stone_battle():
    base = custom_skill(0, '物理', 160); d0 = 3000 - use(base).hp(1); assert 3000 - use(stone('电')).hp(1) == d0 or '电' not in TY
    if {'火', '草'} <= set(TY):                                       # 本系 1.5 倍；非本系没有
        g = lambda k, m: next(l for l in use(k, me=m).log.split('\n') if '初伤' in l); assert '本系 1.5' in g(stone('火'), TY['火']) and '本系 1.0' in g(stone('水'), TY['火'])
    b = use(stone('火'), n=2); assert b.pp(0)[0] == 0 and 0 not in b.legal(0)
    miss = sum('未命中' in use(stone('火'), det=False, seed=s, pre=lambda b: b.set_stages(0, [0, 0, 0, 0, 0, -6])).log for s in range(60)); assert miss > 20       # 不是必中
    b = use(stone('火', perfect=0), det=False); assert not b.statuses(1)


def test_perfect_effects():
    def rate(k, f, n=700): return sum(bool(f(use(k, det=False, seed=s))) for s in range(n)) / n
    for t, st, p in (('草', '中毒', .15), ('水', '冻伤', .15), ('冰', '冻伤', .15), ('火', '烧伤', .15), ('电', '麻痹', .10), ('超能', '混乱', .15), ('光', '睡眠', .10), ('暗影', '害怕', .10), ('神秘', '疲惫', .10), ('次元', '瘫痪', None), ('远古', '流血', None)):
        q = rate(stone(t, 'D', perfect=1), lambda b: b.status(1, st)); assert (0 < q < .3) if p is None else abs(q - p) < .05, (t, q)
    for i, e in enumerate(PERFECT[2:]): q = rate(stone('草', 'D', perfect=e), lambda b: b.stages(0)[i if i < 5 else 5] == 1); assert abs(q - .15) < .05, (e, q)


def test_stone_not_sealed():                                        # 完美技能石的特效不受“攻击技能命中效果失效”影响
    n = {}
    for name, k in (('石', stone('草', 'D', perfect=1)), ('普通', custom_skill(4, '物理', 40, effects=[(11, 15)]))):
        c = 0
        for s in range(400):
            b = Battle([spec(0, skills=[k], stats=FAST)], [spec(0, stats=(3000, 300, 200, 300, 200, 50))], det=False, seed=s); b.op('count_fx', 1, 4237, 5); b.step(0, N); c += b.status(1, '中毒') > 0
        n[name] = c / 400
    assert abs(n['石'] - .15) < .06 and n['普通'] == 0


def test_foe_stone_hidden():                                        # 对手只看得到系别、等级、类别
    a, b2 = stone('火', perfect='速度'), stone('火'); e = BatchEnv(1); t = np.zeros((6, 36), np.int32); t[0] = spec(0, skills=[a, -1]); o = np.zeros((6, 36), np.int32); o[0] = spec(0); e.begin(0, t, o, host=0, seed=3); e.step(np.array([[0, 1]]))
    f = lambda v, who: int(e.obs['sk_id'][0, v, who, 0, 0]); assert f(0, 0) == SKILL_INDEX[a] and f(1, 1) == SKILL_INDEX[b2]
