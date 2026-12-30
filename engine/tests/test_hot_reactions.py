"""缔笙的封回血与恶鬼·图伽的两次异常判定。"""
from test_a2 import N, NOP, S, hit, mk
from test_e1 import bond


def test_bond_delays_and_accumulates_until_actual_action():
    b = mk(4386, [hit(power=10)], fsk=[NOP])
    bond(b, 7)
    for _ in range(2):
        b.op('count_fx', 1, 1793, 1, 1)  # 受击尝试恢复最大体力，发生在缔笙行动中
        b.step(0, N)
        assert not b.get('true_taken', 1)
    hp = b.hp(1)
    assert hp < 1000
    b.step(N, 0)
    assert b.hp(1) == hp - 666
    b.step(N, 0)
    assert b.hp(1) == hp - 666


def test_bond_full_hp_and_post_tick():
    b = mk(4386, [NOP], foe=2987, fsk=[S((43, 2))])
    bond(b, 7)
    b.set('v', 3, 1, -1, 0)  # 重生之翼的续航在回合扣减之后
    b.step(N, 0)
    assert b.get('true_taken', 1) == 166 and b.hp(1) == 1000


def test_tujia_counts_at_round_start():
    b = mk(4459, [S((1605, 100, 28))], fsk=[NOP])
    b.set_hp(0, 100)
    b.set_status(1, '失明', 3)
    b.set_status(1, '星赐', 3)
    b.step(0, N)
    assert b.hp(0) == 300, b.log  # 本次技能刚附加的束缚不计


def test_tujia_native_priority_only():
    for priority in (-1, 0, 1):
        b = mk(0, [28184], fsk=[S(prio=priority)])
        b.step(0, N)
        b.op('turns_fx', 1, 4003, 1, 3)  # 临时先制不改变技能分类
        b.step(N, 0)
        assert bool(b.status(1, '害怕')) == (priority > 0), b.log
