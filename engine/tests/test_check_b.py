"""对照机制解析做的修正（docs/核对/机制解析_B.md）：每条一个场景，编号即该表的 #。"""
from seer_env import *
from seer_env import custom_skill
from seer_env.data import TRAITS
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE, FEAR
from test_check_a import own, bound, PID, ADV, SEAL_ATTR, FX_OFF, CUT
from test_b1 import mul, tid

B100 = base(100); HEAL_BAN = 679; CLEAR_UP = S((33,))
SLOW = (1000, 300, 200, 300, 200, 50); FAST = (1000, 300, 200, 300, 200, 400)
def typed(ty): return S((2253, 100, ty))              # 附加双方体力差 100% 的指定系伤害


# ───── 盖亚 1967、410 ─────
def test_01_1967_reset_on_leave():
    b = own(1967, team=(0,)); b.step(N, N)
    for k, v in ((0, 2), (1, 1), (3, 1)): b.set('v', v, 0, -1, k)
    b.step(6, N); assert [b.get('v', 0, 0, k) for k in (0, 1, 3)] == [0, 0, 0]

def test_1967_pct_before_skill_effects():                                                     # ：先附加（被弹粉弹回），技能的消回合后生效
    b = own(1967, [S((889, 1))], fsk=[NOP]); b.op('turns_fx', 1, 1818, 3); b.step(0, N); assert b.hp(1) == b.hp(1, 0) and not b.fx(1, 1818) and '反弹百分比伤害' in b.full


def test_1967_pct_before_foe_submit_on_hit():
    """152056 第 1 局第 25 步：对手“命中时令其臣服”（2615）晚于盖亚“使用技能时附加 1/6”，这一下百分比伤害照打，臣服之后的才打不出。"""
    b = own(1967, [hit(power=100)], fsk=[NOP]); b.op('turns_fx', 1, 2615, 3, 0, 31); b.step(0, N)
    assert b.status(0, '臣服') > 0 and '受到百分比伤害' in b.full and b.full.index('受到百分比伤害') < b.full.index('进入臣服')


def test_985_leaves_with_user():
    """152056 第 1 局第 27～28 步：“吸取成功则下 n 回合对手属性技能无效”跟着使用者，换下就没了。"""
    b = own(410, [S((985, 2))], fsk=[NOP], team=(0,)); b.op('boost', 1, 0, 1); b.step(0, N); assert b.fx(0, 478)
    b.step(6, N); assert not b.fx(0, 478)


def test_25_1967_evolves_on_helm():
    b = own(1967, fsk=[hit()]); b.step(N, N); b.op('count_fx', 0, 570, 1); w = b.get('v', 0, -1, 0); b.step(N, 0); assert b.hp(0) == 1000 and b.get('v', 0, -1, 0) != w

def test_18_410_only_killed_inside_foe_move():
    b = own(410, fsk=[hit(power=20)], stats=SLOW, team=(0,)); b.set_hp(0, 5); b.step(N, 0); assert b.hp(0, 0) == 0 and lost(b, 1) > 0
    b = own(410, [hit(power=100)], fsk=[hit(power=20)], stats=SLOW, team=(0,)); b.set_hp(0, 40); b.op('turns_fx', 1, 4721, 3, 1); b.step(0, 0)
    assert b.hp(0, 0) == 0 and lost(b, 1) == b.get('atk_dealt', 0)                     # 挨打后剩 13，死于自己出手时的反弹：不弹


# ───── 极渊DS-001、萨特 ─────
def test_23_1987_shared_trait_on_bench():
    for bench_trait, w in ((TRAITS['瞬杀'], 0), (TRAITS['回神'], 1)):
        b = Battle([spec(PID[1987], skills=[custom_skill(0)], stats=ME, trait='瞬杀', trait_lv=5)], [spec(0, stats=FOE), spec(0, stats=FOE, trait=bench_trait, trait_lv=5)]); b.step(N, N); assert b.get('w', 0, -1, 0) == w

def test_04_2079_guard_before_control():
    b = own(2079, fsk=[S((936, 100, FEAR, 1))]); b.step(N, 0); assert b.status(0, '害怕') > 0
    b.set_status(0, '害怕', 0); b.step(N, 0); assert b.status(0, '害怕') == 0        # 第二次同类型：当次就免疫

