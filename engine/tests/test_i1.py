"""1.1.0 榜外补录。以相同的无系别攻击隔离魂印与技能本身的效果。"""
from seer_env import Battle, PETS, custom_skill, implemented, loadout, spec
from test_g1 import mk, FAST, SLOW, N, HIT, NOP, D

NEW = (4373, 4574, 4535, 4757, 4758, 4448, 4427, 4955, 4403, 4508, 4462, 4948, 3858, 3834, 4424, 4337, 3654, 3751, 3572, 4085)


def test_i1_roster():
    assert tuple(PETS)[161:181] == NEW and set(NEW) <= set(implemented())
    for i in NEW:
        assert len(set(PETS[i]['skills'])) == 5 and 0 not in PETS[i]['skills']
        for k in range(5):
            b = Battle([loadout(i)], [0])
            b.step(k, N)
    assert 37360 in PETS[4373]['extra_skills']


def test_dragon_cycle():
    b = mk(mp=4373, bench=1)
    b.step(HIT, HIT)
    assert b.get('prio') == -1 and b.hp(1) == 1000 - D * 3 // 2 and b.pp(0)[1] == 20
    b.step(HIT, HIT)
    assert b.get('prio') == 1 and b.hp(0) == 1000 - D and b.pp(0)[1] == 19
    assert b.hp(1) == 1000 - D * 3 // 2 - D - 333
    b.step(6, N)
    b.step(5, N)
    b.step(HIT, HIT)
    assert b.get('prio') == -1


def test_dragon_immunity_counts():
    fear = custom_skill(0, effects=[(15, 100), (15, 100)])
    hit = custom_skill(1, '物理', 60)
    b = Battle([spec(4373, skills=[hit], stats=FAST)], [spec(0, skills=[fear], stats=SLOW)])
    b.set_hp(0, 100)
    b.step(0, 0)
    assert not b.statuses(0) and b.hp(0) == 766 and b.pp(0)[0] == 19, b.log
    b.step(N, 0)
    assert b.statuses(0) and b.hp(0) == 766


def test_dragon_skills():
    b = mk((1030, 2))
    b.set_stages(0, [-2, 0, 0, -1, 0, 0])
    b.step(0, N)
    assert b.stages(0) == [0]*6 and b.stages(1) == [-2, 0, 0, -1, 0, 0] and b.status(1, '烧伤')
    b = mk((1145, 1))
    b.step(0, N)
    assert b.stages(0) == b.stages(1) == [1]*6
    b = mk((1059, 100, 1, 2, 50, 1), bench=1)
    b.step(0, N)
    assert b.hp(0) == 0 and len(b.statuses(1)) == 1
    b.step(6, N)
    assert b.fx_turns(0, 1010) == 2
    b.step(HIT, NOP)
    assert b.get('prio') == 1 and b.get('atk_dealt') == D * 3 // 2


def test_jirao_pp_snapshot():
    b = mk(mp=4574)
    b.step(HIT, NOP)
    assert b.get('prio') == 1 and b.pp(0)[1] == 19
    assert b.hp(1) == 1000 - 200 - D * 3 // 2
    b.set_hp(0, 999)
    b.step(HIT, NOP)
    assert b.get('prio') == 0 and b.pp(0)[1] == 19 and b.get('atk_dealt') == D and b.hp(0) == 999


def test_jirao_first_and_kill():
    for first in (True, False):
        b = mk((819, 0, 50), first=first)
        b.set_hp(0, 500)
        b.step(0, HIT)
        assert b.hp(0) == 500 - D + 150 * first and b.hp(1) == 1000 - 150 * first
    b = mk((1353, 3, 100, 6))
    b.step(0, NOP)
    assert b.status(1, '害怕')
    b = mk((1353, 3, 100, 6))
    b.op('turns_fx', 1, 48, 3)
    b.step(0, NOP)
    assert not b.fx(1, 48) and not b.statuses(1)
    b = mk((1286,), power=60, bench=1)
    b.set_hp(1, 1)
    b.step(0, N)
    assert b.pp(0)[0] == 20


def test_attr_seals():
    for effect in (1838, 2047):
        a = custom_skill(0, effects=[(effect, 2)])
        attr = custom_skill(1, effects=[(1145, 1)])
        b = Battle([spec(0, skills=[a], stats=FAST)], [spec(0, skills=[attr], stats=SLOW)])
        if effect == 1838:
            b.set_status(1, '烧伤', 3)
        else:
            b.set_stages(1, [1]*6)
        b.step(0, 0)
        assert b.stages(1) == [0]*6 and b.stages(0) == [int(effect == 2047)]*6


