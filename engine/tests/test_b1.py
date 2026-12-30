"""第1批 B 的场景测试。断言依据官方技能/魂印描述。多数用自定义技能单独挂一个效果（参数取官方值），对手是占位精灵。"""
import random
from seer_env import *
from seer_env import custom_skill

N = 11
ME = (1000, 300, 200, 300, 200, 300)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
# 状态编号
PARA, POISON, BURN, FROST, FEAR, TIRED, SLEEP, STONE, BLEED, BLIND, CURSE, BIND, SUBMIT = 0, 1, 2, 5, 6, 7, 8, 9, 16, 20, 23, 28, 31


def S(k, effects=(), cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    """自定义技能的描述；真正注册放到 ids() 里，避免同一局里编号互相覆盖（k 只用于阅读）。"""
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def ids(*lists):
    """把几组技能里的描述统一注册成自定义技能，返回技能 id 列表。"""
    seen, out = {}, []
    for lst in lists:
        row = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            row.append(x)
        out.append(row)
    return out


def base(power):                         # 攻 300 防 200、无本系克制时的初伤
    return int(42 * power * 300 / 200 / 50 + 2)


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1):
    sk, fsk = ids(sk, fsk)
    a = [spec(me, skills=sk or None, stats=stats)] + [spec(p, stats=ME) for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, stats=FOE) for p in fteam]
    return Battle(a, b, det=det, seed=seed)


def nop():
    return S(7)


def hit(power=100, k=6, **kw):
    return S(k, cat='物理', power=power, **kw)


def lost(b, side):
    return b.get('hpmax', side) - b.hp(side)


def tid(n):                              # 官方属性编号 → 引擎下标
    from seer_env._lib import lib
    return next(i for i in range(200) if lib.seer_type_id(i) == n)


def mul(a, d):
    from seer_env._lib import lib
    return lib.seer_type_mul(a, d)


# ═════════ 灭战神决·盖亚（4766，魂印 1967） ═════════
def test_1967_open_heal_pct_and_up():
    b = mk(4766, [hit(100)], fsk=[nop()]); b.set_hp(0, 100)
    assert b.get('v', 0, -1, 0) == 0
    b.step(0, N)
    # 攻击伤害 +50%，附加对手最大体力 1/6，战斗阶段结束恢复 1/6 且血之道翻倍
    assert lost(b, 1) == int(base(100) * 1.5) + 1000 // 6
    assert b.hp(0) == 100 + 1000 * 2 // 6


def test_1967_xie_and_tian_double():
    b = mk(4766, [hit(100)], fsk=[nop()]); b.set('v', 1, 0, -1, 0); b.step(0, N)      # 邪之道
    assert lost(b, 1) == int(base(100) * 1.5) + 2 * 1000 // 6
    b = mk(4766, [hit(100)], fsk=[nop()]); b.set('v', 2, 0, -1, 0); b.set_hp(0, 100); b.step(0, N)   # 天之道
    assert lost(b, 1) == base(100) * 2 + 1000 // 6 and b.hp(0) == 100 + 1000 // 6


def test_1967_block_cycle_and_pp_restore():
    b = mk(4766, [nop(), hit(1)], fsk=[hit(100)])
    b.set('pp', 1, 0, -1, 1)
    seq = []
    for _ in range(4):
        b.set_hp(1, 1000); b.step(0, 0); seq.append((b.get('atk_taken', 0), b.get('v', 0, -1, 0)))
    # 血之道抵挡 → 邪之道（对手在场第 2 回合不挡、第 3 回合挡）→ 天之道抵挡 → 回到血之道并回满 PP
    assert seq == [(0, 1), (base(100), 1), (0, 2), (0, 0)], seq
    assert b.pp(0)[1] == b.get('ppmax', 0, -1, 1) and b.get('v', 0, -1, 2) == 3 * base(100)


def test_1967_xie_needs_foe_over_two_turns():
    b = mk(4766, [nop()], fsk=[hit(100)]); b.set('v', 1, 0, -1, 0)
    got = []
    for _ in range(3):
        b.set_hp(1, 1000); b.step(0, 0); got.append(b.get('atk_taken', 0))
    assert got == [base(100), base(100), 0]                  # 只抵挡在场超过 2 回合的精灵


def test_1967_tian_not_crit():
    b = mk(4766, [nop()], fsk=[S(5, cat='物理', power=100, crit=16)]); b.set('v', 2, 0, -1, 0); b.step(0, 0)
    assert b.hp(0) < 1000 and b.get('v', 0, -1, 0) == 2      # 致命一击不抵挡
    b = mk(4766, [nop()], fsk=[hit(100)]); b.set('v', 2, 0, -1, 0); b.step(0, 0)
    assert b.hp(0) == 1000 and b.get('v', 0, -1, 0) == 0


def test_2299_2294():
    b = mk(4766, [S(0, [(2299,), (2294,)])], fsk=[S(1, [(191, 5)]), hit(100), hit(50, k=2), nop()])
    b.step(N, 0); assert b.fx(1, 191)
    b.step(0, N)
    pp = b.pp(1)
    assert not b.fx(1, 191) and pp[1] == 0 and pp[2] == 0 and pp[3] > 0       # 攻击技能归零，属性技能不变
    assert b.get('v', 0, -1, 0) == 1


def test_2301():
    b = mk(0, [S(0, [(2301, 2)])], fsk=[hit(100)])
    b.step(0, 0); assert b.hp(0) == 1000
    b.step(N, 0); assert b.hp(0) == 1000
    b.step(N, 0); assert b.hp(0) < 1000


def test_1693():
    b = mk(0, [S(0, [(1693, 3, 3, 250)])], fsk=[nop()]); b.step(0, N); assert lost(b, 1) == 333
    b = mk(4500, [nop()], foe=0, fsk=[S(0, [(1693, 3, 3, 250)])]); b.step(0, 0)   # 红鳞免疫百分比 → 追加 250 真伤
    assert lost(b, 0) == 250


def test_2293():
    b = mk(4766, [S(0, [(2293, 1)]), S(1, [(2294,)])], fsk=[nop()]); b.set('v', 1, 0, -1, 1)
    b.step(0, N); assert b.get('v', 0, -1, 1) == 0 and b.stages(0) == [0] * 6
    b.step(1, N); assert b.stages(0) == [1] * 6                 # 下 1 次衍化全属性+1
    b.step(1, N); assert b.stages(0) == [1] * 6


def test_2292():
    b = mk(4766, [S(0, [(2292, 150)])], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100)); b.set('v', 2000, 0, -1, 2); b.step(0, N)
    assert b.get('v', 0, -1, 1) == 1 and b.get('v', 0, -1, 2) == 0
    assert lost(b, 1) == 1000 * 150 // 100 + 3000 // 6            # 反馈最高为自身最大体力 150%
    b = mk(4766, [S(0, [(2292, 150)])], fsk=[nop()]); b.set('v', 200, 0, -1, 2); b.step(0, N)
    assert lost(b, 1) == 200 + 1000 // 6                        # 固伤 200 + 魂印百分比
    # 逆转后：抵挡改为以百分比伤害反弹，攻击伤害照常受到（实战 ）
    b = mk(4766, [nop()], fsk=[hit(100)]); b.set('v', 1, 0, -1, 1); b.step(0, 0)
    assert lost(b, 1) == base(100) + 1000 // 6 and '受到攻击伤害' in b.log, b.log


def test_567():
    foe_pet = next(p for p, t in PETS_BY_TYPE() if mul(t, tid(11)) > 1)      # 属性克制战斗系的对手
    sk = [hit(100, k=0, type=0), S(1, [(567,)], cat='物理', power=100)]
    b = mk(4766, sk, foe=foe_pet, fsk=[nop()]); b.set('v', 1, 0, -1, 0); b.step(0, N); plain = lost(b, 1)
    b = mk(4766, sk, foe=foe_pet, fsk=[nop()]); b.set('v', 1, 0, -1, 0); b.step(1, N)
    assert lost(b, 1) - 1000 * 2 // 6 == (plain - 1000 * 2 // 6) * 2


def PETS_BY_TYPE():
    from seer_env.data import pet_table
    return [(int(r[0]), int(r[1])) for r in pet_table() if r[0]]


