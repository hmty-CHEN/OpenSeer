"""算谁、算几只、归谁：消逝、额外精灵、薇尔诗让场下效果失效（cv50104526；作者 2026-11-16）。"""
from seer_env import *
from seer_env import custom_skill

N = 11
ME = (1000, 300, 200, 300, 200, 300)
FOE = (9000, 300, 200, 300, 200, 100)
VERA, SHENLUO, DAJIE, SHENGHUA, CANGXING, LOKI, QIAO, QIAOLIE = 4000, 4169, 4600, 4321, 4450, 4361, 4186, 3524
X_CRACK, X_ARC, X_EXEC = 5419, 5434, 5525


def nop():
    return custom_skill(7)


def hit(power=100, k=1):
    return custom_skill(k, '物理', power)


def battle(a, fsk=None):
    return Battle(a, [spec(0, skills=fsk or [nop()], stats=FOE)])


def with_vera(vera, lead, *mates):
    return [lead, *mates] + ([spec(VERA, skills=[nop()], stats=ME)] if vera else [spec(0, stats=ME)])


def test_2028_vanished_not_counted_as_dead():
    def dmg(extra_vanished):
        a = [spec(0, stats=ME), spec(QIAO, skills=[hit()], stats=ME, adv=1), spec(0, stats=ME)]
        a += [spec(0, stats=ME)] * extra_vanished
        b = battle(a)
        for i in range(3, 3 + extra_vanished):
            b.set_hp(0, 0, i); b.set('dead', 1, 0, i); b.set('gone', 1, 0, i)
        b.step(6, N); assert b.get('sm', 0) == 2028; h = b.hp(1); b.step(0, 0); return h - b.hp(1)
    assert dmg(0) > 0
    assert dmg(2) == dmg(0), (dmg(0), dmg(2))          # 消逝＝没带过，增伤不该变


def test_1665_corpse_is_not_in_bag():
    def boost(corpse):
        eff = [custom_skill(3, effects=[(2526,)])] if corpse else [nop()]
        b = battle([spec(0, skills=[custom_skill(0, effects=[(1665, 1, 100)])], stats=ME), spec(0, skills=eff, stats=ME)])
        b.step(0, 0); return list(b.stages(0))[0]
    assert boost(False) == 1
    assert boost(True) == 1, boost(True)               # 尸骸不在“出战阵容”里


def test_832_corpse_is_not_in_bag():
    def dmg(corpse):
        eff = [custom_skill(3, effects=[(2526,)])] if corpse else [nop()]
        b = battle([spec(QIAOLIE, skills=[hit()], stats=ME), spec(0, skills=eff, stats=ME)])
        h = b.hp(1); b.step(0, 0); return h - b.hp(1)
    assert dmg(False) > 0
    assert dmg(True) == dmg(False), (dmg(False), dmg(True))


def crack(vera=False, gone=False):
    b = battle(with_vera(vera, spec(0, skills=[nop()], stats=ME), spec(SHENLUO, stats=ME)), [hit(900)])
    if gone:
        b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set('gone', 1, 0, 1)
    b.set_hp(0, 1); b.step(0, 0); assert b.hp(0) <= 0
    return b.fx(1, X_CRACK)


def test_1394_crack_muted_by_vera():
    assert crack()
    assert not crack(vera=True)


def test_1394_crack_gone_with_vanished_shenluo():
    assert crack()
    assert not crack(gone=True)


def test_1806_sync_muted_by_vera():
    def mx(vera):
        b = battle(with_vera(vera, spec(DAJIE, skills=[nop()], stats=ME), spec(0, skills=[nop()], stats=(500, 300, 200, 300, 200, 300))))
        b.step(6, 0); return b.get('hpmax', 0)
    assert mx(False) == 1000, mx(False)
    assert mx(True) == 500, mx(True)


def test_1547_leave_mark_muted_by_vera():
    def mark(vera):
        b = battle(with_vera(vera, spec(SHENGHUA, skills=[nop()], stats=ME), spec(0, stats=ME)))
        b.step(6, 0); return b.fx(1, X_EXEC)
    assert mark(False)
    assert not mark(True)


def test_1664_death_gift_muted_by_vera():
    def next_hp(vera):
        b = battle(with_vera(vera, spec(CANGXING, skills=[nop()], stats=ME), spec(0, skills=[nop()], stats=ME)), [hit(1), hit(900, 2)])
        b.set_hp(0, 200, 1); b.step(0, 0); b.set_hp(0, 1); b.step(0, 1); assert b.hp(0) <= 0
        b.step(6, N); return b.hp(0)
    assert next_hp(False) == 1000, next_hp(False)
    assert next_hp(True) == 200, next_hp(True)


def test_2055_narrate_muted_by_vera():
    def arc(vera):
        b = battle(with_vera(vera, spec(0, skills=[nop()], stats=ME), spec(LOKI, stats=ME)), [hit(20)])
        b.step(0, 0); return b.fx(1, X_ARC)
    assert arc(False)
    assert not arc(True)


def test_next_pet_gifts_muted_by_vera():
    for pid in (4462, 4658):                                       # 月华、库比：按大姐、乌拉、苍星同一写法类推
        def got(vera):
            b = battle(with_vera(vera, spec(pid, skills=[nop()], stats=ME), spec(0, skills=[nop()], stats=ME)))
            b.step(0, 0)
            if pid == 4658: b.set_status(0, '中毒', 3); b.op('inflict', 0, 0, 2)
            b.step(6, 0); return b.get('cover', 0) > 0 or bool(b.statuses(0))
        assert got(False), pid
        assert not got(True), pid