def test_youmei_entry_switch():
    b = mk(mp=4535, bench=1)
    b.step(N, 6)
    assert b.fx(1, 5540) and not b.status(1, '束缚') and not b.status(1, '害怕')      # 对手没有能力提升：害怕、束缚都不给
    b.set_hp(1, 40)
    b.step(N, 5)
    assert b.hp(1, 1) == 1 and b.hp(1) == 1000
    b.step(N, 6)
    assert b.fx(1, 5540) and b.hp(1, 0) == 1000
    b = mk(mp=4535)
    b.set_stages(1, [1]*6)
    b.step(N, HIT)
    assert b.stages(1) == [0]*6 and b.status(1, '害怕') and b.hp(0) == 1000


def test_youmei_prio_and_crit():
    a = custom_skill(0, effects=[(2042, 6, 1), (2044, 1)])
    prio = custom_skill(1, effects=[(2043,)])
    move = custom_skill(2, '特殊', 60, effects=[(2045, 1, 1), (2046, 1, 4)])
    b = Battle([spec(0, skills=[a, prio, move], stats=FAST)], [spec(0, skills=[a], stats=SLOW)])
    b.step(0, N)
    b.step(1, 0)
    assert b.get('prio') == 1
    b.step(2, N)
    b.set_hp(0, 100)
    b.op('turns_fx', 0, 58, 1)
    b.step(2, 0)
    assert b.get('prio') == 2 and b.hp(0) == 600 and b.get('atk_dealt') == D * 2 * 130 // 100, b.log
    assert not b.fx(0, 5541)


def test_youmei_release():
    for power in (60, 350):
        for count in (3, 4):
            b = mk((2048, 300, 1, 4, 1), (2049, 300, 300, 4), power=power)
            b.op('turns_fx', 1, 5540, 3, count)
            b.set('r_fix', 100, 1)
            b.step(0, N)
            assert b.fx(1, 5540) == (count == 3)
            if power == 60:
                assert b.fx_cnt(0, 928) == count - 2
            else:
                assert 1000 - b.hp(1) - b.get('atk_dealt') == (300 if count == 4 else 0)


def test_ray_and_gaia():
    b = mk(mp=4757)
    b.set_hp(0, 500)
    b.step(HIT, N)
    assert b.hp(0) == 500 + D // 2
    b = mk(mp=4757, power=600)
    b.step(0, N)
    assert b.status(1, '麻痹')
    for k in (1, 2):
        b = mk(mp=4758)
        b.set_hp(0, 500)
        b.set_stages(0, [0, k-1, 0, 0, 0, 0])
        b.step(HIT, N)
        assert b.hp(0) == 500 + 100*k and b.hp(1) == 1000 - 100*k - D*(100 + 25*k)//100


def test_snow_and_gold():
    b = mk(mp=4448)
    b.step(N, N)
    assert b.status(1, '冻伤') and b.stages(1) == [0]*6
    b.step(N, N)
    assert b.stages(1) == [-1]*6
    b = mk(mp=4427)
    b.step(HIT, N)
    assert b.get('atk_dealt') == D * 3 // 2
    for move in (HIT, NOP):
        n = 0
        for seed in range(150):
            b = mk(mp=4427, det=False, seed=seed)
            b.step(move, N)
            n += bool(b.status(1, '害怕'))
        assert abs(n - (120 if move == HIT else 60)) < 22


def test_honu_crit_carry():
    b = mk(mp=4955, bench=1)
    b.set_hp(1, 10)
    b.step(HIT, N)
    b.step(N, 6)
    assert b.hp(1) == 1000 - D*2 and not b.fx(1, 5542)
    b = mk(mp=4955, first=False)
    b.op('turns_fx', 1, 48, 3)
    b.step(HIT, NOP)
    assert b.get('atk_dealt') == D and not b.fx(1, 48)


def test_crystal_hp_checked_after_damage():
    b = mk(mp=4403)
    b.set_hp(0, 600)
    b.set_hp(1, 700)
    b.step(N, N)
    assert b.hp(1) == 500 and b.hp(0) == 933


