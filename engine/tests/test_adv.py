"""觉醒魂印和补充分支测试，断言依据 soulmarks.desc_structured 和 glossary。"""
from seer_env import *
N = 11; H = 541
def duel(pid, cat='属性', power=0, eff=(), foe=(('属性',), ('物理', 100)), mates=(0,), **k):
    custom_skill(0, cat, power, eff); custom_skill(1, '物理', 100); custom_skill(2); [custom_skill(4 + i, *x) for i, x in enumerate(foe)]
    return Battle([spec(pid, skills=[-101, -102, -103], adv=1), *mates], [spec(0, skills=[-105 - i for i in range(len(foe))]), 0], **k)
def test_2150_cut_heal_mirror():
    b = duel(3432); assert b.get('sm', 0) == 2150; M = b.hp(0); c = Battle([0], [spec(0, skills=[-106])]);
    b.step(N, 1); d = M - b.hp(0); raw = int((42 * 100 * b.get('st', 1, -1, 0) / b.get('st', 0, -1, 1) / 50 + 2) * type_chart()[0, b.get('type', 0)]); p = raw * 100 // M; assert d == raw - raw * p // 100 and b.get('v', 0, -1, 1) == raw - d
    b.set_hp(0, 200); b.set('v', 490, 0, -1, 1); h = b.hp(1); b.step(1, N); d = h - b.hp(1); assert b.hp(0) - 200 == d * min(50, d * 100 // 200) // 100 and b.get('v', 0, -1, 0) == 1 and b.get('prio', 0) in (0, 1)
def test_2150_low_hp_prio_and_double():
    b = duel(3432); b.step(1, N); x = H - b.hp(1); b = duel(3432); b.set_hp(0, 100); b.step(1, 1); assert b.get('prio', 0) == 1 and abs((H - b.hp(1)) - 2 * x) <= 1
def test_2150_attach_cure_and_reflect():
    b = duel(3432); b.set_status(1, '星赐', 3); b.step(N, N); assert b.status(1, '星赐') == 0 and b.status(0, '星赐') == 0
    b = duel(3432); b.set('v', 1, 0, -1, 0); b.set_hp(0, 300); M = b.get('hpmax', 0); b.set_status(1, '星赐', 4); b.step(N, N); assert b.status(0, '星赐') == 3 and b.hp(0) == min(M, 300 + M * 3 // 10)
    b = duel(3432, foe=[('属性', 0, [(936, 100, 7, 2)])]); b.step(N, 0); assert b.status(1, '疲惫') > 0
def test_1985_shield_cycle():
    b = duel(3516); M = b.get('hpmax', 0); assert b.get('sm', 0) == 1985; b.set_hp(0, 100); b.step(N, N); q = H // 3; assert b.hp(0) == 100 + q and b.hp(1) == H - q and b.get('shield', 0) == q
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set('shield', 0, 0); b.step(N, N); assert b.get('shield', 0) == 400 and b.fx(1, 4301)
    h = b.hp(1); b.set_hp(1, 100); b.set_hp(0, 100); b.op('heal', 1, 50); assert b.hp(1) == 110 and b.hp(0) == 140; b.op('heal', 1, 50); assert b.hp(1) == 160
def test_1985_break_and_uplost():
    b = duel(3516); b.set_stages(0, [0, 0, 0, 0, 1, 0]); b.set('shield', 5, 0); b.set_hp(1, H); b.step(N, 1); assert 250 <= b.get('shield', 0) < 405        # 回合开始 +400，未被打穿
    b = duel(3516, foe=[('物理', 100, [(33,)])]); b.set_stages(0, [0, 0, 0, 0, 1, 0]); b.step(N, 0); assert b.get('v', 0, -1, 0) == 1
    b = duel(3516); b.set('shield', 5, 0); h = b.hp(1); b.step(N, 1); assert b.fx_cnt(0, 4300) == 1 and h - b.hp(1) == 2 * (H // 3)            # 击破 1/3 + 战斗阶段结束吸取 1/3
def test_2072_law():
    b = duel(3711); assert b.get('sm', 0) == 2072 and b.get('w', 0, -1, 0) == 4 and min(b.pp(0)[:3]) > 0 and b.legal(0)[:3] == [0, 1, 2]        # 首发没有上只精灵，不消耗自身 PP
    h = b.hp(1); b.step(1, 0); assert b.hp(1) < h and b.get('prio', 0) == 4; b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    b.step(N, N); assert b.status(1, '沉默') > 0 and b.get('w', 0, -1, 0) == 3
def test_2072_restores_previous():
    b = Battle([0, spec(3711, adv=1)], [0]); b.set('pp', 0, 0, 0, 2); b.step(6, N); assert b.get('pp', 0, 0, 2) == b.get('ppmax', 0, 0, 2); b.step(5, N); assert b.fx(0, 4304); b.set('pp', 0, 0, -1, 1); h = b.hp(1); b.step(0, N); x = h - b.hp(1); b.set('pp', 5, 0, -1, 1); h = b.hp(1); b.step(0, N); y = h - b.hp(1); assert x == y * 108 // 100
def test_2028():
    b = duel(4186, mates=(0, 0)); assert b.get('sm', 0) == 2028; b.step(N, N); assert b.get('shield', 0) == 100 * 5      # 3 只存活 + 金祖、玄源
    b.set_hp(1, H); p = b.pp(1); b.step(N, 1); assert H - b.hp(1) == H // 5 and b.pp(1)[0] == p[0] - 1 and b.pp(1)[1] == p[1] - 2
    b.set('shield', 0, 0); b.set_hp(0, 1); b.set('w', 0, 0, -1, 0); b.step(N, 1); assert b.hp(0) == b.get('hpmax', 0) // 5 and b.get('v', 0, -1, 1) == 1
    b.set_hp(1, 150); b.step(1, N); assert b.get('dead', 1) == 1 and b.get('hpmax', 0) == b.get('hpmax0', 0) * 6 // 5

def test_adv_form_panel_and_skills():
    r = {int(x[0]): x for x in pet_table()}; sk = skill_table()
    for i in implemented(0.0, awakened=True):
        b = Battle([spec(i, adv=1), 0], [0, 0]); t = r[i]; assert b.get('hpmax', 0) == t[16] and [b.get('st', 0, -1, k) for k in range(5)] == list(t[17:22]) and [b.get('sk', 0, -1, k) for k in range(5)] == list(t[22:27]) and b.get('sm', 0) == t[14]
        c = Battle([spec(i), 0], [0, 0]); assert c.get('hpmax', 0) == t[2] and c.get('sm', 0) == t[13] and list(t[16:22]) != list(t[2:8])
        d = Battle([spec(i, adv=1, bonus=[10] * 6), 0], [0, 0]); assert d.get('hpmax', 0) == t[16] + 10
def test_adv_known_values():                                      # 柯尔霍德：觉醒体力种族 180 → 180*2+31+0+110+60；技能替换位依据 pet_skills.tag
    b = Battle([spec(3432, adv=1), 0], [0, 0]); assert b.get('hpmax', 0) == 561; ids = [int(skill_table()[b.get('sk', 0, -1, k)][0]) for k in range(5)]; assert ids == [38551, 25652, 29465, 38552, 38553]
def test_2150_moon_night():                                       # 没夜之月：持有方在场精灵每回合开始得魇昧，不能对柯尔霍德附加非限制类异常，消失时解除魇昧
    P = [('属性', 0, [(936, 100, ST['中毒'], 2)]), ('属性',)]; b = duel(3432, foe=P); b.step(N, 0); assert b.status(0, '中毒') > 0        # 没有月时能附加
    b = duel(3432, foe=P); b.op('turns_fx', 1, 4302, 2); b.step(N, 0); assert b.status(1, '魇昧') > 0 and b.status(0, '中毒') == 0
    b.step(N, 1); assert not b.fx(1, 4302) and b.status(1, '魇昧') == 0
def test_1985_gu_minus_on_death():
    for n in (1, 3):
        b = duel(3516); b.op('count_fx', 1, 4301, 1, n); assert b.fx(1, 4301); b.set('shield', 0, 0); b.set_hp(0, 1); b.step(N, 1); assert b.get('dead', 0, 0) == 1 and b.fx(1, 4301), n; b.set_hp(1, 200); b.op('heal', 1, 50); assert b.hp(1) == 210 and b.fx(1, 4301) == (n > 1), n
def test_2072_best_type():                                        # 火攻 冰暗影：整体 1.5，单看冰是 2；上一只在场的也算
    dual = next(int(x[1]) for x in pet_table() if x[0] == 3432); custom_skill(0, '物理', 100, type=3); custom_skill(2); d = {}
    for best in (0, 1, 2):
        b = Battle([spec(0, skills=[-101, -103]), 0], [spec(0, skills=[-103]), 0])
        if best == 2: b.set('type', dual, 1, 0); b.step(1, 6)      # 冰暗影的那只下场，当前在场无系别
        else: b.set('type', dual, 1)
        if best: b.op('turns_fx', 0, 4303, 3)
        h = b.hp(1); b.step(0, N); d[best] = h - b.hp(1)
    assert abs(d[1] * 3 - d[0] * 4) <= 8 and d[2] == d[1], d
def test_2072_no_prio():
    b = duel(0, foe=[('属性',)]); custom_skill(0, '物理', 50, prio=3); b.step(0, 0); assert b.get('prio', 0) == 3; b.op('turns_fx', 0, 4305, 2); b.step(0, 0); assert b.get('prio', 0) == 0
def test_2028_after_ancestors_dead():
    b = duel(4186); M = b.get('hpmax', 0); b.set_hp(0, M); b.op('pct', 0, 200); assert b.hp(0) == M - 200
    b.set_hp(0, M); b.set('v', 1, 0, -1, 1); b.op('pct', 0, 200); assert b.hp(0) == M - 160; b.set_hp(0, M); b.op('true', 0, 200); assert b.hp(0) == M - 200       # 非真实伤害减少 20%
def test_2028_immune_after_submit_or_tired():
    for st, v in (('臣服', 1), ('疲惫', 2)):
        for dead in (0, 1):
            b = duel(4186, foe=[('属性', 0, [(936, 100, ST[st], 2), (936, 100, ST['中毒'], 2)])]); b.set('v', dead, 0, -1, v); b.step(N, 0); assert (b.status(0, '中毒') == 0) == (not dead), (st, dead)
def test_2028_void_attack():
    for on in (0, 1):
        b = duel(4186, foe=[('物理', 100)]); b.step(N, N); b.set('shield', 0, 0)
        if on: b.op('turns_fx', 0, 4306, 1)
        h = b.hp(0); b.step(N, 0); assert (b.hp(0) == h) == bool(on)
def test_status_end_conversions():                                # 空定结束→沉默 2 回合，渐冻结束→冰封 3 回合
    for a, z in (('空定', '沉默'), ('渐冻', '冰封')): b = duel(0); b.set_status(1, a, 1); b.step(N, N); assert b.status(1, a) == 0 and b.status(1, z) > 0, a
def test_2072_non_stab_immunity():                                # 4 道宁界之律：对手非同系攻击技能 100% 免疫，同系不免疫
    for own in (0, 1):
        b = duel(3711, foe=[('物理', 100, (), 0, 100, True, 0, 1, 3)]); b.set('type', 3 if own else 1, 1); h = b.hp(0); b.step(N, 0); assert (b.hp(0) < h) == bool(own), own
def test_2005_first_hits_cut_pink():                              # 逆命之威登场效果：受到的攻击次数减伤同样作用于该次技能附加的百分比伤害
    d = []
    for n in (0, 1):
        b = duel(3524, foe=[('物理', 100, [(28, 5)])]); b.step(N, N); b.set('shield', 0, 0); b.set('w', n, 0, -1, 4); M = b.get('hpmax', 0); b.set_hp(0, M); b.step(N, 0); d.append(M - b.hp(0))
    assert abs(d[0] - 2 * d[1]) <= 2, d
def test_2051_mark_halves_pink():                                 # 宙变之殢：持有方造成的攻击、固定、百分比伤害减半（本次在场前 n 回合）
    b = duel(0); b.op('count_fx', 0, 4540, 3, 1); h = b.hp(1); b.op('pct', 1, 200); assert h - b.hp(1) == 100
def test_bench_helper_gets_lianzhu():                              # 讨：场下精灵给持有者提供效果 → 该场下精灵得连诛；帝皇之戎攻击后它在场下受 1/8 真实伤害
    for tao in (0, 1):                                            # 场下的帝皇铠甲在己方技能 PP 归零时给在场精灵“金”并回 PP
        custom_skill(0, '属性', 0, [(1222, 1)]); custom_skill(1, '物理', 10); custom_skill(2)
        b = Battle([spec(4950, skills=[-101, -102]), 0], [spec(0, skills=[-103]), spec(4930), 0]); M = b.get('hpmax', 1, 1)
        if tao: b.op('count_fx', 1, 4101, 1)
        b.step(0, 0); assert b.hp(1, 1) == M; b.step(1, 0); assert b.hp(1, 1) == (M - M // 8 if tao else M) and b.hp(1, 2) == b.get('hpmax', 1, 2), tao
def test_rongguang_counts_as_no_status():                         # 荣光之裁：持有者视为不处于异常状态。1680：对手不处于异常状态则附加真实伤害
    for st, on, hit in ((0, 0, 1), (1, 0, 0), (1, 1, 1)):
        b = duel(0, '属性', 0, [(1680, 90)]); h = b.hp(1)
        if st: b.set_status(1, '混乱', 5)
        if on: b.op('count_fx', 1, 4440, 3)
        b.step(0, N); assert (h - b.hp(1) == 90) == bool(hit), (st, on)


def test_shield_cleared_is_not_broken():                             # 护盾被消除不算击破，被攻击打空才算（cv42367142）
    for hit in (0, 1):
        b = duel(3516); b.set('shield', 1, 0)
        if hit: b.step(N, 1)
        else: b.op('clear_shield', 0)
        assert b.fx(0, 4300) == bool(hit)
        if not hit: assert b.get('shield', 0) == 0 and b.hp(1) == H
def test_gu_after_turn_end_counts_next_turn():                       # 留魂之蛊：回合结束后的恢复计入下回合的次数（cv42367142）
    b = duel(3516); b.op('count_fx', 1, 4301, 1, 1); b.set_hp(1, 200); b.op('heal', 1, 50); assert b.hp(1) == 210      # 恢复 50，汲取 40
    b.op('heal', 1, 50); assert b.hp(1) == 260                                                                       # 本回合次数已用完
    b.step(N, 0); h = b.hp(1); b.op('heal', 1, 50); assert b.hp(1) == h + 10
def test_2072_five_law():                                         # 满 5 道：下场保留、不满则重置为 4；受攻击时取自身最有利的系别
    for n in (5, 4):
        b = duel(3711); b.set('w', n, 0, -1, 0); b.step(6, 0); b.step(5, 0); assert b.get('w', 0, -1, 0) == n
    dual = next(int(x[1]) for x in pet_table() if x[0] == 3432); d = {}                  # 冰暗影：火攻整体 1.5，单看暗影是 1
    for n in (0, 4, 5):
        custom_skill(4, '物理', 100, type=3, must=True); b = Battle([spec(3711, adv=1), 0], [spec(0, skills=[-105]), 0]); b.set('type', dual, 0); b.set('type', 3, 1); b.set('w', n, 0, -1, 0); b.step(N, 0); d[n] = b.get('hpmax', 0) - b.hp(0)
    assert type_chart()[3, dual] == 1.5 and abs(d[4] / d[0] - 0.68) < 0.02 and abs(d[5] / d[0] - 0.6 / 1.5) < 0.02, d      # 减伤 8%×道数；5 道时 1.5 倍变 1 倍
def test_1985_bench_shield():                                     # 封邪之嶂 n 层：队友 100 点护盾能抵消 100×(1+0.1n)；护盾被无视时恢复护盾值的 40%×n
    for n in (0, 1, 4):
        custom_skill(1, '物理', 100); custom_skill(2, '物理', 100, [(1568,)])
        def go(sh, a):
            b = Battle([0, spec(3516, adv=1)], [spec(0, skills=[-102, -103])]); b.set('v', n, 0, 1, 0); b.set_hp(0, 300); b.set('shield', sh, 0); b.step(N, a); return 300 - b.hp(0), b.get('shield', 0)
        x = go(0, 0)[0]; assert x > 0; assert go(100, 0) == (max(0, x - 100 * (10 + n) // 10), 0 if x >= 100 * (10 + n) // 10 else go(100, 0)[1])
        big = go(300, 0); assert big[0] == 0 and 300 - big[1] == -(-x * 10 // (10 + n))
        assert go(100, 1) == (x - 40 * n, 100)