def test_41_2079_typed_damage_locked():
    b = own(2079, fsk=[typed(8)]); b.set_hp(1, 50); b.set_hp(0, 600); b.step(N, 0); assert b.hp(0) == 600 - 250 + 500     # 1.2.4：属性直接伤害先扣血、后回血（rpid 295998677409）

def test_43_2079_king_fifth():
    me = tid(109); weak = next(t for t in range(1, 20) if 0 < mul(t, me) < 1); even = next(t for t in range(1, 20) if mul(t, me) == 1)
    for effs, cap in ((((760,),), 250), ((), 250)):                                 # “微弱变普通”不算进第五技能的系数（ 第 1 局第 14、17、19、20 步）
        b = own(2079, fsk=[hit(power=900, type=even), NOP, NOP, NOP, S(*effs, cat='物理', power=10, type=weak)]); b.step(N, 0); assert lost(b, 0) == cap, effs


# ───── 薇尔诗、圣光莫妮卡 ─────
def test_38_2098_skips_gone():
    b = Battle([spec(0, stats=ME), spec(0, stats=ME), spec(PID[2098], skills=[custom_skill(0)], stats=ME), spec(0, stats=ME)], [spec(0, stats=FOE)]); b.step(7, N)
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == -1
    for i in (0, 1): b.set_hp(0, 0, i); b.set('dead', 1, 0, i)
    b.set('gone', 1, 0, 1); b.op('drop', 0, 0, 1); assert b.stages(0)[0] == -1       # 相邻位顺延到阵亡的第 1 只：免能力下降

def test_39_2492_2228_bind():
    b = mk(0, [S((2492, 3)), S((2228, 3, 50))], fteam=(0,)); b.op('shield', 0, 100); b.op('cover', 1, 100); b.step(0, N); assert bound(b, 0, SEAL_ATTR) and bound(b, 0, 4002)
    b.step(1, N); assert bound(b, 0, 4223)

def test_07_2072_costs_only_matching_slots():
    b = mk(0, [NOP] * 5, team=(spec(ADV[2072], stats=ME, adv=1),)); b.set('pp', 0, 0, 0, 1); b.step(6, N)
    p = b.pp(0); assert p[1] == 0 and min(p[0], p[2], p[3]) > 0

def test_08_2072_best_type_turns():
    for n, left in ((4, 1), (5, 2)):
        b = own(2072, [NOP], fsk=[NOP]); b.set('w', n, 0, -1, 0); b.step(0, 0); b.set('w', n, 0, -1, 0); assert b.fx_turns(0, 4303) == left, n

def test_09_10_2072_non_stab():
    b = own(2072, [NOP], fsk=[hit(type=3)]); b.set('w', 5, 0, -1, 0); b.step(N, 0); assert b.hp(0) == 1000 and '无效' in b.log   # 占位精灵不是该系
    b = own(2072, [NOP], fsk=[hit(type=0)]); b.set('w', 5, 0, -1, 0); b.step(N, 0); assert b.hp(0) < 1000


# ───── 柯尔霍德 2150、乔特鲁德 2028 ─────
def test_15_2150_not_blocked_by_heal_ban():
    b = own(2150, [hit()], fsk=[NOP]); b.step(N, N); b.set_hp(0, 100); b.op('turns_fx', 1, HEAL_BAN, 3); b.step(0, N); assert b.hp(0) > 100

def test_16_17_2028_any_damage_and_cost():
    for dmg in (S((1680, 100)), S((479, 0, 100)), hit(power=5)):
        b = own(2028, [dmg], fsk=[NOP], fteam=(0,)); b.set_hp(1, 205); b.op('count_fx', 1, 4422, 9); b.step(0, N); assert b.hp(1, 0) == 0, dmg

def test_26_2028_drain_voids_attack():
    b = own(2028, [NOP], fsk=[hit()]); b.set('v', 1, 0, -1, 2); b.set('shield', 0, 0); b.set('pp', 1, 1, -1, 0); b.step(N, 0); assert b.hp(0) == 1000 and b.get('atk_taken', 0) == 0