def test_crater_attack_pp():
    b = mk(mp=4508)
    b.set_status(0, '烧伤', 4)
    b.step(HIT, N)
    b.step(NOP, N)
    assert b.pp(0)[1:4] == [20, 20, 19]
    b.set_status(0, '烧伤', 0)
    b.step(N, N)
    assert b.pp(0)[3] == 20


def test_moon_entry():
    b = mk(mp=4462, bench=1)
    b.step(HIT, N)
    assert b.get('shield') == 300 and b.get('atk_dealt') == D*3//2
    b.step(6, N)
    assert b.get('cover') == 300
    b.step(N, N)
    assert b.get('cover') == 300


def test_yaba_burn():
    b = mk(mp=4948)
    b.step(N, N)
    assert b.stages(0) == [1]*6 and b.status(1, '焚烬')
    b = mk(mp=4948)
    b.set_status(1, '烧伤', 3)
    b.step(HIT, N)
    assert b.stages(0) == [0]*6 and b.get('atk_dealt') == D*2


def test_daisy_first_three():
    b = mk(mp=3858, fs=(5000, *SLOW[1:]))
    for i in range(4):
        before = b.hp(1)
        b.step(HIT, HIT)
        assert before - b.hp(1) == (333 if i < 3 else 0) + (4*D if i else D)


def test_marina_frostbite():
    b = mk(mp=3834)
    for s in (0, 1):
        b.set_status(s, '冻伤', 3)
    b.step(HIT, N)
    assert b.get('shield') == b.get('cover') == 250 and b.stages(1) == [-1]*6


def test_sapu_cap_and_switch():
    b = mk(mp=4424, bench=1)
    for _ in range(11):
        b.step(NOP, N)
    b.step(6, N)
    b.step(5, N)
    b.step(HIT, N)
    assert b.hp(1) == 1000 - 500 - 3*D


def test_kasper_blind():
    b = mk(mp=4337)
    b.set_hp(0, 600)
    b.step(HIT, N)
    assert b.status(1, '失明') and b.hp(0) == 750 and b.hp(1) == 1000 - D - 150


def test_quinn_order():
    b = mk(mp=3654)
    b.set_hp(0, 499)
    b.step(NOP, N)
    assert b.hp(1) == 667 and b.hp(0) == 832
    b = mk(mp=3654, first=False)
    b.step(HIT, NOP)
    assert b.hp(1) == 1000 - D*2
    b.step(NOP, NOP)
    assert b.get('prio') == 1


def test_dresden_crit():
    b = mk(mp=3751)
    b.step(HIT, N)
    assert b.hp(1) == 1000 - D*2 and b.pp(1)[:4].count(0) == 1
    b.step(HIT, N)
    assert b.hp(1) == 1000 - D*3
    b.step(HIT, next(i for i in b.legal(1) if i < 4))
    assert b.get('prio') == 1


def test_huanxi_shield():
    b = mk(mp=3572)
    b.step(N, N)
    b.step(N, HIT)
    assert b.get('shield') == 180 - (D - D * 27 // 100)
    b = mk(power=250, fp=3572)
    b.step(0, N)
    assert b.hp(0) == 820 and b.get('shield', 1) == 0


def test_kebuli_low_hit():
    b = mk(fp=4085)
    b.step(HIT, N)
    assert b.status(0, '石化') and b.fx(1, 48)
    b = mk(fp=4085)
    b.set_hp(1, 400)
    b.op('turns_fx', 0, 48, 2)
    b.step(HIT, N)
    assert not b.statuses(0) and b.pp(0)[1] == 18
    b.step(HIT, N)
    assert b.get('atk_dealt') == D - D//2


def test_dragon_reflection_not_immunity():
    fear = custom_skill(0, effects=[(15, 100)])
    b = Battle([spec(4373, stats=FAST)], [spec(0, skills=[fear], stats=SLOW)])
    b.set_hp(0, 100)
    b.op('turns_fx', 0, 191, 2)
    b.step(N, 0)
    assert b.status(1, '害怕') and b.hp(0) == 100


def test_daisy_damage_kind():
    for key, extra in [('r_fix', 0), ('r_pct', 333)]:
        b = mk(mp=3858)
        b.set(key, 100, 1)
        b.step(HIT, N)
        assert b.hp(1) == 1000 - D - extra


def test_snow_attribute_can_freeze():
    n = 0
    for seed in range(120):
        b = mk(mp=4448, det=False, seed=seed)
        b.set_status(1, '冻伤', 3)
        b.step(NOP, N)
        n += bool(b.status(1, '冰封'))
    assert 35 < n < 85
