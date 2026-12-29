"""fx_c0：第 73～120 名共用效果。期望值按官方描述和节点总表推出。"""
from seer_env import *
N, H = 11, 541
def B(e=(), f=(), me=0, foe=0, cat='属性', power=0, crit=0, fcat='物理', fpower=80, slow=False, st={}, fst={}, **k):
    """我方技能 0 带效果 e、1 物攻 80、2 空属性；对方 0 物攻带效果 f、1 空属性。slow=我方后手。"""
    a = [custom_skill(0, cat, power, e, crit=crit), custom_skill(1, '物理', 80), custom_skill(2)]; b = [custom_skill(3, fcat, fpower, f), custom_skill(2)]
    g = Battle([spec(me, skills=a, **st), spec(0, skills=a), 0], [spec(foe, skills=b, **fst), spec(0, skills=b), 0], **k); g.set('st', 100 if slow else 900, 0, -1, 4)
    for s in (0, 1): g.set('sm', 0, s)
    return g
def lost(b, side, *a): h = b.hp(side); b.step(*a); return h - b.hp(side)
P = lost(B(), 1, 1, N); FEAR, PARA = ST['害怕'], ST['麻痹']

def test_12_749(): b = B([(12, 100), (749, 100, 1)]); b.step(0, N); assert b.status(1, '烧伤') > 0 and b.stages(1) == [-1] * 6
def test_1326():
    b = B([(1326, 1)]); b.step(0, N); assert b.stages(0) == [1] * 6; b = B([(1326, 1)]); b.op('shield', 0, 50); b.step(0, N); assert b.stages(0) == [2] * 6
