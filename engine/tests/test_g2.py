"""可学普通技能一批，编号 700 以上（fx_g2.cpp 及 fx_b1/c2/e2 里的几条）。每个效果至少真正触发一次；断言来自官方描述。"""
from seer_env import *
from seer_env import custom_skill
from test_g1 import mk, dmg, got, st, hp0, add, taken, first_of, freq, P, D, N, HIT, SPC, NOP, FAST, SLOW, TY
up1 = lambda b: b.set_stages(1, [1, 0, 2, 0, 0, 0]); up0 = lambda b: b.set_stages(0, [1, 0, 2, 0, 0, 0]); dn0 = lambda b: b.set_stages(0, [-1, 0, -2, 0, 0, 0])
def pre(b, *fs): [f(b) for f in fs]; return b
def hp(v, side=0): return lambda b: b.set_hp(side, v)


def test_priority():
    kw = dict(first=False)
    b = pre(mk((714, 3), **kw), up1); assert first_of(b) == 0 and b.stages(1) == [0] * 6 and first_of(b) == 1
    assert first_of(pre(mk(1174, **kw), up0)) == 0 and first_of(mk(1174, **kw)) == 1
    assert first_of(pre(mk((1193, 2, 2), **kw), hp(400))) == 0 and first_of(mk((1193, 2, 2), **kw)) == 1
    assert first_of(pre(mk(1807, **kw), dn0)) == 0 and first_of(mk(1807, **kw)) == 1
    b = pre(mk(1634, prio=-3, **kw), hp(249)); assert first_of(b) == 0 and first_of(pre(mk(1634, **kw), hp(250))) == 1
    b = mk((1201, 100, 6, 1, 2), prio=9, **kw); b.step(0, NOP); assert b.status(1, '害怕') and not b.fx(0, 4003)
    b = mk((1201, 0, 6, 1, 2), prio=9, **kw); b.step(0, NOP); assert first_of(b, NOP) == 0 and first_of(b, NOP) == 1
    if {'火', '草'} <= set(TY):
        k2 = dict(mp=TY['草'], fp=TY['火'], me=SLOW, fs=FAST); big = {**k2, 'mp': TY['火'], 'fp': TY['草']}
        assert mk(1491, **k2).step(0, NOP) and first_of(mk(1491, **k2)) == 0 and first_of(mk(1491, **big)) == 1
        grass = next(i for i, t in enumerate(TYPES) if t and t[1] == '草'); assert first_of(mk(785, power=60, type=grass, **k2)) == 0 and first_of(mk(785, power=60, **k2)) == 1


def test_power_crit():
    b = mk((810, 20), power=60, fs=(9000, 300, 200, 300, 200, 50)); d = []
    for _ in range(4): h = b.hp(1); b.step(0, N); d.append(h - b.hp(1))
    assert d == [P(60), P(40), P(20), P(1)]
    assert dmg(1444, power=1, pre=hp(500)) == P(190) and dmg(1444, power=1) == P(140)
    assert dmg((1538, 0), pre=lambda b: b.set('st', 600, 1, -1, 2)) == P(120)
    assert dmg((1652, 10, 20), pre=hp(700)) == P(120)
    assert dmg((1685, 10, 15, 20), power=5, pre=lambda b: b.set_status(1, '麻痹', 3)) == 20 * P(5) and dmg((1685, 10, 15, 20), power=5) == 15 * P(5)
    assert dmg((1315, 100)) == 2 * D and .4 < freq(lambda s: dmg((1315, 50), det=False, seed=s) > 1.5 * D) < .6
    r = [(lambda b: (b.step(0, N), ('致命一击' in b.log, '失明' in b.statuses(1) or bool(b.statuses(1))))[1])(mk((1429, 100, 6), power=60, det=False, seed=s)) for s in range(200)]; assert all(x != y for x, y in r) and 60 < sum(x for x, _ in r) < 140
    b = mk((1204, 1)); b.step(0, N); assert '致命一击' in b.step(HIT, N) and '致命一击' not in b.step(HIT, N)
    b = mk((1204, 1), power=60); assert '致命一击' not in b.step(0, N) and '致命一击' in b.step(HIT, N) and '致命一击' not in b.step(HIT, N)
    b = mk((718, 3, 2)); b.step(0, NOP); assert '致命一击' in b.step(HIT, N)
    b = mk((1585, 3, 2)); b.step(0, HIT); assert '致命一击' in b.step(HIT, N)
    b = mk((1748, 1), power=60); assert '致命一击' not in b.step(0, N) and '致命一击' in b.step(HIT, N)


