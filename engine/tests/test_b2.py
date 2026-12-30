"""第2批 B 的场景测试。断言依据官方技能/魂印描述。多数用自定义技能单独挂一个效果（参数取官方值），对手是占位精灵。"""
from seer_env import *
from seer_env import custom_skill
from seer_env._lib import lib
import ctypes as C
import numpy as np

N = 11
SW = 5 + 1                               # 换上第 2 只
ME = (1000, 300, 200, 300, 200, 300)     # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
BIG = (3000, 300, 200, 300, 200, 100)
PARA, POISON, BURN, FROST, FEAR, TIRED, SLEEP, STONE, BLEED, ASH, CURSE, BIND, SUBMIT, XINGCI, BLIND = 0, 1, 2, 5, 6, 7, 8, 9, 16, 22, 23, 28, 31, 33, 20
UP1 = (585, 1, 1, 1, 1, 1, 1)


def S(effects=(), cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def ids(*lists):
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


def base(power):
    return int(42 * power * 300 / 200 / 50 + 2)


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1, adv=0, res=(), status_res=None):
    sk, fsk = ids(sk, fsk)
    a = [spec(me, skills=sk or None, stats=stats, adv=adv, res=res, status_res=status_res)] + [spec(p, skills=sk or None, stats=ME) for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, skills=fsk or None, stats=FOE) for p in fteam]
    return Battle(a, b, det=det, seed=seed)


def nop(**kw):
    return S(**kw)


def hit(power=100, effects=(), **kw):
    return S(effects, cat='物理', power=power, **kw)


def lost(b, side):
    return b.get('hpmax', side) - b.hp(side)


def fx_a(b, side, eid, k=0):
    return b.get('fx_a', side, k, eid)


def all_type_ids():
    return range(1, 60)


# ═════════ 神觉·米斯蒂克（魂印 1878） ═════════
def test_1878_appear_seals_and_protects():
    # 对手 2 回合内属性技能无效、攻击技能无法附加异常与能力下降
    b = mk(4676, [nop()], fsk=[nop(effects=[UP1]), hit(50, [(1187, 100, 2), (1428, 100, 0, 0, 0, 0, 0, 0, 0)])], fstats=BIG)
    b.step(0, 0); assert '技能无效' in b.log and max(b.stages(1)) <= 0
    b.step(0, 1); assert b.status(0, '烧伤') == 0 and b.stages(0) == [0] * 6
    b.step(0, 1); assert b.status(0, '烧伤') > 0 and min(b.stages(0)) == -1      # 第 3 回合保护结束


def test_1878_idle_opp_gets_two_locks():
    b = mk(4676, [nop()], fsk=[nop()]); b.step(0, N)
    assert b.fx_cnt(1, 4500) == 2


def test_1878_drop_two_then_attack_next_prio_and_musthit():
    b = mk(4676, [hit(10, must=False)], fsk=[hit(50)], fstats=BIG); b.step(0, 0)
    assert sorted(b.stages(1)) == [-1, -1, 0, 0, 0, 0]
    assert b.fx(0, 4504) and not b.fx(0, 4503)
    b.step(0, 0); assert b.get('prio', 0) == 1


def test_1878_attr_pct_and_vuln():
    b = mk(4676, [hit(100)], fsk=[nop()], fstats=BIG); b.step(N, 0)
    assert lost(b, 1) == 3000 // 3 and b.fx(1, 4505)
    b.set_stages(1, [0] * 6); h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) == 2 * base(100) and not b.fx(1, 4505)                     # 下次受到的攻击伤害 +100%


def test_1878_fail_halves_damage():
    a = mk(0, [nop()], fsk=[hit(100)]); a.set_stages(1, [-6] * 6); a.step(0, 0); d = lost(a, 0)
    b = mk(4676, [nop()], fsk=[hit(100)]); b.set_stages(1, [-6] * 6); b.step(0, 0)
    assert abs(lost(b, 0) - d / 2) <= 1                                           # 能力下降失败 → 当回合受到伤害 -50%
    b2 = mk(4676, [nop()], fsk=[nop()]); b2.set_stages(1, [-6] * 6); b2.step(0, 0)
    h = b2.hp(0); b2.op('pct', 0, 100); assert h - b2.hp(0) == 100                # 只到当回合


def test_lock_accuracy_and_absent_mystic():
    b = mk(4676, [nop(effects=[(2211, 3, 2, 1)])], fsk=[hit(50, must=False)], team=[0], fstats=BIG)
    b.step(0, N); assert b.fx_cnt(1, 4500) == 3
    b.step(N, 0); assert '未命中' in b.log                                    # 在场时每层命中等级 -1
    b.step(SW, N); assert b.fx_cnt(1, 4500) == 2                             # 不在场每回合减 1 层
    b.step(N, 0); assert lost(b, 0) > 0 and b.fx_cnt(1, 4500) == 1


def test_lock_absent_mystic_seals_attr():
    b = mk(4676, [nop(effects=[(2211, 3, 2, 1)])], fsk=[nop(effects=[UP1])], team=[0])
    b.step(0, N); b.step(SW, N); b.step(N, 0)
    assert max(b.stages(1)) == 0 and '技能无效' in b.log


def test_2211_overflow_prio():
    b = mk(4676, [nop(effects=[(2211, 3, 2, 1)]), nop()], fsk=[nop()])
    b.step(0, 0); assert b.fx_cnt(1, 4500) == 3 and not b.fx(0, 4004)
    b.step(0, 0); assert b.fx_cnt(1, 4500) == 3 and b.fx(0, 4004)                # 超出上限 → 下 2 回合对手技能先制 -1
    b.step(1, 0); assert b.get('prio', 1) == -1