def test_45_2028_immunity_covers_bench_and_next_turn():
    b = mk(0, [NOP], fsk=[S((936, 100, 7, 1)), S((936, 100, 31, 1))], team=(spec(ADV[2028], stats=ME, adv=1),)); b.step(N, 0); b.set_status(0, '疲惫', 0)
    b.op('inflict', 0, 7, 2); assert b.status(0, '疲惫') == 0

def test_46_816_and_2360_consumed_together():
    b = mk(0, [NOP], fsk=[hit()]); b.op('count_fx', 0, 816, 1); b.op('count_fx', 0, 4901, 1); b.step(N, 0); assert b.hp(0) == 1000 and not b.fx(0, 816) and not b.fx(0, 4901)


# ───── 莱茵哈特 828 / 1985 ─────
def test_20_828_shield_gone_any_way():
    b = own(828, [NOP], fsk=[hit(power=10)], stats=SLOW); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, N); assert b.get('shield', 0) == 300
    b.step(N, 0); assert lost(b, 1) == 0                                              # 没破盾不触发
    b.op('clear_shield', 0); b.set_stages(0, [0] * 6); b.step(N, N)
    b = own(828, [NOP], fsk=[hit(power=300)], stats=SLOW); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, 0); assert lost(b, 1) == 333 and b.fx(0, 4219)
    b = own(828, [NOP], fsk=[NOP, hit(power=10)], stats=SLOW); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, 0); b.set_stages(0, [0] * 6); b.op('clear_shield', 0); b.set('w', 1, 0, -1, 1)
    b.step(N, 1); assert not b.fx(0, 4219)                                             # 回合开始时已没有护盾且没补上：不算

def test_36_1985_reverse_does_not_count():
    b = own(1985, [NOP], fsk=[CLEAR_UP]); b.step(N, N); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(N, 0); assert b.get('v', 0, -1, 0) == 1

def test_reverse_is_not_removal():                    # 术语表 316：反转属于附加能力下降
    for eid, args in ((834, (3, 2)), (2039, (3, 100, FEAR, 1)), (2271, (3, 100, FEAR, 1)), (573, (3, 100, FEAR, 2)), (1474, (3, 50)), (1109, (3, 3))):
        for foe, want in ((CLEAR_UP, True), (S((1164,)), False)):
            b = mk(0, [S((eid, *args)), NOP], fsk=[foe]); b.step(0, N); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(1, 0)
            assert (b.status(1, '害怕') > 0 or b.fx(0, SEAL_ATTR) or lost(b, 1) > 0) == want, (eid, want)

def test_removal_immunity_does_not_stop_reverse():
    for eid, sign in ((33, 1), (1164, -1)):
        b = mk(0, [S((1683, 3)), NOP], fsk=[S((eid,))]); b.step(0, N); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(1, 0); assert b.stages(0)[0] == 2 * sign, eid
    b = mk(0, [S((47, 3)), NOP], fsk=[S((1771, 1))]); b.step(0, N); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(1, 0); assert b.stages(0)[0] == 2      # 免疫能力下降能挡反转

def test_22_1087_2320_bind():
    b = mk(0, [S((1087, 2))], fteam=(0,)); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert bound(b, 0, 4221)
    b = mk(0, [S((2320, 3, 0, 0, 0, 0, 0, 0, 2)), NOP], fteam=(0,)); b.step(0, N); b.step(1, N); assert bound(b, 0, 4228)


# ───── 天锋 2090、武心婵 1724、天尊 1061、免死 ─────
def test_37_2090_only_exactly_six():
    for v, got in ((5, True), (6, False), (7, True)):
        b = mk(0, [NOP], team=(PID[2090],)); b.set('v', v, 0, 1, 0); b.set_hp(0, 300, 1); s = b.save(); b.step(6, N); assert (b.get('v', 0, -1, 0) != v) == got, v

def test_24_1724_red_kept_when_no_damage():
    b = own(1724, [NOP]); b.step(N, N); b.set('r_fix', 100, 0); b.op('fix', 0, 100); assert b.get('v', 0, -1, 1) & 7 == 0
    b.set('r_fix', 0, 0); b.op('fix', 0, 100); assert b.get('v', 0, -1, 1) & 7 != 0 and b.hp(0) == 1000