def test_damage():
    assert abs(dmg(890, pre=lambda b: b.set_stages(0, [0, 0, 1, 0, 0, 0])) - 2 * D) <= 1 and dmg(890) == D and abs(dmg(1178) - 2 * D) <= 1 and dmg(1178, pre=lambda b: b.set_stages(0, [0, 0, 1, 0, 0, 0])) == D
    big = (2000, 300, 200, 300, 200, 50)
    if 3142 in PETS: b = mk((1063, 50), power=60, fp=3142, fs=big); b.step(0, N); x = b.log; b = mk(3, power=60, fp=3142, fs=big); b.step(0, N); g = lambda s: int(s.split('受到攻击伤害 ')[1].split('，')[0]); assert abs(g(x) - g(b.log) * 1.5) <= 1
    b = pre(mk((1037, 1, 50)), up1); b.step(0, N); h = b.hp(1); b.step(HIT, N); assert abs(h - b.hp(1) - 1.5 * D) <= 1; h = b.hp(1); b.step(HIT, N); assert h - b.hp(1) == D
    b = pre(mk((1037, 1, 50), power=60), up1); b.step(0, N); h = b.hp(1); b.step(HIT, N); assert abs(h - b.hp(1) - 1.5 * D) <= 1
    assert dmg((1176, 100, 2, 300)) == 2 * D and dmg((1176, 30, 2, 300)) == D + 300
    assert dmg((1328, 100, 3, 10, 100)) == 3 * D and dmg((1328, 10, 3, 10, 30)) == D
    assert dmg((1701, 100)) == 2 * D and dmg((1701, 50)) == D and dmg((1701, 50), first=False, foe=NOP) == 2 * D
    assert abs(dmg((1581, 2, 200), pre=hp(499, 1)) - 3 * D) <= 2 and dmg((1581, 2, 200)) == D
    assert dmg((1673, 6, 666)) == 666 and dmg((1673, 100, 666)) == 1000 and dmg((1318, 100, 1)) == 1000 and st((1318, 5, 1), who=1) == [-1] * 6
    b = mk((929, 2), power=1, first=False); b.set_hp(0, 500); b.step(0, HIT); assert b.hp(1) == 1000 - 2 * D and b.hp(0) == 500 - D + 2 * D
    b = mk((790, 2)); b.step(0, N); b.op('turns_fx', 1, 125, 5, 10); assert b.get('fx_cnt', 1, -1, 125) is not None
    for e, k in ((750, dict()), (750, dict(first=False))):
        b = mk(e, power=60, **k); custom_skill(3, '属性', 0, effects=[(125, 5, 10)], prio=9); b.step(HIT, NOP); h = b.hp(1); b.step(0, NOP); assert h - b.hp(1) == (10 if b.get('first') else 10); custom_skill(3, '属性', 0)


def test_ignore_cap():                                              # 750 先出手时、790 n 回合内无视伤害限制
    b = mk(750, power=60); custom_skill(3, '属性', 0, effects=[(125, 5, 10)]); b.step(HIT, NOP); h = b.hp(1); b.step(HIT, NOP); assert h - b.hp(1) == 10; h = b.hp(1); b.step(0, NOP); assert h - b.hp(1) == D
    b = mk((790, 3)); custom_skill(3, '属性', 0, effects=[(125, 5, 10)]); b.step(0, NOP); h = b.hp(1); b.step(HIT, NOP); assert h - b.hp(1) == D; custom_skill(3, '属性', 0)