def test_779_2298():
    sk = [S(0, [(779,)]), S(1, [(2298,)])]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = mk(0, sk, fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.get('prio', 0) == 2
    b = mk(0, sk, fsk=[nop()]); b.step(1, 0); assert b.get('prio', 0) == 2
    b = mk(0, sk, fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(1, 0); assert b.get('prio', 0) == 0


def test_2300():
    sk = [S(0, [(2300, 100, FEAR)], cat='物理', power=200)]
    b = mk(0, sk, foe=4354, fsk=[nop()], fstats=(400, 300, 200, 300, 200, 100)); b.step(0, 0)   # 萨特锁伤
    assert b.status(1, '害怕') > 0
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.status(1, '害怕') == 0


def test_2291():
    b = mk(4766, [S(0, [(2291, 2, 2, 50)])], fsk=[nop()]); b.step(0, 0); assert b.fx(0, 679) and not b.fx(0, 2291)
    b = mk(0, [S(0, [(2291, 2, 2, 50)])], fsk=[nop()]); b.step(0, 0); assert b.fx(0, 679)
    b = mk(4766, [S(0, [(2291, 2, 2, 50)]), nop()], fsk=[hit(200), nop()]); b.set('v', 1, 0, -1, 1); b.set('v', 1, 0, -1, 0)
    b.step(0, 1); assert b.fx(0, 2291) and not b.fx(0, 679)
    b.step(1, 0); assert b.get('atk_taken', 0) == base(200) - base(200) // 2   # 对手攻击伤害减少 50%


# ═════════ 柯尔霍德（3432，魂印 748） ═════════
def test_748_big_hit_halved():
    b = mk(3432, [nop()], fsk=[hit(500)]); b.step(0, 0); d = base(500); assert d > 500 and lost(b, 0) == d - d // 2
    b = mk(3432, [nop()], fsk=[hit(100)]); b.step(0, 0); assert lost(b, 0) == base(100)


def test_748_low_hp():
    b = mk(3432, [hit(100)], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0)
    d = base(100) * 2
    assert b.get('prio', 0) == 1 and lost(b, 1) == d and b.hp(0) == 400 + d // 2


def test_748_high_hp_grace():
    b = mk(3432, [nop()], fsk=[nop()]); b.step(0, 0); b.op('inflict', 0, FEAR, 2)
    assert b.status(0, '害怕') == 0 and b.status(1, '害怕') > 0
    b = mk(3432, [nop()], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0); b.op('inflict', 0, FEAR, 2)
    assert b.status(0, '害怕') == 2


def test_1231():
    b = mk(0, [S(0, [(1231, 100, FEAR, 3)])], fsk=[nop()]); b.step(0, N); assert b.status(1, '害怕') > 0 and b.hp(1) == 1000
    b = mk(0, [S(0, [(1231, 100, FEAR, 3)])], fsk=[nop()]); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert lost(b, 1) == 333


def test_1233():
    b = mk(0, [S(0, [(1233, 20, 10, 40)])], fsk=[nop()]); b.set_hp(0, 100); seen = []
    for want in (200, 300, 400, 400):
        h, m = b.hp(1), b.hp(0); b.set_hp(1, 1000); b.step(0, N); seen.append((1000 - b.hp(1), b.hp(0) - m))
        b.set_hp(0, 100)
    assert seen == [(200, 200), (300, 300), (400, 400), (400, 400)]


# ═════════ 镇世·乔特鲁德（4186，魂印 1409） ═════════
def test_1409_shield_and_solo():
    b = mk(4186, [nop()], team=[0, 0]); assert b.get('shield', 0) == 0
    b.step(0, N); assert b.get('shield', 0) == 250 + 200 and b.get('v', 0, -1, 0) == 0
    b = mk(4186, [nop()]); b.step(0, N); assert b.get('shield', 0) == 250 and b.get('v', 0, -1, 0) == 0


def test_1409_solo_pink_reduce():
    b = mk(0, [nop()], team=[4186]); b.set_hp(0, 1); b.step(N, 0)      # 首发被打死
    b.step(6, N); b.step(0, N)
    b.set_hp(0, 1000); b.op('fix', 0, 100)
    assert b.get('v', 0, -1, 0) == 1 and lost(b, 0) == 75


def test_1409_abnormal():
    b = mk(4186, [nop()], fsk=[hit(100, type=tid(9))]); b.set_hp(0, 500); b.set('shield', 0, 0)
    b.step(0, N); b.set_hp(0, 500); b.set('shield', 0, 0); b.set_status(0, '麻痹', 3)
    b.step(N, N); assert b.hp(0) == 500 + 1000 // 3
    weak4 = next(t for t in range(1, 136) if mul(t, tid(15)) == 4)          # 对龙四倍的双属性
    b = mk(4186, [nop()], fsk=[hit(100, type=weak4)]); b.step(N, N); b.set('shield', 0, 0); b.step(N, 0); four = b.get('atk_taken', 0)
    b = mk(4186, [nop()], fsk=[hit(100, type=weak4)]); b.step(N, N); b.set('shield', 0, 0); b.set_status(0, '麻痹', 3); b.step(N, 0)
    assert four == int((42 * 100 * 300 / 200 / 50 + 2) * 4) and b.get('atk_taken', 0) == int((42 * 100 * 300 / 200 / 50 + 2) * 2)


def test_1409_not_abnormal():
    b = mk(4186, [nop()], fsk=[hit(100)]); pp = b.pp(1)[0]; b.step(0, 0)
    assert b.pp(1)[0] == pp - 1 - 2                             # 未触发固伤 → 减 1-2 点 PP（确定模式取 2）
    got = set()
    for seed in range(30):
        b = mk(4186, [nop()], fsk=[hit(100)], det=False, seed=seed); b.step(0, 0); got.add(b.get('pink_taken', 1))
    assert 0 in got and all(x == 0 or 150 <= x <= 300 for x in got) and len(got) > 1


def test_1672():
    b = mk(0, [S(0, [(1672, 200)])], fsk=[nop()]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 700 and lost(b, 1) == 200
    b = mk(0, [S(0, [(1672, 200)])], fsk=[nop()]); b.step(0, N); assert lost(b, 1) == 0


def test_1155_streak():
    b = mk(0, [S(0, [(1155, 20, 5, 40)]), nop()], fsk=[nop()]); got = []
    for a in (0, 0, 0, 1, 0, 0, 0, 0, 0, 0):
        b.set_hp(1, 1000); b.step(a, N); got.append(1000 - b.hp(1))
    assert got == [200, 250, 300, 0, 200, 250, 300, 350, 400, 400]


def test_813():
    b = mk(0, [S(0, [(813,)])], fsk=[nop()]); b.set_stages(0, [-1, -2, 0, 0, -3, 0]); b.step(0, N)
    assert b.stages(0) == [0] * 6 and b.stages(1) == [-2, -4, 0, 0, -6, 0]


def test_1640():
    sk = [S(0, [(1640,)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, N); assert lost(b, 1) == base(100) * 2
    b = mk(0, sk, fsk=[nop()]); b.set_hp(0, 999); b.step(0, N); assert lost(b, 1) == base(100)


def test_1443():
    b = mk(0, [S(0, [(1443, 25, 100)], cat='物理', power=100), nop()], fsk=[nop()]); got = []
    for a in (0, 0, 0, 0, 0, 0, 1, 0):
        b.set_hp(1, 1000); b.step(a, N); got.append(1000 - b.hp(1))
    assert got == [base(100), base(125), base(150), base(175), base(200), base(200), 0, base(100)]


def test_1670():
    b = mk(0, [S(0, [(1670, 50, TIRED, 30)])], fsk=[S(1, [(191, 4)])]); b.step(N, 0); b.step(0, N)
    assert not b.fx(1, 191) and b.status(1, '疲惫') == 0         # 确定模式 50% 不触发 → 消回合
    got = set()
    for seed in range(20):
        b = mk(0, [S(0, [(1670, 50, TIRED, 30)])], fsk=[nop()], det=False, seed=seed); b.step(0, N); got.add(b.status(1, '疲惫') > 0)
    assert got == {True, False}


# ═════════ 混元天尊（3788，魂印 1061） ═════════
def test_1061_first_entry():
    b = mk(3788, [nop()], fteam=[0]); assert 7 not in b.legal(1) and 6 not in b.legal(1)   # 当回合对手无法主动切换
    assert b.get('v', 0, -1, 0) == 1000 and b.get('v', 0, -1, 2) == 1
    b.step(N, N); assert 6 in b.legal(1)
    got = set()
    for seed in range(20):
        b = mk(3788, [nop()], fteam=[0], det=False, seed=seed); b.step(N, N); got.add(b.get('act', 1))
    assert got == {0, 1}


def test_1061_xin_absorb():
    b = mk(3788, [nop()], fsk=[hit(100)]); b.step(N, 0)
    d = base(100); a = d * 60 // 100
    assert lost(b, 0) == d - a and b.get('v', 0, -1, 0) == 1000 - a
    b = mk(3788, [nop()]); b.op('fix', 0, 100); assert lost(b, 0) == 40 and b.get('v', 0, -1, 0) == 940
    b = mk(3788, [nop()]); b.op('pct', 0, 200); assert lost(b, 0) == 80 and b.get('v', 0, -1, 0) == 880


def test_1061_xin_death_drive_and_immunity():
    b = mk(3788, [nop()], fsk=[nop()], fteam=[0]); b.step(0, 0); b.set('v', 30, 0, -1, 0)
    b.op('fix', 0, 100); assert b.get('v', 0, -1, 0) == 0 and b.get('expel', 1) == 1
    assert b.legal(1) == [N]                                # 被驱逐方这回合只能换人，换上谁由引擎定
    b.step(0, N); assert b.get('act', 1) == 1 and b.get('expel', 1) == 0
    h = b.hp(0); b.op('fix', 0, 100); b.op('pct', 0, 100); assert b.hp(0) == h
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == 0


def test_1061_round_start():
    b = mk(3788, [hit(100)], fsk=[hit(1), nop()]); b.set('v', 590, 0, -1, 0)     # 损失 41% → +20%
    b.set_status(0, '中毒', 3); b.set_stages(0, [0, -1, 0, 0, 0, 0]); pp = b.pp(1)
    b.step(0, 1)
    assert b.pp(1)[:2].count(0) == 1                                               # 随机 1 个技能归零
    assert lost(b, 1) == base(100) * 120 // 100 + 1000 // 4


def test_1061_defeated_seal():
    b = mk(3788, [nop()], team=[0], fsk=[hit(300)]); b.set('v', 0, 0, -1, 0); b.set_hp(0, 1); b.step(N, 0)
    assert b.fx(0, 4211) and b.fx_turns(0, 4211) == 3
    b.step(6, N); b.op('inflict', 0, FEAR, 2); b.op('fix', 0, 100); b.op('pct', 0, 100); b.op('drop', 0, 0, 1)
    assert b.status(0, '害怕') == 0 and b.hp(0) == 1000 and b.stages(0) == [0] * 6
    b.step(0, N); assert lost(b, 1) > 0 and '致命一击' in b.log          # 印记期间攻击必定致命
    b.step(N, N); b.step(N, N); assert not b.fx(0, 4211)


def test_1061_dodge():
    hits = [0, 0]
    for k, foe in enumerate((0, 3550)):                        # 天启帝君为英雄圣殿成员
        for seed in range(400):
            sk, fsk = ids([nop()], [S(6, cat='物理', power=10, must=False)])
            b2 = Battle([spec(3788, skills=sk, stats=ME)] + [spec(0)] * 5, [spec(foe, skills=fsk, stats=FOE)], det=False, seed=seed)
            for i in range(1, 6):
                b2.set('dead', 1, 0, i)
            b2.step(N, 0); hits[k] += '被闪避' in b2.log
    assert 80 < hits[0] < 165 and 190 < hits[1] < 290          # 5×6%=30%，翻倍 60%


def test_789():
    b = mk(0, [S(0, [(789, 2)]), hit(100, k=1)], fsk=[S(1, [(191, 5)]), nop()]); b.step(N, 0); b.step(0, 1)
    assert not b.fx(1, 191) and b.fx_turns(0, 4212) == 2
    b.step(1, 1); assert lost(b, 1) == base(100) * 2


def test_1431():
    b = mk(3788, [S(0, [(1431,)], cat='物理', power=100)], fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = mk(3788, [S(0, [(1431,)], cat='物理', power=100)], fsk=[nop()]); b.set('v', 0, 0, -1, 0); b.step(0, 0); assert b.get('prio', 0) == 1
    got = set()
    for seed in range(40):
        b = mk(3788, [S(0, [(1431,)], cat='物理', power=100)], fsk=[nop()], det=False, seed=seed); b.set('v', 0, 0, -1, 0); b.step(0, 0)
        got.add('致命一击' in b.log)
    assert got == {True, False}


def test_1269_861():
    b = mk(0, [S(0, [(1269, 3, 3), (861, 3, 2)])], fsk=[hit(100), nop()])
    b.set_hp(0, 500); b.step(0, N); pp = b.pp(1)
    b.step(N, 0); assert lost(b, 1) == 333 and b.hp(0) == 500 + 333 - base(100)
    pp = b.pp(1); b.step(N, 1); assert b.pp(1)[0] == pp[0] - 2 and b.pp(1)[1] == pp[1] - 1 - 2


def test_1432():
    b = mk(3788, [S(0, [(1432,)])], fsk=[nop()]); b.set('v', 0, 0, -1, 0); b.step(0, N); assert b.fx(0, 821)      # 辛死亡：100%
    got = set()
    for seed in range(20):
        b = mk(3788, [S(0, [(1432,)])], fsk=[nop()], det=False, seed=seed); b.step(0, N); got.add(b.fx(0, 821))
    assert got == {True, False}


def test_1397():
    b = mk(0, [S(0, [(1397, 1, 2)])]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S(0, [(1397, 1, 2)])]); b.set_hp(0, 499); b.step(0, N); assert b.stages(0) == [2] * 6


def test_1434():
    b = mk(3788, [S(0, [(1434,)])], fsk=[hit(100), nop()]); b.set('v', 0, 0, -1, 0); b.step(0, 1)
    b.step(N, 0); assert lost(b, 0) == base(100) - base(100) // 2 and not b.fx(0, 4213)


def test_1256():
    sk = [S(0, [(1256, 300, TIRED, 1, 100)], cat='物理', power=100), hit(100, k=1)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, N); assert b.status(1, '疲惫') > 0 and not b.fx(0, 4214)
    b = mk(0, sk, fsk=[nop()]); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert b.fx(0, 4214)
    h = b.hp(1); b.step(1, N); assert h - b.hp(1) == base(100) * 2 and not b.fx(0, 4214)
    b = mk(0, [S(0, [(1256, 300, TIRED, 1, 100)], cat='物理', power=300)], fsk=[nop()]); b.step(0, N); assert lost(b, 1) >= 300 and not b.fx(0, 4214) and not b.status(1, '疲惫')   # 伤害 ≥300：什么都没有


def test_1435():
    sk = [S(0, [(1435,)])]
    b = mk(3788, sk, fsk=[nop()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and b.fx(0, 478)
    b = mk(3788, sk, fsk=[nop()]); b.set('v', 0, 0, -1, 0); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == -1


def test_1436():
    sk = [S(0, [(1436, 50, 1)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, N); assert b.stages(0) == [0] * 6              # 未击败：整句不触发
    got = set()
    for seed in range(20):
        b = mk(0, sk, fsk=[nop()], fteam=[0], det=False, seed=seed); b.set_hp(0, 100); b.set_hp(1, 1); b.step(0, N)
        got.add((b.hp(0), b.stages(0)[0]))
    assert got == {(1000, 0), (100, 1)}


def test_1437():
    sk = [S(0, [(1437,)], cat='物理', power=100)]
    b = mk(3788, sk, fsk=[nop()]); b.set_hp(0, 500); b.step(0, N); assert lost(b, 1) == base(100) and b.hp(0) == 500 + base(100) // 2
    b = mk(3788, sk, fsk=[nop()]); b.set('v', 0, 0, -1, 0); b.set_hp(0, 500); b.step(0, N)
    assert lost(b, 1) == base(100) * 150 // 100 and b.hp(0) == 500


# ═════════ 光之惩戒·英卡洛斯（3577，魂印 881） ═════════
def test_881_form():
    b = mk(3577, [hit(100)], fsk=[nop()]); b.step(0, 0)
    assert b.get('prio', 0) == 1 and '克制 2' in b.log
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == 0


def test_881_high_damage():
    b = mk(3577, [hit(200)], fsk=[S(1, [(585, 1)]), nop()]); b.step(0, 1)
    d = base(200) * 2
    assert lost(b, 1) == d + 333 and b.fx(0, 4215)
    b.step(N, 0); assert b.stages(1)[0] == 0                    # 下回合对手属性技能无效


def test_881_low_damage_crit_next():
    b = mk(3577, [hit(50)], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    d = base(50) * 2
    assert lost(b, 1) == d + 333 and b.hp(0) == 833 and b.fx(0, 4216)
    b.set_hp(1, 1000); b.step(0, 0); assert '致命一击' in b.log


def test_881_blessing():
    b = mk(3577, [hit(100), nop()], fsk=[hit(2000), nop()]); b.set_status(0, '中毒', 5); b.step(1, 0)
    assert b.hp(0) == 1 and b.status(0, '中毒') == 0 and b.fx_cnt(0, 4217) == 3
    b.step(0, 1); assert b.get('atk_dealt', 0) == base(100) * 2 * 250 // 100 and b.fx_cnt(0, 4217) == 2
    b.step(1, 0); assert b.hp(0) == 0                            # 只触发一次


def test_1255():
    b = mk(0, [S(0, [(1255, 3, 100, BLIND, 3)])], fsk=[nop()]); b.step(0, N); assert b.status(1, '失明') > 0 and b.hp(1) == 1000
    b = mk(0, [S(0, [(1255, 3, 100, BLIND, 3)])], fsk=[nop()]); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert lost(b, 1) == 333


def test_694():
    b = mk(0, [S(0, [(694, 2)]), hit(100, k=1)], fsk=[nop()], stats=(1000, 300, 200, 300, 200, 10)); b.step(0, 0)
    b.step(1, 0); assert b.get('must', 0) == 7 and b.get('first') == 0
    b.step(1, 0); assert b.get('first') == 0
    b.step(1, 0); assert b.get('first') == 1


def test_769():
    sk = [S(0, [(769, 50)], cat='物理', power=100)]
    b = mk(0, sk); b.step(0, N); assert lost(b, 1) == base(100) * 150 // 100
    b = mk(0, sk); b.set_status(1, '中毒', 3); b.step(0, N); assert b.get('atk_dealt', 0) == base(100)


def test_1258():
    b = mk(0, [S(0, [(1258, 280, 1)], cat='物理', power=250)]); b.step(0, N); assert b.fx_cnt(0, 1440) == 1
    b = mk(0, [S(0, [(1258, 280, 1)], cat='物理', power=100)]); b.step(0, N); assert not b.fx(0, 1440)


def test_905():
    b = mk(0, [S(0, [(905, 2)])], fsk=[nop()]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == 0 and b.fx(0, 679)
    b = mk(0, [S(0, [(905, 2)])], fsk=[nop()]); b.step(0, N); assert not b.fx(0, 679)


def test_1040():
    sk = [S(0, [(1040, 80, TIRED, 1)])]
    got = set()
    for seed in range(30):
        b = mk(0, sk, det=False, seed=seed); b.step(0, N); got.add((b.status(1, '疲惫') > 0, b.stages(0)[0]))
    assert got == {(True, 0), (False, 1)}
    b = mk(0, sk); b.step(0, N); assert b.stages(0) == [1] * 6


# ═════════ 圣甲·盖亚（3056，魂印 410） ═════════
def test_410_revenge():
    b = mk(3056, [nop()], team=[0], fsk=[hit(500)], fteam=[0]); b.set_hp(0, 100); b.set_hp(1, 300); b.step(N, 0)
    assert b.hp(1) == 0 and b.hp(0) == 1 and b.get('dead', 0) == 0
    b = mk(3056, [nop()], team=[0], fsk=[hit(100)], fteam=[0]); b.set_hp(0, 100); b.step(N, 0)
    assert lost(b, 1) == base(100) and b.get('dead', 0) == 1


def test_410_regen():
    b = mk(3056, [nop()]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 100
    b.step(0, N); assert b.hp(0) == 433
    b.step(N, N); assert b.hp(0) == 766


def test_859():
    b = mk(0, [S(0, [(859, 3)])]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0 and lost(b, 1) == 333


def test_60():
    b = mk(0, [S(0, [(60, 4, 150)]), nop()]); b.step(0, N); assert lost(b, 1) == 150
    b.step(1, N); assert lost(b, 1) == 300


def test_806():
    b = mk(0, [S(0, [(806, 3, 1)])], fsk=[hit(10), nop()]); b.step(0, 1); assert b.stages(0) == [0] * 6
    b.step(N, 0); assert b.stages(0) == [1] * 6


def test_826():
    names = ('麻痹', '中毒', '烧伤', '寄生', '冻伤', '害怕', '疲惫', '睡眠', '石化', '混乱', '冰封', '流血')
    b = mk(0, [hit(100), nop()], fteam=[0]); b.set_hp(1, 10); b.step(0, N); assert not b.fx(0, 4218)
    b = mk(0, [S(0, [(826, 1)], cat='物理', power=100), nop()], fteam=[0]); b.set_hp(1, 10); b.step(0, N)
    b.step(N, 6); assert sum(b.status(1, n) > 0 for n in names) == 0       # 换上后、下回合开始前还没有
    b.step(1, N); assert b.log.count('进入') == 1 and not b.fx(0, 4218)


def test_456():
    b = mk(0, [S(0, [(456, 300)])]); b.set_hp(1, 299); b.step(0, N); assert b.hp(1) == 0
    b = mk(0, [S(0, [(456, 300)])]); b.set_hp(1, 300); b.step(0, N); assert b.hp(1) == 300


def test_901():
    sk = [S(0, [(901, 2, 0, 0, 0, 2, 0)])]
    b = mk(0, sk, fsk=[S(1, [(191, 5)])]); b.step(N, 0); b.step(0, N); assert b.stages(0) == [2, 0, 0, 0, 2, 0]
    b = mk(0, sk); b.step(0, N); assert b.stages(0) == [0] * 6


def test_422():
    b = mk(0, [S(0, [(422, 40)], cat='物理', power=100)]); b.step(0, N)
    assert lost(b, 1) == base(100) + base(100) * 40 // 100


# ═════════ 混沌地王莱茵哈特（3516，魂印 828） ═════════
def test_828_up_shield():
    b = mk(3516, [nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, N); assert b.get('shield', 0) == 300
    b.step(N, N); assert b.get('shield', 0) == 300                                              # 不叠加
    b.op('shield', 0, 50); b.step(N, N); assert b.get('shield', 0) == 350 or b.get('shield', 0) == 300


def test_828_drain():
    b = mk(3516, [nop()]); b.set_hp(0, 500); b.step(N, N)
    assert lost(b, 1) == 333 and b.hp(0) == 833 and b.get('shield', 0) == 333


def test_828_shield_broken():
    b = mk(3516, [nop()], fsk=[hit(100), nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set('shield', 0, 0)
    b.step(0, 1); b.set('shield', 50, 0); b.set_stages(0, [0] * 6); b.set_hp(1, 1000); b.set_hp(0, 1000)
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set('shield', 0, 0)
    b = mk(3516, [nop()], fsk=[hit(400), nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    d = base(400)
    assert lost(b, 0) == d - 300 and lost(b, 1) == 333 and b.fx_cnt(0, 4219) == 1
    b.set_hp(0, 1000); b.set_stages(0, [0] * 6); b.step(0, 0)
    assert b.get('atk_taken', 0) <= d - d // 2 and not b.fx(0, 4219)


def test_1052():
    b = mk(0, [S(0, [(1052, 1)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0) == [1] * 6 and b.stages(1) == [0] * 6
    b = mk(0, [S(0, [(1052, 1)])]); b.step(0, N); assert b.stages(0) == [0] * 6


def test_1752():
    b = mk(0, [S(0, [(1752, 400, 300, 2)]), nop()], fsk=[hit(400), nop()]); b.step(0, 1); assert b.get('shield', 0) == 400
    b.set_hp(0, 500); pp = b.pp(1); b.step(1, 0)
    assert b.get('shield', 0) == 0 and lost(b, 1) == 300 and b.pp(1).count(0) == 2 + pp.count(0) and not b.fx(0, 4220)


def test_1087():
    b = mk(0, [S(0, [(1087, 1)]), nop()], fsk=[hit(100), nop()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 1)
    assert b.stages(0)[0] == 1
    b.step(1, 0); assert b.hp(0) == 1000
    b.step(1, 0); assert b.hp(0) < 1000


def test_1280():
    b = mk(0, [S(0, [(1280, 20, 10, 40)])]); b.set_hp(0, 500); got = []
    for _ in range(4):
        b.set_hp(1, 1000); b.step(0, N); got.append(1000 - b.hp(1))
    assert got == [100, 150, 200, 200]


def test_1281():
    def run(sh):
        b = mk(0, [S(0, [(1281,)])]); b.set_hp(0, 500); b.set('shield', sh, 0); b.step(0, N)
        assert b.get('shield', 0) == 0
        return lost(b, 1), b.hp(0)
    assert run(400) == (400 + 333, 500)
    assert run(200) == (200 + 333, 833)
    assert run(300) == (300, 500)
    assert run(0) == (0, 500)


# ═════════ 圣光莫妮卡（3711，魂印 987） ═════════
def test_987_layers():
    b = mk(3711, [nop()], team=[0]); b.step(0, N); assert b.get('v', 0, -1, 0) == 3     # 首次 +4，用了技能 -1
    b.step(N, N); assert b.get('v', 0, -1, 0) == 4
    b.step(6, N); assert b.get('v', 0, 0, 0) == 0                                       # 下场清零
    b.step(5, N); assert b.get('v', 0, -1, 0) == 3                                      # 再次登场 +2，战斗阶段结束未用技能 +1
    b = mk(3711, [nop()], team=[0]); b.set('v', 1, 0, -1, 1); b.step(0, N); assert b.get('v', 0, -1, 0) == 1


def test_987_prio_cut_immune():
    b = mk(3711, [hit(100)], fsk=[hit(100)]); b.step(0, 0)
    assert b.get('prio', 0) == 4 and b.get('atk_taken', 0) == base(100) - base(100) * 32 // 100
    got = set()
    for seed in range(20):
        b = mk(3711, [nop()], fsk=[nop()], det=False, seed=seed); b.step(N, 0); b.set('v', 2, 0, -1, 0); b.op('inflict', 0, FEAR, 2); got.add(b.status(0, '害怕') > 0)
    assert got == {True, False}
    b = mk(3711, [nop()]); b.step(N, N); b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0     # 4 层 = 100%


def test_736():
    b = mk(0, [S(0, [(736, 2)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == 0 and b.fx(0, 478)


def test_1382():
    b = mk(3711, [S(0, [(1382, 1, 250, 1)], cat='物理', power=100)]); b.set('v', 1, 0, -1, 1); b.step(0, N)
    assert b.get('v', 0, -1, 0) == 2 + 1 - 1                                            # 登场 +2、命中 +1、阶段结束 -1
    b = mk(3711, [S(0, [(1382, 1, 250, 1)], cat='物理', power=300)]); b.set('v', 1, 0, -1, 1); b.step(0, N)
    assert b.get('v', 0, -1, 0) == 2 + 2 - 1


def test_1383_1384_1385():
    b = mk(3711, [S(0, [(1383, 1)])]); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(0, [S(0, [(1383, 1)])]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(3711, [S(0, [(1384, 2)]), nop()]); b.set('v', 1, 0, -1, 1); b.step(0, N); assert b.get('v', 0, -1, 0) == 3
    b = mk(3711, [S(0, [(1385,)])], fsk=[hit(10), hit(10, k=1), hit(10, k=2), nop()]); b.set('v', 1, 0, -1, 1); b.step(0, N)
    assert b.pp(1).count(0) >= 2 + 1 and b.get('v', 0, -1, 0) == 0


def test_1152():
    sk = [S(0, [(1152, 75)], cat='物理', power=100)]
    b = mk(0, sk); b.step(0, N); assert lost(b, 1) == base(100) * 175 // 100
    b = mk(0, sk); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(0, N); assert lost(b, 1) == base(100)


def test_1386():
    b = mk(3711, [S(0, [(1386, 1)], cat='物理', power=100)], fteam=[0]); b.set_hp(1, 10); b.step(0, N)
    assert b.get('v', 0, -1, 0) == 4 - 1             # 先手击杀时战斗阶段结束时点跳过，只扣击败的 1 层


# ═════════ 薇尔诗（4000，魂印 2098） ═════════
def test_2098_golden():
    b = mk(4000, [nop()], team=[0], fsk=[hit(500), S(1, [(1231, 100, FEAR, 3)])]); b.set_hp(0, 1); b.step(N, 0)
    assert b.fx(0, 4222)
    b.step(6, N)
    b.set_stages(1, [2, 0, 0, 0, 0, 0])
    b.step(N, 1)                                              # 登场时消强成功 → 本回合免疫异常
    assert b.stages(1)[0] == 0 and b.status(0, '害怕') == 0 and lost(b, 0) == 333


def team5(sk, idx, fsk=(), dead=(), **kw):
    """薇尔诗放在第 idx 位（0 起）并换上场。"""
    sk, fsk = ids(sk, fsk or [nop()])
    a = [spec(0, stats=ME)] * 5
    a[idx] = spec(4000, skills=sk, stats=ME)
    b = Battle(a, [spec(0, skills=fsk, stats=FOE)])
    for d in dead:
        b.set('dead', 1, 0, d)
    if idx:
        b.step(5 + idx, N)
    return b


def test_2098_adjacent():
    b = team5([nop()], 2, fsk=[hit(100), nop()]); b.set_hp(0, 900); b.set_hp(1, 1000); b.step(N, 0)
    d = base(100); healed = 333; over = healed - (1000 - (900 - d))
    assert b.hp(0) == min(1000, 900 - d + healed) and lost(b, 1) == max(0, over) * 26 // 100
    b = team5([nop()], 2, fsk=[hit(1)], dead=[1]); b.op('drop', 0, 0, 1); assert b.stages(0)[0] == 0


def test_2098_two_away():
    b = team5([nop()], 2); b.step(N, N)
    b.op('inflict', 0, FEAR, 2); b.op('inflict', 1, FEAR, 2); assert b.status(0, '害怕') == 0 and b.status(1, '害怕') == 0
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2
    b = team5([nop()], 2, dead=[0, 4]); b.step(N, N)
    for _ in range(3):
        b.op('inflict', 0, FEAR, 2)
    assert b.status(0, '害怕') == 0


def test_2098_first_and_last():
    b = team5([hit(100)], 2); b.set_hp(0, 800); b.set_hp(0, 200, 1); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 120 // 100   # 全队 5000 损失 1000
    b = team5([nop()], 2, dead=[0]); b.op('pct', 0, 100); assert b.hp(0) == 1000
    b.op('fix', 0, 100); assert b.hp(0) == 900
    b = team5([nop()], 2, dead=[4]); b.op('fix', 0, 100); assert b.hp(0) == 1000
    b.op('pct', 0, 100); assert b.hp(0) == 900
    b = team5([nop(), hit(1)], 2); b.set('pp', 1, 0, -1, 1); b.step(N, 0); assert b.pp(0)[1] == 2
    b = team5([nop(), hit(1)], 2, dead=[4]); b.set('pp', 1, 0, -1, 1); b.step(N, 0); assert b.pp(0)[1] == 1


def test_2488_2489_2490_2491():
    b = mk(4000, [S(0, [(2488,)], cat='特殊', power=100, type=tid(12))], fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0
    b.op('true', 1, 1); b.set('true_taken', 0, 1); b.set('v', 1, 0, -1, 0); b.set_hp(1, 1000); b.step(0, 0)
    assert b.get('prio', 0) == 3 and '本系 1.5' in b.log
    b = mk(4000, [nop()], fsk=[S(1, [(1993, 1, 10)]), nop()]); b.step(N, 0); assert b.get('v', 0, -1, 0) == 1      # 魂印记录上回合真伤
    b = mk(4000, [S(0, [(2489,)], cat='特殊', power=100, type=tid(11))], fsk=[nop()]); b.set_status(1, '中毒', 3); b.step(0, 0)
    assert b.get('prio', 0) == 3 and '本系 1.5' in b.log
    foe, ftype = next((p, t) for p, t in PETS_BY_TYPE() if mul(tid(20), t) < 1)
    b = mk(4000, [S(0, [(2490,)], cat='特殊', power=50, type=tid(20))], foe=foe, fsk=[nop()]); b.step(0, 0)
    assert b.get('prio', 0) == 3 and '本系 1.5' in b.log
    b = mk(4000, [S(0, [(2491,)], cat='特殊', power=100, type=tid(10)), nop()], fsk=[S(1, [(1237,)]), nop()]); b.step(1, 1); assert b.get('v', 0, -1, 2) == 0
    b = mk(4000, [S(0, [(2491,)], cat='特殊', power=100, type=tid(10)), nop()], fsk=[S(1, [(2299,)]), S(2, [(191, 1)]), nop()])
    b.set('v', 1, 0, -1, 3); b.step(1, 2); assert b.get('v', 0, -1, 2) == 1
    b.step(0, 2); assert b.get('prio', 0) == 3 and '本系 1.5' in b.log


def test_2498():
    sk = [S(0, [(2498, BURN, FROST, 1, 1)], cat='特殊', power=50)]
    b = mk(0, sk, fsk=[S(1, [(57, 4, 1)])]); b.step(N, 0); b.step(0, N)
    assert b.status(1, '烧伤') > 0 and b.status(1, '冻伤') > 0 and b.get('atk_dealt', 0) == base(50)
    b = mk(0, sk); b.step(0, N); assert b.get('atk_dealt', 0) == base(50)                # 没有回合类可消：不翻倍
    b = mk(0, sk); b.op('turns_fx', 1, 57, 4); b.op('count_fx', 1, 1440, 2); b.step(0, N); assert b.get('atk_dealt', 0) == base(50) * 4            # 两种都未触发
    b = mk(0, sk, fsk=[S(1, [(57, 4, 1)])]); b.step(N, 0); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert b.get('atk_dealt', 0) == base(50) * 2


def test_2492():
    b = mk(0, [S(0, [(2492, 2)])], fsk=[S(1, [(585, 1)])], fteam=[0]); b.set('shield', 100, 0); b.set('cover', 100, 1); b.step(0, N)
    assert b.get('shield', 0) == 0 and b.get('cover', 1) == 0 and b.fx(0, 4002) and b.fx(0, 478)
    assert 6 not in b.legal(1)
    b.step(N, 0); assert b.stages(1)[0] == 0
    b = mk(0, [S(0, [(2492, 2)])]); b.set('shield', 100, 1); b.step(0, N); assert not b.fx(0, 478) and b.get('shield', 1) == 0


def test_2228():
    b = mk(0, [S(0, [(2228, 2, 80)])]); b.step(0, N); b.op('fix', 0, 100); b.op('pct', 0, 100); assert lost(b, 0) == 40


def test_2494_2495():
    sk = [S(0, [(2494, 170, 9, 260, 1), (2495, 26)])]
    b = mk(4000, sk, fsk=[nop()]); b.step(0, 0)
    assert b.get('shield', 0) == 260 and b.get('cover', 0) == 260 and b.hp(1) == 1000
    b = mk(4000, sk, fsk=[hit(1), nop()]); b.step(N, 0); assert b.get('v', 0, -1, 1) == 1 and b.get('v', 0, -1, 4) == 300
    b.set_hp(1, 1000); b.step(0, 1)
    assert b.get('shield', 0) == 0 and lost(b, 1) == int(340 * mul(tid(9), 0))           # 对手攻击值 300 → 翻倍 1 次


def test_2497():
    b = team5([S(0, [(2497,)]), nop()], 2); b.step(1, N)
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0                          # 登场免疫 1 次，记录害怕
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2
    b.set_status(0, '害怕', 0); b.set_status(0, '中毒', 2); b.step(0, N); assert b.status(0, '中毒') == 0 and not b.fx(0, 4225)
    b.set_status(0, '害怕', 2); b.set('status', 0, 0, -1, FEAR)
    b = team5([S(0, [(2497,)]), nop()], 2); b.step(1, N); b.op('inflict', 0, POISON, 2); b.set_status(0, '中毒', 2); b.step(0, N)
    assert b.status(0, '中毒') == 0 and b.fx(0, 4225)
    b.op('inflict', 0, POISON, 2); assert b.status(0, '中毒') == 0


def test_2501():
    sk = [S(0, [(2501,)], cat='特殊', power=50)]
    b = mk(4000, sk, fsk=[S(1, [(2301, 2)]), nop()]); b.step(N, 0); b.step(0, 1)
    assert lost(b, 1) == base(100)                                                      # 特攻 300 → 威力翻倍 1 次
    b = mk(4000, sk, fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(50)


def test_2493():
    b = mk(0, [S(0, [(2493, 4, 1, 17, 1, 1, 1, 1)]), hit(1)]); b.set('pp', 0, 0, -1, 1); b.set_hp(0, 500); b.step(0, N)
    got = lost(b, 1)
    assert b.pp(0)[1] == 4 and got == 4 * 17 and b.hp(0) == 500 + got
    b = mk(0, [S(0, [(2493, 4, 1, 17, 1, 1, 1, 1)], prio=2), hit(1)], fsk=[nop()]); b.set('pp', 0, 0, -1, 1); b.step(0, 0)
    assert lost(b, 1) == 4 * 17 * 4


def test_2500():
    five = [tid(x) for x in (20, 12, 9, 10, 223)]                                        # 自然 光 冰 超能 神灵
    foe, ft = next((p, t) for p, t in PETS_BY_TYPE() if max(mul(x, t) for x in five) >= 2 and mul(0, t) == 1)
    b = mk(0, [S(0, [(2500,)], cat='特殊', power=100, type=0)], foe=foe, fsk=[nop()]); b.step(0, 0)
    assert f'克制 {max(mul(x, ft) for x in five):g}' in b.log


def test_1922():
    b = mk(0, [S(0, [(1922, 2)])], fsk=[S(1, [(191, 5)]), S(2, [(585, 1)])]); b.step(N, 0); b.step(0, N)
    assert not b.fx(1, 191); b.step(N, 1); assert b.stages(1)[0] == 0


def test_1880():
    sk = [S(0, [(1880, 1, 100, 2, 1)]), hit(100, k=1)]
    b = mk(0, sk, fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(0)[0] == 1 and b.fx(0, 4226) and not b.fx(0, 4003)
    b.set_stages(0, [0] * 6); b.step(1, 0); assert lost(b, 1) == base(100) * 2
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.fx_turns(0, 4003) == 2
    b.step(0, 0); assert b.get('prio', 0) == 1


def test_2075():
    b = mk(0, [S(0, [(2075, 2)]), nop()], fsk=[S(1, [(710, 3)]), nop()]); b.step(0, 1); assert b.fx(0, 4227)
    b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(1, 0); assert b.stages(1)[0] == -1
    b.step(1, 1); b.step(1, 0); assert b.stages(1)[0] == 0


# ═════════ 极渊DS-001（4797，魂印 1987） ═════════
def test_1987():
    b = mk(4797, [nop()]); b.set_hp(0, 500); b.step(N, N)               # 算力乱流的回合 5 条 20% 全部必定触发，因此不得算力
    assert b.get('v', 0, -1, 0) == 100 - 50 and b.get('w', 0, -1, 0) == 1 and b.hp(0) == 700 and b.stages(0)[0] == 1 and lost(b, 1) == 200
    seen = set()                                                        # v=-100 抵掉登场的 100 算力，只看 20% 的随机
    for seed in range(60):
        b = mk(4797, [nop(), hit(1)], det=False, seed=seed); b.set('v', -100, 0, -1, 0); b.set_hp(0, 500); b.set_status(0, '中毒', 9); b.set('pp', 1, 0, -1, 1); pp = b.pp(1)[0]; b.step(0, N)
        if b.hp(0) > 700 - 200 and b.get('pink_taken', 1) == 200:
            seen.add('heal')
        if b.status(0, '中毒') == 0:
            seen.add('cure')
        if b.stages(0)[0] == 1:
            seen.add('boost')
        if b.pp(1)[0] == pp - 1:
            seen.add('pp-')
        if b.pp(0)[1] == 2:
            seen.add('pp+')
        if b.get('v', 0, -1, 0) == 20:
            seen.add('none')
    assert seen == {'heal', 'cure', 'boost', 'pp-', 'pp+', 'none'}


def ds_duel(mine, theirs, sk=(), fsk=()):
    """极渊DS-001 对占位精灵，双方带指定特性（5 星）。"""
    my, foe_sk = ids(list(sk) or [nop()], list(fsk) or [nop()])
    return Battle([spec(4797, skills=my, stats=ME, trait=mine, trait_lv=5)], [spec(0, skills=foe_sk, stats=FOE, trait=theirs, trait_lv=5)])


def test_1987_turbulence():
    frost = lambda b: b.status(1, '冻伤') > 0                   # 冰冷特性：受物理攻击时小概率令攻击者冻伤
    b = ds_duel('冰冷', 0, fsk=[hit(10)])
    got = []
    for _ in range(3):
        b.set_status(1, '冻伤', 0); b.step(N, 0); got.append('进入冻伤' in b.log)
    assert got == [True, True, False], got                       # 100 算力够触发两次算力乱流
    assert b.get('v', 0, -1, 0) == 20                            # 100-50-50，第 3 回合不足 50 不消耗，5 条都没随机到 +20


def test_1987_limit_and_resonance():
    b = ds_duel('瞬杀', 0, fsk=[hit(10)], sk=[hit(100, k=1)]); b.step(0, N)
    assert b.hp(1) == 1000 - base(100) and b.get('w', 0, -1, 0) == 1 and b.get('hpmax', 0) == 1000         # 瞬杀失效；自己满体力，回合结束时没有等量固定伤害
    b = ds_duel('瞬杀', '回神'); b.step(N, N); assert b.get('w', 0, -1, 0) == 1 and b.get('hpmax', 0) == 1000   # 不是同一个特性
    b = ds_duel('瞬杀', '瞬杀'); b.step(N, N)
    assert b.get('w', 0, -1, 0) == 0 and b.get('hpmax', 0) == 1100 and b.hp(0) == 1100
    b = ds_duel('瞬杀', '瞬杀', sk=[hit(100, k=1)]); b.step(0, N); assert b.hp(1) == 0                    # 限制解除 + 算力乱流 → 瞬杀必定触发
    blas = [S(0, [(2322,)], cat='物理', power=100)]
    b = ds_duel('回神', 0, sk=blas); b.step(0, N); assert b.hp(1) == 1000                               # 渎神：限制中无法造成伤害
    b = ds_duel('回神', '回神', sk=blas); b.step(0, N); assert b.hp(1) == 1000 - base(100)                 # 共振后解除


def test_1987_relimit_on_reentry():
    sk, fsk = ids([nop()], [nop()])
    b = Battle([spec(4797, skills=sk, stats=ME, trait='顽强', trait_lv=5), spec(0, skills=sk, stats=ME)], [spec(0, skills=fsk, stats=FOE, trait='顽强', trait_lv=5)])
    b.step(N, N); assert b.get('hpmax', 0) == 1100
    b.step(6, N); assert b.get('hpmax', 0, 0) == 1000 and b.hp(0, 0) == 1000                             # 下场后体力上限复原
    b.step(5, N); b.step(N, N); assert b.get('hpmax', 0) == 1100                                           # 重新受限后才可能再次共振


def test_2098_golden_counts_as_alive():
    sk, fsk = ids([nop()], [hit(500)])
    b = Battle([spec(4000, skills=sk, stats=ME), spec(0, stats=ME)], [spec(0, skills=fsk, stats=FOE), spec(0, stats=FOE)], max_turn=1)
    b.set_hp(0, 1); b.step(0, 0)
    assert b.over and b.winner == 2                               # 存活 1:2，薇尔诗视为存活 → 2:2 平局


def test_1724_bench_hp_pp_kept():
    sk, fsk = ids([nop()], [S(0, [(1237,)])])
    b = Battle([spec(0, skills=sk, stats=ME), spec(4500, skills=sk, stats=ME)], [spec(0, skills=fsk, stats=FOE)])
    before = (b.hp(0, 1), b.get('pp', 0, 1, 0)); b.step(N, 0)
    assert b.pp(0)[0] == 0 and (b.hp(0, 1), b.get('pp', 0, 1, 0)) == before


def test_867():
    b = mk(0, [S(0, [(867, 3)]), nop()], fsk=[S(1, [(191, 5)]), nop()]); b.step(N, 0); b.step(0, 1); b.step(1, 1)
    assert b.get('prio', 1) == -3


def test_1220():
    b = mk(0, [S(0, [(1220, 2)]), hit(100, k=1)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); b.step(1, N)
    assert lost(b, 1) == base(100) * 2


def test_2117():
    b = mk(0, [S(0, [(2117, BLEED, CURSE)])]); b.set_status(1, '流血', 3); b.step(0, N); assert b.status(1, '流血') == 0 and b.status(1, '诅咒') > 0
    b = mk(0, [S(0, [(2117, BLEED, CURSE)])]); b.step(0, N); assert b.status(1, '诅咒') == 0


def test_2321():
    b = mk(0, [S(0, [(2321, 200, 2)], cat='物理', power=100)], fsk=[nop()]); b.step(0, N); assert b.fx(0, 478)
    b = mk(0, [S(0, [(2321, 200, 2)], cat='物理', power=300)], fsk=[nop()]); b.step(0, N); assert not b.fx(0, 478)


def test_2303():
    b = mk(0, [S(0, [(2303, 2, BLEED, 3, 2)])]); b.step(0, N); assert b.hp(0) == 500 and b.status(1, '流血') > 0
    b = mk(0, [S(0, [(2303, 2, BLEED, 3, 2)])]); b.set_hp(0, 500); pp = b.pp(1); b.step(0, N)
    assert b.hp(0) == 833 and lost(b, 1) == 333 and [x - y for x, y in zip(pp, b.pp(1))] == [2] * 5


def test_2245():
    b = mk(0, [S(0, [(2245, 125, 125)])], team=[0, 0]); b.set('dead', 1, 0, 1); b.set('dead', 1, 0, 2); b.step(0, N)
    assert b.get('shield', 0) == 250 and b.get('cover', 0) == 250


def test_1012():
    b = mk(0, [S(0, [(1012, 300)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.get('shield', 0) == 300 and b.stages(0)[0] == 1
    b = mk(0, [S(0, [(1012, 300)])]); b.step(0, N); assert b.get('shield', 0) == 0


def test_power_after_steal():
    """“每处于 1 种提升威力 +20”等按场况改威力的效果，在同一招前面的吸强、消强之后才算，初伤也用那时的能力等级重算（152056 第 5 局极渊·荡世：吸 5 项后打出 1954）。"""
    def one(fx, mine, foe):
        b = mk(0, [S(0, fx, cat='物理', power=100)], fsk=[nop()])
        b.set('hpmax', 9000, 1); b.set_hp(1, 9000); b.set_stages(0, mine); b.set_stages(1, foe); b.step(0, N); return 9000 - b.hp(1)
    up, no = [2, 1, 1, 1, 1, 0], [0] * 6
    after = one([(882, 20)], up, no)
    assert one([(1012, 300), (882, 20)], no, up) == after > one([(882, 20)], no, up)
    assert one([(882, 20), (1012, 300)], no, up) == one([(882, 20)], no, up)                                    # 写在吸强前面就按吸之前算


def test_1679():
    b = mk(0, [S(0, [(1679, 400, 100, BLEED, 3)], cat='物理', power=350)]); b.step(0, N); assert b.status(1, '流血') > 0 and lost(b, 1) == base(350)
    b = mk(0, [S(0, [(1679, 400, 100, BLEED, 3)], cat='物理', power=100)]); b.set_hp(0, 500); b.step(0, N)
    assert b.status(1, '流血') == 0 and lost(b, 1) == base(100) and b.hp(0) == 500              # 没到 400：整条不执行（ 第 5 局）
    b = mk(0, [S(0, [(1679, 400, 0, BLEED, 3)], cat='物理', power=350)]); b.set_hp(0, 500); b.step(0, N); assert lost(b, 1) == base(350) + 333 and b.hp(0) == 833


def test_2322():
    b = mk(4797, [S(0, [(2322,)], cat='物理', power=300)]); b.set_status(0, '中毒', 5); b.set_hp(0, 500); b.step(0, N)
    assert b.status(0, '中毒') == 0 and b.hp(1) == 800                    # 攻击无伤害，200 是魂印的固定伤害
    b = mk(0, [S(0, [(2322,)], cat='物理', power=100)]); b.step(0, N); assert lost(b, 1) == base(100)


def test_1237():
    b = mk(0, [S(0, [(1237,)]), hit(1, k=2)], fsk=[S(1, [(191, 5)]), hit(1)]); b.step(N, 0); b.set_stages(0, [1, -1, 0, 0, 0, 0]); b.set_stages(1, [-1, 1, 0, 0, 0, 0])
    b.step(0, N)
    assert b.pp(0) == [0] * 5 and b.pp(1) == [0] * 5 and b.stages(0) == [0] * 6 and b.stages(1) == [0] * 6 and not b.fx(1, 191)


def test_1814():
    b = mk(0, [S(0, [(1814, 2, 100, SUBMIT, 3)])]); b.step(0, N); assert b.status(1, '臣服') > 0 and b.hp(1) == 1000
    b = mk(0, [S(0, [(1814, 2, 100, SUBMIT, 3)])]); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert lost(b, 1) == 333


def test_2320():
    sk = [S(0, [(2320, 2, -1, 0, -1, 0, -1, 0, 2)]), nop()]
    b = mk(0, sk, fsk=[nop()]); b.step(0, N); assert b.stages(1) == [-1, 0, -1, 0, -1, 0] and not b.fx(0, 4228)
    b = mk(0, sk, fsk=[hit(100), nop()]); b.set_stages(1, [-6, 0, -6, 0, -6, 0]); b.step(0, 1); assert b.fx(0, 4228)
    b.step(1, 0); assert b.hp(0) == 1000


# ═════════ 武心婵（4500，魂印 1724） ═════════
def test_1724_red_yellow_blue_white():
    b = mk(4500, [nop(), S(1, [(1995,)])], fsk=[hit(100), nop()])
    assert 4 not in b.legal(0)
    b.step(0, 0); assert b.hp(0) == 1000                                   # 红鳞免疫攻击
    b.set_stages(1, [1, 0, 0, 0, 0, 0])
    assert b.get('v', 0, -1, 0) == 6                                       # 回合结束后红鳞消失
    b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1); assert b.status(0, '害怕') == 0 and b.stages(0)[0] == 0
    b.set('shield', 100, 1); b.step(N, 1)
    assert b.get('v', 0, -1, 0) == 0 and b.stages(1)[0] == 0 and b.get('shield', 1) == 0    # 黄消强、蓝消盾
    assert b.get('w', 0, -1, 0) == 3 and b.get('v', 0, -1, 2) == 1
    # 白鳞：免疫并在战斗阶段结束时触发
    b.set_hp(1, 1000); b.step(N, 0); assert b.hp(0) == 1000 and b.fx(0, 4232)
    b.op('fix', 0, 50); b.op('pct', 0, 50); b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1)
    assert b.hp(0) == 1000 and b.status(0, '害怕') == 0 and b.stages(0)[0] == 0
    b.set_hp(1, 1000); b.step(N, 1)
    assert lost(b, 1) == 300 + 300 and b.stages(1) == [-2] * 6
    assert sum(b.status(1, n) > 0 for n in ('麻痹', '害怕', '疲惫', '睡眠', '石化', '冰封', '焚烬', '诅咒', '感染')) >= 1
    b.step(N, N); assert b.get('w', 0, -1, 0) == 0


def test_1724_red_dispel():
    b = mk(4500, [nop()], fsk=[S(1, [(57, 4, 1)]), hit(100)]); b.step(N, 0); assert b.fx(1, 57)
    b.step(N, 1); assert not b.fx(1, 57)


def test_1724_seal_fifth_and_dragon_stab():
    b = Battle([4500], [0]); assert 4 not in b.legal(0)
    b.set('v', 1, 0, -1, 2); b.step(N, N); assert 4 in b.legal(0)
    b = mk(4500, [hit(100, type=tid(15))]); b.step(0, N); assert '本系 1.5' in b.log


def test_1984_1985_1986_1987():
    b = mk(0, [S(0, [(1984, 5, 100)])], fsk=[hit(100)]); b.step(0, 0); assert b.hp(0) == 1000
    sk = [S(0, [(1985, 50), (1986, 150), (1987, 15)], cat='物理', power=100)]
    b = mk(4500, sk); b.set('v', 1, 0, -1, 3); b.set('v', 0, 0, -1, 0); b.step(0, N)
    assert lost(b, 1) == base(100) * 150 // 100 + 150 + 150
    b = mk(4500, sk); b.step(0, N); assert lost(b, 1) == base(100) * 2 + 300 + 300      # 持红鳞翻倍


def test_1988_1989_1990_1991_1992():
    b = mk(0, [S(0, [(1988, 2)])]); b.step(0, N)
    assert len(b.statuses(1)) == 2
    b = mk(4500, [S(0, [(1988, 2)])]); b.step(0, N)
    assert len(b.statuses(1)) == 2 and all(ST_CLASS[n] == '控制' for n in b.statuses(1))
    b = mk(0, [S(0, [(1989,)])]); b.set('shield', 100, 1); b.set('cover', 100, 1); b.step(0, N); assert b.get('shield', 1) == 0 and b.get('cover', 1) == 0
    b = mk(0, [S(0, [(1990, 1)])]); b.step(0, N); assert b.stages(1) == [-1] * 6
    b = mk(4500, [S(0, [(1990, 1)])]); b.step(0, N); assert b.stages(1) == [-2] * 6
    b = mk(0, [S(0, [(1991, 1)])]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(4500, [S(0, [(1991, 1)])]); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(4500, [S(0, [(1992,)])]); b.set('v', 1, 0, -1, 3); b.set('v', 1, 0, -1, 2); b.step(0, N); assert b.get('v', 0, -1, 0) == 7


def test_1993_1994():
    b = mk(0, [S(0, [(1993, 4, 300)]), nop()]); b.step(0, N); assert lost(b, 1) == 300; b.step(1, N); assert lost(b, 1) == 600
    b = mk(4500, [S(0, [(1994, 2, 1, 2)]), nop()], fsk=[nop()]); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 3
    b = mk(4500, [S(0, [(1994, 2, 1, 2)]), nop()], fsk=[S(1, [], prio=3)], fteam=[0])
    b.set('v', 1, 0, -1, 3); b.set('v', 0, 0, -1, 0); b.set('w', 3, 0, -1, 0); b.step(0, 0)
    assert b.fx(0, 4231) and b.fx(0, 4002)
    b.set('v', 1, 0, -1, 2); b.step(1, 0); assert 6 not in b.legal(1) and b.get('prio', 1) == 0


def test_1995_87():
    b = mk(4500, [S(0, [(1995,), (585, 1)]), S(1, [(87,)])], fsk=[S(1, [(180,), (33,)]), nop()]); b.step(0, 0)
    assert b.get('v', 0, -1, 0) == 0 and b.stages(0)[0] == 1 and '无法被消除' in b.log     # 解放三鳞 → 本回合免断、强化无法被消除
    b = mk(4500, [S(0, [(1995,)]), S(1, [(87,)])], fsk=[S(1, [(3,)]), nop()]); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1)[0] == -1                                                             # 对手下降无法解除
    b = mk(4500, [S(0, [(1995,)]), S(1, [(87,)])], fsk=[nop()]); b.set('v', 1, 0, -1, 3); b.set('v', 0, 0, -1, 0); b.set('v', 1, 0, -1, 2); b.set('w', 2, 0, -1, 0)
    b.step(0, 0)
    assert lost(b, 1) == 300 + 300 and b.stages(1) == [-2] * 6 and b.fx(0, 4232)
    b.set('pp', 0, 0, -1, 0); b.set_status(0, '麻痹', 0); b.step(1, 0); assert b.pp(0)[0] == b.get('ppmax', 0, -1, 0)


# ═════════ 帝录天锋（4903，魂印 2090） ═════════
def test_2090_entry_counts():
    def run(k):
        b = mk(4903, [nop()], fsk=[hit(500), nop()]); b.set('enters', k, 0); b.set_stages(1, [0] * 6); b.step(0, 1)
        return b
    b = run(1); assert b.fx(0, 4233) and b.get('fx_a', 0, -1, 4233) == 1 and b.stages(1)[0] == -1
    b = mk(4903, [hit(100), nop()], fsk=[S(5, cat='物理', power=500, crit=16), nop()]); b.set('enters', 6, 0); b.step(1, 0)
    assert lost(b, 0) == 0                                                  # 抵挡致命一击
    b = mk(4903, [hit(100), nop()], fsk=[hit(500), nop()]); b.step(1, 0); assert lost(b, 0) == 250       # 不超过 25%
    b = mk(4903, [hit(100), nop()], fsk=[nop()]); b.set('enters', 2, 0); b.step(0, 0); assert b.get('atk_dealt', 0) > 0
    d2 = b.get('atk_dealt', 0); b = mk(4903, [hit(100), nop()], fsk=[nop()]); b.step(0, 0); assert d2 == b.get('atk_dealt', 0) * 2
    b = mk(4903, [nop()], fsk=[S(1, [(43, 1)]), nop()]); b.set('enters', 4, 0); b.set_hp(1, 100); b.step(0, 0); assert b.hp(1) == 600
    b = mk(4903, [nop(), hit(1)], fsk=[hit(1), nop()]); b.set('enters', 5, 0); pp = b.pp(1)[0]; b.set('pp', 1, 0, -1, 1); b.step(0, 1)
    assert b.pp(1)[0] == pp - 1 and b.pp(0)[1] == 2
    b = mk(4903, [nop()], fsk=[nop()]); b.set('enters', 6, 0); b.step(0, 0); b.op('fix', 1, 0)
    assert b.get('fx_a', 0, -1, 4233) == 6


def test_2090_pink_up_and_limit():
    b = mk(4903, [S(0, [(1672, 100)])], fsk=[nop()]); b.set('enters', 6, 0); b.set_hp(0, 900); b.step(0, 0)
    assert lost(b, 1) == 130
    b = mk(4903, [nop()], fsk=[nop()]); b.set('v', 6, 0, -1, 0); b.step(0, 0); assert not b.fx(0, 4233)


def test_2090_retrigger():
    b = mk(4903, [nop()], fsk=[nop()]); b.set_status(0, '中毒', 5); b.step(0, 0); b.step(0, 0)
    assert b.stages(1)[0] < 0 and b.stages(1)[2] < 0 and b.stages(1)[4] < 0
    b.set_stages(1, [-6, 0, -6, 0, -6, 0]); b.set_status(0, '中毒', 5); n = b.get('v', 0, -1, 0); b.step(0, 0)
    assert b.status(0, '中毒') == 0 and b.get('v', 0, -1, 0) == n + 1


def test_2090_low_hp():
    b = mk(4903, [hit(100)], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0)
    assert b.get('prio', 0) == 1 and lost(b, 1) == base(200)
    b = mk(4903, [hit(100)], fsk=[S(1, [(2301, 2)]), nop()]); b.step(N, 0); b.set_hp(0, 400); b.step(0, 1)
    assert b.hp(1) == 0 and b.hp(0) == 1000


def test_2090_high_damage():
    b = mk(4903, [hit(300)], fsk=[nop()]); b.set_hp(0, 600); b.step(0, 0)
    assert lost(b, 1) == base(300) + 333 and b.stages(0)[2] == 0 and b.stages(0)[4] == 0
    b = mk(4903, [hit(100)], fsk=[nop()]); b.step(0, 0); assert b.stages(0)[2] == 1 and b.stages(0)[4] == 1


def test_1655_1469():
    b = mk(0, [S(0, [(1655, 2, 1, 1)]), hit(1)], fsk=[hit(1)]); b.set('pp', 2, 0, -1, 1); b.step(0, N); pp = b.pp(1)[0]
    assert b.pp(0)[1] == 3
    b.step(N, N); assert b.pp(1)[0] == pp - 1 and b.pp(0)[1] == 4
    b = mk(0, [S(0, [(1469, 2, 30)]), S(1, [(1672, 100)])]); b.step(0, N); b.set_hp(0, 500); b.step(1, N); assert lost(b, 1) == 130


def test_2476():
    sk = [nop(), nop(), nop(), nop(), S(0, [(2476, 1, BURN, FROST, POISON, PARA, FEAR, SLEEP, 1, 1)])]
    b = mk(0, sk, fsk=[nop()]); b.set('pp', 2, 0, -1, 4); b.step(4, 0)
    assert b.get('prio', 0) == 2 and b.log.count('进入') == 2 and '1 回合' in b.log
    b = mk(0, sk, fsk=[S(1, [(57, 4, 1)]), nop(), nop(), nop(), nop()]); b.step(N, 0); b.step(4, 1)
    assert not b.fx(1, 57)                                    # PP 不比对手多 → 未触发 → 消回合


def test_2477():
    sk = [S(0, [(2477, 1, 60, 3)])]
    b = mk(0, sk); b.set_status(1, '中毒', 2); b.set_status(1, '害怕', 1); b.set_hp(0, 500); b.step(0, N)
    assert b.get('pink_taken', 1) == 180 and b.hp(0) == 680
    b = mk(0, [S(0, [(2477, 1, 60, 3)], prio=4)], fsk=[nop()]); b.set_status(1, '中毒', 2); b.step(0, 0); assert b.get('pink_taken', 1) == 240


def test_2231():
    b = mk(0, [S(0, [(2231, 1, 2)]), hit(100, k=1)]); b.step(0, N); b.set_hp(0, 800); b.step(1, N)
    assert b.hp(0) == 400 and lost(b, 1) == base(100) + 400


def test_2269():
    b = mk(0, [S(0, [(2269,)], cat='物理', power=100)], fsk=[S(1, [(2301, 2), (57, 4, 1)]), hit(100), nop()])
    b.step(N, 0); b.step(0, 2); assert not b.fx(1, 57) and b.fx_cnt(0, 570) == 1
    b.step(N, 1); assert b.hp(0) == 1000


# ═════════ 狂沙之主·萨特（4354，魂印 2079） ═════════
def test_2079_dust_use():
    b = mk(4354, [hit(100, type=tid(3)), nop()], fsk=[nop()]); b.set('pp', 0, 0, -1, 1); b.step(0, 0)
    k = int(mul(tid(3), 0))
    assert b.get('prio', 0) == k and b.get('atk_dealt', 0) == base(100) * 180 // 100 and b.pp(0)[1] == 2 and b.get('v', 0, -1, 0) == 0
    b.set_hp(1, 1000); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100)


def test_2079_dust_low_hp_dispel():
    b = mk(4354, [nop()], fsk=[S(1, [(57, 4, 1)]), nop()]); b.step(N, 0); assert b.fx(1, 57)
    b.set_hp(0, 100); b.step(0, 0); b.set_hp(0, 100); b.step(0, 1)         # 对手类型相同 → 不获得
    b = mk(4354, [nop()], fsk=[S(1, [(57, 4, 1)]), hit(1)]); b.step(N, 0); b.set_hp(0, 100); b.set('v', 0, 0, -1, 0); b.step(0, 1)
    assert not b.fx(1, 57) and b.get('v', 0, -1, 0) == 1


def test_2079_type_compare():
    b = mk(4354, [nop()], fsk=[nop(), hit(1)]); b.step(N, 0); b.step(N, 0); assert b.fx_cnt(0, 1440) == 1
    b = mk(4354, [nop()], fsk=[nop(), hit(1)]); b.step(N, 0); b.set('v', 0, 0, -1, 0); b.step(N, 1); assert b.get('v', 0, -1, 0) == 1 and not b.fx(0, 1440)


def test_2079_high_hp_cap():
    b = mk(4354, [nop()], fsk=[hit(900), nop(), nop(), nop(), S(4, cat='物理', power=10)]); b.step(N, 0); assert lost(b, 0) == 500
    b = mk(4354, [nop()], fsk=[hit(900)]); b.step(N, 0); assert lost(b, 0) == 250            # 对手没有第五技能：没有系数可比，必定视为大于
    b = mk(4354, [nop()], fsk=[hit(900), nop(), nop(), nop(), nop()]); b.step(N, 0); assert lost(b, 0) == 250   # 第五是属性技能同理
    fifth = S(4, cat='物理', power=10)
    foe_type = next(t for t in range(1, 20) if mul(t, tid(109)) > 1)
    b = mk(4354, [nop()], fsk=[hit(900, type=foe_type), nop(), nop(), nop(), fifth]); b.step(N, 0)
    assert lost(b, 0) == 250 and b.get('atk_taken', 0) == 250                # 锁 1/4；恢复 1/2 早于扣血，满体力时回不到
    b = mk(4354, [nop()], fsk=[hit(900)]); b.set_hp(0, 600); b.step(N, 0); assert b.hp(0) == 1000 - 250


def test_2079_fifth_uses_best_type():
    """152056 第 4 局第 21 步：对手正按“最优系别”（4303）攻击时，它的第五技能也按最优系别比，两者相等就只锁 1/2。"""
    fifth = S(4, cat='物理', power=10)
    for best, want in ((0, 250), (1, 500)):
        for t in range(1, 60):                                               # 对 109 系整体不克制、但对其子系别更克制的单属性
            b = mk(4354, [nop()], fsk=[hit(900, type=t), nop(), nop(), nop(), fifth])
            if best: b.op('turns_fx', 1, 4303, 3)
            b.step(N, 0); n = lost(b, 0)
            if not best and n == 250: strong = t; break
        if best:
            b = mk(4354, [nop()], fsk=[hit(900, type=strong), nop(), nop(), nop(), S(4, cat='物理', power=10, type=strong)]); b.op('turns_fx', 1, 4303, 3); b.step(N, 0); assert lost(b, 0) == want


def test_2079_low_hp():
    b = mk(4354, [nop()], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0); assert b.get('prio', 0) == 2
    sk = [nop(), nop(), nop(), nop(), S(4, cat='物理', power=10)]          # 第五技能系别对自身克制系数为 1
    for want, cond in ((0, lambda x: x > 1), (5, lambda x: x <= 1)):
        ftype = next(t for t in range(1, 21) if cond(mul(tid(109), t)))
        b = mk(4354, sk, fsk=[nop()]); b.set('type', ftype, 1); b.set_hp(0, 100); b.set_status(0, '失明', 5); b.step(N, 0)
        assert b.status(0, '失明') == (0 if want == 0 else 4), (want, b.log)


def test_1110():
    b = mk(0, [S(0, [(1110, 1)])], fsk=[S(1, [(585, 1)]), nop()]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == -2 and b.fx_cnt(1, 4011) == 1
    b.step(N, 0); assert b.stages(1)[0] == -2 and not b.fx(1, 4011)


def test_977():
    b = mk(0, [S(0, [(977, 4, 2)])]); b.set_hp(0, 600); b.step(0, N); assert lost(b, 1) == 250 and b.hp(0) == 850
    b = mk(0, [S(0, [(977, 4, 2)])]); b.set_hp(0, 400); b.step(0, N); assert lost(b, 1) == 500 and b.hp(0) == 900


def test_1786():
    b = mk(0, [S(0, [(1786, 3, 1), (57, 4, 1)]), nop()], fsk=[S(1, [(180,)], cat='物理', power=1), S(2, [(29, 100)], cat='物理', power=1), nop()])
    b.step(0, 2); b.step(1, 0); assert b.fx_cnt(0, 4237) == 1
    h = b.hp(0); b.step(1, 1); assert h - b.hp(0) == base(1) and not b.fx(0, 4237)     # 附加固伤的命中效果失效


def test_2352():
    sk = [S(0, [(2352, 50)], cat='物理', power=100)]
    b = mk(0, sk); b.step(0, N); assert lost(b, 1) == base(100) * 150 // 100
    b = mk(0, sk); b.set_status(1, '麻痹', 3); b.step(0, N); assert lost(b, 1) == base(100) * 2


def test_2354():
    b = mk(0, [S(0, [(2354, 250)])]); b.set_hp(0, 500); b.set_status(1, '麻痹', 3); b.step(0, N); assert b.get('pink_taken', 1) == 250 and b.hp(0) == 750
    b = mk(0, [S(0, [(2354, 250)])]); b.set_hp(0, 500); b.step(0, N); assert b.get('true_taken', 1) == 250 and b.hp(0) == 750


def test_1787():
    b = mk(0, [S(0, [(1787, 1)], cat='物理', power=100), hit(100, k=1)], fsk=[nop()]); b.set('pp', 1, 0, -1, 1)
    b.step(0, 0); assert b.get('atk_dealt', 0) == base(100)                  # 本次攻击不吃
    b.step(1, 0); assert b.get('prio', 0) == 1 and b.get('atk_dealt', 0) == base(100) * 180 // 100 and not b.fx(0, 4235)


def test_1788():
    sk = [S(0, [(1788, 100, BIND, 30)])]
    b = mk(0, sk); b.step(0, N); assert b.status(1, '束缚') > 0 and b.hp(1) == 1000
    b = mk(0, sk); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert b.get('pink_taken', 1) == 300
    b = mk(0, sk, foe=4500, fsk=[nop()]); b.set('v', 1, 1, -1, 3); b.set('v', 1, 1, -1, 0); b.op('count_fx', 1, 1440, 1); b.step(0, N)
    assert b.get('true_taken', 1) == 300 and b.get('pink_taken', 1) == 0      # 红鳞免疫百分比 → 转为真实伤害


# ═════════ 整体：真实配招随机对战不出错 ═════════
def test_random_battles():
    pets = [4766, 3432, 4186, 3788, 3577, 3056, 3516, 3711, 4000, 4797, 4500, 4903, 4354]
    for g in range(300):
        r = random.Random(g)
        b = Battle(r.sample(pets, 6), r.sample(pets, 6), det=False, seed=g)
        while not b.over:
            acts = [r.choice([a for a in b.legal(i) if a != N and (a < 5 or r.random() < 0.3)] or b.legal(i)) for i in (0, 1)]
            b.step(*acts)
            for s in (0, 1):
                assert 0 <= b.hp(s) <= b.get('hpmax', s)
