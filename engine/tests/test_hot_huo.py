"""霍光·北冥狂刃。术语 218、cv34855856。"""
from test_c1 import N, NOP, hit, spe, mk, base


def blade():
    b = mk(4515, [hit(20, (2011, 100)), spe(20, must=False), NOP], fteam=(0,))
    b.set_hp(1, 1)
    b.step(0, N)
    amount = b.get('atk_dealt', 0)
    assert amount > 0 and b.get('v', 0, -1, 1) == amount
    b.step(N, 6)
    return b, amount


def test_huo_seal_stops_skill_bonus_only():
    b, amount = blade()
    b.op('count_fx', 1, 4237, 1)
    b.step(0, N)
    assert not b.fx(1, 4237)
    assert b.get('atk_dealt', 0) == base(20) * 4  # 2011 增伤被封，保留强击暴伤
    assert b.get('true_taken', 1) == amount


def test_huo_used_attack_even_if_invalid_or_missed():
    b, amount = blade()
    b.op('count_fx', 0, 4010, 1)
    b.step(0, N)
    assert '技能无效' in b.log and b.get('true_taken', 1) == amount
    b.set_stages(0, [0, 0, 0, 0, 0, -6])
    b.step(1, N)
    assert '未命中' in b.log and b.get('true_taken', 1) == amount


def test_huo_no_damage_on_pass_attribute_or_expiry():
    b, _ = blade()
    for action in (N, 2, N, 0):
        b.step(action, N)
        assert b.get('true_taken', 1) == 0
