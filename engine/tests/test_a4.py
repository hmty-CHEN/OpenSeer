"""第4批 A：觉醒形态专属效果和魂印 2093。断言依据官方效果描述（skill_effect_uses.text、soulmarks.desc、glossary）。
默认对手是占位精灵（体力 541，无魂印）；测单个技能效果时尽量也用占位精灵，避免被魂印干扰数值。"""
from seer_env import *

N = 11; H = 541
KE, LAI, MO, ZHU, LIE, GE = 3432, 3516, 3711, 3613, 4125, 3407
NOOP = ('属性',)


def atk(power=100, *eff, **kw): return ('物理', power, list(eff), kw)
def attr(*eff, **kw): return ('属性', 0, list(eff), kw)


def mk(pid=0, me=(NOOP,), foe=(NOOP,), mates=(), foemates=(), res=(), fpid=0, adv=1, **kw):
    """我方技能用自定义编号 0～3，对手用 4～7。"""
    ids = []
    for base, lst in ((0, me), (4, foe)):
        for i, x in enumerate(lst):
            cat, power, eff, k = x[0], x[1] if len(x) > 1 else 0, x[2] if len(x) > 2 else (), x[3] if len(x) > 3 else {}
            custom_skill(base + i, cat, power, eff, **k)
        ids.append([-101 - base - i for i in range(len(lst))])
    return Battle([spec(pid, skills=ids[0], adv=adv if pid else 0), *mates], [spec(fpid, skills=ids[1], res=res), *foemates], **kw)


def loss(b, side=1, a=0, f=N):
    h = b.hp(side); b.step(a, f); return h - b.hp(side)


# ═════════════ 柯尔霍德 ═════════════
def test_2579_dec_and_control():
    b = mk(me=[attr((2579, 1, 100, 15, 100, 6))]); b.set_status(0, '中毒', 3); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert b.status(1, '冰封') > 0 and b.status(1, '害怕') > 0                 # 双方都减少成功
    assert b.status(0, '中毒') == 1 and b.status(1, '烧伤') == 1              # 效果 -1、回合末自然 -1
    b = mk(me=[attr((2579, 1, 100, 15, 100, 6))]); b.set_status(0, '中毒', 3); b.step(0, N)
    assert b.status(1, '冰封') > 0 and b.status(1, '害怕') == 0 and not b.fx(1, 4302)      # 只有自身成功
    b = mk(me=[attr((2579, 1, 100, 15, 100, 6))]); b.set_status(1, '中毒', 1); b.step(0, N)     # 只剩 1 回合：不再减少，也不算成功
    assert b.status(1, '害怕') == 0 and '获得效果 4302' in b.log                 # 0 面镜只给 1 回合，当回合末就扣完
    b = mk(me=[attr((2579, 1, 100, 15, 100, 6))])                               # 没夜之月最多 5 回合
    for _ in range(8): b.set('pp', 5, 0, -1, 0); b.step(0, N)
    assert b.fx_turns(1, 4302) <= 5


def test_2579_moon():
    b = mk(me=[attr((2579, 1, 100, 15, 100, 6))]); b.step(0, N); assert '获得效果 4302' in b.log and not b.fx(1, 4302)
    b.step(N, N); assert '魇昧' not in b.log
    b = mk(KE, me=[attr((2579, 1, 100, 15, 100, 6))]); b.set('v', 2, 0, -1, 0); b.step(0, N)
    assert b.fx_turns(1, 4302) == 2
    b.step(N, N); assert '[1] 进入魇昧 2 回合' in b.log, b.log


def test_871_floor():
    b = mk(me=[attr((871, 2, 400)), atk(10)]); b.step(0, N)
    for _ in range(2):
        b.set_hp(1, H); assert loss(b, a=1) == 400
    b.set_hp(1, H); assert loss(b, a=1) < 400


def test_2578_moon_move():
    b = mk(me=[attr((2578,))]); b.op('turns_fx', 1, 4302, 4); b.step(0, N)
    assert b.fx(0, 4302) and not b.fx(1, 4302) and b.fx_turns(0, 4302) == 3


