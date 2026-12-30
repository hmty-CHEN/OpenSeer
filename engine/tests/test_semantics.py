"""待办里的文案歧义。测试只验证所选读法，依据与置信度见 docs/判定复核.md。"""
from seer_env import Battle, custom_skill, spec
from test_g1 import FAST, SLOW, N, HIT, NOP, D, mk


def test_748_current_hp_strictly_over_half():
    # 受击前体力不同，最大体力同为 1000。刚好一半不减伤。
    for hp, taken in ((2 * D, D), (2 * D - 1, D - D // 2)):
        b = mk(power=60, fp=3432)
        b.set_hp(1, hp)
        b.step(0, N)
        assert b.hp(1) == hp - taken, b.log


def test_1875_healing_only():
    for hp, after, foe in ((499, 1000, 667), (500, 833, 667), (990, 1000, 990)):      # 2026-12-28：伤害不超过实际恢复量
        b = mk((1875, 4, 3, 2))
        b.set_hp(0, hp)
        b.step(0, N)
        assert (b.hp(0), b.hp(1)) == (after, foe), b.log
    # 1065 同样的参数，但多了“和百分比伤害”。
    b = mk((1065, 4, 3, 2))
    b.set_hp(0, 100)
    b.step(0, N)
    assert (b.hp(0), b.hp(1)) == (766, 334)
    # 瑞尔斯使用属性技能的原文明确同时翻倍。
    b = mk(mp=3482)
    b.set_hp(0, 100)
    b.step(NOP, N)
    assert (b.hp(0), b.hp(1)) == (766, 334)


def test_792_double_damage_is_independent():
    b = mk(mp=3482, power=60)
    b.set_hp(1, 900)
    b.op('turns_fx', 0, 1010, 2, 50)
    b.step(0, N)
    assert b.get('atk_dealt', 0) == 3 * D, b.log


def test_792_feedback_after_mitigation():
    for cover, resist, immune, boost in (
        (0, 0, False, 1), (0, 0, True, 0), (0, 50, False, 0),
        (1000, 0, False, 0), (26, 0, False, 0), (25, 0, False, 1)
    ):
        b = mk(power=400, fp=3482)  # 506 攻击伤害，反馈 126
        b.set('r_pct', resist, 0)
        if cover:
            b.op('cover', 0, cover)
        if immune:
            b.op('turns_fx', 0, 4126, 2)
        b.step(0, N)
        assert b.get('atk_dealt', 0) // 4 == 126, b.log
        assert b.stages(1) == [boost] * 6, b.log


def test_recovery_damage_depends_on_actual_healing():
    for pet, act, damage in ((3724, N, 0), (3482, HIT, D)):
        for reduction in (0, 50, 100):
            b = mk(mp=pet, fs=(2000, *SLOW[1:]))
            b.set_hp(0, 980)
            b.op('turns_fx', 1, 761, 2, reduction)
            b.step(act, N)
            assert b.hp(0) == (980 if reduction == 100 else 1000), b.log
            assert 2000 - b.hp(1) == damage + b.hp(0) - 980, b.log
        b = mk(mp=pet, fs=(2000, *SLOW[1:]))
        b.set_hp(0, 100)
        b.op('turns_fx', 1, 761, 2, 50)
        b.step(act, N)
        assert 2000 - b.hp(1) - damage == b.hp(0) - 100 == (damage or 333) - (damage or 333) // 2     # 1.2.4：“减少 50%”对减少量取整（test_batch2）


def test_red_curtain_unique_and_reversible():
    for values, expected in (((40, 55), (40, 75)), ((55, 55), (55, 55)),
                             ((95, 10), (100, 10)), ((0, 0), (0, 0))):
        lead = spec(4861, skills=[38228], status_res=dict(zip(('睡眠', '害怕'), values)), res=(0, 0, 0, 0, 0, 5))
        b = Battle([lead, 0], [0])
        b.step(N, N)
        def res():
            return tuple(b.get('rs_v', 0, 0, i) for i in range(2))
        assert res() == expected and b.get('r_all', 0) == 5 and b.get('r_ctl', 0) == 0
        b.step(6, N)
        assert res() == values
        b.step(5, N)
        assert res() == expected


def test_star_record_matches_single_status():
    for other in (0, 55):
        b = Battle([spec(4643, status_res={'睡眠': 55, '害怕': other})], [0])
        assert bool(b.fx(0, 4511)) == (other == 0)
        b.op('inflict', 0, 8, 3)
        assert bool(b.status(0, '星赐')) == (other == 0)
    assert not Battle([4643], [0]).fx(0, 4511)


def test_1021_stacks_with_normal_damage_bonus():
    for up in (0, 1):
        b = mk((1021, 100), power=60)
        b.set_stages(1, [up, 0, 0, 0, 0, 0])
        b.op('turns_fx', 0, 1010, 2, 100)
        b.step(0, N)
        assert b.get('atk_dealt', 0) == D * (2 if up else 4), b.log


def test_1474_removed_stats_not_levels_or_steals():
    for effect, amount in ((33, 160), (85, 0), (1164, 0)):
        clear = custom_skill(0, effects=[(effect,)])
        buff = custom_skill(1, effects=[(1474, 3, 80)])
        b = Battle([spec(0, skills=[buff], stats=FAST)], [spec(0, skills=[clear], stats=SLOW)])
        b.set_stages(0, [2, 3, 0, 0, 0, 0])
        b.step(0, 0)
        assert max(b.stages(0)) == 0 and b.hp(1) == 1000 - amount, b.log
        if effect == 85:
            assert b.stages(1)[:2] == [2, 3]


def test_755_lethal_after_cover_and_resistance():
    for hp, cover, resist, after, fear in (
        (400, 0, 0, 1, True), (200, 201, 0, 1, False), (200, 200, 0, 1, True),
        (250, 0, 50, 50, False), (200, 0, 100, 200, False), (200, 500, 0, 200, False)
    ):
        b = mk((755, 250, 350, 300, 400, 6, 1), cat='物理', bench=1)
        b.set_hp(0, 100)
        b.set_hp(1, hp)
        b.set('r_fix', resist, 1)
        b.op('cover', 1, cover)
        b.step(0, N)
        assert (b.hp(0), b.hp(1), bool(b.status(1, '害怕'))) == (0, after, fear), b.log
        assert b.get('cover', 1) == max(0, cover - 400)


def test_846_draws_a_group():
    successes = 0
    for seed in range(240):
        b = mk((846, 30, 2), det=False, seed=seed)
        b.step(0, N)
        n = len(b.statuses(1))
        assert n in (0, 2), b.log
        successes += n == 2
    assert 45 < successes < 100, successes


def test_502_owner_and_duration():
    b = mk((502, 3, 4), first=False, bench=1)
    b.step(0, NOP)
    assert b.fx_turns(0, 502) == 3
    b.step(HIT, 6)
    assert b.hp(1) == 1000 - 250 - D
    b.step(6, N)
    assert not b.fx(0, 502)
    b = mk((502, 3, 4), power=60, first=False)
    b.step(0, NOP)
    assert b.hp(1) == 1000 - 250 - D and b.fx_turns(0, 502) == 2


def test_712_follows_target():
    b = mk((712, 4, 1, 0, 1, 0, 0, 0), bench=1)
    b.step(0, NOP)
    b.step(6, HIT)
    assert 0 < 1000 - b.hp(0) <= 3
    b.step(N, 6)
    b.step(N, HIT)
    assert b.get('atk_dealt', 1) == D


def test_22_duration_is_encoded():
    for raw in (1, 2, 3):
        b = mk((22, 100, raw))
        b.step(0, HIT)
        assert b.hp(0) == 1000 and b.status(1, '疲惫') == raw
        for _ in range(raw):
            b.step(N, HIT)
        assert b.hp(0) == 1000 and not b.status(1, '疲惫')
        b.step(N, HIT)
        assert b.hp(0) == 1000 - D


def test_virtual_burn_is_specific_and_not_a_second_burn():
    a = custom_skill(0, effects=[(133, 80), (552, 100, 40)])
    idle = custom_skill(1)
    for real, immune, damage in ((False, False, 0), (False, True, 205),
                                 (True, False, 245), (True, True, 245)):
        b = Battle([spec(0, skills=[a], stats=FAST), 4875], [spec(0, skills=[idle], stats=SLOW)])
        if immune:
            b.op('turns_fx', 1, 47, 2)
        if real:
            b.set_status(1, '烧伤', 3)
        b.step(0, 0)
        assert b.hp(1) == 1000 - damage and bool(b.status(1, '烧伤')) == real, b.log
    # 使用技能时免弱消失，后续效果按实时条件判定。
    a = custom_skill(0, effects=[(180,), (133, 80)])
    b = Battle([spec(0, skills=[a], stats=FAST), 4875], [spec(0, skills=[idle], stats=SLOW)])
    b.op('turns_fx', 1, 47, 2)
    b.step(0, 0)
    assert b.hp(1) == 875 and not b.fx(1, 47)


def test_piercing_immunity_keeps_resistance():
    for target, low, protected in ((4169, True, True), (4169, False, False),
                                   (3550, False, True), (0, False, False)):
        b = mk((1094,), mp=3291, fp=target)
        if low:
            b.set_hp(1, 490)
        b.step(N, N)
        b.op('count_fx', 0, 4535, 1)  # 星皇之怒概率翻倍
        before = b.hp(1)
        b.step(0, N)
        assert '星皇之怒' in b.log, b.log
        assert before - b.hp(1) == (0 if protected else 333), b.log
        assert b.get('r_pct', 1) == 0


def test_final_order_follows_other_action_end_effects():
    a = custom_skill(0, '物理', 10, effects=[(2115,)])
    idle = custom_skill(1)
    for hp, left in ((1000, 1), (200, 0)):
        b = Battle([spec(4604, skills=[idle] * 4 + [a], stats=FAST), 0],
                   [spec(0, skills=[idle], stats=SLOW), 0])
        b.set('v', 0, 0, -1, 0)
        b.set('v', 15, 0, -1, 1)
        b.set_hp(1, hp)
        b.op('count_fx', 0, 4012, 1)
        b.op('turns_fx', 0, 5112, 2, 1)  # 虚之彩在行动结束时先造成 200 真伤
        b.step(4, N)
        assert b.hp(1) == left and bool(b.get('gone', 0, 0)) == bool(left), b.log
        assert not b.fx(0, 2115)


def test_617_keep_one_only_after_mitigation():
    b = mk((617, 300, 400), bench=1)
    b.set_hp(1, 300)
    b.set('r_fix', 50, 1)
    b.step(0, N)
    assert b.hp(1) == 100


def test_flame_last_turn_consumed_before_damage():
    b = mk(power=60)
    b.op('turns_fx', 0, 5513, 1)
    b.set_status(1, '烧伤', 3)
    b.step(0, NOP)
    assert b.get('prio', 0) == 2 and b.status(1, '烧伤') == 3
    assert b.get('atk_dealt', 0) == D and not b.fx(0, 5513)


def test_mortarian_after_attack_is_not_after_taking_damage():
    b = mk(power=60, fp=4541, acc=0, must=False)
    b.step(0, N)
    assert b.get('atk_dealt', 0) == 0 and b.stages(0)[4] == -2
