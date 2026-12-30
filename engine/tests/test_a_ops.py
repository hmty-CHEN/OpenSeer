"""engine 1.2.1：按作者回答第 1 批第 3 份逐条核对（docs/复核/a_ops.md）。"""
from seer_env import Battle, custom_skill, spec

ST = (1000, 300, 200, 300, 200, 300)
SLOW = (1000, 300, 200, 300, 200, 50)


def mk(mp=0, eff=(), power=0, cat='属性', adv=0, fs=SLOW, foes=(), crit=0):
    a = custom_skill(0, cat, power, effects=list(eff), **({'crit': crit} if crit else {}))
    nop = custom_skill(3, '属性', 0)
    kw = {'adv': adv} if adv else {}
    mine = spec(mp, skills=[a, nop], stats=ST, **kw)
    return Battle([mine], [spec(0, skills=[nop], stats=fs), *foes], det=True, seed=1)


def lost(b, side=1):
    return b.get('hpmax', side) - b.hp(side)


# ── 833（rpid 220787579392，2024-05-10；cv40778673，2025-02-21）：未击败吸血打不死人 ──
def test_833_cannot_kill():
    b = mk(eff=[(833, 3)]); b.set_hp(1, 100); b.step(0, 0)
    assert b.hp(1) == 1


# ── 月亮按实际恢复量（rpid 223703869104，2024-05-29；opus936805394643157064）──
def test_1239_uses_healed():
    b = mk(eff=[(1239, 1, 2)]); b.set_hp(0, 400); b.step(0, 0)
    assert b.hp(0) == 1000 and lost(b) == 600


def test_799_uses_healed():
    b = mk(eff=[(799, 3, 2)]); b.set_hp(0, 990); b.step(0, 0)
    assert lost(b) == 10


def test_1323_uses_healed():
    ref = mk(eff=[], power=200, cat='物理', crit=16); ref.step(0, 0); atk = lost(ref)
    b = mk(eff=[(1323, 50)], power=200, cat='物理', crit=16); b.set_hp(0, 990); b.step(0, 0)
    assert lost(b) == atk + 10


def moon(pet, adv=0, fs=SLOW, prep=None, turns=1):
    b = mk(pet, adv=adv, fs=fs)
    for _ in range(turns - 1):
        b.step(1, 0)
    if prep: prep(b)
    hp = b.hp(1)
    b.set_hp(0, b.get('hpmax', 0) - 10); b.step(0, 0)
    return hp - b.hp(1)


def test_1606_uses_healed():
    assert moon(4387, prep=lambda b: b.set('pp', 0, 0, -1, 1)) == 10


def test_792_uses_healed():
    assert moon(3482) == 10


def test_1816_uses_healed():
    assert moon(3763) == 10


def test_2062_uses_healed():
    assert moon(4875) == 10


def test_722_uses_healed():
    assert moon(3407, prep=lambda b: b.set_status(1, '失神', 3)) == 10


def boosted(pet, adv=0, **kw):
    """星赎让恢复效果提升 30%：按实际恢复量的月亮粉跟着变大（体力压得很低，不受上限截断）。"""
    b = mk(pet, adv=adv, **kw); b.step(1, 0); ref = b.save(); hp = b.hp(1); out = []
    for st in (False, True):
        b.load(ref); b.set_hp(0, 100)
        if st: b.set_status(0, '星赎', 3)
        b.step(0, 0); out.append(hp - b.hp(1))
    return out


def test_1756_uses_healed():
    plain, up = boosted(3724, adv=1)
    assert up > plain, (plain, up)


def test_993_and_1769_use_healed():
    big = (1200, 300, 200, 300, 200, 50)
    assert moon(3716, fs=big) == 10
    assert moon(3716, adv=1, fs=big) == 10


def test_1356_and_2051_use_healed():
    for adv in (0, 1):
        b = mk(4125, power=1, cat='物理', adv=adv)
        b.step(1, 0); hp = b.hp(1); ref = b.save()
        b.set_hp(0, b.get('hpmax', 0)); b.step(0, 0); full = hp - b.hp(1)       # 满体力：恢复 0，没有月亮
        b.load(ref); b.set_hp(0, b.get('hpmax', 0) - 10); b.step(0, 0)
        assert hp - b.hp(1) == full + 10, (adv, full, hp - b.hp(1))


def test_832_uses_healed():
    plain, up = boosted(3524, power=1, cat='物理')
    assert up > plain, (plain, up)


def test_1149_uses_healed():
    nop = custom_skill(3, '属性', 0); hit = custom_skill(1, '物理', 350)
    b = Battle([spec(3880, skills=[nop], stats=ST)], [spec(0, skills=[hit], stats=SLOW)], det=True, seed=1)
    b.step(0, 0)
    assert b.get('shield', 0) == 0 or b.get('cover', 0) == 0, '护盾、护罩至少一个要被打掉'
    assert b.hp(0) == b.get('hpmax', 0) and 0 < lost(b) < b.get('hpmax', 0) // 3, lost(b)


# ── 海瑟薇锁血早于闪光皮神的神羽（rpid 255947864305，2025-03-01；257113499697，2025-03-16）──
def test_836_before_feather():
    nop = custom_skill(3, '属性', 0)
    b = mk(3529, foes=[spec(4732, skills=[nop], stats=SLOW)])
    b.set_hp(0, 400); b.step(1, 0)
    assert b.hp(1) == b.hp(1, 1) > 350, (b.hp(1), b.hp(1, 1))     # 先锁到 350（低于一半），神羽再把体力抬到皮神的值