def test_2504_ignore_prio_once():
    b = mk(me=[atk(50, (2504,))], foe=[atk(50, prio=3)])
    b.step(0, 0); assert b.get('first') == 0 and b.get('prio', 1) == 0
    b.step(0, 0); assert b.get('first') == 1 and b.get('prio', 1) == 3         # 命中后本次在场失效


def test_2001():
    for up in (1, 0):
        b = mk(me=[attr((2001, 100, 15, 3))]); b.op('turns_fx', 1, 47, 4)
        if up: b.op('boost', 1, 0, 1)
        b.step(0, N); assert (b.status(1, '冰封') == 2) == bool(up) and b.fx(1, 47) == (not up)


def test_2577():
    for moon in (1, 0):
        b = mk(me=[attr((2577, 44, 15, 0))], foemates=(0,))
        if moon: b.set_status(1, '魇昧', 3)
        b.set_status(1, '冰封', 1); b.step(0, N)
        assert b.get('dead', 1, 0) == moon


def test_2577_only_natural_end():                                             # 解除不算结束；断回合清不掉；对手换下后不再生效
    b = mk(me=[attr((2577, 44, 15, 0))], foemates=(0,)); b.set_status(1, '魇昧', 5); b.step(0, N); assert b.fx(1, 2577)
    b.set_status(1, '冰封', 3); b.op('cure', 1); b.step(N, N); assert not b.get('dead', 1, 0)
    b.set_status(1, '冰封', 1); b.step(N, N); assert b.get('dead', 1, 0) == 1
    b = mk(me=[attr((2577, 44, 15, 0))], foemates=(0,)); b.set_status(1, '魇昧', 5); b.step(0, N); b.step(N, 6); assert not b.fx(1, 2577)


def test_2590_drain_and_boost():
    base = loss(mk(me=[atk(100)]))
    assert loss(mk(me=[atk(100, (2590, 25, 5))])) == H * 25 // 100 + base * 125 // 100
    b = mk(KE, me=[atk(100)]); b.set('v', 2, 0, -1, 0); base = loss(b)
    b = mk(KE, me=[atk(100, (2590, 25, 5))]); b.set('v', 2, 0, -1, 0); assert loss(b) == H * 35 // 100 + base * 135 // 100


# ═════════════ 莱茵哈特 ═════════════
def test_2319_pct_and_gu():
    b = mk(me=[attr((2319, 20, 5))]); d = b.get('st', 0, -1, 1) + b.get('st', 0, -1, 3); assert loss(b) == d * 20 // 100
    b = mk(me=[attr((2319, 20, 5))]); b.op('count_fx', 1, 4301, 1, 2); assert loss(b) == d * 30 // 100 and b.get('v', 0, -1, 0) == 0


def test_2319_layer_when_no_pct():
    b = mk(LAI, me=[attr((2319, 20, 5))], res=(0, 0, 100))                    # 对手百分比伤害抗性 100%
    b.step(0, N); assert b.get('v', 0, -1, 0) == 1 and b.fx(1, 4301) and b.get('fx_a', 1, 0, 4301) == 1
    b.step(0, N); assert b.get('v', 0, -1, 0) == 2 and b.get('fx_a', 1, 0, 4301) == 3      # 1 + 2 层


