"""对神兵器肯扎特（4749）魂印 1953。"""
from seer_env import TYPES
from test_c1 import E, N, NOP, hit, mk


def enemy_type(b, name):
    b.set('type', next(i for i, t in enumerate(TYPES) if t and t[1] == name), 1)


def test_ken_dispel_does_not_follow_replacement():
    b = mk(4749, [NOP], fsk=[E((435,), prio=8)], fteam=[0])
    b.op('turns_fx', 1, 47, 5)       # 免弱，防御和速度均降不下去
    b.step(N, 0)                    # 先手自耗全部体力，跳过战斗阶段结束
    b.step(N, 6)
    b.op('turns_fx', 1, 191, 4)
    b.step(N, N)
    assert b.fx_turns(1, 191) == 3


def test_ken_drain_only_when_super_effective():
    for ty, strong in [('龙', True), ('普通', False)]:
        b = mk(4749, [NOP, hit()], fsk=[NOP, hit()])
        enemy_type(b, ty)
        b.set_hp(0, 100)
        for k in (0, 1):
            b.set('pp', 4, 0, -1, k)
            b.set('pp', k, 1, -1, k)
        b.step(N, N)
        assert b.hp(0) == (433 if strong else 100)
        assert b.pp(1)[:2] == [0, 1 - strong] and b.pp(0)[:2] == [4, 4 + strong]


def test_ken_mutual_type_immunity():
    for ty, immune in [('机械', True), ('暗影', True), ('冰', False), ('普通', False)]:
        b = mk(4749, [NOP], fsk=[E((5, 0, 100, -1), (1605, 100, 6))])
        enemy_type(b, ty)
        b.step(N, 0)
        assert b.stages(0)[0] == (0 if immune else -1)
        assert bool(b.status(0, '害怕')) != immune


def test_ken_inverse_multiplier():
    damage = []
    for ty in ('普通', '自然'):
        b = mk(4749, [hit()], fsk=[NOP])
        enemy_type(b, ty)
        b.step(0, N)
        damage.append(b.get('atk_dealt', 0))
    assert damage[0] > 0 and damage[1] == 2 * damage[0]
