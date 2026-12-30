"""五轮排查（2026-12-27）改过的地方，每条一个断言。依据写在 docs/近似/g.md 和 docs/排查记录.md。"""
from seer_env import *
from seer_env import custom_skill
from test_g1 import mk, dmg, got, st, hp0, add, taken, first_of, freq, P, D, N, HIT, SPC, NOP, FAST, SLOW, TY
from test_g2 import pre, hp, up1, up0, dn0
FANG, SOAK = 5140, 4706


def test_items_locked():                                            # 瘫痪、凝滞：不能切换，但能用药（2026-12-28 实战 3 次，推翻 2024 年文章的“不能嗑药”）
    for s, sw in (('瘫痪', 0), ('凝滞', 0), ('沉默', 1)):
        b = mk(bench=1); assert {6, 12, 13, 14} <= set(b.legal(0)); b.set_status(0, s, 3); b.set_hp(0, 500); b.step(NOP, NOP); m = set(b.legal(0)); assert {12, 13, 14} <= m and (6 in m) == bool(sw), (s, m)
    b = mk(bench=1); b.set_status(0, '瘫痪', 3); b.set_hp(0, 500); b.step(12, NOP); assert not b.status(0, '瘫痪') and b.hp(0) == 670 and '无法行动' not in b.log, b.log      # 修：解掉瘫痪，恢复 170


def test_self_source_dot():                                         # 沉默、烈焰诅咒、束缚的伤害来源是自身
    for s, n in (('沉默', 3), ('烈焰诅咒', 3), ('束缚', 1)):
        for w in (None, '臣服', '星哲'):
            b = mk(); b.set_status(1, s, n); b.set_hp(0, 900)
            if w: b.set_status(0, w, 3)
            b.step(NOP, NOP); assert b.hp(1) == 1000 - 125, (s, w, b.hp(1))
    b = mk(); b.set_status(0, '沉默', 3); b.set_hp(1, 0); b.step(NOP, NOP); assert b.hp(0) == 1000           # 对手 0 血时沉默不结算


def test_hard_before_floor():                                       # 坚硬早于保底：沸涌的 30% 保底不再被坚硬削掉
    b = Battle([spec(0, skills=[custom_skill(0, '物理', 10)], stats=FAST)], [spec(0, skills=[custom_skill(1)], stats=SLOW, trait='坚硬', trait_lv=3)]); b.set_status(1, '沸涌', 3); b.step(0, N); assert b.get('atk_taken', 1) == 300
    a = [Battle([spec(0, skills=[custom_skill(0, '物理', 100)], stats=FAST)], [spec(0, skills=[custom_skill(1)], stats=SLOW, **k)]) for k in ({}, dict(trait='坚硬', trait_lv=3))]
    for b in a: b.step(0, N)
    x, y = (b.get('atk_taken', 1) for b in a); assert y == x - x // 10 or abs(y - x * .9) <= 1


def test_must_level():                                              # 必先级别：1634 十级、1412 十一级；435 四级、1812 五级
    b = Battle([spec(0, skills=[custom_skill(0, '物理', 60, effects=[(1634,)])], stats=SLOW)], [spec(0, skills=[custom_skill(1, '物理', 60, effects=[(1412,)])], stats=FAST)], host=1)
    b.set_hp(0, 200); b.set_hp(1, 200); b.step(0, 0); assert b.get('first') == 0; custom_skill(1, '物理', 60)


def test_reflect_respects_caster():                                 # 弹回来的异常也要看施放方的草系免寄生、凝滞免控
    a = custom_skill(4, '属性', 0, effects=[(15, 100)]); b = Battle([spec(0, skills=[a], stats=FAST)], [spec(0, skills=[custom_skill(1, '属性', 0)], stats=SLOW)])
    b.op('turns_fx', 1, 191, 5); b.step(0, N); assert b.status(0, '害怕'); b.set_status(0, '害怕', 0); b.set_status(0, '凝滞', 5); b.step(0, N); assert not b.status(0, '害怕') and not b.status(1, '害怕')
    custom_skill(1, '物理', 60)


def test_soft_must_hit():                                           # 假必中（574、754、435）：命中下降仍可打空；真必中（1812）不受影响
    def go(e, stage, n=60):
        k = 0
        for s in range(n):
            b = mk(e, bench=1, det=False, seed=s, first=True); b.step(0, N); b.step(6, N)
            b.set_stages(0, [0, 0, 0, 0, 0, stage]); b.set_hp(1, 1000); custom_skill(1, '物理', 60, acc=50, must=0); b.step(HIT, N); custom_skill(1, '物理', 60); k += b.hp(1) < 1000
        return k / n
    assert go(574, 0) == 1 and 0.05 < go(574, -6) < .5 and go(435, -6) < .5 and go(1812, -6) == 1


