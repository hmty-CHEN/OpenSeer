"""术语 531、532、576。两种月冕印记与柯尔霍德的丧月之夜。"""
from test_a2 import N, NOP, S, POISON, mk

BLOOD, COLD, NIGHT = 5401, 5402, 4302


def test_2578_takes_all_moons_during_temporary_pause():
    b = mk(0, [S((2578,))], foe=4147, fsk=[NOP])
    b.op('count_fx', 1, BLOOD, 1)
    b.op('turns_fx', 1, NIGHT, 4)
    b.set_hp(1, 600)  # 回合开始，寒月先交给对方，因同侧暂停自动转移
    b.step(0, N)
    for eid in (COLD, BLOOD, NIGHT):
        assert b.fx(0, eid) and not b.fx(1, eid)
    assert b.fx_turns(0, NIGHT) == 3
    b.step(N, N)
    assert b.fx(0, COLD)  # 仍保留暂停，没自动回到低体的对手


def test_2578_takes_blood_without_natural_transfer():
    b = mk(0, [S((2578,))], foe=4147, fsk=[NOP])
    b.op('count_fx', 1, BLOOD, 1)
    b.step(0, N)  # 等体力时无自动转移
    assert b.fx(0, BLOOD) and not b.fx(1, BLOOD)
    assert not b.fx(0, COLD) and not b.fx(1, COLD)


def test_2578_respects_2507_and_still_moves_night():
    b = mk(0, [S((2507,)), S((2578,))], foe=4147, fsk=[NOP])
    b.op('count_fx', 1, BLOOD, 1)
    b.set_hp(1, 600)
    b.step(0, N)
    b.op('turns_fx', 1, NIGHT, 4)
    b.step(1, N)
    assert b.fx(0, NIGHT) and not b.fx(1, NIGHT)
    for eid in (COLD, BLOOD):
        assert b.fx(1, eid) and not b.fx(0, eid)


def test_2578_does_not_claim_unowned_moons():
    b = mk(0, [S((2578,))], foe=4147, fsk=[NOP])
    b.step(0, N)  # 体力相同，血月、寒月都还没有归属
    assert not any(b.fx(side, eid) for side in (0, 1) for eid in (COLD, BLOOD))


def test_cold_suppresses_holder_outgoing_only():
    def poison_count(actor, pct):
        total = 0
        for seed in range(32):
            sk = S((1605, pct, POISON))
            b = mk(0, [sk], fsk=[sk], team=(4147,), det=False, seed=seed)
            b.set_hp(0, 500)
            b.step(*((0, N) if actor == 0 else (N, 0)))
            assert b.fx(0, COLD)
            total += b.status(1 - actor, '中毒') > 0
        return total

    assert poison_count(0, 50) == 0
    assert poison_count(0, 51) > 0
    assert poison_count(1, 50) > 0
