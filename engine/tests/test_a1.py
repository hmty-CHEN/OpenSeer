"""第1批·A 的效果与魂印测试。断言依据官方效果描述。单个效果多用自定义技能挂在占位精灵上单测（避开魂印干扰）。"""
from seer_env import *
from seer_env import Battle as _Battle

N = 11                      # 不出手
ATK_, DEF_, SPA_, SPD_, SPEED_, ACC_ = range(6)
# 自定义效果编号（与 fx_a1.cpp 一致）
A_PLEDGE, A_TAO, A_LIANZHU, A_STAR, A_JIN, A_MU, A_SHUI, A_HUO = 4100, 4101, 4102, 4110, 4120, 4121, 4122, 4123
A_HOLY, A_EVIL, A_JIE, A_QIE, A_WUZHU = 4140, 4141, 4160, 4161, 4162


_DEF = {}                   # 本局已定义的自定义槽，防止同一局里被覆盖


def _define(k, *args, **kw):
    sig = (args, tuple(sorted(kw.items())))
    if _DEF.get(k, sig) != sig:
        _DEF.clear(); raise AssertionError(f'自定义技能槽 {k} 在同一局里重复定义')
    _DEF[k] = sig
    return custom_skill(k, *args, **kw)


def Battle(*a, **kw):
    _DEF.clear()
    return _Battle(*a, **kw)


def cs(k, *effects, cat='属性', power=0, **kw):
    return _define(k, cat, power, effects, **kw)


def atk(k, power=90, *effects, cat='物理', **kw):          # 攻击技能用 4～7 号槽，避免和 cs 的 0～3 号槽互相覆盖
    return _define(4 + k, cat, power, effects, **kw)


def duel(me=0, op=0, my=None, their=None, bench=0, obench=0, **kw):
    """me/op：精灵 id；my/their：技能列表。bench/obench：后排占位精灵数。"""
    return Battle([spec(me, skills=my)] + [spec(0)] * bench, [spec(op, skills=their)] + [spec(0)] * obench, **kw)


def hp(b, s=0): return b.hp(s)
def mx(b, s=0): return b.get('hpmax', s)
def dmg_of(b, s=1): return mx(b, s) - hp(b, s)
def stat(b, s, k): return b.get('st', s, -1, k)


def formula(b, power, side=0, cat=0):
    a = stat(b, side, ATK_ if cat == 0 else SPA_); d = stat(b, 1 - side, DEF_ if cat == 0 else SPD_)
    return int(42 * power * a / d / 50 + 2)


# ═════════ 圣灵谱尼 ═════════
def test_1238_double_when_not_chaos():
    b = duel(my=[cs(0, (1238, 1, 222))]); b.step(0, N); assert b.stages(0) == [2] * 6
    b = duel(op=4762, my=[cs(0, (1238, 1, 222))], their=[cs(3)]); b.step(0, N); assert b.stages(0) == [1] * 6