def test_immunity_no_extend():                                      # 免异常、免弱后出手不延长；免断（821）照旧延长
    for e in (48, 191, 47):
        b = mk((e, 2), first=False); b.step(0, NOP); assert b.fx_turns(0, e) == 1, e
        b = mk((e, 2)); b.step(0, NOP); assert b.fx_turns(0, e) == 1
    b = mk((821, 2), first=False); b.step(0, NOP); assert b.fx_turns(0, 821) == 2


def test_tough_refill():                                            # 顽强、回神：对手出手流程结束时看体力，0 血、附加伤害、秒杀都算；回合末的伤害不算
    a = custom_skill(0, '属性', 0, effects=[(1282, 5000)]); n = {}
    for t in ('顽强', '回神'):
        k = 0
        for s in range(1500):
            b = Battle([spec(0, skills=[a], stats=FAST)], [spec(0, skills=[custom_skill(1)], stats=SLOW, trait=t, trait_lv=5)], det=False, seed=s); b.step(0, N); k += b.hp(1) == {'顽强': 2, '回神': 1000}[t]
        n[t] = k / 1500
    assert all(.045 < v < .095 for v in n.values()), n                 # 5 星 7%
    k = 0
    for s in range(400):
        b = Battle([spec(0, skills=[custom_skill(0)], stats=FAST)], [spec(0, skills=[custom_skill(1)], stats=SLOW, trait='顽强', trait_lv=5)], det=False, seed=s); b.set_hp(1, 50); b.set_status(1, '沉默', 3); b.step(0, N); k += b.hp(1) > 0
    assert k == 0


def test_star_marks():                                              # 星芳之缠、星海之浸：“对手”是打过来的一方
    for m, t in ((FANG, '火'), (SOAK, '草')):
        o = next(i for i in PETS if i and PETS[i]['type'] == t and PETS[i].get('soulmark', 0) not in (1847, 1848, 1849)); kw = dict(mp=o)
        b = mk(power=60, **kw); b.op('count_fx', 1, m, -1); b.step(0, N); a = b.get('atk_taken', 1); assert f'真实伤害 {a}' in b.log and f'百分比伤害 {a // 2}' in b.log and not b.fx(1, m)
    b = mk(power=60); b.op('count_fx', 1, FANG, -1); b.step(0, N); assert '真实伤害' not in b.log and '百分比伤害' in b.log and b.fx(1, FANG)