def test_1061_xin_absorbs_typed():
    b = own(1061, fsk=[typed(8)]); b.step(N, N); b.set_hp(1, 500); s = b.save(); xin = b.get('v', 0, -1, 0); b.step(N, 0); assert b.get('v', 0, -1, 0) < xin

def test_kill_beats_guards_b():
    for sm in (1848, 1016):
        for sk, alive in ((S((456, 9000)), False), (hit(power=900), True)):
            b = own(sm, fsk=[sk], team=(0,), stats=SLOW); b.step(N, N); b.set_hp(0, 100); b.set_status(0, '中毒', 5) if sm == 1016 else None; b.step(N, 0); assert (b.hp(0, 0) > 0) == alive, (sm, alive)

def test_13_1016_guard_ends_with_round():
    b = own(1016, foe=PID[1987], fsk=[hit(power=900)], team=(0,), stats=SLOW); b.set_status(0, '中毒', 5); b.set_hp(1, 1)   # 体力不低于对手：战斗阶段结束不回血
    b.step(N, 0); assert '受到攻击伤害' in b.log and b.hp(0, 0) == 0                    # 挨打剩 1，回合结束后 1987 的 200 固定伤害照样击杀


# ───── 琉梦 1972、星皇 622、蓓丽安特 1844、米斯蒂克 1878 ─────
def test_12_2304_binds_foe():
    b = own(1972, [S((2304,))], fsk=[hit((180,), power=1)], stats=FAST)                # 对手随后断我方回合类
    b.op('turns_fx', 1, SEAL_ATTR, 1); b.op('count_fx', 1, 1440, 9); b.step(0, 0)
    after = b.log.split('获得效果 478'); assert len(after) == 2 and '回合类效果被消除' not in after[1]   # 绑定对手，断不掉

def test_14_622_rage_pierces():
    b = own(622, [hit((1094,), power=10)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.set('w', 0, 0); b.step(N, N)
    got = set()
    for seed in range(40):
        b = own(622, [hit((1094,), power=10)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100), det=False, seed=seed); b.set('r_pct', 100, 1); b.set('cover', 500, 1); b.step(0, N)
        if '星皇之怒' in b.log: got.add(lost(b, 1) > 0)
    assert got == {True}

def test_29_622_miss_still_rages():
    rage = miss = 0
    for seed in range(60):
        b = own(622, [hit((1094,), power=100, must=False)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100), det=False, seed=seed); b.set_stages(0, [0] * 5 + [-6]); b.step(0, N)
        if '未命中' in b.log: miss += 1; rage += '星皇之怒' in b.log
    assert miss > 5 and 0 < rage < miss, (miss, rage)

def test_33_4505_consumed_by_attr():
    b = mk(PID[1878], [NOP], fsk=[NOP]); b.step(N, N); b.op('count_fx', 1, 4505, 1); b.step(0, N); assert not b.fx(1, 4505)

def test_34_1844_convert_counts_as_not_inflicted():
    a = custom_skill(0, effects=[(936, 100, FEAR, 2)])
    b = Battle([spec(0, skills=[a])], [spec(PID[1844], status_res={'害怕': 55})]); b.step(0, N); assert b.status(1, '星赐') > 0 and b.fx(0, SEAL_ATTR)   # 936：未触发则对手属性技能无效


# ───── 环·源 2139、霞冠 2033 ─────
def test_27_2139_attr_skill_triggers():
    b = own(2139, [NOP], fsk=[S((57, 5, 2))], stats=FAST, fteam=(0,)); b.step(0, 0); assert b.fx(1, 4717) and not b.fx(1, 57)
    assert not b.get('fx_fl', 1, -1, 4717) & 16                                      # 2026-09-04 起只绑定在场那只，不再传给下一只（opus1244081579910758407）

def test_28_2033_steal_allowed():
    for sk, kept in ((CLEAR_UP, True), (S((985, 1)), False)):
        b = own(2033, fsk=[sk]); b.set_stages(0, [2] * 6); b.step(N, 0); assert (b.stages(0)[0] > 0) == kept, sk