def test_1626_reflect_shield_when_second():
    for prio in (-3, 3):
        b = mk(me=[attr((1626, 40), prio=prio)], foe=[atk(100)]); b.set('shield', 1000, 0); h = b.hp(1); b.step(0, 0)
        absorbed = 1000 - b.get('shield', 0); assert absorbed > 0 and h - b.hp(1) == (absorbed * 40 // 100 if prio < 0 else 0)


def test_2318_consume_shield():
    for s in (300, 450):
        b = mk(me=[attr((2318,))]); b.set('shield', s, 0); assert loss(b) == min(H, s + 40 * (s // 400)) and b.get('shield', 0) == 0
    b = mk(LAI, me=[attr((2318,))]); b.set('shield', 100, 0); d = loss(b)
    assert d == 100 + 2 * (H // 3) and b.fx(0, 4300)                          # 视为击破：魂印附加 1/3；战斗阶段结束另吸取 1/3


# ═════════════ 圣光莫妮卡 ═════════════
def test_1485():
    for up, slp, void in ((1, 1, 0), (0, 0, 0)):
        b = mk(me=[attr((1485, 100, 8, 100, 40))])
        if up: b.op('boost', 1, 0, 1)
        b.step(0, N); assert (b.status(1, '睡眠') > 0) == slp and (b.status(1, '空定') > 0) == void
    b = mk(me=[attr((1485, 0, 8, 100, 40))]); b.op('boost', 1, 0, 1); b.step(0, N); assert b.status(1, '空定') > 0


def test_2429():
    for on in (1, 0):
        b = mk(me=[attr((2429, 5))], foe=[NOOP, atk(), atk(), atk()]); p = b.pp(1)
        if on: b.op('turns_fx', 1, 47, 3)
        b.step(0, N); assert b.pp(1) == ([0] * 4 + [0] if on else p)


def test_2428():
    for have, want in ((1, 4), (2, 5), (4, 4)):
        b = mk(MO, me=[attr((2428,))]); b.set('w', have, 0, -1, 0); b.op('count_fx', 0, 4304, -1, 3); b.step(0, 0)
        assert b.get('w', 0, -1, 0) == want, have


def test_1558_crit_up():
    b = mk(me=[attr((1558, 3, 100)), atk(50, crit=16), atk(50)])
    c = loss(b, a=1); b.set_hp(1, H); n = loss(b, a=2); b.set_hp(1, H); b.step(0, N)
    assert loss(b, a=1) == c * 2; b.set_hp(1, H); assert loss(b, a=2) == n


def test_2380_crit_counts_as_hit():
    b = mk(me=[attr((2380, 2)), atk(50, (29, 7), crit=16), atk(50, (29, 7))]); b.step(0, N); b.op('count_fx', 0, 4012, 9)
    assert loss(b, a=2) == 0 and loss(b, a=1) == 7 and loss(b, a=1) == 7 and loss(b, a=1) == 0      # 不暴击不生效；只有 2 次；强制执行的是效果，攻击伤害仍为 0（术语表）


def test_2427():
    b = mk(MO, me=[attr((2427,), prio=3)], foe=[attr((585, 1, 1, 1, 1, 1, 1))]); b.step(0, 0)
    assert b.get('w', 0, -1, 0) == 2 and b.fx(0, 4001) and b.stages(1) == [0] * 6
    b.step(N, 0); assert b.stages(1) == [0] * 6; b.step(N, 0); assert b.stages(1)[0] == 1      # 剩 2 道 → 2 回合
    b = mk(MO, me=[attr((2427,))]); b.set('w', 5, 0, -1, 0); b.step(0, N); assert b.get('w', 0, -1, 0) == 5   # 满 5 道不减少


def test_1909():
    b = mk(me=[attr((1909, 100, 50), prio=3)], foe=[atk(50)]); b.set_hp(0, 300); b.step(0, 0); assert b.hp(0) == H
    b = mk(me=[attr((1909, 100, 50), prio=3)], foe=[atk(50)]); b.set_hp(0, 200); b.step(0, 0); assert b.hp(0) < H


def test_2425():
    base = loss(mk(me=[atk(60)]))
    assert loss(mk(me=[atk(60, (2425, 50, 1, 1, 25))])) == base * 150 // 100
    b = mk(me=[atk(60, (2425, 50, 1, 1, 25)), NOOP], foe=[NOOP]); b.set('pp', 1, 0, -1, 1); b.set('pp', 0, 1, -1, 0); assert loss(b) == base * 200 // 100


def test_2432_next_pet_pp():
    b = mk(me=[atk(30, (2432, 1, 1))], mates=(spec(0, skills=[-101]),)); b.set('pp', 2, 0, 1, 0)
    b.step(0, N); b.step(0, N); b.step(6, N); assert b.get('pp', 0, -1, 0) == 4


def test_2426():
    b = mk(MO, me=[atk(100, (2426,))], foe=[atk(100, (936, 100, 1, 1)), attr((936, 100, 1, 1))], foemates=(spec(0, skills=[-105, -106]),))
    b.set_hp(1, 1); b.step(0, N); assert b.get('w', 0, -1, 0) == 2 and b.fx_turns(1, 4804) == 2   # 绑定对方，换精灵继承
    b.step(N, 6); h = b.hp(0); b.step(N, 0); assert b.hp(0) == h and b.status(0, '中毒') == 0      # 第 1 回合
    b.step(N, 1); assert b.status(0, '中毒') == 0                                                  # 第 2 回合
    b.step(N, 0); assert b.hp(0) < h


# ═════════════ 芳馨·茉蕊儿 ═════════════
def test_2122_cover():
    b = mk(me=[attr((2122, 300, 5)), NOOP]); b.step(0, N); assert b.get('cover', 0) == 300
    b.set('pp', 0, 0, -1, 1); b.op('pct', 0, 100); b.step(N, N); assert b.pp(0)[1] == 0
    b.op('pct', 0, 250); b.step(N, N); assert b.pp(0)[1] == 5 and b.get('cover', 0) == 0


def test_1726():
    b = mk(me=[attr((1726, 2, 3, 1))], foe=[atk(10, prio=3)]); b.op('boost', 1, 0, 2); b.step(0, N)
    assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0
    for _ in range(2): b.step(N, 0); assert b.get('prio', 1) == 0             # 无选择时不计算先手，改由双方出手
    b = mk(me=[attr((1726, 2, 3, 1))]); b.step(0, N); assert b.stages(1) == [-1] * 6


def test_1726_prio_minus():
    b = mk(me=[attr((1726, 2, 3, 1)), NOOP], foe=[atk(10, prio=3)]); b.op('boost', 1, 0, 2); b.step(0, 0)
    for _ in range(2): b.step(1, 0); assert b.get('prio', 1) == 0
    b.step(1, 0); assert b.get('prio', 1) == 3


def test_2124():
    base = loss(mk(me=[atk(60)]))
    assert loss(mk(me=[atk(60, (2124, 50))])) == base                          # 50% 在确定模式下不触发
    b = mk(me=[atk(60, (2124, 50))]); b.op('boost', 0, 5, 1); assert loss(b) == base * 2
    b = mk(me=[atk(60, (2124, 50))]); b.op('drop', 1, 5, 1); assert loss(b) == base * 2


def test_939():
    for prio, on in ((-3, 1), (3, 0)):
        b = mk(me=[attr((939, 3), prio=prio)], foe=[attr(prio=0)]); b.set_hp(0, 100); h = b.hp(1); b.step(0, 0)
        assert h - b.hp(1) == on * (H // 3) and b.hp(0) == 100 + on * (H // 3)


def test_2123_infect_immune_but_others_land():

    b = mk(ZHU, me=[attr((2123, 3))]); b.set('v', 2, 0, -1, 0); b.set_hp(0, 100); b.op('turns_fx', 1, 47, 3); b.op('count_fx', 1, 1440, 1); b.step(0, 0)
    assert b.status(1, '感染') == 0 and b.status(1, '中毒') > 0 and '恢复体力' not in b.log


def test_2123():
    b = mk(me=[attr((2123, 3))]); b.set_hp(0, 100); assert loss(b) == 0 and b.hp(0) == 100                    # 没有回合类：什么都不给
    b = mk(me=[attr((2123, 3))]); b.set_hp(0, 100); b.op('turns_fx', 1, 47, 3); b.op('count_fx', 1, 1440, 1); assert loss(b) == H // 3 and b.hp(0) == 100 + H // 3      # 消掉了但被免疫：吸取
    b = mk(ZHU, me=[attr((2123, 3))]); b.set('v', 2, 0, -1, 0); b.op('turns_fx', 1, 47, 3); b.step(0, 0)
    assert b.status(1, '感染') > 0 and b.status(1, '中毒') > 0 and b.status(1, '睡眠') > 0 and b.status(1, '寄生') == 0 and not b.fx(1, 47)
    b = mk(ZHU, me=[attr((2123, 3))]); b.set('v', 3, 0, -1, 0); b.op('turns_fx', 1, 47, 3); b.step(0, 0); assert b.status(1, '寄生') > 0


# ═════════════ 洪荒·列奥尼达 ═════════════
def test_2020():
    b = mk(me=[attr((2020,))]); b.step(0, 0); assert b.get('prio', 0) == 0
    b.set_status(0, '中毒', 3); b.step(0, 0); assert b.get('prio', 0) == 3


def test_2398():
    b = mk(me=[attr((2398, 1, 3))]); b.step(0, N); assert b.stages(0) == [1] * 6 and b.fx_cnt(1, 4540) == 1
    b = mk(me=[attr((2398, 1, 3))], mates=(spec(0, skills=[-101]),)); b.step(6, N); b.set_hp(0, 100, 0); b.set_status(0, '害怕', 0); b.set_status(0, '失明', 3); b.step(0, N)
    assert b.get('hp', 0, 0) == 100 + H // 3 and not b.fx(1, 4540)


def test_2399():
    def one(seal):
        b = mk(LIE, me=[atk(30, (2399,))]); b.set('w', 1, 0, -1, 6); b.set('v', 2, 0, -1, 0); b.set_status(1, '衰弱', 4)
        if seal: b.op('count_fx', 1, 4011, 3)
        b.step(0, N); return b.status(1, '衰弱')
    assert one(True) == 1 + 2 and one(False) == 4                              # 1 回合 + 每层日晷；有宙变之殢时不递减
    b = mk(me=[atk(30, (2399,))]); b.op('count_fx', 0, 4011, 3); b.step(0, N); assert b.fx(1, 4540)


def test_2401():
    base = loss(mk(me=[atk(50)], mates=(0,), foemates=(0,)))
    b = mk(me=[atk(50, (2401,))], mates=(0,), foemates=(0,)); b.set('gone', 1, 0, 1); b.set('gone', 1, 1, 1)
    assert loss(b) == base * 160 // 100 + H * 2 // 10
    assert loss(mk(me=[atk(50, (2401,))], mates=(0,))) == base


def test_2401_threshold():
    for gone in (0, 1):
        b = mk(LIE, me=[atk(50, (2401,)), NOOP], mates=(0,), foemates=(0, 0))
        if gone: b.set('gone', 1, 1, 2)
        b.step(0, N); b.set('v', 1, 0, -1, 0); b.set('pp', 40 - 11, 0, -1, 1); b.set('ppmax', 40, 0, -1, 1); b.set('pp', b.get('ppmax', 0, 0, 0), 0, -1, 0)
        b.set_hp(0, 100); b.step(N, N)
        assert (b.pp(0)[1] == 40) == bool(gone)                                # 损失 11 点：阈值 12-1 才触发


def test_2400():
    b = mk(LIE, me=[atk(30, (2400,))]); b.step(0, N); assert b.get('w', 0, -1, 0) == 0
    b = mk(LIE, me=[atk(30, (2400,))], foemates=(0,)); b.set_hp(1, 1); b.step(0, N); assert b.get('w', 0, -1, 0) == 1      # 物理类型记录保留


def test_2396():
    base = loss(mk(me=[atk(30)]))
    b = mk(me=[atk(30, (2396,))])
    for k in range(6):
        b.set_hp(1, H); assert loss(b) == base * (100 + min(120, 30 * k)) // 100, k


def test_2397():
    b = mk(me=[atk(50, (2397,))], foemates=(0,)); b.op('count_fx', 1, 4540, 2, 1); b.set_hp(1, 1); b.step(0, N)
    assert not b.fx(1, 4540) and b.status(0, '星赐') > 0 and b.status(0, '星哲') > 0 and b.status(0, '星赎') == 0


# ═════════════ 格劳恩斯：技能 ═════════════
def test_2478_1229():
    for low in (1, 0):
        b = mk(me=[attr((2478, 100, 0), (1229, 3))]); b.set_hp(0, 300 if low else 540); b.set_hp(1, 400); d = loss(b)
        assert (b.status(1, '麻痹') > 0) == bool(low) and d == (0 if low else 540 // 3)


def test_2482():
    b = mk(me=[attr((2482, 1, 30))]); b.set_hp(0, 100); b.set_status(0, '中毒', 3); b.set_status(0, '失明', 3); b.step(0, N)
    assert b.hp(0) == 100 + 2 * (H * 30 // 100) and b.status(0, '中毒') == 0


def test_2479():
    for hp, on in ((150, 1), (200, 0)):
        b = mk(me=[attr((2479, 3, 30)), NOOP], foe=[atk(10, prio=3)]); b.step(0, N); b.set_hp(1, hp); b.step(1, 0)
        assert b.get('prio', 1) == (0 if on else 3)


def test_2484_2486_2483():
    b = mk(me=[attr((2484,))]); b.set_status(1, '中毒', 3); b.set_status(1, '失明', 3); b.step(0, 0); assert b.get('prio', 0) == 2
    base = loss(mk(me=[atk(30)]))
    b = mk(me=[atk(30, (2486, 1, 100))]); b.set_status(1, '失明', 3); b.set_status(1, '星赐', 3); assert loss(b) == base * 3
    b = mk(me=[attr((2483, 1, 30))]); b.set_status(1, '失明', 3); b.set_status(1, '星赐', 3); assert loss(b) == H * 60 // 100


def test_2485():
    for cover in (1, 0):
        b = mk(me=[attr((2485, 0, 22))]); b.op('shield', 1, 100)
        if cover: b.op('cover', 1, 100)
        b.step(0, N); assert b.get('shield', 1) == (0 if cover else 100) and b.get('cover', 1) == 0
        assert (b.status(1, '麻痹') > 0 and b.status(1, '焚烬') > 0) == bool(cover)


def test_2480():
    for st in (0, 1):
        b = mk(me=[attr((2480, 3)), NOOP]); b.set('pp', 1, 0, -1, 1)
        if st: b.set_status(1, '中毒', 3)
        b.step(0, N); assert b.pp(0)[1] == (1 if st else 4)


def test_2487_average():
    b = mk(GE, me=[atk(10, (2487,))]); b.set('v', 3, 0, -1, 0); b.set('v', 0, 0, -1, 1); b.set_hp(0, 100); b.set_hp(1, 100); b.step(0, N)
    assert (b.get('v', 0, -1, 0), b.get('v', 0, -1, 1)) == (1, 1)                    # 向下取整
    b = mk(GE, me=[atk(10, (2487,))]); b.set('v', 1, 0, -1, 0); b.set_hp(0, 100); b.set_hp(1, 100); b.step(0, N); assert b.get('v', 0, -1, 0) == b.get('v', 0, -1, 1) == 0


def test_2481():
    b = mk(GE, me=[atk(50, (2481,))], foemates=(0,)); b.set('v', 1, 0, -1, 0); b.set('v', 2, 0, -1, 1); b.set_hp(1, 1); b.step(0, N)
    assert b.fx(1, 4813); b.step(N, 6)                                         # 2 组：下只精灵前两种异常 + 两次 10% 吸取
    assert b.status(1, '束缚') > 0 and b.status(1, '麻痹') > 0 and b.status(1, '焚烬') == 0 and b.hp(1) == H - 2 * (H // 10) and not b.fx(1, 4813)


# ═════════════ 魂印 2093 ═════════════
def test_2093_high_hp_prio_leijie():
    b = mk(GE, me=[atk(30), NOOP]); assert b.get('sm', 0) == 2093; b.set_hp(1, 300); h = b.hp(1); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.status(0, '雷解') > 0 and b.get('v', 0, -1, 0) == 1 and b.status(1, '焚烬') == 0
    assert h - b.hp(1) > 0
    b = mk(GE, me=[atk(30), NOOP]); b.set_hp(1, 300); b.step(1, 0); assert b.get('prio', 0) == 0 and b.status(0, '雷解') == 0      # 属性技能不触发


def test_2093_self_reflect():                                                # 自己开着弹控：雷解弹给对手，自己算未触发，对手再得焚烬
    b = mk(GE, me=[atk(30)]); b.op('turns_fx', 0, 191, 3); b.set_hp(1, 300); b.step(0, N)
    assert b.status(0, '雷解') == 0 and b.get('v', 0, -1, 0) == 0 and b.status(1, '焚烬') > 0


def test_2093_low_hp_para():
    b = mk(GE); b.set_hp(0, 100); b.step(N, 0); assert b.status(1, '麻痹') > 0 and b.status(1, '烧伤') > 0 and b.get('v', 0, -1, 1) == 0
    b = mk(GE); b.set_hp(0, 100); b.op('count_fx', 1, 1440, 9); b.step(N, 0)
    assert b.status(1, '麻痹') == 0 and b.status(1, '烧伤') == 0 and b.get('v', 0, -1, 1) == 1


def test_2093_turn_end_heal_and_attr_debuff():
    b = mk(GE, me=[NOOP], foe=[attr((936, 100, 1, 1), prio=0)]); b.set_hp(1, 100); b.step(N, N)
    assert b.fx_cnt(1, 4810) == 2
    b.set_hp(0, 500)
    b.set_hp(1, 100); b.step(0, 0); assert b.get('prio', 1) == -2 and b.status(0, '中毒') == 0
    b = mk(GE); b.set_hp(0, 100); b.set_hp(1, 500); b.set_status(1, '失明', 3); h = b.hp(0); b.step(N, N)
    assert b.hp(0) >= h + b.get('hpmax', 0) // 3


def test_2093_turn_end_attack_buff():
    b = mk(GE, me=[atk(10)]); b.set_hp(0, 100); b.op('count_fx', 1, 1440, 99); b.step(N, N); assert b.fx_cnt(0, 4811) == 2
    b.step(0, 0); assert b.get('prio', 0) == 2


def test_2093_attack_buff_ash():
    b = mk(GE, me=[atk(10)]); b.op('count_fx', 0, 4811, 2); b.set_hp(1, 300); b.step(0, N)
    assert b.status(1, '焚烬') > 0 and b.fx_cnt(0, 4811) == 1


def test_2093_marks_immunity_and_convert():
    b = mk(GE); b.set('v', 1, 0, -1, 0); b.op('inflict', 0, ST['麻痹'], 2); assert b.status(0, '麻痹') == 0
    b.op('inflict', 0, ST['中毒'], 2); assert b.status(0, '中毒') == 0 and b.status(0, '雷解') > 0
    b.step(N, N); assert b.status(0, '雷解') == 2                              # 回合结束时转化为 3 回合，随后扣 1
    b = mk(GE); b.set('v', 1, 0, -1, 1); b.op('inflict', 0, ST['焚烬'], 2); assert b.status(0, '焚烬') == 0
    b.set_status(1, '星赐', 4); b.step(N, N); assert b.status(1, '星赐') == 0 and b.status(1, '烧伤') == 2


def test_2093_leave_pairs():
    b = mk(GE, mates=(spec(0, skills=[-101]),)); b.set('v', 3, 0, -1, 0); b.set('v', 1, 0, -1, 1); b.step(6, N)
    assert (b.get('v', 0, 0, 0), b.get('v', 0, 0, 1)) == (1, 1)               # 每 1 组保留 1 层
    b = mk(GE, mates=(spec(0, skills=[-101]),), foe=[attr((936, 100, 0, 1))]); b.set('v', 1, 0, -1, 0); b.set('v', 1, 0, -1, 1); b.step(6, 0)
    assert b.status(0, '麻痹') == 0
    b.step(N, 0); assert b.status(0, '麻痹') > 0                                    # 只有 1 回合


# ═════════════ 觉醒默认配招整体走一遍 ═════════════
def test_default_skills_run():
    for pid in (KE, LAI, MO, ZHU, LIE, GE):
        b = Battle([spec(pid, adv=1), 0, 0], [0, 0, 0], seed=pid)
        for k in (1, 2, 0, 3, 4, 1, 2, 3):
            if b.over: break
            legal = b.legal(0); f = b.legal(1)
            b.step(k if k in legal else legal[0], f[0])
