"""乌拉诺斯 1357 的神王血契。术语 118 指明取乌拉诺斯的速度。"""
from test_b3 import N, mk, hit, nop


def test_contract_uses_uranus_speed_after_switch():
    for speed in (301, 417):
        b = mk(4126, [nop()], fsk=[nop()], stats=(1000, 300, 200, 300, 200, speed),
               team=[0], tsk=[hit(50), nop()])
        b.set_stages(0, [0, 0, 0, 0, 3, 0])
        b.step(6, N)
        b.step(0, N)
        assert b.get('pink_taken', 1) == speed * 70 // 100
        b.set_hp(0, 100)
        b.step(1, N)
        assert b.hp(0) == 100 + speed * 70 // 100


def test_contract_after_uranus_death():
    b = mk(4126, [nop()], fsk=[hit(5000)], stats=(1000, 300, 200, 300, 200, 450),
           team=[0], tsk=[hit(50)])
    b.step(N, 0)
    b.step(6, N)
    b.step(0, N)
    assert b.get('pink_taken', 1) == 315 and b.fx(0, 4724)
