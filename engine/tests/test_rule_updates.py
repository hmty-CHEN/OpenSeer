"""伤害、护盾、切换与魂印时点的合成回归用例。"""
import re
from seer_env import *
from seer_env import custom_skill
from seer_env.data import ST
from test_b2 import nop, N
from test_a2 import hit
from test_check_a import own, PID

FAST = (1000, 300, 200, 300, 200, 300)


def test_soulmark_flag_keeps_form():
    row = next(r for r in pet_table() if r[27] and r[13] and r[14] != r[13])
    pet = int(row[0])
    for form in (0, 1):
        marked = spec(pet, adv=form, bonus=[0] * 6)
        bare = spec(pet, adv=form | 2, bonus=[0] * 6)
        assert (marked[6:12] == bare[6:12]).all()
        assert default_moves(pet, form) == default_moves(pet, form | 2)
        assert learnable(pet, form) == learnable(pet, form | 2)
        battle = Battle([marked], [bare])
        assert battle.get('sm', 0) == row[13 + form]
        assert battle.get('sm', 1) == 0


def test_2105_shield_and_cover_replace():
    b = own(2105, [nop()]); b.set('shield', 900, 0); b.set('cover', 900, 0); b.step(N, N)
    lost = sum(b.get('ppmax', 0, -1, i) - b.pp(0)[i] for i in range(5) if b.get('sk', 0, -1, i))
    total = sum(b.pp(0)[i] for i in range(5) if b.get('sk', 0, -1, i))
    assert b.get('shield', 0) == (lost * 10 if lost and total <= 30 else 900) and b.get('cover', 0) == (total * 10 if total >= 20 else 900), b.log


def test_1735_damage_follows_actual_heal():
    b = own(1735, [nop()]); h = b.hp(1); b.step(0, N); assert b.hp(1) == h, b.log


def test_2108_second_part_ends_after_revive():
    for v0 in (0, ST['中毒'] + 1):
        b = own(2108, [nop()], fsk=[nop()], stats=FAST); b.set('v', 1, 0, -1, 3); b.set('v', v0, 0, -1, 0); b.set('v', 3, 0, -1, 1); b.step(0, 0)
        assert not b.status(0, '凝滞') and not b.status(1, '中毒'), b.log


def test_trait_status_is_not_entering():
    seen = 0
    for seed in range(400):
        custom_skill(0, '物理', 40, (), acc=100, must=True, crit=0)
        b = Battle([spec(PID[2108], skills=[-101])], [spec(0, skills=[-101], trait='颤栗', trait_lv=5)], det=False, seed=seed + 1); b.step(N, 0)
        if '进入害怕' in b.log: seen += 1; assert b.get('v', 0, -1, 0) == 0 and b.status(0, '害怕'), b.log
    assert seen >= 5


def test_870_pp_zero_only_when_shield_vanishes():
    b = own(870, [nop()], fsk=[hit(power=200)] + [nop()] * 4, stats=(1000, 300, 200, 300, 200, 50)); b.step(0, 1)
    assert b.get('shield', 0) == 500 and sum(v == 0 for v in b.pp(1)) == 0, b.log
    b.set('shield', 1, 0); b.step(0, 0)
    assert b.get('shield', 0) == 0 and sum(v == 0 for v in b.pp(1)) == 2, b.log


def test_1967_reversed_wudao_takes_damage_and_reflects_once():
    b = own(1967, [nop()], fsk=[hit(power=100)], stats=FAST); b.set('v', 1, 0, -1, 1); b.step(0, 0)
    assert '受到攻击伤害' in b.log and '受到百分比伤害' in b.log and b.log.count('武道衍化') == 1, b.log


def test_tao_lianzhu_from_bench_designation():
    b = own(2149, [hit(power=40)], fsk=[nop()], fteam=(PID[1930],), stats=FAST)
    b.step(0, 0); b.step(0, 0); h = b.get('hp', 1, 1); m = b.get('hpmax', 1, 1); b.step(0, 0)
    assert '获得连诛' in b.full and b.get('hp', 1, 1) == h - m // 8, b.full[-800:]


def test_2080_lock_survives_defeat():
    free = lambda b: bool(set(b.legal(1)) & set(range(5, 11)))
    for dies in (False, True):
        b = own(2080, [nop()], team=[0, 0], fsk=[hit(power=100)], fteam=[0, 0], stats=FAST); assert free(b); b.set('v', 4, 0, -1, 1)
        if dies: b.set_hp(0, 1)
        b.step(N, 0)
        if dies: assert b.hp(0) <= 0, b.log; b.step(6, N); assert b.fx(0, 4626)
        assert not free(b), b.log
        b.step(N, N); assert free(b), b.log


def test_2612_cleared_boost_not_in_damage():
    def dmg(lv):
        b = own(638, [38634], fsk=[nop()], stats=(30000, 300, 200, 300, 200, 200))
        b.set('stage', lv, 0, -1, 0); b.step(0, 0)
        return int(re.search(r'受到攻击伤害 (\d+)', b.log).group(1))
    assert dmg(2) == dmg(0)


def test_1919_hpmax_raise_survives_leaving():
    b = own(1919, [nop()], team=[0, 0], fsk=[nop()]); m = b.get('hpmax', 0, 0); b.step(0, 0)
    up = b.get('hpmax', 0, 0); assert up > m, b.log
    b.step(6, 0); assert b.get('hpmax', 0, 0) == up, b.log


def test_1729_shield_is_replaced_not_stacked():
    b = own(1729, [nop()], fsk=[nop()])
    for amount in (10, 30, 50):
        b.step(0, 0)
        assert b.get('shield', 0) == b.get('cover', 0) == amount, b.log


def test_zero_power_attack_hits_with_power_gem():
    def dmg(gems):
        st = [2000, 300, 200, 300, 200, 300]
        b = Battle([spec(0, skills=[38537], gems=gems, stats=st)], [spec(0, skills=[custom_skill(0)], stats=st[:5] + [50])], det=True, seed=1)
        b.step(0, 0); m = re.search(r'受到攻击伤害 (\d+)', b.log); return int(m.group(1)) if m else 0
    assert dmg(()) == 0 and dmg(('威力',)) > 0


def test_shield_same_source_refreshes_other_source_stacks():
    b = own(1356, [nop()], fsk=[nop()], team=(0, 0))
    def turn():
        b.set_status(1, '中毒', 3); b.step(0, N); return b.get('shield', 0)
    n = turn(); third = b.get('hpmax', 0) // 3
    assert n == third and turn() == third                                     # 同源两次不叠加
    b.op('shield', 0, 300); assert turn() == third + 300                      # 异源叠加
    b.set('shield', 100, 0); assert turn() == third                           # 打掉一部分（先消耗别的来源）后刷新
    b.op('clear_shield', 0); b.op('shield', 0, 300); assert turn() == third + 300     # 消掉后别的来源先建：不算自己的
    b.step(6, N); assert b.get('shield', 0) == 0
    b.step(5, N); assert turn() == third, b.log                               # 换人后再来