def test_params():                                                  # 之前没读的官方参数
    for a1, phy, spe in ((0, 1, 0), (2, 1, 1), (1, 0, 1)):               # 599：0 只减物理，2 都减
        for foe, cut in ((HIT, phy), (SPC, spe)):
            b = mk((599, 3, a1, 50)); b.step(0, foe); x = b.get('atk_taken', 0); c = mk(); c.step(0, foe); y = c.get('atk_taken', 0); assert (x == y - y // 2 or x == y // 2) if cut else x == y, (a1, foe, x, y)
    assert dmg((606, 0), pre=hp(500, 1)) == P(120) and dmg((606, 1), pre=hp(500, 1)) == D and dmg((606, 1), pre=hp(500)) == P(120) and dmg((606, 0), pre=hp(500)) == D
    b = mk((1003, 100, 6, 1)); b.step(0, N); assert b.status(1, '害怕') and not b.status(1, '冰封')
    b = pre(mk((1139, 2, 1, 1)), hp(500)); b.step(0, N); assert b.status(0, '中毒') and b.status(1, '中毒'); [b.step(NOP, N) for _ in range(2)]; assert b.hp(0) == 1000
    for a1 in (0, 1):
        b = mk((1655, 3, a1, 2)); b.set('pp', 5, 0, -1, 2); p = b.pp(1)[0]; b.step(0, N); assert b.pp(0)[2] == 7 and b.pp(1)[0] == p - a1
    for a2, a3, h, p in ((2, 3, 100 + 333, 7), (40, 1, 1000, None)):
        b = pre(mk((2067, 1, 100, a2, a3)), hp(100)); b.set('pp', 5, 0, -1, 2); b.step(0, NOP); assert b.hp(0) == h and (b.pp(0)[2] == p if p else b.pp(0)[2] > 7)
    for k, z in ((2, 2), (5, 4)):
        b = mk((2163, k)); b.op('turns_fx', 1, 47, 5); b.op('turns_fx', 1, 821, 5); b.step(0, N); assert sum(v == 0 for v in b.pp(1)[:4]) == z, (k, b.pp(1))


def test_round1():
    b = mk((8, ), power=2000); b.set_hp(1, 300); b.set('shield', 50, 1); b.step(0, N); assert b.hp(1) == 1                      # 8：有护盾也余 1
    b = mk((765, 3), fs=(1000, 300, 200, 300, 200, 50)); custom_skill(3, '属性', 0, effects=[(4, 0, 100, 1)]); s = []
    for i in range(4): b.step(0 if not i else HIT, NOP); s.append(b.stages(1)[0])
    custom_skill(3, '属性', 0); assert s == [0, 0, 0, 1], s                                                                       # 765：3 回合消 3 次
    b = pre(mk((658, 100)), hp(30)); b.step(0, HIT); assert b.hp(0) <= 0 and b.hp(1) < 1000                                      # 658：被打死也反馈
    for e in ((1282, 100), (1313, 100), (136, 2)):                                                                            # 命中但效果失效：不算未命中
        c = custom_skill(5, '属性', 0, effects=[e]); q = Battle([spec(0, skills=[c], stats=FAST)], [spec(0, skills=[-102], stats=SLOW)]); q.set_hp(0, 400); q.op('count_fx', 1, 4001, 1); q.step(0, N); assert q.hp(0) == 400, (e, q.log)
    f = sum((lambda b: (b.step(0, N), b.step(HIT, N), '致命一击' in b.log)[2])(mk((498, 5, 8), det=False, seed=s, fs=(30000, 300, 200, 300, 200, 50))) for s in range(1200)) / 1200; assert .1 < f < .155, f     # 自定义技能本身致命值 0，+1/8
    b = mk((874, 3, 300), first=False, bench=1); b.step(0, HIT); assert b.fx_turns(0, 874) == 2; b.step(6, N); assert b.fx(0, 874)      # 874：不后延，自己换人不丢
    b = pre(mk((506, 1), first=False), hp(100)); b.step(0, NOP); b.set_hp(0, 10); b.step(NOP, HIT); assert b.hp(0) == 1                 # 506：后手顺延到下回合
    b = mk((838, 200), bench=1); b.step(0, N); b.step(6, N); assert b.hp(1) == 1000; b.step(NOP, N); assert b.hp(1) == 800; b.step(NOP, N); assert b.hp(1) == 800   # 838：己方下次用技能后结算，换人不丢，只一次
    b = mk((746, 5, 5)); b.step(0, N); b.set_hp(0, 100); b.set_hp(1, 100); b.set_status(1, '星赎', 3); b.op('heal', 1, 100); assert b.hp(1) == 230 and b.hp(0) == 230      # 746：按对手实际恢复量
    b = mk((1259, 3, 0, 0, 0, 0, -2, -2, 0), first=True); b.step(0, NOP); assert b.stages(1)[3:5] == [-2, -2]                         # 1259：对手用属性技能也给补偿


def test_1664_late():
    b = mk((1664, 160), first=False, bench=1, power=2000, fs=(100, 300, 200, 300, 200, 400)); b.step(0, NOP); assert not b.fx(0, 1664)                     # 后出手击败：没有“延续”
    b = mk((1664, 160), first=True, bench=1, power=2000, fs=(100, 300, 200, 300, 200, 50)); b.step(0, NOP); assert b.fx(0, 1664)


def test_copy_attack():                                             # 1619：复制到攻击技能时照样有伤害
    n = 0
    for s in range(40):
        b = pre(mk(1619, det=False, seed=s, fs=(1000, 300, 200, 300, 200, 50)), hp(300)); b.step(0, HIT); c = b.get('atk_taken', 1) > 0; assert c != (b.stages(1)[0] == -1); n += c
    assert 8 < n < 32


def test_soulmarks():
    if 4604 in PETS:                                                # 萨芙凯特：“速度值高于对手”按当前速度
        b = Battle([spec(4604, skills=[custom_skill(0)], stats=(1000, 300, 200, 300, 200, 200))], [spec(0, skills=[custom_skill(1)], stats=(1000, 300, 200, 300, 200, 300))]); b.set_stages(0, [0, 0, 0, 0, 6, 0]); b.step(0, 0); assert b.get('first') == 0 and '先制 1:0' in b.log
    if 4636 in PETS:                                                # 西塔伦：反转成功后当回合照给增减伤
        x = []
        for d in (0, -1):
            b = Battle([spec(4636, skills=[custom_skill(0, '特殊', 60)], stats=FAST)], [spec(0, skills=[custom_skill(1, '物理', 60)], stats=SLOW)]); b.set_stages(0, [0, 0, 0, d, 0, 0]); b.step(0, 0); x.append((b.get('atk_taken', 1), b.get('atk_taken', 0)))
        assert x[0] == x[1] and x[0][1] < 77 < x[0][0], x      # 打出的 +50%、受到的 -25%，和本来就没有能力下降时一样


def typed(sm, setup=None, **kw):                                    # 让带魂印 sm 的 1 号方受到一次属性直接伤害，返回掉的体力和局面
    p = next((i for i in PETS if i and sm in (PETS[i]['soulmark'], PETS[i].get('soulmark_adv'))), 0); assert p, sm
    b = Battle([spec(0, skills=[custom_skill(0)], stats=FAST)], [spec(p, skills=[custom_skill(1, '物理', 40)], stats=SLOW, adv=int(PETS[p]['soulmark'] != sm))])
    if setup: b.step(N, N); setup(b)
    h = b.hp(1); b.op('typed', 1, 200, 0); return h - b.hp(1), b


def test_typed_damage():                                            # “技能伤害”“免疫属性伤害”要管到属性直接伤害
    raw = typed(1356)[0]; assert raw > 150, raw
    x, b = typed(1971); assert 0 < x < raw * .8 and b.get('w', 1, -1, 0) > 0, (x, raw)
    assert typed(2144, lambda b: b.set('v', 1, 1, -1, 3))[0] == 0
    assert typed(1839, lambda b: b.set('w', 1, 1, -1, 1))[0] == 40


def test_1985_cap():                                                # 莱茵哈特·觉醒：吸取来的护盾最高叠到 400
    p = next(i for i in PETS if i and PETS[i].get('soulmark_adv') == 1985)
    b = Battle([spec(p, skills=[custom_skill(0)], stats=(600, 300, 200, 300, 200, 300), adv=1)], [spec(0, skills=[custom_skill(1)], stats=(900, 300, 200, 300, 200, 50))]); s = []
    for _ in range(4): b.set_hp(1, 900); b.step(0, 0); s.append(b.get('shield', 0))
    assert s == [300, 400, 400, 400], s


def test_2149_no_limit():                                           # 帝皇之戎：回合结束时的控制异常不含瘫痪
    src = open(__import__('os').path.dirname(__file__) + '/../src/fx_a1.cpp', encoding='utf8').read(); assert 'rand_st(b, me, 1, 100, ST_CTRL & ~ST_LIMIT)' in src


def test_obs_hidden():                                              # 没亮相的对手精灵身上的效果不进观测；亮相过才给
    from seer_env import BatchEnv; import numpy as np
    sp = np.zeros((1, 6, 36), np.int32); sp[0, 0] = spec(0, skills=[custom_skill(0)]); sp[0, 1] = spec(0, skills=[custom_skill(0)])
    for info, want in (('seen', 0), ('names', 1)):
        e = BatchEnv(1, 1, teams=(sp, np.array([2], np.int32)), info=info, auto_reset=False); e.reset(0)
        lib = __import__('seer_env')._lib.lib; import ctypes as C
        lib.seer_op(e._h, 0, 17, 1, (C.c_int32 * 8)(1, 4001, 3)); ids = e.obs['fx_id'][0, 0, 1]; assert (4001 in ids) == bool(want), (info, ids); assert 4001 in e.obs['fx_id'][0, 1, 0]


def test_obs_status_cells():                                        # 每种异常独占一格
    from seer_env import BatchEnv; import ctypes as C, numpy as np
    from seer_env.data import ST
    lib = __import__('seer_env')._lib.lib; used = {}
    for n, k in ST.items():
        if n.startswith('_'): continue
        e = BatchEnv(1, 1, auto_reset=False); e.reset(0); a = e.obs['pet'][0, 0, 0, 0].copy(); lib.seer_op(e._h, 0, 2, 0, (C.c_int32 * 8)(k, 3)); d = [i for i in np.nonzero(e.obs['pet'][0, 0, 0, 0] != a)[0] if i not in (5, 6, 12, 13, 14, 15, 16, 17, 23, 24)]
        assert len(d) <= 1, (n, d)
        for i in d: assert i not in used, (n, used[i]); used[i] = n
    assert len(used) >= 38, len(used)