def test_extra_damage():
    assert add((744, 300), pre=hp(900, 1)) == 300 and add((744, 300)) == 0 and add((751, 40), pre=hp(500, 1)) == 200
    assert add((808, 80), pre=up0) == 160 and add((814, 40)) == 160 and add((814, 40), first=False, foe=NOP) == 0
    assert add(818, first=False, foe=HIT) == D and add(818) == 0
    b = mk((838, 200)); b.step(0, N); assert b.hp(1) == 1000; b.step(NOP, N); assert b.hp(1) == 800; b.step(NOP, N); assert b.hp(1) == 800
    assert add((932, 50)) == 150 and add((932, 50), first=False, foe=NOP) == 0 and add((996, 2, 30)) == 300 and add((996, 2, 30), pre=hp(400)) == 0
    assert add((1046, 3)) == 333 and add((1046, 3), pre=lambda b: b.set_status(1, '麻痹', 3)) == 0
    b = mk((1072, 20, 5, 50)); b.step(0, N); b.step(0, N); assert b.hp(1) == 1000 - 200 - 250
    b = mk((1272, )); b.op('shield', 0, 123); b.step(0, N); assert b.hp(1) == 877
    for e in (1282, 1313):
        b = mk((e, 500), bench=1); b.step(0, N); assert b.hp(1) == 500 and b.hp(0) == 1000
        b = mk((e, 500), bench=1, must=False, acc=0); b.step(0, N); assert b.hp(1) == 1000 and b.hp(0) == 0; b.step(6, N); b.step(NOP, HIT); assert ('技能无效' in b.log) == (e == 1313)
    b = mk((1480, 150, 50, 300)); b.step(0, N); b.step(0, N); assert b.hp(1) == 1000 - 150 - 200 and add((1528, 50)) == 50
    assert dmg((1553, 2, 30)) == D + D * 30 // 100 and dmg((1553, 2, 30), pre=hp(400)) == D
    b = mk((1563, 150, 300, 150)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (850, 700)
    b = pre(mk((1563, 150, 300, 150), bench=1), hp(100)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (0, 400)
    b = mk((1574, 10, 15, 40)); b.step(0, N); b.step(0, N); assert b.hp(1) == 1000 - 60 - 150
    assert add((1653, 10, 30), pre=hp(550, 1)) == 150
    b = mk((1720, 40)); b.op('shield', 1, 200); b.step(0, N); assert b.hp(1) == 920
    b = pre(mk((1185, 2)), hp(800)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (400, 600)
    b = mk((1324, ), bench=1, fs=(3000, 300, 200, 300, 200, 50)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (0, 2000); custom_skill(3, '属性', 0, effects=[(43, 1)]); b.step(6, N); b.step(N, NOP); assert b.hp(1) == 2000; custom_skill(3, '属性', 0)
    b = mk((1908, 100, 2, 0, 1)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (500, 1000)
    b = mk((1908, 0, 2, 100, 4)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (1000, 750)
    b = mk((764, 4, 3)); b.step(0, NOP); assert b.hp(1) == 1000; b.step(NOP, HIT); assert b.hp(1) == 667
    b = mk((1142, 1, 50)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (1, 1000 - 499)
    b = mk((1007, 3, 100, 6, 1)); b.step(0, N); b.step(HIT, N); assert b.status(1, '害怕') and b.stages(1) == [0] * 6
    b = mk((1007, 3, 0, 6, 1)); b.step(0, N); b.step(HIT, N); assert b.stages(1) == [-1] * 6
    b = mk((1028, 3, -2, 0, -2, 0, -2, 0, 3)); b.step(0, N); assert b.stages(1) == [-2, 0, -2, 0, -2, 0] and b.hp(1) == 1000; b.set_stages(1, [-6, 0, -6, 0, -6, 0]); b.step(NOP, N); assert b.hp(1) == 667


def test_heal():
    assert hp0((704, 650, 650)) == 700 and hp0((704, 100, 100), start=300) == 100 and hp0((708, 150, 2)) == 300 and hp0((708, 150, 2), start=600) == 150
    b = pre(mk((724, 4, 100, 2)), hp(300)); b.step(0, HIT); assert b.hp(0) == 800 - D
    assert hp0((734, 200)) == 200 and hp0((734, 200), pre=up1) == 0
    b = pre(mk((746, 5, 5)), hp(300), hp(500, 1)); custom_skill(3, '属性', 0, effects=[(43, 4)]); b.step(0, NOP); assert (b.hp(0), b.hp(1)) == (550, 750); custom_skill(3, '属性', 0)
    assert hp0((1015, 3)) == 333 and hp0((1015, 3), pre=hp(200, 1)) == 0
    b = pre(mk((1025, 1)), hp(1), up1); b.step(0, N); assert b.hp(0) == 1000 and b.stages(0) == [1, 0, 2, 0, 0, 0]
    assert hp0((1039, 4, 3, 2), start=600) == 333 and hp0((1039, 4, 3, 2)) == 700
    b = pre(mk((1148, 150, 250)), hp(300)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (550, 750)
    b = pre(mk((1362, 200)), hp(300)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (500, 800)
    b = pre(mk((1723, 200, 1, 100)), hp(100)); b.step(0, N); assert b.hp(1) == 800; b.set('pp', 0, 1, -1, 0); b.step(0, N); assert b.hp(1) == 500
    b = pre(mk((1925, 4)), hp(100)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (350, 750)
    b = pre(mk(705), hp(100), hp(900, 1)); b.step(0, N); assert (b.hp(0), b.hp(1)) == (900, 100)
    b = pre(mk(1463), hp(1), dn0); b.set_status(0, '麻痹', 0); b.step(0, HIT); assert b.hp(0) == 1000 and b.stages(0) == [0] * 6
    b = pre(mk(1463, bench=1), hp(1)); b.step(0, NOP); b.step(NOP, HIT); assert b.hp(0) == 0                       # 只管当回合


def test_stages():
    assert st((706, 2), pre=dn0, who=1) == [-2, 0, -4, 0, 0, 0] and st((706, 2), pre=dn0) == [0] * 6
    b = mk((712, 3, 1, 0, 1, 0, 0, 0)); b.step(0, HIT); assert 1000 - b.hp(0) <= 3; b.step(NOP, SPC); assert 1000 - b.hp(0) <= 6
    b = mk(727, first=False); b.step(NOP, NOP); custom_skill(3, '属性', 0, effects=[(5, 0, 100, -2)]); b.step(0, NOP); assert b.stages(0) == [0] * 6; custom_skill(3, '属性', 0)
    b = pre(mk((765, 3)), up1); b.step(0, N); assert b.stages(1) == [0] * 6; b.set_stages(1, [1] * 6); b.step(NOP, N); assert b.stages(1) == [0] * 6; b.step(NOP, N); b.set_stages(1, [1] * 6); b.step(NOP, N); assert b.stages(1) == [1] * 6
    assert st(896, pre=dn0) == [2, 0, 4, 0, 0, 0]
    assert st((1009, 1), pre=up1, who=1) == [-1] * 6 and st((1009, 1), who=1) == [0] * 6 and st(1113, pre=up0) == [0] * 6
    assert st((1130, 1), pre=hp(500), who=1) == [-2] * 6 and st((1130, 1), who=1) == [-1] * 6
    b = pre(mk((1134, 1)), dn0); b.step(0, N); assert b.stages(1) == [-1, 0, -2, 0, 0, 0] and b.stages(0) == [0] * 6 and st((1134, 1)) == [1] * 6
    assert st((1191, 1)) == [-1] * 6
    b = pre(mk((1260, 3)), dn0); b.step(0, N); assert b.stages(1) == [-2, 0, -4, 0, 0, 0]; b.op('drop', 0, 0, 1); assert b.stages(0) == [0] * 6
    assert st((1346, 3, 100, 1, 1)) == [1] * 6 and st((1346, 3, 0, 1, 1), who=1) == [-1] * 6
    assert st((1352, 1), pre=dn0) == [1] * 6 and st((1352, 1)) == [0] * 6
    assert st((1476, 1, 2), pre=hp(400), who=1) == [-2] * 6 and st((1476, 1, 2), who=1) == [-1] * 6
    b = pre(mk((1468, 300, 1)), up1, dn0); b.op('shield', 1, 200); b.step(0, N); assert b.hp(1) == 700 and b.stages(0) == b.stages(1) == [0] * 6 and b.pp(1)[:4].count(0) == 1 and b.get('shield', 1) == 0


def test_status():
    b = mk((771, 3, 100)); b.step(0, N); b.step(HIT, N); assert len(b.statuses(1)) == 1
    b = mk((782, 60, 2, 40, 100)); b.step(0, N); assert not b.statuses(1); b.step(0, N); assert b.statuses(1)
    b = pre(mk((788, 2)), up1); b.step(0, N); b.op('inflict', 0, 0, 3); assert not b.statuses(0)
    assert all(ST_CLASS[x] == '控制' for x in got((846, 100, 2))) and len(got((846, 100, 2))) == 2
    assert len(got((851, 2))) == 2 and set().union(*(got((851, 2), det=False, seed=s) for s in range(120))) == {'害怕', '失明', '烧伤', '冻伤', '中毒'}
    b = pre(mk((916, 0, 20)), hp(1)); b.step(0, N); assert b.hp(0) == 1000
    b = pre(mk((916, 100, 20)), hp(1)); b.step(0, N); assert b.hp(0) == 1 and b.status(1, '失明')
    assert add((917, 0, 4, 4)) == 250 and got((917, 100, 0, 4)) == {'麻痹'} and add((1000, 0, 1, 200)) == 200 and got((1000, 100, 0, 200)) == {'麻痹'}
    b = mk((1865, 2)); b.step(0, N); assert len(b.statuses(0)) == 2
    if {'火', '草'} <= set(TY): b = mk((1488, 100, 0), mp=TY['草'], fp=TY['火'], me=FAST, fs=SLOW); b.step(0, N); assert '麻痹' in b.log
    assert got((1488, 100, 0)) == set()
    b = mk((2371, 100, 41, 1)); b.step(0, HIT); assert b.status(0, '狂信') and b.hp(0) == 1000


def test_defence():
    for e, first in ((720, True), ((721, 2), False)):
        b = mk(e, first=first); custom_skill(1, '物理', 60, must=False); b.step(0, NOP if e != 720 else HIT); h = b.hp(0); assert e != 720 or h == 1000
        b.step(NOP, HIT); assert (b.hp(0) < h) == (e == 720)
    custom_skill(1, '物理', 60)
    assert taken((874, 3, D + 1)) == 0 and taken((874, 3, D)) == D
    b = mk((1202, 200, 1, 50), power=60); b.step(0, HIT); assert b.hp(0) == 1000 - (D - 50); b.step(NOP, HIT); assert b.hp(0) == 1000 - (D - 50) - D
    b = mk((1259, 3, 100, 0, 0, 0, -2, -2, 0)); b.step(0, HIT); assert b.hp(0) == 1000 and b.stages(1) == [0] * 6
    b = mk((1259, 3, 0, 0, 0, 0, -2, -2, 0)); b.step(0, HIT); assert b.hp(0) == 1000 - D and b.stages(1) == [0, 0, 0, -2, -2, 0]
    b = mk(1545); b.op('shield', 1, 200); b.step(0, N); assert b.get('shield', 1) == 0 and b.get('shield', 0) == 200


def test_seal():
    b = mk((854, 120)); custom_skill(2, '特殊', 130); b.step(0, HIT); assert b.hp(0) < 1000; h = b.hp(0); b.step(NOP, SPC); assert b.hp(0) == h; b.step(NOP, SPC); assert b.hp(0) < h; custom_skill(2, '特殊', 60)
    b = mk((1266, 4, 1)); b.step(0, NOP); b.step(NOP, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) < 1000
    b = mk((1664, 160)); b.step(0, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) < 1000
    b = pre(mk((1664, 160), power=60, bench=1), hp(1, 1)); b.step(0, N); b.step(N, 6); b.step(NOP, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) < 1000


def test_pp():
    b = mk((1494, 100, 1)); b.step(0, N); assert b.pp(1)[:4].count(0) == 1; b = pre(mk((1494, 100, 1)), hp(999)); b.step(0, N); assert 0 not in b.pp(1)[:4]
    b = mk((1589, 3)); b.set_status(1, '麻痹', 3); b.step(0, N); assert b.pp(1)[:4].count(0) == 3
    b = mk((1603, 100, 2)); p = b.pp(1); b.step(0, N); assert [x - y for x, y in zip(p, b.pp(1))][:4] == [2] * 4
    b = pre(mk((1663, 5), power=60, bench=1), hp(1, 1)); b.step(0, N); b.step(N, 6); assert b.pp(1)[:4] == [0] * 4


def test_next_pet_and_copy():
    b = mk(1812, bench=1, first=False); b.step(0, N); b.step(6, N); b.set('st', 1, 0, -1, 4); b.step(NOP, NOP); assert b.get('first') == 0; b.step(NOP, NOP); assert b.get('first') == 1
    b = mk((904, 1, 500, 3), bench=1); b.op('turns_fx', 1, 47, 5); b.step(0, N); assert not b.fx(1, 47); b.step(6, N); assert b.get('shield', 0) == 500; b.op('inflict', 0, 0, 3); assert not b.statuses(0); b.op('inflict', 0, 0, 3); assert b.statuses(0)
    b = mk((904, 1, 500, 3), bench=1); b.step(0, N); b.step(6, N); b.step(NOP, NOP); assert '技能无效' in b.log
    for e, f in ((1911, 'cover'), (1937, 'shield')):
        b = mk((e, 350), bench=1); b.step(0, N); b.step(6, N); assert b.get(f, 0) == 350
        b = pre(mk((e, 350), bench=1), hp(1)); b.step(0, HIT); b.step(6, N); assert b.get(f, 0) == 0                  # 被击败下场不算
    foe = [(43, 2)]; n = 0
    for s in range(40):
        b = pre(mk(1619, first=False, det=False, seed=s), hp(100), hp(1000, 1)); custom_skill(3, '属性', 0, effects=[(885, 1)]); b.step(0, NOP); assert (b.stages(0) == [1] * 6) != (b.hp(0) == 600); n += b.hp(0) == 600
    custom_skill(3, '属性', 0); assert 8 < n < 32
    b = pre(mk(1619), hp(100)); b.step(0, NOP); assert b.hp(0) == 600                                              # 对手还没出手：没有可复制的


def test_exclusive():
    if 4500 in PETS:                                                # 武心婵：单片龙鳞
        for e, k in ((1996, 1), (1997, 2), (1998, 4)): b = mk(e, mp=4500); b.set('v', 0, 0, -1, 0); b.step(0, N); assert b.get('v', 0, -1, 0) & k
    b = mk(1503); b.step(0, N); assert b.hp(1) == 1000
    h = next(i for i in PETS if '霍德尔' in PETS[i]['name']); b = mk(1501, 1503, mp=h); b.step(0, N); assert 500 <= b.hp(1) < 1000
    if {'火', '草'} <= set(TY):                                       # 2276：场下对自身克制系数最高的一只
        a = next(i for i in PETS if '阿尔忒弥斯' in PETS[i]['name']); custom_skill(0, '属性', 0, effects=[(2276,)]); ty = type_chart(); t = lambda i: next(k for k, x in enumerate(TYPES) if x and x[1] == PETS[i]['type'])
        foes = [0, TY['草'], TY['火'], 5000]; b = Battle([spec(a, skills=[-101])], [spec(x) for x in foes]); b.step(0, N); best = max(range(1, 4), key=lambda i: ty[b.get('type', 1, i)][b.get('type', 0)]); assert b.get('fx', 1, best, 5529) or '5529' in b.log