def test_1055_485():                                               # 下 2 回合攻击无效；没有强化时不触发
    b = B([(485,)]); b.set_hp(0, 100); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == H
    b = B([(1055, 2)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == 0
    assert [lost(b, 0, N, 0) > 0 for _ in range(3)] == [False, False, True]
    b = B([(1055, 2), (485,)]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 and lost(b, 0, N, 0) > 0
def test_1823():                                                   # 都没触发才改等级；a5=1 改对手
    e = [(1823, 50, PARA, 50, FEAR, 1, -1, 0, -1, 0, 0, 0)]; b = B(e); b.step(0, N); assert b.stages(1) == [-1, 0, -1, 0, 0, 0] and not b.status(1, '麻痹')
    e = [(1823, 50, PARA, 100, FEAR, 1, -1, 0, -1, 0, 0, 0)]; b = B(e); b.step(0, N); assert b.status(1, '害怕') and b.stages(1) == [0] * 6
def test_1355():
    b = B([(1355, 1)], cat='物理', power=80, crit=16); b.step(0, N); b.op('inflict', 0, PARA, 2); assert not b.status(0, '麻痹'); b.op('inflict', 0, PARA, 2); assert b.status(0, '麻痹')
def nem(e):                                                        # 对手为自身天敌：对手属性克制我方
    me = next(i for i, p in PETS.items() if i); t = lambda i: int(pet_table()[lib_index(i)][1]); foe = next(i for i in PETS if i and type_chart()[t(i)][t(me)] > 1); b = B(e, me=me, foe=foe); return b
def lib_index(i): from seer_env._lib import lib; return lib.seer_pet_index(i)
def test_1489_1490():
    b = nem([(1489, 100, FEAR, 2, 100)]); b.step(0, N); assert b.status(1, '害怕') and not b.fx(0, 426)
    b = B([(1489, 100, FEAR, 2, 100)]); b.step(0, N); assert not b.status(1, '害怕') and not b.fx(0, 426)                             # 非天敌：整条不执行
    b = nem([(1489, 0, FEAR, 2, 100)]); b.step(0, N); assert b.fx(0, 426)
    b = nem([(1490, 100, FEAR, 2)]); b.step(0, N); assert b.status(1, '害怕')
def test_after_mover_only():                                       # 723、863、1799 只在后出手时结算；1799 先出手时整条不执行
    b = B([(723, 1, 2)]); b.step(0, 1); b.step(1, 0); assert b.get('prio', 1) == 0; b = B([(723, 1, 2)], slow=True); b.step(0, 1); b.step(1, 0); assert b.get('prio', 1) == -2 and b.get('first') == 0; b.step(1, 0); assert b.get('prio', 1) == 0
    b = B([(863, 1)]); b.step(0, 1); assert lost(b, 0, N, 0) > 0; b = B([(863, 1)], slow=True); b.step(0, 1); assert lost(b, 0, N, 0) == 0 and lost(b, 0, N, 0) > 0
    b = B([(1799, 50, PARA, 2)], slow=True); b.step(0, 1); assert [lost(b, 0, N, 0) > 0 for _ in range(3)] == [False, False, True]
    b = B([(1799, 50, PARA, 2)]); b.step(0, 1); assert not b.status(1, '麻痹') and lost(b, 0, N, 0) > 0
def test_dispel_rewards():
    b = B([(880, 3)]); b.op('turns_fx', 1, 761, 3, 10); b.step(0, N); b.step(1, 1); assert b.get('prio', 0) == 3; b.step(1, 1); assert b.get('prio', 0) == 0
    b = B([(913, 100)]); b.op('turns_fx', 1, 761, 3, 10); b.step(0, N); assert lost(b, 1, 1, N) == 2 * P and lost(b, 1, 1, N) == P
    b = B([(913, 100)]); b.step(0, N); assert lost(b, 1, 1, N) == P
def test_1688():
    b = B([(1688, 3, 100, PARA)]); b.set_hp(0, 100); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == H - H // 3 and b.hp(0) == 100 + H // 3 and b.status(1, '麻痹') and b.stages(0)[0] == 0
    b = B([(1688, 3, 100, PARA)]); b.step(0, N); assert b.hp(1) == H and not b.status(1, '麻痹')
def test_1294():                                                   # 都没消到 → 什么也不发生；消到任意一项 → 两种异常
    b = B([(1294,)]); b.set_hp(0, 100); b.step(0, N); assert b.hp(1) == H and b.hp(0) == 100
    b = B([(1294,)]); b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.op('shield', 1, 99); b.step(0, N); assert b.get('shield', 1) == 0 and b.stages(0)[1] == 0 and sum(b.status(1, k) > 0 for k in ST) >= 1 and b.log.count('进入') == 2
def test_1067():                                                   # 每回合使用技能时回 1/3；体力低于 1/2 时改为吸取
    b = B([(1067, 2, 3, 2, 3)]); b.step(0, N); b.set_hp(0, 300); assert lost(b, 1, 2, N) == 0 and b.hp(0) == 300 + H // 3
    b = B([(1067, 2, 3, 2, 3)]); b.set_hp(0, 100); b.step(0, N); assert b.hp(1) == H - H // 3 and b.hp(0) == 100 + H // 3
def test_1449():                                                   # 封自身技能回血，并按原本恢复量 1/1 反噬
    b = B([(1449, 2, 1)], f=[(43, 2)]); b.step(0, N); b.set_hp(1, 400); b.step(N, 0); assert '恢复体力' not in b.log and b.hp(1) == 400 - min(H // 2, H - 400)
def test_761():
    b = B([(761, 2, 50)]); b.step(0, N); b.set_hp(1, 100); b.op('heal', 1, 200); assert b.hp(1) == 200; b.op('heal', 0, 1)
def test_1450():
    b = B([(1450, 100, 3)]); b.set_hp(0, 100); assert lost(b, 1, 0, N) == 100 and b.hp(0) == 200; b = B([(1450, 100, 3)]); b.set('pp', 2, 1, -1, 1); assert lost(b, 1, 0, N) == 200
def test_1451():
    b = B([(1451, 200, 2)]); b.set_hp(1, 100); b.step(0, N); assert b.get('shield', 0) == 200; b = B([(1451, 200, 2)]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + H // 2 and b.get('shield', 0) == 0
    b = B([(1451, 200, 2)]); b.step(0, N); assert b.get('shield', 0) == 0
def test_1273(): b = B([(1273, 4)]); assert lost(b, 1, 0, N) == H // 4; b = B([(1273, 4)]); b.set_hp(0, 540); assert lost(b, 1, 0, N) == 0
def test_low_damage_followups():
    b = B([(1066, 300, 100, 50)], cat='物理', power=80); assert lost(b, 1, 0, 1) == P + 150; b = B([(1066, 300, 100, 50)], cat='物理', power=80, slow=True); assert lost(b, 1, 0, 1) == P + 100
    b = B([(1082, 300, 30)], cat='物理', power=80); assert lost(b, 1, 0, N) == P + H * 30 // 100; b = B([(1082, P, 30)], cat='物理', power=80); assert lost(b, 1, 0, N) == P                                   # 恰好等于不算低于
def test_1740():
    b = B([(1740, 40)]); b.step(2, N); assert lost(b, 1, 0, N) == 40 and lost(b, 1, 0, N) == 80;                       # PP 在出手结束时才扣，这一招自己的 PP 还是满的
    b = B([(1740, 40)]); b.step(0, N); assert b.hp(1) == H                                                                     # 没有不满的就没有伤害
def test_2031():
    b = B([(2031, 5, PARA, 99, FEAR)]); b.set('pp', 5, 0, -1, 0); b.step(0, N); assert b.pp(0)[:3] == [4, 5, 5] and b.pp(1)[:2] == [5, 5] and b.status(1, '麻痹')
def test_1860():
    b = B([(1860,)], cat='物理', power=80, slow=True); b.step(0, 1); assert b.get('first') == 0; b = B([(1860,)], cat='物理', power=80, slow=True); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 1); assert b.get('first') == 1
def test_195(): b = B([(195,)], cat='物理', power=80); b.set_stages(1, [0, 6, 0, 0, 0, 0]); assert lost(b, 1, 0, N) == P; b = B(cat='物理', power=80); b.set_stages(1, [0, 6, 0, 0, 0, 0]); assert lost(b, 1, 0, N) < P
def test_1103_2073():
    b = B([(1103, 100)], cat='物理', power=80); b.set_stages(1, [1, 0, 0, 0, 0, 0]); assert lost(b, 1, 0, N) == 2 * P; b = B([(1103, 100)], cat='物理', power=80); assert lost(b, 1, 0, N) == P
    b = B([(2073, 50)], cat='物理', power=80); b.set_status(1, '害怕', 2); b.set_status(1, '麻痹', 2); assert lost(b, 1, 0, N) == 2 * P
def test_920():
    b = B([(920, 50)], cat='物理', power=80); assert lost(b, 1, 0, N) == P and lost(b, 1, 1, N) == P * 150 // 100 and lost(b, 1, 1, N) == P
def test_692():                                                    # 只挡致命，并扣对手等量
    f = custom_skill(3, '物理', 80, crit=16); b = B([(692, 2)]); custom_skill(3, '物理', 80, crit=16); b.step(0, N); h = b.hp(1); assert lost(b, 0, N, 0) == 0 and b.hp(1) < h; custom_skill(3, '物理', 80); assert lost(b, 0, N, 0) == P
def test_574():                                                    # 牺牲后下一只：必先、必中、必暴
    b = B([(574,)]); b.step(0, 1); assert b.get('dead', 0); b.step(6, N); b.set('st', 10, 0, -1, 4); assert lost(b, 1, 1, 1) == 2 * P or b.get('first') == 0; b.set('st', 10, 0, -1, 4); b.set_hp(1, H); assert lost(b, 1, 1, 1) == P and b.get('first') == 1
def test_883():
    b = B([(883, 10, 20)], cat='物理', power=80); [b.step(0, N) for _ in range(3)]; b.step(N, 6); assert b.get('hpmax', 1) == H - H * 20 // 100; b.step(N, 5); b.step(N, 6); assert b.get('hpmax', 1) == H - H * 20 // 100