def test_677_steal_each_skill_use():
    b = duel(my=[cs(0, (677, 3)), cs(1)]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0
    b.set_stages(1, [0, 1, 0, 0, 0, 0]); b.step(1, N); assert b.stages(0)[1] == 1 and b.stages(1)[1] == 0


def test_1240_next_skill_extra_pct():
    b = duel(my=[cs(0, (1240, 1, 3)), cs(1)]); b.step(0, N); assert b.fx_cnt(0, A_PLEDGE) == 1 and hp(b, 1) == 541
    b.step(1, N); assert hp(b, 1) == 541 - mx(b, 0) // 3 and not b.fx(0, A_PLEDGE)


def test_753_void_blocks_next_hit():
    b = duel(5000, their=[atk(2, 90), atk(3, 90)], my=[cs(2)]); b.set_hp(0, 500); b.step(0, 0)
    first = 500 - (hp(b) - mx(b) // 4)      # 回合结束有“生命”回复
    assert first > 0
    before = hp(b); b.step(0, 1); assert hp(b) >= before                        # 第二次攻击被挡


def test_753_appear_dispel_seal():
    b = duel(op=5000, their=[cs(3, (48, 5))], my=[cs(0, (48, 5))], bench=1)
    b = Battle([spec(0, skills=[cs(0, (48, 5))]), spec(5000, skills=[cs(2)])], [spec(0)])
    b = duel(my=[cs(0)], their=[cs(3, (48, 5))])
    b = Battle([spec(0, skills=[cs(0)]), spec(5000, skills=[cs(2)])], [spec(0, skills=[cs(1, (48, 5))])])
    b.step(N, 0); assert b.fx(1, 48)
    b.step(6, N); b.step(N, 0); assert not b.fx(1, 48)                          # 谱尼登场消回合，且对手下 1 次技能无效


def test_753_energy_and_life():
    b = duel(5000, my=[cs(0)]); m = mx(b); b.set_hp(0, m - 200); b.set('pp', 3, 0, -1, 0); b.step(0, N)
    assert hp(b, 1) == 541 - (200 // 2 if 200 // 2 < 541 else 541)
    assert hp(b) == m - 200 + m // 4
    assert b.pp(0)[0] == 3 - 1 + 1                                              # 使用扣 1、生命回 1


def test_753_samsara_restores_snapshot():
    b = duel(5000, my=[cs(0)], their=[atk(2, 90)]); b.set_hp(0, 40); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, 0)
    assert hp(b) == 40 and b.stages(0)[0] == 1 and b.get('dead', 0) == 0
    for _ in range(3):                                                          # 只触发一次（虚无至多挡下其中隔次的攻击）
        if not b.over: b.set_hp(0, 1); b.set_hp(1, 541); b.step(N, 0)
    assert b.get('dead', 0) == 1


def test_753_eternal_first_and_immunity():
    b = duel(5000, my=[cs(0)], their=[atk(2, 40, prio=6)]); b.set_hp(1, 100); b.step(0, 0); assert b.get('first') == 0
    b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    b.op('drop', 0, 0, 2); assert b.stages(0)[0] == 0


# ═════════ 帝皇之戎 ═════════
def rong(slot_first=True, my=None, their=None, **kw):
    me = spec(4950, skills=my)
    t0 = [me, spec(0)] if slot_first else [spec(0), me]
    return Battle(t0, [spec(0, skills=their)], **kw)


def test_2149_roles_and_stats():
    b = rong(my=[atk(0, 90)]); base = PETS_STATS(); assert stat(b, 0, ATK_) == base[1] + 100 and stat(b, 0, SPEED_) == base[5]
    b = rong(False); b.step(6, N); assert stat(b, 0, SPEED_) == base[5] + 100 and stat(b, 0, ATK_) == base[1]


def PETS_STATS(): return PETS[4950]['panel']


def test_2149_yue_main_prio_and_damage():
    b = rong(my=[atk(0, 90)], their=[cs(3)]); b.step(0, 0); assert b.get('prio', 0) == 3          # 钺主位 +1，御副位登场 +2
    assert dmg_of(b) == int(formula(b, 90) * 1.5)


def test_2149_sub_present_crit_shield_tao():          # 1.2.4：原先把“副位没有空缺”读反了（见 test_batch2）
    b = rong(my=[atk(0, 20)], their=[atk(3, 90, crit=16)])
    b.op('shield', 1, 500); b.step(0, 0)
    assert hp(b) == mx(b) and dmg_of(b) > 0 and b.get('shield', 1) == 500 and b.fx(1, A_TAO)


def test_2149_tao_zero_damage_half_hp():
    b = rong(my=[atk(0, 0)]); b.step(0, N); assert hp(b, 1) == 541 - 541 // 2


def test_2149_yue_sub_control_every_300():
    b = rong(False, my=[cs(0, (29, 350))]); b.step(6, N)
    b.step(0, N); assert any(b.status(1, n) for n in '麻痹 害怕 疲惫 睡眠 石化 冰封 焚烬 诅咒 感染'.split())


def test_2149_yu_main_reflect_true():
    b = rong(False, my=[cs(0)], their=[atk(2, 90)]); b.step(6, N); h0, h1 = hp(b), hp(b, 1); b.step(N, 0)
    lost = h0 - hp(b); assert lost > 0 and h1 - hp(b, 1) == lost


def test_2149_yu_sub_appear():
    b = rong(my=[cs(0)]); b.set_status(0, '中毒', 3); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert b.status(0, '中毒') == 0 and b.status(1, '烧伤') == 0 and b.fx(0, 48) and b.fx(0, 4003)


def test_2149_sub_takes_over_on_death():
    b = rong(my=[cs(0)], their=[atk(2, 90)]); b.set_hp(0, 5); b.step(0, 0)
    assert b.get('dead', 0) == 0 and b.get('v', 0, -1, 0) == 1 and hp(b) == mx(b)
    b.set_hp(0, 5); b.step(N, 0); assert b.get('dead', 0) == 1


def test_2582_select_without_pp():
    b = rong(my=[cs(0, (2582,)), cs(1)]); b.set('pp', 0, 0, -1, 0); b.set('pp', 0, 0, -1, 1); b.step(N, N)
    assert 0 in b.legal(0) and 1 not in b.legal(0)


def test_1343_next_damage_to_hp():
    b = duel(my=[cs(0, (1343, 1)), cs(1)], their=[cs(2, (48, 3)), atk(2, 90)]); b.step(N, 0); b.step(0, N)
    b.set_hp(0, 100); b.step(1, 1); assert hp(b) == 100 + formula(b, 90, 1)


def test_2587_no_action():
    b = duel(my=[cs(0, (2587, 1, 2)), cs(1)], their=[atk(2, 90)]); b.set_status(1, '中毒', 5); b.step(0, N)
    assert b.status(1, '中毒') == 0
    b.step(1, 0); assert hp(b) == 541                                            # 第 2 回合仍无法行动（含当回合共 2 回合）
    b.step(1, 0); assert hp(b) < 541


def test_2583_yue_and_yu():
    s = cs(0, (2583,)); b = rong(my=[s], their=[cs(3, (48, 3))]); b.step(0, 0); assert not b.fx(1, 48) and b.fx_turns(0, 478) <= 1
    b = rong(False, my=[s]); b.step(6, N); b.step(0, N); assert '进入疲惫' in b.log
    b = rong(False, my=[s]); b.step(6, N); b.op('count_fx', 1, A_TAO, 1); b.step(0, N); assert '进入瘫痪' in b.log


def test_663_738():
    b = duel(my=[cs(0, (663, 4, 100, 7))], their=[atk(2, 40)]); b.step(0, 0); assert '进入疲惫' in b.log
    b = duel(my=[cs(0, (738, 4, 2)), cs(1)], their=[cs(3, prio=-1), atk(2, 90, (33,))])
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(1, 1); assert hp(b) == 541 and b.stages(0)[0] == 1
    b.step(1, 1); assert hp(b) == 541
    b.step(1, 1); assert hp(b) < 541


def test_663_before_dispel():
    # 对手的攻击技能一出手就触发，早于它自己的“消除回合类效果”（2026-12-28 实战 6 次）
    b = duel(my=[cs(0, (663, 4, 100, 7))], their=[atk(2, 40), atk(3, 40, (976, 1))]); b.step(0, N); b.step(N, 1)
    assert b.log.index('进入疲惫') < b.log.index('回合类效果被消除') and not b.fx(0, 663)


def test_976_seal_survives_target_switch():
    # “使对手下 1 次使用的属性技能失效”画在施加方身上：对手换人后仍有效，施加方换下就没了
    def go(mine):
        b = Battle([spec(0, skills=[cs(0, (976, 1))]), spec(0)], [spec(0, skills=[cs(3, (47, 9))]), spec(0, skills=[cs(3, (47, 9))])])
        b.step(N, 0); b.step(0, N); assert b.fx(1, 4011)
        b.step(mine, 6); b.step(N, 0); return '技能无效' in b.log
    assert go(N) and not go(6)


def test_2580_2586():
    s = cs(0, (2580, 3)); b = Battle([spec(4950, skills=[s])], [spec(0), spec(0)]); b.step(N, N); assert 6 in b.legal(1)
    b.set_status(0, '中毒', 3); b.step(0, N); assert b.status(0, '中毒') == 0 and 6 not in b.legal(1) and b.fx_turns(0, 4002) == 3      # 先手也顺延：当回合已经选完动作（图标 829，实战 9 次）
    b = rong(False, my=[s]); b.step(6, N); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == 0
    b = duel(my=[cs(0, (2586, 2, 100)), atk(1, 90)], their=[cs(3, (3,))]); b.op('turns_fx', 1, 4003, 0)
    b.set_status(1, '山神守护', 5); b.step(0, N); b.step(1, N); assert dmg_of(b) == formula(b, 90)


def test_2588_first_mover_bonus():
    b = duel(my=[atk(0, 40, (2588, 200, 1, 25, 100))]); b.step(0, N)
    assert dmg_of(b) == formula(b, 40) * (100 + 175) // 100                     # 出战 1 次：200-25


def test_1549_1054_2589():
    b = duel(my=[atk(0, 40, (1549, 3), prio=-6), cs(1)], their=[cs(3)]); b.step(0, 0); b.step(0, 0); assert b.get('prio', 0) == -3
    b = duel(my=[cs(0, (1054, 31))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 2 and b.status(1, '臣服') > 0
    s = atk(0, 90, (2589,)); b = rong(my=[s], their=[cs(3)]); b.set_hp(0, 100); b.step(0, 0); assert hp(b) == 100 + dmg_of(b)
    b = rong(False, my=[s], their=[cs(3)]); b.step(6, N); b.step(0, 0); assert hp(b, 1) == mx(b, 1) - mx(b, 1) // 2   # 御位打出 0 伤害，吃讨的 50% 粉伤


def test_2149_yu_reflects_typed():                                      # 御主位的弹伤响应属性直接伤害（opus1253455135549423620）
    b = rong(False, my=[cs(0)], their=[cs(1)]); b.step(6, N); h0, h1 = hp(b), hp(b, 1); b.op('typed', 0, 100, 5)
    lost = h0 - hp(b); assert lost > 0 and h1 - hp(b, 1) == lost
    b = rong(True, my=[cs(0)], their=[cs(1)]); h1 = hp(b, 1); b.op('typed', 0, 100, 5); assert hp(b, 1) == h1      # 钺主位没有


def test_2584_extra_pet_on_kill():                                      # 额外精灵不占栏位、不能上场，只持续提供星皇之赐（cv53160604、cv43726667）
    for n in (1, 6):
        b = Battle([spec(4950, skills=[atk(0, 90, (2584,)), cs(1)])] + [spec(0)] * (n - 1), [spec(0), spec(0, skills=[cs(3)])]); b.set_hp(1, 5); b.step(0, N)
        assert b.get('n', 0) == n and b.fx(0, 4532) and not b.fx(0, 4533)
        b.step(N, 6); b.set_hp(0, 100); b.step(1, 0); assert hp(b) == 100 + mx(b) // 4                                     # 副位没空缺：赐翻倍
        b.step(0, N)
    b = Battle([spec(4950, skills=[atk(0, 90, (2584,)), cs(1)]), spec(3291)], [spec(0), spec(0, skills=[cs(3)])]); b.set_hp(1, 5); b.step(0, N)
    assert b.fx(0, 4532)                                                 # 本来就有星皇：不再加


def test_2584_extra_points_at_turn_end():                                  # 额外星皇每回合末指定在场精灵：对面帝皇铠甲挂的水之掩藏刷回 5（起四十步）
    b = Battle([spec(0, skills=[atk(0, 90, (2584,)), cs(1)])], [spec(0), spec(0, skills=[cs(3)]), spec(4930)]); b.set_hp(1, 5); b.step(0, N)
    b.step(N, 6); b.step(1, 0); b.step(1, 0)
    assert b.fx_turns(0, 4122) == 5


def test_622_with_rong():                                               # 赐、佑只能给帝皇之戎：翻倍、佑的回合数不减；戎下场佑消失
    b = Battle([spec(4950, skills=[cs(1)]), spec(3291), spec(0, skills=[cs(1)])], [spec(0, skills=[cs(3)])]); assert b.fx_turns(0, 4533) == 3
    b.set_hp(0, 100); b.step(0, 0); assert hp(b) == 100 + mx(b) // 4 and b.fx_turns(0, 4533) == 3
    b.step(0, 0); assert b.fx_turns(0, 4533) == 3
    b.step(7, 0); assert not b.fx(0, 4533); b.set_hp(0, 100); b.step(0, 0); assert hp(b) == 100
    b = Battle([spec(0, skills=[cs(1)]), spec(3291), spec(4950, skills=[cs(1)])], [spec(0, skills=[cs(3)])]); assert not b.fx(0, 4533)        # 首发不是戎：没有佑
    b = Battle([spec(4950, skills=[cs(1)]), spec(3291)], [spec(0, skills=[cs(3)])]); b.set('v', 1, 0, 0, 1); b.set_hp(0, 100); b.step(0, 0)
    assert hp(b) == 100 + mx(b) // 8 and b.fx_turns(0, 4533) == 2              # 副位空缺：恢复成普通的赐、佑


def test_2581_swap_and_effectiveness():
    b = rong(my=[cs(0, (2581, 2, 2)), atk(1, 40)], their=[cs(3)]); b.set_hp(0, 300); b.step(0, 0)
    assert b.get('v', 0, -1, 0) == 1 and hp(b) == mx(b) and b.get('v', 0, -1, 4) == 300 and b.fx_cnt(0, 2581) == 2
    b.step(1, 0); assert b.fx_cnt(0, 2581) == 1
    b.step(0, 0); assert b.get('v', 0, -1, 0) == 0 and hp(b) == 300


def test_2585_tao_lianzhu():
    b = duel(my=[cs(0, (2585, 2, 2, 2))]); b.op('count_fx', 1, A_TAO, 1); b.step(0, N); assert b.fx(0, 4105)
    b.step(N, 0); assert hp(b) == 541
    b = duel(my=[cs(0, (2585, 2, 2, 2))]); b.op('count_fx', 1, A_LIANZHU, 1); b.step(0, N)
    assert b.fx_cnt(0, 570) == 2 and b.fx_cnt(0, 1440) == 2


def test_2149_lianzhu_blocks_heal():
    b = rong(my=[cs(0)], their=[cs(3, (43, 2))]); b.op('count_fx', 1, A_LIANZHU, 1); b.set_hp(1, 100); b.step(0, 0); assert hp(b, 1) == 100


# ═════════ 万霆神律·雷伊 ═════════
def lei(my=None, their=None, **kw):
    return duel(4946, my=my, their=their, **kw)


def test_794_block_2_rounds():
    b = duel(my=[cs(0, (794, 2)), cs(1)], their=[atk(2, 90)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == 0
    b.step(1, 0); assert hp(b) == 541


def test_2570_on_invalid():
    b = duel(my=[atk(0, 90, (2570,))], their=[cs(3, (48, 5))]); b.step(N, 0); b.set_hp(0, 10); b.op('count_fx', 0, 4012, 1); b.step(0, N)
    assert hp(b) == mx(b) and not b.fx(1, 48)


def test_2576_cap_pink():
    b = duel(my=[cs(0, (2576, 4, 70))]); b.step(0, N); b.op('fix', 0, 200); assert hp(b) == 541 - 70


def test_1200():
    b = duel(my=[cs(0, (1200, 4, 100, 0))], their=[atk(2, 40)]); b.step(0, 0); assert '进入麻痹' in b.log
    b = duel(my=[cs(0, (1200, 4, 100, 0))], their=[atk(2, 40), cs(3, (48, 9))]); b.step(N, 1); b.op('turns_fx', 1, 48, 9)
    b.step(0, 0); assert not b.fx(1, 48)


def test_1834_cap_and_reflect():
    raw = duel(their=[atk(2, 400)], my=[cs(1)]); raw.step(N, 0); d = 541 - hp(raw); assert d > 300
    b = duel(my=[cs(0, (1834, 1, 300, 70))], their=[atk(2, 400)]); b.step(0, 0)
    assert hp(b) == 541 - 300 and hp(b, 1) == 541 - (d - 300) * 70 // 100 and not b.fx(0, 1834)


def test_2430_no_damage_dispel_para():
    b = duel(my=[atk(0, 0, (2430, 0))], their=[cs(3, (48, 9))]); b.step(N, 0); b.op('turns_fx', 1, 57, 5)
    b.step(0, N); assert not b.fx(1, 57)


def test_2571_declare_then_kill():
    b = duel(4946, my=[atk(0, 0, (2571,)), atk(1, 40)], their=[cs(3)]); b.set('v', 1, 0, -1, 0)
    b.step(0, N); assert b.get('v', 0, -1, 0) == 0 and b.get('w', 0, -1, 1) == 1
    b.step(1, N); assert b.get('dead', 1) == 1


def test_2572_kill_leijie_star():
    b = duel(my=[atk(0, 90, (2572,))], obench=1); b.set_hp(1, 5); b.step(0, N)
    assert b.status(0, '雷解') > 0 and b.fx(0, A_STAR)


def test_2573_power_with_star():
    b = duel(4946, my=[atk(0, 40, (2573,))], their=[cs(3)]); b.set('v', 1, 0, -1, 0); b.step(0, 0)
    b2 = duel(4946, my=[atk(0, 200)], their=[cs(3)]); b2.step(0, 0); assert dmg_of(b) == dmg_of(b2)


def test_1885_drain_or_para():
    b = duel(my=[cs(0, (1885, 3, 100, 19))]); b.set_hp(0, 100); b.step(0, N); assert hp(b, 1) == 541 - 541 // 3 and hp(b) == 100 + 541 // 3
    b = duel(my=[cs(0, (1885, 3, 100, 19))], their=[cs(3, (1818, 4))]); b.step(N, 0); b.step(0, N); assert b.status(1, '瘫痪') > 0


def test_2574_blocks_bench_effects():
    b = duel(my=[cs(0, (2574, 3))]); b.step(0, N); assert b.fx(0, 2574)


def test_2591_not_kill():
    b = duel(my=[atk(0, 40, (2591, 1, 100)), atk(1, 40)], their=[cs(3)]); b.set('pp', 2, 0, -1, 1); b.step(0, N)
    assert b.pp(0)[1] == 3
    assert b.fx(0, 693) and b.get('buff', 0, -1, 693) == 0   # 界面图标是 904“伤害提升”，读 169“额外提升”时不算它
    h = hp(b, 1); b.step(1, N); assert h - hp(b, 1) == formula(b, 40) * 2
    h = hp(b, 1); b.step(1, N); assert h - hp(b, 1) == formula(b, 40)


def test_2017_foe_first_round_no_prio():
    b = duel(my=[atk(0, 90, (2017,)), cs(1)], their=[atk(2, 40, prio=3)], obench=1); b.set_hp(1, 5); b.set('st', 999, 0, -1, SPEED_)
    b.step(0, N); b.step(11, 6); b.step(1, 0); assert b.get('prio', 1) == 0 and b.get('first') == 0


def test_2146_bench_star_on_low_prob_status():
    b = Battle([spec(0), spec(4946)], [spec(0, skills=[cs(0, (663, 4, 100, 7))])])
    b.op('inflict', 0, ST['害怕'], 2); assert not b.fx(0, A_STAR)                 # 100% 不低于体力百分比
    b = Battle([spec(0, skills=[atk(1, 40)]), spec(4946)], [spec(0, skills=[atk(2, 40, (1047, 50, 6, 8))])])
    b.step(N, 0); assert b.fx(0, A_STAR)


def test_2146_no_star_from_own_holy_mark():                                # 圣诰的 70% 疲惫由带着它的一方执行，不算对手执行
    b = Battle([spec(0), spec(4946)], [spec(0, skills=[atk(2, 40)])]); b.op('count_fx', 0, A_HOLY, 1); b.step(N, 0)
    assert '疲惫' in b.log and not b.fx(0, A_STAR), b.log


def test_2146_star_turn_end():
    b = Battle([spec(0), spec(4946)], [spec(0, skills=[atk(2, 40, (1047, 50, 6, 8)), cs(1, (48, 9))])])
    b.step(N, 1); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(N, 0)
    assert not b.fx(1, 48) and b.stages(1)[0] == 0 and b.status(1, '麻痹') > 0


LEI = 38536     # 雷·裂阳圣耀（物理 90）


def test_2146_attack_para_or_drain():
    b = lei(my=[LEI], their=[cs(3)]); b.step(0, 0); assert b.status(1, '麻痹') > 0
    b = lei(my=[LEI], their=[cs(3)]); b.set_hp(0, mx(b) // 2); b.step(0, 0)
    d = b.get('atk_dealt', 0); assert hp(b, 1) == 541 - d - (541 - d) * 70 // 100    # 体力百分比<100：测试模式视为未触发
    b = lei(my=[LEI], their=[cs(3, (1818, 4))]); b.set_hp(0, mx(b) // 2); b.step(N, 0); b.step(0, N)
    d = b.get('atk_dealt', 0); assert hp(b, 1) == 541 - d - (541 - d) * 70 // 100    # 免百分比改为汲取


def test_2146_round_start():
    b = lei(my=[atk(0, 40)], their=[cs(3)]); b.set_stages(1, [1, 0, 0, 0, 1, 0]); b.step(0, 0)
    assert b.get('w', 0, -1, 0) == 2 and '固定伤害 70' in b.log and b.log.count('固定伤害 70') == 2
    b = lei(my=[atk(0, 40)], their=[cs(3)]); b.step(0, 0); assert b.get('prio', 0) == 1
    b = lei(my=[atk(0, 90)], their=[cs(3)]); b.set_status(1, '山神守护', 5); b.step(0, 0)
    d = int(formula(b, 90)); assert dmg_of(b) == d - d * 30 // 100                  # 80% 减伤被限制到 30%


def test_2146_low_hp_recover_once():
    b = lei(my=[cs(0)], their=[cs(3, (48, 9))]); b.op('shield', 1, 100); b.set_hp(0, 50); b.step(N, 0)
    assert hp(b) == mx(b) and not b.fx(1, 48) and b.get('shield', 1) == 0
    assert b.get('v', 0, -1, 2) == 3 and '觉醒' in b.log                          # 4 颗雷辰 → 回合结束后觉醒
    b.set_hp(0, 50); b.step(N, N); assert hp(b) == 50


def test_2146_awake():
    b = lei(my=[atk(0, 40)], their=[cs(3)]); b.set('v', 4, 0, -1, 0); b.set_status(0, '中毒', 5); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N)
    assert b.status(0, '中毒') == 0 and b.stages(0)[0] == 0
    b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    b.set_hp(0, 100); b.step(0, 0); assert hp(b) > 100 and '致命' in b.log
    for _ in range(3): b.step(N, N)
    assert b.get('v', 0, -1, 2) == 0 and b.get('v', 0, -1, 0) == 0


def helm(pet, my, slot, awake):                             # 雷伊打尤纳斯（后排 3 只，盔在；体力调高免得一击打倒）。slot：觉醒剩余回合记在 v 的第几格
    b = duel(pet, 4717, my=my, their=[cs(3)], obench=3)
    for k in range(4): b.set('hpmax', 5000, 1, k); b.set('hp', 5000, 1, k)
    b.set('v', awake, 0, -1, slot); b.step(0, N); return b


def test_2146_1966_awake_forces_through_helm():             # 觉醒“命中效果强制生效”＝强制执行（实战 ：觉醒中的裂阳圣耀打穿尤纳斯的免疫攻击，盔随之失效）
    for pet, slot in ((4946, 2), (4765, 5)):
        for awake in (0, 3):
            b = helm(pet, [38536], slot, awake)             # 变威力的招：重新打出伤害
            assert ('受到攻击伤害' in b.log) == (awake > 0) and b.get('v', 1, -1, 0) == (awake > 0), b.log
        b = helm(pet, [atk(0, 90, (781, 2))], slot, 3)      # 不变威力的招：效果照常，伤害仍归 0，盔还在
        assert '技能无效' not in b.log and '受到攻击伤害' not in b.log and b.get('v', 1, -1, 0) == 0, b.log


# ═════════ 帝皇铠甲 ═════════
def test_2530_879_453():
    b = duel(my=[cs(0, (2530, 100, 11))]); b.step(0, N); assert b.status(1, '衰弱') > 0
    b = duel(my=[cs(0, (2530, 100, 11))], their=[cs(3, (48, 9))]); b.step(N, 0); b.set_status(0, '中毒', 5); b.step(0, N); assert b.status(0, '中毒') == 0
    b = duel(my=[cs(0, (879,))], their=[cs(3, (48, 9))]); b.step(N, 0); b.set_hp(0, 10); b.step(0, N); assert hp(b) == mx(b)
    b = duel(my=[cs(0, (453, 31))]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '臣服') > 0


def test_1818_reflect_pink():
    b = duel(my=[cs(0, (1818, 4))]); b.step(0, N); b.op('fix', 0, 100); assert hp(b) == 541 and hp(b, 1) == 441


def test_2529_submit_cannot_act():
    b = duel(my=[cs(0, (2529, 4, 31))], their=[atk(2, 90)]); b.set_status(1, '臣服', 3); b.step(0, 0); assert '无法行动' in b.log


def test_1803():
    b = duel(my=[atk(0, 90, (1803,))]); b.set_hp(0, 100); b.op('count_fx', 0, 4012, 1); b.step(0, N)
    assert hp(b) == 100 + mx(b) // 3 * 2 and b.fx_turns(0, 4001) == 1
    b = duel(my=[atk(0, 90, (1803,))]); b.set_hp(0, 300); b.op('count_fx', 0, 4012, 1); b.step(0, N)
    assert hp(b) == 300 + mx(b) // 3 and b.fx_turns(0, 4001) == 2


def test_2162_next_foe_submit():
    b = duel(my=[cs(0, (2162, 31)), atk(1, 90)], obench=1); b.step(0, N); b.set_hp(1, 5); b.step(1, N); b.step(11, 6)
    assert b.status(1, '臣服') > 0


def test_2316_immune_when_down():
    b = duel(my=[cs(0, (2316, 3))], their=[atk(2, 90)]); b.set_stages(1, [0, -1, 0, 0, 0, 0]); b.step(0, 0); assert hp(b) == 541
    b = duel(my=[cs(0, (2316, 3))], their=[atk(2, 90)]); b.step(0, 0); assert hp(b) < 541


def test_2171():
    b = duel(my=[cs(0, (2171, 60))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, N); assert hp(b, 1) == 421 and hp(b) == 220
    b = duel(my=[cs(0, (2171, 60))]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert hp(b, 1) == 421


def test_2532_no_bench_damage():
    b = duel(4930, my=[cs(0, (2532, 100, 100, 50))], bench=1); b.step(0, N); assert hp(b, 1) == 541


def test_2532_bench_damage_drain():
    b = duel(4930, my=[cs(0, (2532, 100, 100, 50))], bench=2); b.step(N, N)
    b.op('bench_hurt', 0, 1, 300); b.op('bench_hurt', 0, 2, 50); h = hp(b, 1); b.step(0, N)          # 场下共受 350 → 3 次
    assert h - hp(b, 1) == 270 and b.hp(0, 1) == 241 + 270 and b.hp(0, 2) == 541            # 上限为对手最大体力 50%=270


def test_2531_2527_marks():
    b = duel(my=[atk(0, 40, (2531, 25))], their=[cs(3)]); b.op('count_fx', 0, A_JIN, 1); b.op('count_fx', 1, A_MU, 1); b.step(0, 0)
    assert dmg_of(b) == formula(b, 40) * 150 // 100
    b = duel(my=[cs(0, (2527, 5, 1))]); b.op('turns_fx', 0, A_JIN, 5); b.op('turns_fx', 1, A_MU, 5); b.step(0, N)
    b.op('fix', 0, 100); assert hp(b) == 541


def test_2040_switch_submit():
    b = duel(my=[cs(0, (2040, 3, 100, 31)), cs(1)], obench=1); b.step(0, N); b.step(1, 6); assert b.status(1, '臣服') > 0


def test_2528_regen_and_pink():
    b = duel(my=[atk(0, 90, (2528, 1, 100)), atk(1, 0)], obench=1); b.set_hp(1, 5); b.set_hp(0, 241); b.step(0, N); b.step(11, 6)
    b.step(1, N); assert hp(b) == mx(b) and hp(b, 1) == 541 - 300


def test_2125_appear():
    b = duel(4930, my=[cs(0)], their=[cs(3, (48, 9))])
    b = Battle([spec(0, skills=[cs(0)]), spec(4930, skills=[cs(0)])], [spec(0, skills=[cs(1, (48, 9)), cs(2, (1222, 5))])])
    b.step(N, 1); b.step(N, 0); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(6, N); b.step(N, N)      # 已有 1 种：新增 3 种，三项都触发
    assert b.fx(0, A_JIN) and b.fx(0, A_HUO) and b.fx(1, A_MU) and b.fx(1, A_SHUI)
    assert not b.fx(1, 48) and b.stages(1)[0] == 0
    assert any(b.status(1, n) for n in '麻痹 感染 冰封 焚烬 石化'.split())


def test_2125_appear_fail_heal():
    for had, n in ((0, 0), (1, 3), (2, 2)):                                                  # 挂印记之前场上没有五行印记就不触发（opus1233670523376893959）
        b = Battle([spec(0, skills=[cs(3)]), spec(4930, skills=[cs(0)])], [spec(0, skills=[cs(1, (1222, 5)), atk(2, 40, (1047, 50, 6, 8))])]); b.set_hp(0, 100, 1)
        for i in range(had): b.step(N, i)                                                    # 清 PP → 金；50% 异常 → 木
        b.step(6, N); b.step(N, N); assert hp(b) == 100 + 100 * n, (had, hp(b))


def test_2125_appear_status_per_new_kind():                                              # 2026-12-28 全部录像 14 次登场：附加的异常种数＝新增印记种数，互不重复，和消没消掉无关
    L = '麻痹 感染 冰封 焚烬 石化'.split()
    def go(had, imm=False, left=5):
        b = Battle([spec(0, skills=[cs(3)]), spec(4930, skills=[cs(0)])], [spec(0, skills=[atk(1, 40), cs(2)])])
        for e in (A_SHUI, A_MU)[:had]: b.op('turns_fx', 1, e, left)
        if imm: b.op('count_fx', 1, 1440, 9)                                                   # 下 9 次免疫异常：次数类，消回合清不掉
        b.step(6, 1); return b
    for had, n in ((0, 0), (1, 3), (2, 2)): b = go(had); assert sum(b.status(1, x) > 0 for x in L) == n, (had, n)
    b = go(1, True); assert not any(b.status(1, x) for x in L)
    h = [hp(b)]; b.step(N, 0); h.append(hp(b)); b.step(N, 0); h.append(hp(b)); b.step(N, 0); h.append(hp(b)); assert h[0] == h[1] == h[2] > h[3]      # 3 种都没附上：3 回合技能无效
    assert not any(go(1, left=1).status(1, x) for x in L)                                     # 只剩 1 回合的印记不算


def test_2527_side_wide():                                                                    # “己方 n 回合内免疫固定、百分比”：换人接着算，消回合清不掉
    b = Battle([spec(0, skills=[cs(0, (2527, 5, 2)), cs(3)]), spec(0, skills=[cs(3)])], [spec(0, skills=[cs(1, (879,)), cs(2)])])
    b.op('turns_fx', 0, A_JIN, 9); b.op('turns_fx', 1, A_MU, 9); b.step(0, N); b.op('turns_fx', 0, 191, 3); b.step(1, 0); assert not b.fx(0, 191); h = hp(b); b.op('fix', 0, 100); assert hp(b) == h
    b.step(6, N); h = hp(b); b.op('fix', 0, 100); assert hp(b) == h


def test_2125_triggers():
    b = Battle([spec(0), spec(4930)], [spec(0, skills=[cs(0, (1114, 1))])])
    b.op('turns_fx', 0, 57, 3); b.set('pp', 1, 0, -1, 0)
    b = Battle([spec(0, skills=[cs(2)]), spec(4930)], [spec(0, skills=[cs(0, (1222, 5))])]); b.step(N, 0)
    assert b.fx(0, A_JIN) and b.pp(0)[0] == 5
    b = Battle([spec(0, skills=[cs(2)]), spec(4930)], [spec(0, skills=[atk(2, 40, (1047, 50, 6, 8))])])
    b.step(N, 0); assert b.fx(1, A_MU) and b.status(0, '害怕') == 0
    b = Battle([spec(0, skills=[atk(0, 40)]), spec(4930)], [spec(0, skills=[cs(1, (794, 2))])])
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, 0); b.step(0, N); assert b.fx(0, A_HUO)


def test_mark_effects():
    b = duel(); b.op('turns_fx', 1, A_MU, 5); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') > 0      # 100% 不受影响
    b = duel(my=[cs(0, (1047, 50, 6, 8))]); b.op('turns_fx', 0, A_MU, 5); b.step(0, N); assert b.status(1, '害怕') == 0
    b = duel(my=[atk(0, 90)], their=[cs(3)]); b.set_status(1, '山神守护', 5); b.op('turns_fx', 0, A_HUO, 5); b.step(0, 0)
    assert dmg_of(b) == formula(b, 90) - formula(b, 90) * 50 // 100
    b = Battle([spec(0, status_res={'害怕': 55, '睡眠': 18})], [spec(0)]); b.op('turns_fx', 0, A_HUO, 5); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0


# ═════════ 英卡洛斯 ═════════
def test_970():
    b = duel(my=[cs(0, (970, 1)), cs(1)], their=[cs(2)]); b.set_stages(1, [2, 0, 0, 0, 1, 0]); b.step(0, N)
    assert b.stages(1) == [-4, 0, 0, 0, -2, 0]; b.step(1, 0); assert b.get('prio', 0) == 1
    b = duel(my=[cs(0, (970, 1))]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('turns_fx', 1, 47, 5); b.step(0, N); assert b.stages(1)[0] == 0


def test_101():
    b = duel(my=[atk(0, 90, (101, 100))], their=[cs(3)]); b.set_hp(0, 100); b.step(0, 0); assert hp(b) == 100 + dmg_of(b)


def test_922():
    b = duel(my=[cs(0, (922, 4)), cs(1)]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 0 and b.stages(1)[0] == -2
    for _ in range(3): b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(1, N); assert b.stages(0)[1] == 0
    b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(1, N); assert b.stages(0)[1] == -1


def test_1013_1336_1751_2353():
    b = duel(my=[cs(0, (1013, 1, 50))]); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.step(0, N); assert b.get('shield', 0) == 100
    b = duel(my=[cs(0, (1336, 3, 25))]); b.step(0, N); assert hp(b, 1) == 541 - (mx(b) + stat(b, 0, ATK_)) * 25 // 100
    b = duel(my=[cs(0, (1751, 400, 400, 100, 16))], their=[atk(2, 400)]); b.step(0, N); assert b.get('shield', 0) == 400
    b.step(N, 0); assert hp(b, 1) <= 141 and '流血' in b.log
    b = duel(my=[cs(0, (2353, 30))]); b.op('shield', 0, 200); b.step(0, N); assert b.get('shield', 0) == 0 and hp(b, 1) == 341
    b = duel(my=[cs(0, (2353, 30))]); b.step(0, N); v = mx(b) * 30 // 100; assert hp(b) == mx(b) - v and hp(b, 1) == 541 - v
    b = duel(my=[cs(0, (2353, 30))]); b.set_hp(0, 50); b.step(0, N); assert hp(b) == 1 and hp(b, 1) == 541 - 49


def test_2350():
    b = duel(my=[atk(0, 20, (2350, 60))], their=[cs(3)]); b.set_hp(0, 241); b.step(0, 0)
    assert dmg_of(b) == 300 * 60 // 100 * 2 and hp(b) == mx(b)
    b = duel(my=[atk(0, 20, (2350, 60))], their=[cs(3)]); b.set_hp(0, 241); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert dmg_of(b) == 180 and hp(b) == 241


def test_879_form():
    b = duel(3586, my=[cs(0)], their=[atk(2, 90)]); assert b.get('r_fix', 0) == 15 and b.get('r_pct', 0) == 15
    b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0


def test_879_eff_cap():
    raw = duel(3586, my=[cs(0)], their=[atk(2, 90)]); raw.step(N, 0); low = mx(raw) - hp(raw)
    assert low > 0


def test_879_hit_small_and_big():
    b = duel(3586, my=[cs(0)], their=[atk(2, 40)]); b.step(N, 0); assert sorted(b.stages(0)).count(1) == 3 and sum(b.stages(0)) == 3
    assert sum(b.pp(1)[k] == 0 for k in range(1)) == 1
    b = duel(3586, my=[cs(0)], their=[atk(2, 400), atk(3, 400)]); b.step(N, 0); d1 = mx(b) - hp(b); assert d1 > 280 and sum(b.stages(1)) == -3
    h = hp(b); b.set_hp(0, mx(b)); b.step(N, 1); assert mx(b) - hp(b) < d1 * 6 // 10 + 40


def test_879_blessing_once():
    b = duel(3586, my=[cs(0)], their=[atk(2, 90), cs(3, (48, 9))]); b.step(N, 1); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.set_hp(0, 10); b.step(N, 0)
    assert b.get('dead', 0) == 0 and hp(b) == mx(b) // 2 and hp(b, 1) == 541 - mx(b) // 2 and b.stages(1)[0] == 0 and not b.fx(1, 48)
    b.set_hp(0, 10); b.step(N, 0); assert b.get('dead', 0) == 1


# ═════════ 圣谕邪魇 ═════════
def xie(my, their=None, **kw):
    return duel(4554, my=my, their=their, **kw)


def test_1764_form_immunity():
    b = xie([cs(0)]); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    h = hp(b); b.op('fix', 0, 50); assert hp(b) == h
    b.op('pct', 0, 50); assert hp(b) == h - 50
    b = xie([cs(0, (2064,))]); b.step(0, N); assert b.get('v', 0, -1, 0) == 1
    b.op('drop', 0, 0, 2); assert b.stages(0)[0] == 0
    h = hp(b); b.op('pct', 0, 50); assert hp(b) == h; b.op('fix', 0, 50); assert hp(b) == h - 50
    b = xie([cs(0, (2064,)), cs(1, (2063,))]); b.step(0, N); b.step(1, N); assert b.get('v', 0, -1, 0) == 0


def test_1764_appear_boost_and_layer():
    b = xie([atk(0, 40), cs(1)], their=[cs(3)]); b.set('st', 3000, 1, -1, DEF_); b.step(0, 0); assert b.get('prio', 0) == 1 and b.fx_cnt(1, A_HOLY) == 1 and '进入疲惫' not in b.log
    b.step(0, 0); assert b.get('prio', 0) == 0 and b.fx_cnt(1, A_HOLY) >= 1


def test_1764_no_choice_immunity():
    b = xie([cs(0), cs(1, (48, 9))], their=[cs(3, (180,))]); b.step(1, N); b.op('boost', 0, 0, 2)
    b.step(0, 0); assert not b.fx(0, 48)                                        # 对手选了技能：可消
    b = Battle([spec(4554, skills=[cs(0, (48, 9))])], [spec(0), spec(5000)]); b.step(0, N); b.step(N, 6)   # 对手换人（未选技能）
    assert b.fx(0, 48) and b.fx_cnt(1, A_EVIL) == 1
    b = xie([cs(1, (48, 9))]); b.step(0, N); b.op('turns_fx', 0, 57, 5); b.step(N, N); assert b.fx(0, 57)


def test_1764_dispel_denied_when_foe_not_choosing():
    b = xie([cs(0, (48, 9))], their=[atk(2, 40, (180,))]); b.step(0, N); b.step(N, 0); assert not b.fx(0, 48)   # 对手选了技能：可消


def test_holy_evil_effects():
    b = duel(my=[atk(0, 40)], their=[cs(3)]); b.op('count_fx', 1, A_HOLY, 1); b.step(0, 0)
    assert '疲惫 未触发' in b.log and not b.fx(1, A_HOLY)       # 伤害高于威力减 1 层
    b = duel(my=[atk(0, 40)], their=[cs(3)]); b.op('count_fx', 1, A_EVIL, 2); b.set_hp(0, 100); b.step(0, 0)
    d = formula(b, 40); assert hp(b, 1) == 541 - d - d * 70 // 100 * 2 and hp(b) == 100 + d * 70 // 100 * 2


def test_2062():
    b = duel(my=[cs(0, (2062,))], their=[cs(3, (48, 9))]); b.step(N, 0); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert not b.fx(1, 48) and b.stages(1)[0] == -1 and hp(b, 1) == 541 - 238


def test_2068():
    b = duel(my=[cs(0, (2068, 100, 6))]); b.step(0, N); assert b.status(1, '害怕') > 0
    b = duel(my=[cs(0, (2068, 100, 6))], their=[cs(3, (48, 9))]); b.step(N, 0); b.step(0, N); assert not b.fx(1, 48) and '回合类效果被消除' in b.log


def test_2067():
    b = duel(my=[cs(0, (2067, 3, 100, 40, 1)), cs(1)], their=[atk(2, 90, must=False)]); b.set_hp(0, 100); b.set('pp', 0, 0, -1, 1); b.step(0, 0)
    assert hp(b) == 100
    b.step(N, 0); b.step(N, 0); assert hp(b) == mx(b) and b.pp(0)[1] == 20


def test_1378():
    b = duel(my=[cs(0, (1378, 1, 50, 3, 1, 0, 0, 0, 1, 1))]); b.step(0, N)
    assert b.stages(0) == [2, 1, 1, 1, 2, 2]                                     # 全+1 后当回合即触发一次 攻速命中+1


def test_2077_2078():
    b = duel(my=[cs(0, (2077, 5, 280, 2, 180))]); b.step(0, N); assert hp(b, 1) == 541 - 280
    b = duel(my=[cs(0, (2077, 5, 280, 2, 180))]); b.set_hp(1, 541); b.op('cover', 1, 200); b.step(0, N); assert hp(b, 1) == 541 - 80 - 180
    b = xie([cs(0, (2077, 5, 280, 2, 180))]); b.op('cover', 1, 200); b.step(0, N); assert b.fx_cnt(1, A_HOLY) == 1
    b = xie([cs(0, (2078, 280))]); b.op('cover', 1, 200); b.step(0, N); assert b.fx_cnt(1, A_EVIL) == 1
    b = xie([cs(0, (2078, 280))]); b.step(0, N); assert hp(b, 1) == 261 and not b.fx(1, A_EVIL)


def test_2065():
    b = xie([cs(0, (2065,))]); b.step(0, N); assert b.pp(1).count(0) == 2
    b = xie([cs(0, (2064,)), cs(1, (2065,))], their=[cs(3, (48, 9))]); b.step(0, N); b.step(1, N); b.step(N, 0); assert '技能无效' in b.log


def test_857_1725_2066():
    b = duel(my=[cs(0, (857, 50, 1, 100, 1))]); b.step(0, N); assert b.stages(1) == [-1] * 6
    b = duel(my=[cs(0, (857, 50, 1, 100, 1), prio=-6)], their=[cs(3)]); b.step(0, 0); assert b.stages(1) == [0] * 6
    b = xie([cs(0, (1725, 100, 50)), cs(1)], their=[atk(2, 40)]); b.step(1, 0); d = mx(b, 0) - hp(b); b.step(0, N); assert hp(b, 1) == 541 - d
    b = duel(my=[cs(0, (2066, 3))]); b.op('count_fx', 1, A_HOLY, 2); b.op('count_fx', 1, A_EVIL, 3); b.step(0, N)
    assert hp(b, 1) == 541 - 476 and not b.fx(1, A_HOLY) and b.fx_cnt(1, A_EVIL) == 1


# ═════════ 圣光灵神 ═════════
def test_1124():
    b = duel(my=[cs(0, (1124, 2, 100)), atk(1, 40)], their=[cs(3, (48, 9))]); b.step(N, 0); b.step(0, N)
    b.step(1, N); assert dmg_of(b) == formula(b, 40) * 2


def test_470_1125():
    b = duel(my=[cs(0, (470, 3, 70, 7)), atk(1, 40)]); b.step(0, N); assert b.fx_turns(0, 470) == 3
    b = duel(my=[cs(0, (470, 3, 100, 7)), atk(1, 40)]); b.step(0, N); b.step(1, N); assert b.status(1, '疲惫') > 0
    b = duel(my=[cs(0, (1125, 3, 2))], their=[atk(2, 90, must=False)]); b.step(0, 0); assert hp(b) == 541
    b = duel(my=[cs(0, (1125, 3, 2))], their=[atk(2, 90), cs(3, (48, 9))]); b.step(0, 0); assert hp(b) < 541
    b.step(N, 1); assert not b.fx(1, 48)


def test_1126_523():
    b = duel(my=[cs(0, (1126, 2, 1))]); b.step(0, N); assert b.pp(1).count(0) == 2
    b = duel(my=[cs(0, (1126, 2, 1), prio=-6)]); b.step(0, 0); assert b.pp(1).count(0) == 3
    b = duel(my=[atk(0, 40, (523, 1, 0, 0, 0, 0, 0))]); b.step(0, N); assert b.stages(0)[0] == 1 and dmg_of(b) == formula_nostage(b)


def formula_nostage(b): return formula(b, 40)


def test_638_half_damage_pink():
    b = duel(3311, my=[atk(0, 40), cs(1)], their=[atk(2, 90)]); b.step(1, 0); d = mx(b) - hp(b); h = hp(b, 1)
    b.step(0, N); assert h - hp(b, 1) == formula(b, 40) + d // 2
    assert '固定伤害 %d' % (d // 2) in b.log


def test_638_revive():
    b = duel(3311, my=[atk(0, 40)], their=[atk(2, 90), cs(3, (48, 9))]); b.step(N, 1); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 5); b.step(N, 0)
    assert b.get('dead', 0) == 0 and hp(b) == mx(b) and b.stages(1)[0] == 0 and not b.fx(1, 48)
    b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    h = hp(b, 1); b.step(0, N); assert h - hp(b, 1) >= formula(b, 80) * 1 - 2       # 威力翻倍
    b.set_hp(0, 5); b.step(N, 0); assert b.get('dead', 0) == 1


# ═════════ 无极圣武 ═════════
def wu(my=None, their=None, team=1, **kw):
    return Battle([spec(4800, skills=my)] + [spec(0)] * team, [spec(0, skills=their)] + [spec(0)] * kw.pop('ob', 0), **kw)


def test_2009_glory_and_stats():
    b = wu(team=5); assert b.get('v', 0, -1, 0) == 5
    p = PETS[4800]['panel']; add = abs(p[1] - p[3]) * 75 // 100
    assert stat(b, 0, DEF_) == p[2] + add and stat(b, 0, SPEED_) == p[5] + add
    b = Battle([spec(4800), spec(0, trait='带电'), spec(0)], [spec(0)]); assert b.get('v', 0, -1, 0) == 0


def test_2009_appear_dili_jie_wuzhu():
    b = wu(team=3); assert b.fx(0, A_JIE) and b.fx(1, A_JIE) and b.status(0, '砥砺') == 1 and b.status(1, '砥砺') == 1
    b.step(N, N); assert b.fx(1, A_WUZHU) and b.fx_turns(1, A_WUZHU) == 2


def test_2009_dili_fail_qie():
    b = Battle([spec(4800), spec(0)], [spec(0, skills=[cs(1, (2148, 1))]), spec(0)])     # 对手挂“免疫下 1 次异常”后换人
    b.step(N, 0); b.step(N, 6); assert b.fx(1, A_QIE) and not b.fx(1, A_JIE) and b.status(1, '砥砺') == 0


def test_2009_qie_reduces():
    b = duel(my=[atk(0, 90)], their=[cs(3)]); b.op('turns_fx', 0, A_QIE, 3); b.step(0, 0); d = formula(b, 90); assert dmg_of(b) == d - d * 60 // 100
    b = duel(my=[cs(0, (29, 100))]); b.op('turns_fx', 0, A_QIE, 3); b.step(0, N); assert hp(b, 1) == 501


def test_jie_blocks_and_restores_pp():
    b = duel(my=[cs(0, (1047, 50, 6, 8))]); b.op('turns_fx', 0, A_JIE, 3); b.set('pp', 0, 1, -1, 0); b.step(0, N)
    assert b.status(1, '害怕') == 0 and b.pp(1)[0] == 5


def test_2009_ignore_up_shield_and_wuzhu():
    b = wu(my=[atk(0, 40), cs(1)], their=[cs(3), atk(3, 90)], team=5); b.set('hpmax', 9000, 1); b.set_hp(1, 9000); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.op('shield', 1, 500)
    b.step(1, 0)
    d0 = b.fx_turns(1, A_WUZHU)
    b.step(0, 0); assert b.get('shield', 1) == 500 and d0 > 0 and not b.fx(1, A_WUZHU)     # 触发后消除武诛
    b.step(0, 0); assert b.fx_turns(1, A_WUZHU) >= 1                                        # 无武诛则使用后附加


def test_2009_wuzhu_bonus():
    b = wu(my=[atk(0, 40)], their=[cs(3)], team=0); b.op('turns_fx', 1, A_WUZHU, 3); b.step(0, 0)
    d = formula(b, 40) * 150 // 100                                                          # 先结算武诛受伤 +50%
    assert dmg_of(b) == d * 160 // 100                                                       # 武诛：对手体力>1/2 受伤+50%
    b = wu(my=[atk(0, 40)], their=[cs(3)], team=0); b.op('turns_fx', 1, A_WUZHU, 2); b.op('shield', 1, 300); b.step(0, 0)
    d = formula(b, 40) * 150 // 100 * 130 // 100 * 140 // 100;   # 武诛额外 50%、护盾额外 30% 乘算，每回合武诛 20% 为通用增伤
    assert dmg_of(b) == d and b.get('shield', 1) == 300


def test_2009_wuzhu_see_up_as_down_and_qie():
    b = wu(my=[atk(0, 40)], their=[cs(3)], team=0); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.set_stages(0, [0, -2, 0, 0, 0, 0])
    b.op('turns_fx', 1, A_WUZHU, 1); b.step(0, 0)
    d = int(42 * 40 * stat(b, 0, ATK_) / (stat(b, 1, DEF_) * 2 // 6) / 50 + 2); assert dmg_of(b) == min(541, d * 150 // 100 * 120 // 100)
    b = wu(my=[atk(0, 20)], their=[cs(3, (570, 3))], team=0); b.step(N, 0); b.op('turns_fx', 1, A_WUZHU, 2); b.step(0, N); assert b.fx(1, A_QIE)


def test_wuzhu_prio():
    b = duel(op=4800, my=[cs(0)], their=[cs(3)]); b.op('turns_fx', 0, A_WUZHU, 3); b.step(0, 0); assert b.get('prio', 0) == -2


def test_2345_2346_2347():
    sk = [atk(0, 40, (2345,)), cs(1, (2346,)), cs(2, (2347,))]
    b = wu(my=sk, their=[cs(3)], team=3); assert b.get('v', 0, -1, 0) == 3
    for k in range(3): b.set('pp', 0, 0, -1, k)
    b.step(N, N); assert {0, 1, 2} <= set(b.legal(0))
    b.step(0, 0); assert b.get('prio', 0) == 1
    b.set_status(0, '中毒', 5); b.step(1, 0); assert b.status(0, '中毒') == 0
    b.op('turns_fx', 0, 57, 5); b.step(2, 0); assert not b.fx(0, 57)


def test_2195_2342():
    b = duel(my=[cs(0, (2195, 2, 2)), cs(1)], their=[cs(3, (48, 9))]); b.step(N, 0); b.step(0, N); b.step(1, 0); assert b.get('prio', 1) == -2
    b = duel(my=[cs(0, (2342, 1, 40))]); b.set_stages(1, [2, 1, 0, 0, 0, 0]); b.step(0, N); assert hp(b, 1) == 541 - 120


def test_972_2348_2274():
    b = duel(my=[cs(0, (972, 1))], their=[atk(2, 90)]); b.set_hp(0, 100); b.step(0, 0); assert hp(b) == 100
    b = duel(my=[cs(0, (2348,))]); b.set_hp(1, 100); b.step(0, N); assert b.fx_turns(1, A_QIE) == 2
    b = duel(my=[cs(0, (2274, 40)), cs(1)]); b.set('pp', 17, 0, -1, 1); b.step(0, N); assert hp(b, 1) == 541 - 3 * 40 and b.pp(0)[1] == 20


def test_2344_hall():
    b = Battle([spec(0, skills=[atk(0, 0, (2344,))]), spec(3311, res=(0, 0, 0, 16, 16, 3))], [spec(0)])
    b.step(0, N); assert b.get('dead', 0) == 1 and b.get('st', 0, 1, ATK_) == PETS[3311]['panel'][1] + 65
    assert b.get('r_ctl', 0, 1) == 100 and b.get('r_weak', 0, 1) == 100 and b.get('r_all', 0, 1) == 0
    b.step(6, N); assert b.get('gone', 0, 0) == 1


def test_2148_1955():
    b = Battle([spec(0, skills=[cs(0, (2148, 3), (1955, 650))]), spec(0)], [spec(0)]); b.set_hp(0, 10, 1); b.step(0, N)
    assert b.hp(0, 1) == b.get('hpmax', 0, 1) and b.fx_cnt(0, 2148) == 3
    b.step(6, N); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0 and b.fx_cnt(0, 2148) == 2


def test_1395_2343_1709_2252():
    b = duel(my=[atk(0, 40, (1395,))], their=[cs(3)]); b.step(0, 0); assert '致命一击' in b.log
    b = duel(my=[cs(0, (2343,)), cs(1)], their=[atk(2, 40)]); b.op('turns_fx', 1, A_QIE, 2); b.step(0, N); b.step(1, 0); assert hp(b) == 541
    b = duel(my=[atk(0, 0, (1709, 3))]); b.set_hp(0, 100); b.step(0, N); assert hp(b, 1) == 541 - 180 and hp(b) == 280
    b = duel(my=[atk(0, 40, (2252, 2))], obench=1); b.set_hp(1, 5); b.step(0, N); assert b.fx_cnt(0, 1440) == 2


# ═════════ 咤克斯 ═════════
def zha(my=None, their=None, **kw):
    return duel(4762, my=my, their=their, **kw)


def test_1973_start_layers():
    b = Battle([spec(4762)], [spec(0, trait='瞬杀'), spec(0, trait='瞬杀'), spec(0, trait='带电')]); assert b.get('v', 0, -1, 0) == 2


def test_1973_kill_immunity_to_layer():
    b = zha(my=[cs(0)], their=[cs(3, (584, 3, 100)), atk(2, 40)]); b.step(N, 0); b.set_hp(0, 500); b.step(N, 1)
    assert b.get('dead', 0) == 0 and b.get('v', 0, -1, 0) == 1
    b = Battle([spec(0, skills=[cs(0)]), spec(4762)], [spec(0, skills=[cs(1, (584, 3, 100)), atk(2, 40)])]); b.step(N, 0); b.step(N, 1)
    assert b.get('dead', 0) == 0 and b.get('v', 0, 1, 0) == 1


def test_1973_full_hp_dispel_and_wounded_shield():
    b = zha(my=[cs(0)], their=[cs(3, (48, 9))]); b.step(N, 0); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(N, 0)
    assert b.stages(1)[0] == 0
    b = zha(my=[cs(0)], their=[cs(3)]); m = mx(b); b.set_hp(0, m - 200); b.step(N, 0)
    assert b.get('shield', 0) == 100 and b.get('cover', 0) == 100 and hp(b) == m


def test_1973_kill_and_defeat():
    b = zha(my=[atk(0, 90)], obench=1); a0 = stat(b, 0, ATK_); m = mx(b); b.set_hp(1, 5); b.step(0, N)
    assert stat(b, 0, ATK_) == a0 + 35 and mx(b) == m + 35 and b.get('v', 0, -1, 0) == 2
    b = zha(my=[cs(0)], their=[atk(2, 900)], bench=1); b.set_hp(0, 5); b.step(N, 0); assert mx(b, 1) == 541 - 541 * 35 // 100


def test_1973_layers_modify_damage():
    b = zha(my=[atk(0, 40)], their=[cs(3)]); b.set('v', 4, 0, -1, 0); b.step(0, N); d = dmg_of(b)
    c = zha(my=[atk(0, 40)], their=[cs(3)]); c.step(0, N); assert d == dmg_of(c) * 120 // 100
    b = zha(my=[cs(0)], their=[atk(2, 90)]); b.set('v', 4, 0, -1, 0); b.step(N, 0); d = mx(b) - hp(b)
    c = zha(my=[cs(0)], their=[atk(2, 90)]); c.step(N, 0); r = mx(c) - hp(c); assert d == r - r * 20 // 100
    b = zha(my=[cs(0)]); b.set('v', 10, 0, -1, 0); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0


def test_803():
    b = duel(my=[cs(0, (803, 100, 23, 2, 3, 200))]); b.step(0, N); assert b.status(1, '诅咒') > 0
    b = duel(my=[cs(0, (803, 100, 23, 2, 3, 200))], their=[atk(2, 250)]); b.op('turns_fx', 1, 48, 5); b.set_hp(0, 241); b.step(0, 0)
    assert hp(b) == 241 + mx(b) // 2 - 200


def test_584_911():
    b = duel(my=[cs(0, (584, 3, 100)), atk(1, 40)]); b.step(0, N); b.step(1, N); assert b.get('dead', 1) == 1
    b = duel(my=[cs(0, (911, 1))]); b.step(0, N); assert b.stages(0) == [1] * 6; b.step(0, N); assert b.stages(0) == [3] * 6


def test_2296_2105():
    b = Battle([spec(0, skills=[cs(0, (2296,))], stats=[800, 300, 200, 300, 200, 300])], [spec(0), spec(0, stats=[400, 100, 100, 100, 100, 30])])
    b.step(0, N); assert b.get('hpmax', 1, 1) == 800 and b.hp(1, 1) == 800 and b.get('st', 1, 1, ATK_) == 50 and b.get('st', 1, 1, SPEED_) == 1
    b = duel(my=[atk(0, 0, (2105,)), atk(1, 90)], obench=2); b.set_hp(1, 5); b.step(1, N); b.step(11, 6); b.step(0, N); assert b.get('gone', 1, 0) == 1


def test_2295():
    b = zha(my=[cs(0, (2295,))], obench=1); b.set_hp(1, 100); b.set('v', 1, 0, -1, 0); b.step(0, N)
    assert b.get('v', 0, -1, 0) >= 6 and b.get('dead', 1) == 1 and b.get('sk', 0, -1, 0) == 0
    b = zha(my=[cs(0, (2295,))]); b.set('pp', 3, 0, -1, 0); b.set_hp(1, 100); b.step(0, N)
    assert hp(b, 1) == 541 and b.get('v', 0, -1, 0) == 3


def test_2295_floor_when_kill_immune():
    b = Battle([spec(4762, skills=[atk(0, 0, (2295,), cat='特殊')])], [spec(4762, skills=[cs(1)]), spec(0)]); b.set('v', 3, 0, -1, 0); b.step(0, N)
    assert b.get('dead', 1) == 1                                                  # 秒杀被免疫，保底伤害仍生效


def test_698():
    b = duel(my=[atk(0, 90, (698, 100, 23))], obench=1); b.set_hp(1, 5); b.step(0, N); b.step(11, 6); assert b.status(1, '诅咒') > 0


# ═════════ 天启星魂 ═════════
def star(my=None, their=None, **kw):
    return duel(4677, my=my, their=their, **kw)


def test_1879_atk_sum_prio_drain():
    b = star(my=[atk(0, 40), atk(1, 40, cat='特殊')], their=[cs(3)])
    b.step(0, 0); a = stat(b, 0, ATK_) + stat(b, 0, SPA_); d = int(42 * 40 * a / stat(b, 1, DEF_) / 50 + 2)
    d = d * 130 // 100                                                            # 星赐 +30%
    drain = (stat(b, 1, DEF_) + stat(b, 1, SPD_)) * 30 // 100
    assert hp(b, 1) == max(0, 541 - d - drain)
    b = star(my=[atk(1, 40, cat='特殊')], their=[cs(3)]); b.step(0, 0); assert b.get('prio', 0) == 1


def test_1879_star_start_and_immunity():
    b = star(my=[cs(0)]); b.step(N, N); assert b.status(0, '星赐') > 0
    b.op('inflict', 0, ST['疲惫'], 2); assert b.status(0, '疲惫') == 0
    b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') > 0
    b.set_status(0, '星哲', 2); b.op('inflict', 0, ST['石化'], 2); assert b.status(0, '石化') == 0
    b = star(my=[cs(0)]); b.set_status(0, '中毒', 5); b.step(N, N); assert b.status(0, '中毒') == 0


def test_1879_disk():
    b = star(my=[cs(0)], their=[atk(2, 90)]); b.step(N, N); b.set_status(0, '中毒', 1); b.step(N, N); assert b.get('v', 0, -1, 0) == 1
    h = hp(b); b.op('fix', 0, 100); assert hp(b) == h - 1                           # 减 99%
    pps = sum(b.pp(1)); b.step(N, 0); assert h - 1 - hp(b) <= 5 and '归零' in b.log and '星赐' in b.log


def test_1879_return():
    b = star(my=[cs(0)], their=[atk(2, 90)]); b.set('v', 12, 0, -1, 0); b.set('v', 1, 0, -1, 1)
    b.step(N, 0); assert hp(b) == mx(b) and hp(b, 1) < 541 and b.get('v', 0, -1, 0) == 11


def test_1060_2208_447_2209():
    b = duel(my=[cs(0, (1060, 1)), cs(1)], their=[atk(2, 40)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1
    b.step(1, 0); assert hp(b) == 541
    b = star(my=[atk(0, 40, (2208, 15))], their=[cs(3)]); b.set('v', 4, 0, -1, 0); b.step(0, 0); assert '威力 100' in b.log
    b = duel(my=[atk(0, 40, (447, 400))], their=[cs(3)]); b.step(0, 0); assert dmg_of(b) == 400
    b = star(my=[cs(0, (2209, 30))]); b.set('v', 4, 0, -1, 0); b.step(0, N); assert hp(b, 1) == 541 - 120
    b = star(my=[cs(0, (2209, 30))], their=[cs(3, (1818, 4))]); b.set('v', 4, 0, -1, 0); b.set('v', 1, 0, -1, 1); b.step(N, 0); b.step(0, N); assert '真实伤害 90' in b.log


def test_802_2207_426_1674():
    b = duel(my=[cs(0, (802, 5))]); b.step(0, N); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0
    b = duel(my=[cs(0, (2207, 1))]); b.set_status(0, '中毒', 3); b.step(0, N); assert b.status(0, '中毒') == 1     # 效果 -1，回合结束再 -1
    b = duel(my=[cs(0, (426, 3, 100))], their=[atk(2, 90, must=False)]); b.step(0, 0); assert hp(b) == 541
    b = duel(my=[cs(0, (1674, 4, 3, 300))]); b.step(0, N); assert hp(b, 1) == 541 - 180
    b = duel(my=[cs(0, (1674, 4, 3, 300))], their=[cs(3, (1818, 4))]); b.step(N, 0); b.step(0, N); assert '真实伤害 300' in b.log


def test_2218():
    b = duel(my=[cs(0, (2218, 2, 33, 1))]); b.step(0, N); assert b.status(0, '星赐') == 1 and b.stages(0) == [0] * 6
    b.step(0, N); assert b.stages(0) == [1] * 6
    b = duel(my=[cs(0, (2218, 2, 34, 1))]); b.step(0, N); assert b.status(0, '星哲') == 1


def test_2210_transform():
    b = star(my=[cs(0, (2210,))], their=[cs(3)]); b.set_status(0, '星赐', 3); b.step(0, 0); assert dmg_of(b) > 0
    b = star(my=[cs(0, (2210,))], their=[cs(3)]); b.step(N, N); b.set_status(0, '星赐', 0); b.set_status(0, '星哲', 3); b.step(0, 0)
    assert b.get('prio', 0) == 1 and dmg_of(b) > 0
    b = star(my=[cs(0, (2210,))], their=[cs(3)]); b.step(N, N); b.set_status(0, '星哲', 3); b.set_status(0, '星赐', 3); b.step(0, 0); assert dmg_of(b) == 0


def test_976_935_773():
    b = duel(my=[cs(0, (976, 1))], their=[cs(3, (48, 9))]); b.step(N, 0); b.step(0, N); b.step(N, 0); assert '技能无效' in b.log
    b = duel(my=[cs(0, (935, 28))]); b.set_hp(1, 100); b.step(0, N); assert b.status(1, '束缚') > 0
    b = duel(my=[cs(0, (773,))]); b.set_hp(0, 100); b.step(0, N); assert hp(b) == 541 and hp(b, 1) == 100


# ═════════ 艾夏拉 ═════════
def test_959_first_bonus_and_reduction():
    b = duel(3673, my=[atk(0, 40)], their=[cs(3, prio=-6)]); b.set('v', 0, 0, -1, 0); b.step(0, 0); assert dmg_of(b) == formula(b, 40) * 3 // 2
    b = duel(3673, my=[cs(0, prio=-6)], their=[atk(2, 90)]); b.step(0, 0); d = formula(b, 90, 1); assert mx(b) - hp(b) == d - d // 2


def test_959_round_start():
    b = duel(3673, my=[cs(0)]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == 0 and '进入睡眠' in b.log and b.get('prio', 0) == 0
    b = duel(3673, my=[cs(0)], their=[cs(3)]); b.step(0, 0); assert b.get('prio', 0) == 1


def test_959_death_punish():
    for their_first in (True, False):
        b = duel(3673, my=[cs(0, prio=-6 if their_first else 6)], their=[atk(2, 90), cs(3, (48, 9))], bench=1)
        b.step(N, 1); b.set_hp(0, 5); b.step(0, 0)
        assert b.get('dead', 0) == 1 and bool(b.fx(1, 48)) == their_first and ('进入睡眠' in b.log) != their_first   # 先手阶段有人死亡则整段战斗阶段结束被跳过


def test_1359_1283_1365():
    b = duel(my=[cs(0, (1359, 1))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == -2 and b.stages(0) == [1] * 6
    b = duel(my=[cs(0, (1359, 1))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.op('turns_fx', 1, 47, 5); b.step(0, N); assert b.stages(0) == [0] * 6
    b = duel(my=[cs(0, (1283, 1))]); b.step(0, N); assert b.stages(0) == [2] * 6
    b = duel(my=[cs(0, (1283, 1), prio=-6)], their=[cs(3)]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = duel(my=[cs(0, (1365, 80, 8, 20, 5))]); b.set_hp(0, 100); b.step(0, N); assert b.status(1, '睡眠') > 0   # 80+20=100%
    b = duel(my=[cs(0, (1365, 80, 8, 20, 5))]); b.set_hp(0, 1); b.step(0, N); assert b.status(1, '睡眠') > 0


def test_2149_sub_hp_capped_by_shared_max():                  # 两形态共用体力上限：上限下降后换位，体力不得超过上限
    b = Battle([spec(4950, skills=[cs(0, (2581, 2, 2))])], [spec(0, skills=[cs(3)])]); b.set('hpmax', 365, 0); b.set_hp(0, 100)
    b.step(0, 0); assert hp(b) == 365 and b.get('v', 0, -1, 4) == 100


def test_2149_yue_sub_control_ticks_same_turn():                            # 实战 ：回合结束时挂上的异常当回合就扣 1
    b = rong(False, my=[cs(0, (29, 350))]); b.step(6, N); b.step(0, N)
    got = [n for n in '麻痹 害怕 疲惫 睡眠 石化 冰封 焚烬 诅咒 感染'.split() if b.status(1, n)]
    assert got and b.status(1, got[0]) < 3, b.log