def test_1471():
    b = mk(0, [hit(10, [(1471, 100, 7, 3)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, N)
    assert b.status(1, '疲惫') > 0 and b.hp(0) == 100
    b = mk(0, [hit(10, [(1471, 100, 7, 3)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 100                                                                # 没有能力提升可消：不回血
    b = mk(0, [hit(10, [(1471, 100, 7, 3)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('count_fx', 1, 1440, 1); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 100 + 333


def test_2212_tire_or_block():
    b = mk(0, [nop(effects=[(2212, 3, 150, 7)])], fsk=[hit(150)]); b.step(0, 0)
    assert b.status(1, '疲惫') > 0
    b = mk(0, [nop(effects=[(2212, 3, 150, 7)])], fsk=[hit(150)]); b.op('count_fx', 1, 1440, 3); b.step(0, 0)
    assert b.status(1, '疲惫') == 0 and b.hp(0) == 1000
    b = mk(0, [nop(effects=[(2212, 3, 150, 7)])], fsk=[hit(160)]); b.step(0, 0)
    assert b.status(1, '疲惫') == 0 and b.hp(0) < 1000


def test_1848_449():
    b = mk(0, [nop(effects=[(1848,), (449, 100, 7)])], fsk=[nop(prio=1)])
    b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.get('prio', 0) == 2 and b.get('first') == 0 and b.status(1, '疲惫') > 0


def test_1428():
    b = mk(0, [nop(effects=[(1428, 100, 3, -1, 0, -1, 0, -1, 0)]), nop()], fsk=[nop()])
    b.step(0, N); assert b.stages(1) == [-2, -1, -2, -1, -2, -1]
    b.step(1, N); assert b.stages(1) == [-3, -1, -3, -1, -3, -1]
    b.step(1, N); b.step(1, N); assert b.stages(1) == [-4, -1, -4, -1, -4, -1]      # 只持续 3 回合


def test_1338():
    b = mk(0, [nop(effects=[(1338, 1)])], fsk=[nop()]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [nop(effects=[(1338, 1)])], fsk=[nop()]); b.set_stages(1, [0, -1, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0) == [2] * 6


def test_2076():
    sk = [nop(effects=[(2076, 4, 3, 2, 200)])]
    b = mk(0, sk, fsk=[nop()]); b.set_hp(0, 600); b.step(0, N)
    assert lost(b, 1) == 333 and b.hp(0) == 600 + 333
    b = mk(0, sk, fsk=[nop()]); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == 666 and b.hp(0) == 100 + 666
    b = mk(0, sk, fsk=[nop()], team=[0]); b.set_hp(0, 100, 1); b.op('cover', 1, 2000); b.step(0, N)
    assert lost(b, 1) == 0 and b.hp(0, 1) == 300                              # 对手体力未减少 → 场下回 200


def test_2213():
    b = mk(0, [hit(10, [(2213, 50)])], fsk=[nop()], team=[0]); b.set_hp(0, 800); b.step(0, N)
    assert b.hp(0) == 0
    b.step(SW, N)
    assert b.get('shield', 0) == 400 and b.get('cover', 0) == 400


def test_2214():
    fsk = [hit(10), nop()]
    b = mk(0, [nop(effects=[(2211, 3, 2, 1)]), hit(100, [(2214, 100)])], fsk=fsk, fstats=BIG)
    b.step(0, N); b.step(1, N)
    assert b.pp(1)[0] == 0 and b.pp(1)[1] > 0
    assert lost(b, 1) == 2 * base(100)                                        # 攻击技能个数不足 → 伤害 +100%


def test_1827():
    b = mk(0, [hit(160, [(1827, 1)])], fsk=[nop(effects=[UP1])], fteam=[0]); b.set_hp(1, 1); b.step(0, N)
    b.step(N, SW); b.step(N, 0)
    assert max(b.stages(1)) == 0 and '技能无效' in b.log


# ═════════ 魔灵王·斯摩亚蒂（魂印 847） ═════════
def test_847_first_appear_void_attack_dispel_fear():
    b = mk(3541, [nop()], fsk=[hit(100)]); b.step(0, 0); assert b.hp(0) == 1000 and '技能无效' in b.log
    b.step(0, 0); assert b.hp(0) < 1000                                        # 只无效一次
    b = mk(0, [nop()], team=[3541], fsk=[nop(effects=[(47, 4)]), nop()])
    b.step(0, 0); assert b.fx(1, 47)
    b.step(SW, 1); b.step(0, 1)
    assert not b.fx(1, 47) and b.status(1, '害怕') > 0


def test_847_round_start_high_low():
    b = mk(3541, [nop(effects=[(47, 4)])], fsk=[hit(10, [(180,)])])
    b.step(0, N); b.step(0, 0); assert b.fx(0, 47)       # 高于 1/2：回合类效果无法被消除
    b = mk(3541, [nop()], fsk=[nop()]); b.set_hp(0, 300); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.hp(0) == 300 + 333


def test_1162():
    b = mk(0, [nop(effects=[(1162, 2, 80, 6, 6, 1, 300)])], fsk=[hit(100)]); b.step(0, 0)
    assert b.status(1, '害怕') == 0 and lost(b, 0) == max(0, base(100) - 300) and not b.fx(0, 4507)


def test_1085():
    b = mk(0, [nop(effects=[(1085, 3, 300, 300)])], fsk=[hit(100)]); b.step(0, 0)
    assert base(100) < 300 and lost(b, 1) == 300
    b = mk(0, [nop(effects=[(1085, 3, 300, 300)])], fsk=[hit(250)]); b.step(0, 0)
    assert base(250) > 300 and lost(b, 1) == 0


def test_571():
    b = mk(0, [nop(effects=[(571, 2, 500)]), nop()], fsk=[nop()])
    b.step(0, N); b.step(1, N); assert lost(b, 1) == 0
    b.step(1, N); assert lost(b, 1) == 500
    b.step(1, N); assert lost(b, 1) == 500


def test_1010():
    b = mk(0, [nop(effects=[(1010, 1, 150)]), hit(100)], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    b.step(1, N); assert lost(b, 1) == int(base(100) * 2.5)


# ═════════ 魂帝·天循道（魂印 1620） ═════════
def test_1620_status_drain():
    b = mk(3847, [hit(10)], fsk=[nop()], fstats=BIG); b.set_status(1, '中毒', 3); b.set_hp(0, 1); b.step(0, N)
    assert b.hp(0) == 1000 and '百分比伤害 1000' in b.log


def test_1620_high_damage_counter():
    b = mk(3847, [nop(prio=1)], fsk=[hit(250, [(47, 4)])], fstats=BIG); b.step(0, 0)
    d = lost(b, 0); assert d > 300 and lost(b, 1) == d and b.status(1, '疲惫') > 0 and not b.fx(1, 47)


def test_1620_counter_even_if_killed():
    b = mk(3847, [nop(prio=1)], fsk=[hit(600, [(47, 4)])], fstats=BIG); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 0 and lost(b, 1) > 0 and not b.fx(1, 47)


def test_1620_low_damage_buff():
    b = mk(3847, [hit(100)], fsk=[hit(50), nop()], fstats=BIG); b.step(0, 0); h = b.hp(1)
    b.step(0, 1); assert h - b.hp(1) == 2 * base(100) and b.get('prio', 0) == 1


def test_2058_2057():
    t = next((x, y) for x in all_type_ids() for y in all_type_ids() if lib.seer_type_mul(x, y) > 1 and lib.seer_type_mul(y, x) <= 1)
    b = mk(0, [nop(effects=[(2058,), (2057, 1)])], fsk=[nop()]); b.set('type', t[0], 0); b.set('type', t[1], 1); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.stages(0) == [2] * 6
    b = mk(0, [nop(effects=[(2058,), (2057, 1)])], fsk=[nop()]); b.set('type', t[1], 0); b.set('type', t[0], 1); b.step(0, 0)
    assert b.get('prio', 0) == 0 and b.stages(0) == [1] * 6


def dual_type():
    return pet_type_of(3847)


def pet_type_of(pid):
    b = Battle([spec(pid)], [0]); return b.get('type', 0)


def test_2284_strip_soul_and_restore():
    ty = pet_type_of(3541)                                                    # 混沌 邪灵 双系
    b = mk(0, [nop(effects=[(2284, 2, 250)]), nop()], fsk=[nop()], fstats=BIG, fteam=[0]); b.set('type', ty, 1)
    normal = next(i for i in range(1, 200) if lib.seer_type_id(i) == 8)
    b.op('count_fx', 1, 1440, 5); b.step(0, N)
    assert b.get('type', 1) == normal and b.fx(0, 4510) and lost(b, 1) > 0      # 放出的当次行动结束就额外行动 1 次
    h = b.hp(1)
    for _ in range(3): b.step(1, N); assert b.hp(1) < h; h = b.hp(1)           # 两条魂契各 2 次，每次行动结束只做 1 次
    assert not b.fx(0, 4510)
    b.step(1, N); assert b.hp(1) == h
    b.step(N, SW); assert b.get('type', 1, 0) == ty


def test_1199():
    b = mk(0, [hit(10, [(1199, 2)])], fsk=[nop(), nop(effects=[(43, 1)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 1 and b.fx(0, 679)
    b.set_hp(1, 100); b.step(N, 1); assert b.hp(1) == 100


def test_1427():
    b = mk(0, [nop(effects=[(1427, 3, 50, 50)])], fsk=[hit(100)]); b.step(0, 0)
    assert abs(lost(b, 0) - base(100) / 2) <= 1                                   # det：闪避未触发 → 伤害 -50%
    seen = set()
    for s in range(20):
        c = mk(0, [nop(effects=[(1427, 3, 50, 50)])], fsk=[hit(100, must=False)], det=False, seed=s); c.step(0, 0)
        seen.add(lost(c, 0) == 0)
    assert seen == {True, False}


def test_1151():
    b = mk(0, [nop(effects=[(1151, 3, 1)])], fsk=[hit(10)]); b.step(0, 0); assert b.stages(0) == [1] * 6


def test_573():
    b = mk(0, [nop(effects=[(573, 3, 100, 7, 2), UP1], prio=3)], fsk=[hit(10, [(33,)])]); b.step(0, 0)
    assert b.status(1, '疲惫') > 0


def test_1423():
    b = mk(0, [hit(10, [(1423, 100, 6, 3)])], fsk=[nop(effects=[(47, 4)], prio=1)]); b.set_hp(0, 100); b.step(0, 0)
    assert b.status(1, '害怕') > 0 and b.hp(0) == 100
    b = mk(0, [hit(10, [(1423, 100, 6, 3)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100
    b = mk(0, [hit(10, [(1423, 0, 6, 3)])], fsk=[nop(effects=[(47, 4)], prio=1)]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 433


# ═════════ 蓓丽安特（魂印 1844） ═════════
def test_1844_xingzhi_convert():
    b = mk(4643, [nop()], fsk=[nop(effects=[(1187, 100, 2)]), nop()], status_res={'烧伤': 30}); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.status(0, '星赐') > 0                  # 记录弱化最高 → 烧伤转星赐
    b = mk(4643, [nop()], fsk=[nop()], status_res={'害怕': 30}); b.op('inflict', 0, FEAR, 3)
    assert b.status(0, '害怕') == 0 and b.status(0, '星赐') > 0


def test_1844_record_public_from_start():
    """星执记录的是哪种异常：对局面板从开局就写明，蓓丽安特没上场时对手也看得到。"""
    a = [spec(0, skills=ids([nop()], [])[0], stats=ME), spec(4643, stats=ME, status_res={'害怕': 30})]
    e = BatchEnv(1, 1, auto_reset=False, info='seen'); e.begin(0, team(a), team([spec(0, stats=FOE)]))
    for side in (0, 1):                                                       # 0=自己看，1=对手看
        i = np.nonzero(e.obs['fx_id'][0, side, side] == 4511)[0]; assert len(i) == 1
        assert tuple(np.round(e.obs['fx'][0, side, side, i[0], [8, 15]].astype(float), 3)) == (.06, 1.2)
    assert lib.seer_peek(e._h, 0, b'star', 0, -1, 0) == 6


def test_1844_keeper():
    b = mk(4643, [nop()], fsk=[hit(100)], team=[0, 0], fstats=(3000, 300, 200, 300, 200, 400))
    b.set_hp(0, 1); b.step(0, 0)
    assert b.get('gone', 0, 0) == 1 and b.fx(0, 4512) and not b.fx(0, 4511)
    e = fx_a(b, 0, 4512); assert e == 1000                                     # 本次登场时的最大体力
    b.step(SW, N)
    h = b.hp(1); me = b.hp(0); b.step(0, N)
    assert h - b.hp(1) == 150 and fx_a(b, 0, 4512) == 1000 - 150 - 150          # 使用技能 150 + 回合结束 150
    b.op('inflict', 0, POISON, 3); assert b.status(0, '中毒') == 0 and b.status(0, '星赐') > 0


def test_1844_keeper_gains_on_ally_defeat():
    b = mk(4643, [nop()], fsk=[hit(100)], team=[0, 0], fstats=(3000, 300, 200, 300, 200, 400))
    b.set_hp(0, 1); b.step(0, 0); b.step(SW, N)
    e = fx_a(b, 0, 4512); b.set_hp(0, 1); b.step(N, 0)
    assert fx_a(b, 0, 4512) == e + 300


def test_1203():
    b = mk(0, [hit(10, [(1203, 300, 1, 1)]), nop()], fsk=[nop()]); b.step(0, N); assert b.fx(0, 4513)
    b.step(1, 0); assert b.get('prio', 0) == 1 and not b.fx(0, 4513)


def test_1314():
    b = mk(0, [nop(effects=[(1314, 1)])], fsk=[hit(100)]); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 500 + base(100)
    b.step(N, 0); assert b.hp(0) == 500


def test_2168():
    b = mk(4643, [nop(effects=[(2168, 3, 240)])], fsk=[nop()], status_res={'害怕': 30}); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == 240 and b.hp(0) == 340
    b = mk(4643, [nop(effects=[(2168, 3, 240)])], fsk=[nop()], status_res={'烧伤': 30}); b.set_hp(0, 100); b.op('cover', 1, 999); b.step(0, N)
    assert lost(b, 1) == 240 and b.hp(0) == 100                                 # 真实伤害不受护罩影响


def test_2169():
    b = mk(4643, [nop(effects=[(2169, 1, 3)])], fsk=[nop()], status_res={'害怕': 30}); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(4643, [nop(effects=[(2169, 1, 3)], prio=1)], fsk=[hit(10, [(33,)])], status_res={'烧伤': 30}); b.step(0, 0)
    assert b.stages(0) == [1] * 6


def test_931():
    b = mk(0, [hit(10, [(931, 2)])], fsk=[nop(), hit(10), hit(20)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 1 and b.pp(1)[:3].count(0) == 2


def test_1702():
    b = mk(0, [nop(effects=[(1702, 300)])], fsk=[nop()], team=[0]); b.set_hp(0, 100, 1); b.step(0, N)
    b.step(SW, N); assert b.hp(0) == 400


def test_2167():
    b = mk(4643, [hit(10, [(2167, 3, 2)])], fsk=[nop()], status_res={'害怕': 30}, fstats=BIG)
    b.set_status(1, '中毒', 3); b.set_hp(0, 100); b.step(0, N)
    assert b.status(1, '中毒') == 0 and b.status(1, '害怕') > 0 and b.hp(0) == 1000 and lost(b, 1) >= 1000
    b = mk(4643, [hit(10, [(2167, 3, 2)])], fsk=[nop(effects=[UP1])], status_res={'烧伤': 30}, fstats=BIG)
    b.set_status(1, '麻痹', 0); b.step(0, N); b.step(N, 0); assert max(b.stages(1)) == 0


def test_2102():
    b = mk(0, [nop(effects=[(2102, 2, 100, 1)])], fsk=[nop()]); b.step(0, N)
    assert len(b.statuses(1)) == 1 and ST_CLASS[b.statuses(1)[0]] == '弱化'


def test_1654():
    b = mk(0, [hit(160, [(1654, 1)])], fsk=[nop(effects=[UP1])], fteam=[0]); b.set_hp(1, 1); b.step(0, N)
    b.step(N, SW); b.step(N, 0); assert b.stages(1) == [0] * 6
    b.step(N, 0); assert b.stages(1) == [1] * 6


# ═════════ 镇世神岳·玄武（魂印 2144） ═════════
def test_2144_start_stats():
    b = mk(4995, [nop()], fsk=[nop()])
    up = (200 + 200) * 15 // 100
    assert b.get('hpmax', 0) == 1000 + up and [b.get('st', 0, -1, k) for k in range(5)] == [300 + up, 200 + up, 300 + up, 200 + up, 300]


def test_2144_round_immunities_and_kill():
    b = mk(4995, [nop()], fsk=[nop(effects=[(1187, 100, 2), (456, 9999)], prio=1)]); h = b.hp(0); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.hp(0) > 0
    b = mk(4995, [nop()], fsk=[nop(effects=[(456, 9999)], prio=1)]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.hp(0) == 0                                                         # 处于提升状态时没有秒杀免疫


def test_2144_qitun_layers_and_zhenwu():
    a = mk(0, [nop()], fsk=[hit(100)], stats=(1060, 360, 260, 360, 260, 300)); a.step(0, 0); d = lost(a, 0)
    b = mk(4995, [nop()], fsk=[nop(effects=[(1187, 50, 2)]), hit(100)], fstats=BIG)
    b.step(0, 0); assert b.get('v', 0, -1, 1) == 1                               # 对手非百分百的异常判定 → 气吞山河 1 层
    b.set_hp(0, 1060); b.step(N, 1); assert lost(b, 0) == d - d * 20 // 100      # 每层受到伤害 -20%
    for i in range(4): b.step(N, 0)
    assert b.get('v', 0, -1, 1) == 5 and b.get('v', 0, -1, 3) == 1
    h = b.hp(0); b.op('fix', 0, 100); assert b.hp(0) == h                        # 八方真武帝：免疫固定/百分比伤害
    b.op('pct', 0, 100); assert b.hp(0) == h
    b.step(N, 1); assert b.hp(0) >= h                                            # 抵挡攻击伤害


def test_2144_first_mover_pp():
    b = mk(4995, [nop()], fsk=[hit(10), nop()]); b.set('pp', 1, 1, -1, 0); b.set('pp', 2, 0, -1, 0); b.step(0, N)
    assert b.pp(1)[0] == 0 and b.pp(0)[0] > 2 and b.fx(0, 4517)
    b = mk(4995, [nop()], fsk=[hit(10), nop()]); b.set('pp', 3, 1, -1, 1); b.step(0, N)
    assert b.pp(1)[1] == 2 and not b.fx(0, 4517)


def test_2144_zhenwu_force():
    b = mk(4995, [nop(effects=[UP1])], fsk=[nop()]); b.op('count_fx', 0, 4011, 1); b.set('v', 1, 0, -1, 3); b.step(0, N)
    assert max(b.stages(0)) >= 1                                                # 强制执行：被封的属性技能照常生效


def test_2144_second_mover_heal():
    b = mk(4995, [nop()], fsk=[nop(prio=1)]); b.set_hp(0, 500); b.step(0, 0)
    v = (260 + 260) * 25 // 100
    assert b.hp(0) == 500 + v and lost(b, 1) == v                                 # 后出手：回复并附加等量百分比伤害
    b = mk(4995, [nop()], fsk=[nop(prio=1)], foe=3291); b.step(0, 0)
    assert '免疫石化' in b.log and b.fx(0, 4517)                                  # 百分比伤害被免疫 → 附加石化、获得八方真武帝
    b = mk(4995, [nop()], fsk=[nop(prio=1)], foe=3291); b.set('nfx', 0, 1); b.step(0, 0); assert b.status(1, '石化') > 0


def test_856_1119_1120():
    b = mk(0, [hit(10, [(856, 3)])], fsk=[nop(effects=[(47, 4)], prio=1)]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 433
    b = mk(0, [hit(10, [(1119, 1, 2), (1120, 300, 300)]), nop()], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 0 and b.get('shield', 0) == 300
    b.step(1, 0); assert b.get('prio', 0) == 2


def test_2593():
    b = mk(0, [hit(10, [(2593,)])], fsk=[nop(effects=[(47, 4)], prio=1)]); b.op('count_fx', 0, 4010, 1); b.step(0, 0)
    assert not b.fx(1, 47) and b.status(1, '石化') > 0


def test_1852_1856():
    b = mk(0, [nop(effects=[(1852, 1)])], fsk=[nop()]); b.step(0, N); assert b.stages(0) == [1] * 6
    b.step(0, N); assert b.stages(0) == [0] * 6
    b = mk(0, [nop(effects=[(1856, 1)])], fsk=[nop()]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0) == [1, 1, 1, 1, 1, 1]                                    # -2 +1 再额外 +2


def test_165():
    b = mk(0, [nop(effects=[(165, 2, 2)]), nop()], fsk=[nop()]); b.step(0, N); assert b.stages(0) == [0, 2, 0, 2, 0, 0]
    b.step(1, N); b.step(1, N); assert b.stages(0) == [0, 4, 0, 4, 0, 0]


def test_2271():
    b = mk(0, [nop(effects=[(2271, 4, 100, 9, 2), UP1], prio=3)], fsk=[hit(10, [(33,)])]); b.step(0, 0)
    assert b.status(1, '石化') > 0 and not b.fx(0, 4519)
    b = mk(0, [nop(effects=[(2271, 4, 100, 9, 2), UP1], prio=3), hit(100)], fsk=[hit(10, [(33,)])], fstats=BIG); b.op('count_fx', 1, 1440, 3); b.step(0, 0)
    assert b.fx_cnt(0, 4519) == 2
    b.step(1, N); assert '致命一击' in b.log and b.fx_cnt(0, 4519) == 1


def test_2157_2422_645():
    st = (1000, 300, 200, 300, 200, 300)
    a = mk(0, [hit(150, [(2157,)])], fsk=[nop()], fstats=BIG); a.set_stages(0, [0, 2, 0, 0, 0, 0]); a.step(0, N)
    assert lost(a, 1) == int(42 * 150 * 600 / 200 / 50 + 2)                      # 防御 +2 视为攻击 +2
    b = mk(0, [hit(150, [(2422,)])], fsk=[nop()], fstats=BIG); b.op('shield', 0, 100); b.step(0, N)
    assert lost(b, 1) == int(42 * 150 * 400 / 200 / 50 + 2)
    c = mk(0, [hit(100, [(645, 3, 3)])], fsk=[nop()], fstats=BIG); c.set_hp(0, 300); c.step(0, N)
    assert lost(c, 1) == base(300)


def test_1447_2592():
    b = mk(0, [hit(10, [(1447, 3, 100, 28)])], fsk=[nop()]); b.step(0, N); assert b.status(1, '束缚') > 0
    b = mk(0, [hit(10, [(1447, 3, 100, 28)])], fsk=[nop()]); b.set_hp(0, 300); b.step(0, N); assert b.status(1, '束缚') == 0
    b = mk(0, [hit(100, [(2592, 0, 1)])], fsk=[nop()]); b.op('shield', 1, 5000); b.step(0, N)
    assert lost(b, 1) == 200


def test_2012():
    b = mk(0, [hit(160, [(2012,)])], fsk=[hit(100)], fteam=[0]); b.set_hp(1, 1); b.step(0, N)
    b.step(N, SW); b.step(N, 0); assert b.hp(0) == 1000 and '技能无效' in b.log
    b.step(N, 0); assert b.hp(0) < 1000


# ═════════ 混沌魔君索伦森（魂印 728） ═════════
def test_728_appear():
    b = mk(0, [nop()], team=[3414], fsk=[nop(effects=[UP1]), nop()])
    b.step(0, 0); assert b.stages(1) == [1] * 6
    b.step(SW, 0); assert b.stages(1) == [0] * 6 and b.fx(0, 4521) and '技能无效' in b.log      # 消除提升 + 下 1 次属性技能无效
    b.step(N, 0); assert b.stages(1) == [0] * 6 and '技能无效' not in b.log                    # 2 回合内无法处于提升状态


def test_728_suppress_and_guard():
    b = mk(3414, [nop()], fsk=[hit(100)]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == -1
    a = mk(3414, [nop()], fsk=[hit(100)]); a.step(0, 0); assert lost(a, 0) == base(100) - base(100) * 50 // 100 or abs(lost(a, 0) - base(100) / 2) <= 1
    seen = set()
    for s in range(12):
        c = mk(3414, [nop()], fsk=[hit(100)], det=False, seed=s); c.step(0, 0); seen.add(lost(c, 0) == 0)
    assert seen == {True, False}


def test_728_battle_end_heal():
    b = mk(3414, [nop()], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 900); b.step(0, N)
    assert b.hp(0) == 1000 and lost(b, 1) == 100
    b = mk(3414, [nop()], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 433 and lost(b, 1) == 333


def test_1215_1021_1216_1133():
    b = mk(0, [nop(effects=[(1215, 1)])], fsk=[nop()]); b.op('shield', 1, 50); b.set_hp(0, 500); b.step(0, N)
    assert b.get('shield', 1) == 0 and b.stages(1) == [-2] * 6
    b = mk(0, [hit(100, [(1021, 100)])], fsk=[nop()], fstats=BIG); b.step(0, N); assert lost(b, 1) == 2 * base(100)
    b = mk(0, [hit(10, [(1216,)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.set('pp', 1, 0, -1, 0); b.step(0, N)
    assert b.hp(0) == 1000 and b.stages(1)[0] == -1
    b = mk(0, [nop(effects=[(1133, 1, 120)])], fsk=[nop()]); b.set_stages(1, [1, 1, 0, 0, 0, 0]); b.step(0, N)
    assert lost(b, 1) == 4 * 120


# ═════════ 洪荒·列奥尼达（魂印 1356） ═════════
def test_1356_round_start_shield():
    b = mk(4125, [nop()], fsk=[nop(), hit(10)]); b.set_status(1, '中毒', 3); b.step(N, N)
    assert b.get('shield', 0) == 333 and 0 in b.pp(1)[:2]


def test_1356_same_type_and_different():
    b = mk(4125, [hit(100), nop()], fsk=[nop()], fstats=BIG)
    b.step(0, N); h = b.hp(1); assert 3000 - h == base(100)                      # 首次使用没有“上次”
    b.step(0, 0); assert b.get('prio', 0) == 1                                   # 与上次类型相同：先制+1
    assert h - b.hp(1) >= 2 * base(100)                                          # det 取 +100%
    b = mk(4125, [hit(100), nop()], fsk=[nop()], fstats=BIG); b.step(0, N); h = b.hp(1); b.set_hp(0, 100)
    b.step(1, N); assert b.hp(0) >= 433 and h - b.hp(1) >= 333
    assert b.statuses(1)


def test_1356_fail_drain():
    b = mk(4125, [nop()], fsk=[nop()], fstats=BIG); b.step(0, N); b.op('count_fx', 1, 1440, 9); h = b.hp(1); b.set_hp(0, 100)
    b.step(0, N); assert h - b.hp(1) == 1000 and b.hp(0) == 1000


def test_1508_1621():
    b = mk(0, [hit(100, [(1508,)])], fsk=[nop()]); b.op('count_fx', 1, 570, 1); b.step(0, N); assert lost(b, 1) > 0
    b = mk(0, [hit(10, [(1621, 100, 1)])], fsk=[nop()]); p = b.pp(1)[0]; b.step(0, N); assert b.pp(1)[0] == p - 2
    b = mk(0, [hit(10, [(1621, 100, 1)])], fsk=[nop()]); b.set_hp(0, 999); b.step(0, N); assert b.pp(1)[0] == p - 1


def test_1622_1121():
    b = mk(0, [nop(effects=[(1622, 3, 50, 1, 50)], prio=1)], fsk=[nop(effects=[UP1]), hit(100)]); b.step(0, 0)
    assert b.stages(1) == [1] * 6 and b.fx(0, 4525)                              # det：未触发 → 下 1 次攻击伤害 -50%
    b.set_stages(1, [0] * 6); b.step(N, 1); assert abs(lost(b, 0) - base(100) / 2) <= 1
    b = mk(0, [nop(effects=[(1121, 1, 50)])], fsk=[nop()]); b.step(0, N); b.op('pct', 0, 100); assert lost(b, 0) == 50
    b.op('fix', 0, 100); assert lost(b, 0) == 150


def test_1089():
    b = mk(0, [nop(effects=[(1089, 3, 2)])], fsk=[hit(10)]); b.step(0, 0)
    assert len(b.statuses(1)) == 2


def test_1080():
    b = mk(0, [hit(10, [(1080,)]), nop()], fsk=[nop()], fstats=BIG)
    b.step(0, 0); assert b.get('prio', 0) == 0
    b.step(0, 0); assert b.get('prio', 0) == 1
    b.step(1, 0); b.step(0, 0); assert b.get('prio', 0) == 0


def test_1131_1132_1249():
    b = mk(0, [nop(effects=[(1131, 100, 300, 200, 400)])], fsk=[nop()]); b.step(0, N); assert lost(b, 1) == 300
    b = mk(0, [nop(effects=[(1131, 100, 300, 200, 400)])], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert lost(b, 1) == 400
    b = mk(0, [nop(effects=[(1132, 100, 300, 200, 400)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 500
    b = mk(0, [nop(effects=[(1132, 100, 300, 200, 400)])], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 400
    b = mk(0, [hit(100, [(1249, 50)])], fsk=[nop()], fstats=BIG); b.set_hp(0, 100); b.set_status(1, '束缚', 3); b.step(0, N)
    assert b.hp(0) == 100 + base(100) // 2 and lost(b, 1) >= base(100) + base(100) // 2


# ═════════ 洪荒·列奥尼达 觉醒魂印 2051 ═════════
def awk(sk=None, **kw):
    kw.setdefault('fstats', BIG)
    return mk(4125, sk or [hit(100), nop()], adv=1, **kw)


def layers(b):
    return b.get('v', 0, -1, 0)


def test_2051_same_and_different():
    b = awk(fsk=[nop()]); assert b.get('sm', 0) == 2051
    b.step(0, 0); assert layers(b) == 1                                          # 首次使用（没有上述效果）→ 旧日之晷
    b.fx(1, 4540); b.set('nfx', 0, 1); b.set_status(1, '中毒', 0)
    h = b.hp(1); b.step(0, 0); assert b.get('prio', 0) == 1 and '受到攻击伤害 %d' % int(base(100) * 1.5) in b.log      # 同类型：先制+1、伤害+50%
    assert b.statuses(1) and layers(b) == 1
    b.set_hp(0, 100); h = b.hp(1); b.step(1, 0); assert b.hp(0) >= 433 and '百分比伤害 333' in b.log                  # 不同类型：回 1/3 并附加等量百分比伤害


def test_2051_status_fail_drain():
    b = awk(fsk=[nop()]); b.step(0, 0); b.op('count_fx', 1, 1440, 9); b.set_hp(0, 100); h = b.hp(1); b.step(0, 0)
    assert '百分比伤害 1000' in b.log and b.hp(0) == 1000                           # 未触发异常 → 吸取对手最大体力 1/3


def test_2051_round_start_with_status():
    b = awk(fsk=[nop()]); b.set_status(1, '中毒', 2); b.step(1, 0)
    assert b.get('shield', 0) == 333 and b.fx_cnt(1, 4540) == 1
    assert b.status(1, '中毒') == 2                                                # 宙变之殢：异常回合数不减少
    b.step(1, 0); assert b.fx_cnt(1, 4540) == 2 and b.status(1, '中毒') == 2


def test_2051_round_start_without_status():
    b = awk(fsk=[nop()]); b.set_hp(0, 100); b.op('shield', 0, 50); b.op('shield', 1, 70); b.step(1, 0)
    assert b.hp(0) == 100 + 120                                                  # 战斗阶段结束恢复双方护盾值
    assert '进入衰弱 1 回合' in b.log and not b.fx(1, 4540)                           # 本次在场未获得过日晷 → 衰弱 1 回合
    b = awk(fsk=[nop()]); b.op('count_fx', 1, 1440, 9); b.step(1, 0)
    assert b.fx_cnt(1, 4540) == 3                                                # 未触发 → 3 层宙变之殢


def test_2051_zhoubian_halves_damage():
    b = awk(fsk=[hit(100), nop()]); b.op('count_fx', 1, 1440, 9); b.step(1, 1); assert b.fx_cnt(1, 4540) == 3
    b.set('shield', 0, 0); b.set('turn', 3); b.set('v', 1, 0, -1, 1); b.set_hp(0, 1000); b.step(1, 0)
    assert '受到攻击伤害 %d' % (base(100) - base(100) // 2) in b.log
    assert b.fx_cnt(1, 4540) == 3                                                # 已获得日晷，不再追加
    b.set('turn', 8); b.set_hp(0, 1000); b.step(1, 0); assert '受到攻击伤害 %d' % base(100) in b.log      # 超过层数对应的回合后不再减半


def test_2051_sundial_invalidates():
    b = awk(fsk=[hit(100), nop(), hit(50)]); b.step(0, 1); assert layers(b) == 1
    b.set('pp', 1, 1, -1, 2); b.step(1, 0); assert '技能无效' in b.log              # 对手有 PP=1 的物理技能 → 同类型技能无效
    b.step(1, 0); assert '技能无效' not in b.log                                   # 1 层：每次在场限 1 次


def test_2051_full_restore():
    b = awk(fsk=[nop()]); b.step(0, 0); b.set_hp(0, 100); p = b.get('ppmax', 0, -1, 1)
    b.set('pp', 0, 0, -1, 0); b.set('ppmax', max(p, 12), 0, -1, 0); b.step(1, 0)
    assert b.get('pp', 0, -1, 0) == b.get('ppmax', 0, -1, 0) and b.hp(0) == 1000


# ═════════ 卫岳（魂印 1723） ═════════
def test_1723_stats_and_antiheal():
    b = mk(4510, [nop()], fsk=[nop(effects=[(43, 2)])], stats=(1000, 250, 100, 300, 400, 300), team=[0])
    assert b.get('st', 0, -1, 1) == 250 and b.get('st', 0, -1, 3) == 250
    b.set_hp(1, 100); b.step(N, 0); assert b.hp(1) == 100 + 250                  # 体力恢复减少 50%
    b.step(SW, N); assert b.get('st', 0, 0, 1) == 100 and b.get('st', 0, 0, 3) == 400


def test_1723_first_round_guards():
    b = mk(4510, [nop()], fsk=[hit(100)]); b.step(0, 0)
    assert b.get('w', 0, -1, 2) == 1 and '护盾抵消 86，剩 214' in b.log and b.hp(0) == 1000      # 首回合对手用攻击技能 → 拥君之盾 +300
    b.op('inflict', 0, SUBMIT, 3); assert b.status(0, '臣服') == 0                # 拥君之盾：免疫臣服
    b = mk(4510, [nop()], fsk=[nop()]); b.step(0, 0)
    assert b.get('w', 0, -1, 2) == 2 and b.get('cover', 0) == 300
    b.op('inflict', 0, PARA, 3); assert b.status(0, '麻痹') == 0                  # 绝缘之罩：免疫麻痹
    b = mk(4510, [nop()], fsk=[nop()]); b.step(0, N); assert b.get('w', 0, -1, 2) == 0
    b.step(0, N); assert b.get('w', 0, -1, 2) == 3 and b.get('shield', 0) == 300 and b.get('cover', 0) == 300    # 对手未出手 → 下回合双开


def test_1723_bonus_damage():
    b = mk(4510, [hit(100), nop(effects=[(28, 10)])], fsk=[nop()], fstats=BIG); b.set('w', 3, 0, -1, 2); b.step(0, N)
    assert lost(b, 1) == int(base(100) * 1.5)
    h = b.hp(1); b.step(1, N); assert h - b.hp(1) == 300 + 75


def test_1723_release():
    b = mk(4510, [nop()], fsk=[hit(160), nop(effects=[(43, 1)])], team=[0], fstats=(3000, 300, 200, 300, 200, 400))
    b.set('w', 3, 0, -1, 2); b.set_hp(0, 1); b.step(0, 0)
    assert b.hp(0) == 0 and b.fx(0, 4522) and b.fx(0, 4523) and b.fx(0, 4524)    # 盾与罩全部解放
    b.step(SW, N); b.set_hp(1, 2000); b.step(N, 1); assert b.hp(1) == 2000         # 对手体力恢复效果 -100%
    b.op('fix', 1, 40); assert b.hp(1) == 2000 - 60                               # 固定伤害 +50%
    h = b.hp(1); b.set_hp(0, 1000)
    c = mk(4510, [hit(100)], fsk=[hit(160), nop()], team=[0], fstats=(3000, 300, 200, 300, 200, 400))
    c.set('w', 1, 0, -1, 2); c.set_hp(0, 1); c.step(0, 0); assert c.hp(0) == 0 and c.fx(0, 4522)
    h = c.hp(1); c.step(SW, N); c.step(0, 1); assert h - c.hp(1) == 2 * base(100)   # 造成的攻击伤害 +100%


def test_1935_1973_1974():
    b = mk(0, [nop(effects=[(1935, 1)], prio=1)], fsk=[nop(effects=[(1187, 100, 2)])]); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.status(1, '烧伤') > 0
    b = mk(4510, [nop(effects=[(1973,)])], fsk=[nop()]); b.step(0, N); assert b.get('shield', 0) == 300 and b.get('cover', 0) == 300
    b = mk(0, [nop(effects=[(1974,)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set('pp', 1, 0, -1, 1); b.step(0, N)
    assert b.stages(1)[0] == 0 and b.pp(0)[0] > 1


def test_717():
    b = mk(0, [nop(effects=[(717, 4, 3, 2)])], fsk=[nop()]); b.set_hp(0, 600); b.step(0, N)
    assert lost(b, 1) == 333 and b.hp(0) == 933
    b = mk(0, [nop(effects=[(717, 4, 3, 2)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == 333 and b.hp(0) == 766


def test_1975():
    b = mk(0, [nop(effects=[(1975, 4, 100, 31, 0)], prio=1)], fsk=[hit(100, must=False), hit(100)]); b.step(0, 0)
    assert '闪避' in b.log and b.hp(0) == 1000
    b.step(N, 1); assert b.status(1, '臣服') > 0


def test_1976_1977():
    b = mk(4510, [hit(100, [(1976,)])], fsk=[nop()], fstats=BIG); b.set('w', 1, 0, -1, 2); b.step(0, 0)
    assert b.get('prio', 0) == 1 and lost(b, 1) == int(base(100) * 1.5) * 2
    b = mk(4510, [hit(10, [(1977, 3)])], fsk=[nop()], fstats=BIG); b.set('w', 2, 0, -1, 2); b.step(0, 0)
    assert b.get('prio', 0) == 1 and lost(b, 1) >= 333 + 83


def test_1978_1979():
    b = mk(0, [hit(10, [(1978, 100, 0, 3)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.status(1, '麻痹') > 0
    b = mk(0, [hit(10, [(1978, 100, 0, 3)])], fsk=[nop()], fstats=BIG); b.step(0, N); assert lost(b, 1) < 333
    b = mk(0, [hit(10, [(1978, 0, 0, 3)])], fsk=[nop()], fstats=BIG); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert lost(b, 1) >= 333
    b = mk(0, [nop(effects=[(1979,)])], fsk=[nop(effects=[(47, 4), UP1], prio=1)], team=[0]); b.set_hp(0, 10, 1); b.set('pp', 0, 0, 1, 0)
    b.step(0, 0); assert b.hp(0) == 0 and not b.fx(1, 47) and b.stages(1) == [0] * 6
    b.step(SW, N); assert b.hp(0) == 1000 and b.pp(0)[0] > 0


# ═════════ 希拓（魂印 1829） ═════════
def test_1829():
    b = mk(4622, [nop()], fsk=[nop(effects=[(43, 1)])], team=[4622, 0], fstats=BIG); b.set_hp(1, 2000); b.step(0, 0)
    assert b.status(1, '烧伤') > 0 and b.hp(1) <= 2000                            # 烧伤时无法恢复
    assert b.get('v', 0, -1, 0) == 3                                            # 2 层 + 场下 1 只火系
    h = b.hp(1); b.step(0, N); assert h - b.hp(1) == 3000 // 8 + 30 and b.get('v', 0, -1, 0) == 6
    b.step(0, N); b.step(0, N); assert b.get('v', 0, -1, 0) == 12 and b.get('v', 0, -1, 1) == 1
    h = b.hp(0); b.op('pct', 0, 100); assert h - b.hp(0) == 100 - 48


def test_1829_attack_up_and_fate():
    b = mk(4622, [hit(100)], fsk=[nop()], fstats=BIG, res=(0, 0, 0, 20, 20, 10)); b.set('v', 8, 0, -1, 0); b.step(0, N)
    assert lost(b, 1) >= int(base(100) * 1.4)
    assert [b.get(k, 0) for k in ('r_ctl', 'r_weak', 'r_all')] == [100, 100, 0]
    b = Battle([spec(4622, skills=[custom_skill(1, '属性', 0, [])], status_res={'麻痹': 40, '烧伤': 15})], [spec(0, skills=[custom_skill(0, '属性', 0, [])])]); b.set('v', 8, 0, -1, 0); b.step(0, 0)
    assert [b.get('rs_v', 0, -1, i) for i in range(3)] == [100, 100, 0]          # 单独列出的抗性也提到 100（opus919544075657412611）


def test_2000_1287():
    b = mk(0, [hit(10, [(2000,), (1287, 1, 50)], must=False)], fsk=[nop(), hit(100)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.stages(0)[0] == 1 and b.fx(0, 4525)
    b.set_stages(1, [0] * 6); b.step(N, 1); assert abs(lost(b, 0) - base(100) / 2) <= 1


def test_2126_1187_1604_1960():
    b = mk(0, [hit(10, [(2126,)])], fsk=[nop(effects=[(47, 4), UP1], prio=1)]); b.op('count_fx', 0, 4010, 1); b.step(0, 0)
    assert not b.fx(1, 47) and b.stages(1) == [0] * 6 and b.status(1, '焚烬') > 0
    b = mk(0, [nop(effects=[(1187, 100, 2)])], fsk=[nop(effects=[(47, 4)], prio=1)]); b.op('count_fx', 1, 1440, 2); b.step(0, 0)
    assert not b.fx(1, 47)
    b = mk(0, [nop(effects=[(1604, 100, 2)])], fsk=[nop()]); b.set('pp', 1, 0, -1, 0); b.step(0, N); assert b.pp(0)[0] == 2
    b = mk(0, [hit(160, [(1960, 3), UP1])], fsk=[hit(10, [(33,)])], fteam=[0]); b.set_hp(1, 1); b.step(0, N)
    b.step(N, SW); b.step(N, 0); assert max(b.stages(0)) == 1


# ═════════ 圣灵守护奥斯卡（魂印 1030） ═════════
def test_1030_heal_and_boost():
    b = mk(3425, [hit(100)], fsk=[nop()], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    d = base(100); assert b.hp(0) == 100 + d // 2 and d // 2 < 300
    h = b.hp(1); me = b.hp(0); b.step(0, N)
    assert h - b.hp(1) == 2 * d and b.hp(0) == me + 2 * d                         # 伤害 +100%，恢复比例翻倍


def test_1030_attr_seal():
    b = mk(3425, [nop()], fsk=[nop(effects=[UP1])]); b.step(0, 0); assert b.stages(1) == [1] * 6
    b.step(0, 0); assert b.stages(1) == [1] * 6 and '技能无效' in b.log


def test_514_1226():
    b = mk(0, [hit(10, [(514, 40)])], fsk=[nop()], fstats=BIG); b.set_hp(1, 2000); b.step(0, N)
    assert 2000 - b.hp(1) == base(10) + 1000 * 40 // 100                          # 附加已损失体力 40% 的百分比伤害（伤害结算前）
    b = mk(0, [nop(effects=[(1226, 3, 300, 300)])], fsk=[hit(250), nop()]); b.step(0, 0)
    assert lost(b, 0) == base(250) - 300 and lost(b, 1) == 0
    b.step(N, 1); assert lost(b, 1) == 300                                        # 未受到攻击伤害 → 吸取 300


def test_877_792():
    b = mk(0, [nop(effects=[(877, 1), (792,)])], fsk=[hit(100)]); b.step(0, 0)
    assert b.stages(0) == [1] * 6 and b.hp(0) == 1000
    b = mk(0, [nop(effects=[(877, 1), (792,)])], fsk=[hit(100, prio=1)]); b.step(0, 0)
    assert b.stages(0) == [0] * 6 and b.hp(0) < 1000


# ═════════ 玛洛迪斯（魂印 1017） ═════════
def test_1017_revive_or_seal():
    seen = set()
    for s in range(12):
        b = mk(3739, [nop()], fsk=[hit(100, [(47, 4), UP1], prio=1), nop(effects=[UP1])], det=False, seed=s, team=[0]); b.set_hp(0, 1); b.step(0, 0)
        if b.hp(0) > 0:
            seen.add('重生'); assert b.hp(0) == 1000 and not b.fx(1, 47) and b.stages(1) == [0] * 6
        else:
            seen.add('封属'); assert b.fx(1, 4529)
    assert seen == {'重生', '封属'}


def test_1017_damage_threshold():
    b = mk(3739, [hit(250)], fsk=[nop()], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == base(250) + 300 and b.hp(0) == 400
    b = mk(3739, [hit(100)], fsk=[nop()], fstats=BIG); b.step(0, N); b.step(0, N); assert '致命一击' in b.log


def test_1296():
    b = mk(0, [nop(effects=[(1296, 2, 100)], prio=1)], fsk=[hit(10)]); b.step(0, 0); assert b.fx(0, 4531)


def test_1357_1401_1323():
    b = mk(0, [hit(100, [(1357, 60)])], fsk=[nop(prio=1)], fstats=BIG); b.step(0, 0); assert lost(b, 1) == int(base(100) * 1.6)
    b = mk(0, [hit(100, [(1401, 100, 1, 2)])], fsk=[nop(prio=1)], fstats=BIG); b.step(0, 0); assert b.status(1, '中毒') > 0
    b = mk(0, [hit(10, [(1401, 100, 1, 2)]), hit(100)], fsk=[nop(prio=1)], fstats=BIG); b.op('count_fx', 1, 1440, 2); b.step(0, 0)
    b.step(1, 0); assert '致命一击' in b.log
    b = mk(0, [hit(100, [(1323, 50)])], fsk=[nop()], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 100 + base(100) // 2 and lost(b, 1) == base(100)
    b = mk(0, [hit(100, [(1323, 50)], crit=16)], fsk=[nop()], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == 2 * base(100) + base(100) and b.hp(0) == 100 + base(100)


# ═════════ 瀚宇星皇（魂印 622） ═════════
def test_622_immunities():
    b = mk(3291, [nop()], fsk=[nop()]); b.op('fix', 0, 100); b.op('pct', 0, 100); b.op('drop', 0, 0, 1)
    assert b.hp(0) == 1000 and b.stages(0) == [0] * 6


def test_622_gift_and_bless():
    b = mk(0, [nop()], team=[3291], fsk=[nop(effects=[(1187, 100, 2)]), nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.hp(0) == 100 + 125                     # 首发 3 回合免异常；行动结束回 1/8
    b.step(0, 1); b.step(0, 1); b.step(0, 0); assert b.status(0, '烧伤') > 0


def rage(effect, cat='物理', power=100, fsk=None, fstats=BIG, **kw):
    sk = [S([(effect,)], cat=cat, power=power)]
    b = mk(3291, sk, fsk=fsk or [nop()], fstats=fstats, **kw)
    b.op('count_fx', 0, 4535, 1)                                                # 概率翻倍 → 必定触发
    return b


def test_622_invalid_rage():
    hits = 0
    for s in range(12):
        b = mk(3291, [hit(100, [(1098,)])], fsk=[nop()], fstats=BIG, det=False, seed=s); b.op('count_fx', 0, 4010, 1); b.step(0, N)
        hits += '星皇之怒' in b.log
    assert 0 < hits < 12


def test_1094():
    b = rage(1094, fsk=[nop(effects=[(47, 4)], prio=4), hit(10), hit(20)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert not b.fx(1, 47) and b.pp(1).count(0) >= 2 and b.stages(1)[0] == 0 and b.fx(0, 4534)
    assert '星皇之怒' in b.log and lost(b, 1) > 1000


def test_1095():
    b = rage(1095, cat='属性', power=0, fsk=[nop(effects=[(1187, 100, 2)]), hit(10)]); p = b.pp(1)
    b.step(0, N); assert b.fx(0, 821) and b.fx(0, 843)
    b.step(N, 0); assert b.status(0, '烧伤') == 0 and b.pp(1)[1] < p[1]
    h = b.hp(1); b.step(N, 1); assert h - b.hp(1) == 1000


def test_1096():
    b = rage(1096, cat='属性', power=0); b.set_hp(0, 400); b.step(0, N)
    assert b.stages(0) == [2] * 6 and lost(b, 1) == 2000                          # 低于 1/2：强化与吸取都翻倍
    assert b.fx(0, 776) and b.fx_cnt(0, 4537) == 2
    b = rage(1096, cat='属性', power=0, fsk=[nop(), hit(100)]); b.step(0, N); assert b.stages(0) == [1] * 6 and lost(b, 1) == 1000
    b.set_stages(0, [0] * 6); b.set_hp(0, 1000); b.step(N, 1); assert '受到攻击伤害 %d' % (base(100) - base(100) // 2) in b.log      # 受到攻击伤害额外 -50%


def test_1097():
    b = rage(1097, power=100, fsk=[hit(100), nop()]); b.step(0, N)
    assert b.status(1, '疲惫') > 0 and b.fx(0, 478)                              # det：失明未触发 → 封属


def test_1097_not_kill_seals_attack():
    b = mk(0, [hit(400, [(1097,)]), nop()], fsk=[hit(100)], fstats=BIG); b.step(0, N)
    b.step(1, 0); assert b.hp(0) == 1000 and '技能无效' in b.log


def test_1098():
    b = rage(1098, power=100); b.step(0, N); assert b.fx_cnt(0, 4538) == 2
    b.step(0, 0); assert b.get('prio', 0) == 2
    b = mk(3291, [hit(100, [(1098,)])], fsk=[nop()], fstats=BIG, det=False, seed=2)
    for _ in range(5):
        b.step(0, N)
        if '致命一击' in b.log: break
    assert b.fx(0, 4536)
