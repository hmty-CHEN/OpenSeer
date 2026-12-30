"""龙神哈莫。用相同面板和无系别招式隔离伤害倍率。"""
from test_a2 import N, NOP, S, hit, mk, base


def test_dragon_steps_and_retaliation():
    for hp, step in [(1000, 0), (901, 0), (900, 1), (500, 5), (300, 7)]:
        b = mk(3809, [hit()], fsk=[hit()])
        b.set_hp(0, hp)
        b.step(0, 0)
        dealt = base(100) * (150 + 10 * step) // 100
        assert b.hp(1) == 1000 - dealt - 300, b.log
        assert b.hp(0) == hp - base(100) + base(100) * max(0, 50 - 10 * step) // 100, b.log


def test_dragon_attr_immunity_expires():
    effects = [(1605, 100, 6), (749, 100, 1)]
    b = mk(3809, [NOP], fsk=[S(*effects), hit(*effects)])
    b.step(N, 0)
    assert not b.statuses(0) and b.stages(0) == [0] * 6 and b.hp(1) == 1000
    b.step(N, 1)
    assert b.status(0, '害怕') and b.stages(0) == [-1] * 6, b.log


def test_dragon_battle_soul():
    b = mk(3809, [26595, hit(must=False)], fsk=[NOP])
    b.step(0, N)
    b.set_stages(0, [0] * 5 + [-6])
    for priority in (3, 3, 0):
        b.step(1, 0)
        assert b.get('prio', 0) == priority, b.log
        assert b.get('atk_dealt', 0) == (base(100) * 5 // 2 if priority else 0), b.log


def test_dragon_guard_soul():
    b = mk(3809, [S((1453, 2)), hit()], fsk=[S((29, 100), (28, 10)), NOP])
    b.step(0, 0)
    assert b.hp(0) == 800
    b.step(N, 0)
    assert b.hp(0) == 650
    b.step(1, N)
    assert b.pp(1)[:2].count(0) == 1, b.log
    b.step(1, N)
    assert b.pp(1)[:2].count(0) == 1, b.log


def test_dragon_pressure():
    outcomes = set()
    for seed in range(32):
        b = mk(3809, [NOP], 3809, [NOP], det=False, seed=seed)
        b.step(0, 0)
        outcomes.add(b.get('prio', 1))
    assert outcomes == {-1, 0}
