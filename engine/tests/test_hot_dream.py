"""梦魇塔奇拉顿（4756）魂印与两招专属效果。"""
from test_a2 import N, NOP, hit, mk


def test_dream_start_and_pp():
    b = mk(4756, [NOP], fsk=[hit()])
    b.set_status(0, '失明', 4)
    start = b.pp(0)[0]
    b.step(0, 0)
    half = b.get('atk_taken', 0)
    assert b.status(0, '失明') == 2 and b.pp(0)[0] == start
    # 反转特攻不会改动物理伤害，正好核对上回合的减伤已结束。
    b.set_stages(1, [0, 0, 1, 0, 0, 0])
    b.step(0, 0)
    assert b.stages(1)[2] == -1 and b.pp(1)[0] == 0
    assert b.status(0, '失明') == 1 and b.pp(0)[0] == start - 1
    assert 0 < half and abs(b.get('atk_taken', 0) - 2 * half) <= 1


def test_dream_crushing_punch():
    for stone in (False, True):
        b = mk(4756, [37901], fsk=[NOP], fteam=(0,))
        if stone:
            b.set_status(1, '石化', 3)
        b.set_hp(1, 1)
        b.step(0, N)
        b.step(N, 6)
        assert bool(b.status(1, '石化')) == stone


def test_dream_hardening():
    b = mk(4756, [37902], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100))
    for k in (1, 2, 3, 3):
        b.step(0 if k == 1 else N, N)
        assert b.stages(0)[1:4:2] == [k, k] and b.stages(1)[1:4:2] == [-k, -k]
