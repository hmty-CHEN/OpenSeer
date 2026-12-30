"""第三批作者回答核对与实战录像修正（engine/docs/复核/c_第三批.md）。每条注明依据与日期。"""
from seer_env import *
from seer_env import custom_skill

A = (3000, 300, 200, 300, 200, 300)
D = (3000, 300, 200, 300, 200, 100)


def nop():
    return custom_skill(0)


def duel(my, their=None, **kw):
    a = spec(skills=my, stats=A, **kw)
    return Battle([a, spec(0, stats=A)], [spec(skills=their or [nop()], stats=D)])


# ───── 恢复体力并造成等量伤害：按实际恢复量（2026-12-28 实战录像） ─────
def moon(effect, hurt, pre=False, **kw):
    """我方缺 hurt 点体力时用带 effect 的属性技能，返回 (回血量, 对手掉血量)。pre=True 表示回合类：先开，下回合再出手。"""
    k = custom_skill(1, effects=[effect]); b = duel([k, nop()], **kw)
    if pre: b.step(0, 0)
    b.set_hp(0, 3000 - hurt); b.set_hp(1, 3000); b.step(1 if pre else 0, 0)
    return b.hp(0) - (3000 - hurt), 3000 - b.hp(1)


def check_moon(effect, pre=False, hurt=100, full=0):
    got, dmg = moon(effect, 0, pre)
    assert (got, dmg) == (0, full), ('满血', effect, got, dmg)
    got, dmg = moon(effect, hurt, pre)
    assert (got, dmg) == (hurt, hurt), ('缺血', effect, got, dmg)


def test_moon_1005():
    check_moon((1005, 4))


def test_moon_532():
    check_moon((532, 5, 3), pre=True)


def test_moon_1065():
    check_moon((1065, 5, 4, 3), pre=True)


def test_moon_997():
    k = custom_skill(1, effects=[(997, 1, 3)]); b = duel([k])      # 低于 1/1 时恢复 1/3
    b.set_hp(0, 2900); b.step(0, 0)
    assert (b.hp(0), 3000 - b.hp(1)) == (3000, 100), (b.hp(0), b.hp(1))


def test_moon_1875_low_double_keeps_base_damage():
    """1875 只翻倍恢复：伤害不超过未翻倍值，也不超过实际恢复量。"""
    check_moon((1875, 5, 4, 3), pre=True)
    got, dmg = moon((1875, 5, 4, 3), 2500, pre=True)
    assert (got, dmg) == (1500, 750), (got, dmg)


def test_moon_1290():
    k = custom_skill(1, effects=[(1290, 3, 1)]); b = duel([k])
    b.set_hp(0, 2900); b.step(0, 0)
    assert 3000 - b.hp(1) == 100, b.hp(1)


def test_moon_1281():
    k = custom_skill(1, effects=[(1281,)]); b = duel([k])
    b.set('shield', 200, 0); b.step(0, 0)
    assert 3000 - b.hp(1) == 200, b.hp(1)            # 只有护盾量的固定伤害，满血没有百分比段


def test_moon_1135():
    k = custom_skill(1, effects=[(1135, 1)]); b = duel([k])
    b.set_hp(0, 2000); b.step(0, 0)
    assert (b.hp(0), 3000 - b.hp(1)) == (3000, 1000), (b.hp(0), b.hp(1))


def test_moon_1695():
    got, dmg = moon((1695, 5, 3, 4), 100, pre=True)
    assert (got, dmg) == (100, 100), (got, dmg)
    assert moon((1695, 5, 3, 4), 0, pre=True)[1] == 750      # 满血走另一分支：附加 1/4


def test_moon_1924():
    check_moon((1924, 5, 300), pre=True)


def test_moon_2282():
    check_moon((2282, 5, 3, 10), pre=True)


def test_moon_2099():
    atk = custom_skill(1, effects=[(2099, 5, 3)]); b = duel([atk, nop()], [nop()])
    b.step(0, 0); b.set_hp(0, 2900); b.set_hp(1, 3000); b.step(1, 0)
    assert 3000 - b.hp(1) == 100, b.hp(1)


def test_moon_2060():
    k = custom_skill(1, effects=[(2060, 5, 0, 0, 3)]); b = duel([k, nop()])
    b.step(0, 0); b.set_hp(0, 2900); b.set_hp(1, 3000); b.step(1, 0)
    assert 3000 - b.hp(1) == 100, b.hp(1)


# ───── 同源护盾只刷新不叠加（2026-12-28 实战录像；rpid 304687014657，2026-07-03） ─────
def shield_twice(effect, other=0):
    k = custom_skill(1, effects=[effect]); b = duel([k])
    b.set('shield', other, 0); b.step(0, 0); x = b.get('shield', 0); b.step(0, 0)
    return x, b.get('shield', 0)


def test_same_source_shield_refresh():
    for eff in [(1751, 500, 100, 0, 0), (847, 500), (1752, 500, 1, 1), (1753, 500, 3), (1754, 500, 1, 1), (1661, 500, 0, 0),
                (1387, 500, 1), (2542, 500, 1, 1)]:
        assert shield_twice(eff) == (500, 500), (eff, shield_twice(eff))
        assert shield_twice(eff, 200) == (700, 700), ('别的来源照常叠加', eff, shield_twice(eff, 200))


def soul(pet, sm, their=None):
    b = Battle([spec(pet, skills=[nop()], stats=A), spec(0)], [spec(0, skills=their or [nop()], stats=D)])
    assert b.get('sm', 0) == sm, b.get('sm', 0)
    return b


def block_heal(b):
    b.op('turns_fx', 1, 4524, 5)      # 对手挂“我方恢复量减少 100%”


def test_moon_1005_healing_blocked():
    k = custom_skill(1, effects=[(1005, 4)]); b = duel([k])
    block_heal(b); b.set_hp(0, 2000); b.step(0, 0)
    hm = b.get('hpmax', 0); assert (b.hp(0), b.hp(1)) == (2000, 3000 - min(hm // 4, hm - 2000)), (b.hp(0), b.hp(1))   # 自己不回，伤害照打（ 实战）
    b = duel([k]); block_heal(b); b.set_hp(0, hm - 7); b.step(0, 0); assert b.hp(1) == 3000 - 7                           # 溢出的不算


def test_moon_soulmark_1427():
    for blocked in (False, True):
        b = soul(4208, 1427)
        if blocked: block_heal(b)
        hm = b.get('hpmax', 0); b.set_hp(0, hm // 2 - 100); b.step(0, 0)
        got = b.hp(0) - (hm // 2 - 100)
        assert (got, 3000 - b.hp(1)) == ((0, 0) if blocked else (hm // 3, hm // 3)), (blocked, got, b.hp(1), b.log)


def test_moon_soulmark_1954():
    for blocked in (False, True):
        b = soul(4750, 1954)
        if blocked: block_heal(b)
        hm = b.get('hpmax', 0); b.set_hp(0, 100); b.step(0, 0)
        got = b.hp(0) - 100
        assert (got, 3000 - b.hp(1)) == ((0, 0) if blocked else (2 * (hm // 3), 2 * (hm // 3))), (blocked, got, b.hp(1), b.log)


def test_round_start_shield_not_stacked_1149():
    b = soul(3880, 1149)
    b.step(0, 0); b.step(0, 0)
    assert (b.get('shield', 0), b.get('cover', 0)) == (300, 300), (b.get('shield', 0), b.get('cover', 0))


def test_shield_1973_replaced_by_smaller():
    """rpid 262906612225（2025-05-27）：新盾罩刷掉旧的。"""
    b = soul(4762, 1973)
    hm = b.get('hpmax', 0); b.set_hp(0, hm - 400); b.step(11, 0)
    assert (b.get('shield', 0), b.get('cover', 0)) == (200, 200), b.log
    b.set_hp(0, hm - 200); b.step(11, 0)
    assert (b.get('shield', 0), b.get('cover', 0)) == (100, 100), (b.get('shield', 0), b.get('cover', 0), b.log)


# ───── 第三批回答 ─────
def fight(my, their=None, det=True, seed=1, me=None, foe=None):
    a = spec(skills=my, **{'stats': A, **(me or {})}); d = spec(skills=their or [nop()], **{'stats': D, **(foe or {})})
    return Battle([a], [d], det=det, seed=seed)


def survived(kill_effect, trait, seeds, attacker=None):
    """对手带顽强时被打到 0 血后还站着的局数。"""
    n = 0
    for i in range(seeds):
        k = custom_skill(1, effects=[kill_effect]) if kill_effect else custom_skill(1, '物理', 200)
        b = fight([k], det=False, seed=i + 1, me=attacker, foe=dict(trait=trait, trait_lv=5)); b.set_hp(1, 10); b.step(0, 0)
        n += b.hp(1) > 0 and not b.over
    return n


def test_skill_kill_skips_tough():
    """rpid 303193406817（2026-06-19）：秒杀效果不会触发顽强、回神。"""
    assert survived(None, '顽强', 400) > 0
    assert survived((691, 100), '顽强', 400) == 0


def test_skill_kill_skips_refill():
    n = 0
    for i in range(400):
        b = fight([custom_skill(1, effects=[(691, 100)])], det=False, seed=i + 1, foe=dict(trait='回神', trait_lv=5)); b.set_hp(1, 10); b.step(0, 0)
        n += '特性·回神' in b.log
    assert n == 0, n


def test_trait_instakill_still_allows_tough():
    """rpid 205537063520（2024-01-30）：瞬杀特性仍可能被顽强、回神接住。"""
    hits = 0
    for i in range(6000):
        b = fight([custom_skill(1, '物理', 10)], det=False, seed=i + 1, me=dict(trait='瞬杀', trait_lv=5), foe=dict(trait='顽强', trait_lv=5))
        b.step(0, 0); hits += '特性·瞬杀' in b.log and '特性·顽强' in b.log
    assert hits > 0


def dmg_of(effects=(), gems=(), trait=0, prep=None, typ=1, stats=A):
    k = custom_skill(1, '物理', 100, effects=effects, type=typ)
    b = fight([k], me=dict(gems=gems, trait=trait, trait_lv=5 if trait else 0, stats=stats))
    if prep: prep(b)
    h = b.hp(1); b.step(0, 0)
    return h - b.hp(1)


def test_varied_power_drops_element_trait():
    """rpid 256259620721（2025-03-05）、251299061409（2025-01-08）：变威力时单属性增伤特性不生效。"""
    assert dmg_of(trait='叶绿') > dmg_of()
    assert dmg_of([(925, 50)], trait='叶绿') == dmg_of([(925, 50)])


def test_plus_zero_still_counts_as_varied():
    """rpid 280486000849（2025-11-13）、207396355344：“每层威力提升”即使 +0 层也算变威力。"""
    for eff in [(882, 20), (2377, 20), (2237, 20)]:
        assert dmg_of([eff], gems=('威力',), trait='叶绿') == dmg_of(), eff


def half_foe(b):
    b.set_hp(1, 1400)


def test_early_double_is_damage_multiplier():
    """rpid 194397754656（2023-11-14）、259297322417（2025-04-12）、224111830432（2024-06-01）：早期“威力翻倍”是伤害翻倍，宝石和单属性特性都保留。"""
    def burn_foe(b): b.set_status(1, '烧伤', 2)
    def para_foe(b): b.set_status(1, '麻痹', 2)
    def down_foe(b): b.set_stages(1, [0, 0, 0, 0, -1, 0])
    cases = [((2,), half_foe), ((96,), burn_foe), ((102,), para_foe), ((431,), down_foe), ((132,), lambda b: b.set_hp(0, 1000)), ((188,), para_foe)]
    base = dmg_of(gems=('威力',))
    for eff, prep in cases:
        dot = dmg_of(gems=('威力',), prep=prep) - base            # 异常状态自身的持续扣血另算
        got = dmg_of([eff], gems=('威力',), prep=prep) - dot
        assert got == 2 * base and dmg_of([eff], gems=('威力',), trait='叶绿', prep=prep) - dot > got, (eff, base, got, dot)


def test_513_double_keeps_gem():
    def burn_me(b): b.set_status(0, '中毒', 2)
    base = dmg_of(gems=('威力',)); got = dmg_of([(513,)], gems=('威力',), prep=burn_me)
    assert got == 2 * base, (base, got)


def test_1930_negative_priority_no_damage():
    """rpid 309862702961（2026-08-11）：看实际先制，负先制打不出伤害。"""
    for prio, some in ((0, True), (-1, False)):
        b = fight([custom_skill(1, '物理', 100, effects=[(1930, 1, 1, 5)], prio=prio)]); b.step(0, 0)
        assert (b.hp(1) < 3000) == some, (prio, b.hp(1))


def test_2268_weakness_as_strength_does_not_double():
    """rpid 292517434081（2026-03-09）：1874 的“下降视为提升”不让 2268 连击翻倍。"""
    def down_me(b): b.set_stages(0, [-1, 0, 0, 0, 0, 0])
    def up_me(b): b.set_stages(0, [0, 1, 0, 0, 0, 0])
    eff = [(2268, 2, 1, 1), (1874,)]
    plain = dmg_of(eff)
    assert dmg_of(eff, prep=up_me) > plain
    assert dmg_of(eff, prep=down_me) <= plain * 1.6, (plain, dmg_of(eff, prep=down_me))


def test_155_self_sleep_ignores_resist():
    """rpid 242922349921（2024-09-24）：155 的自身睡眠是老代码，不看免疫和抗性。"""
    k = custom_skill(1, effects=[(155, 2)]); b = fight([k], me=dict(status_res={'睡眠': 100})); b.set_hp(0, 10); b.step(0, 0)
    assert b.hp(0) == 3000 and b.status(0, '睡眠') > 0, (b.hp(0), b.status(0, '睡眠'))


def test_1141_rolls_control_once():
    """rpid 274621581281（2025-09-14）：连击控制只判一次，被抗性挡掉后不再重试。"""
    n = 0
    for i in range(400):
        k = custom_skill(1, '物理', 10, effects=[(1141, 5, 5, 100, 0, 10, 100, 0)])
        b = fight([k], det=False, seed=i + 1, foe=dict(status_res={'麻痹': 50})); b.step(0, 0)
        n += b.status(1, '麻痹') > 0
    assert 150 < n < 250, n


def test_1388_covers_current_and_next_turn():
    """rpid 283442995313、283443752305、283445056481（2025-12-15）：护罩消失后本回合和下回合对手攻击都无效。"""
    s = custom_skill(1, effects=[(1388, 30, 1)]); hurt_self = custom_skill(2, '物理', 80, effects=[(6, 1)])
    atk = custom_skill(3, '物理', 50)
    b = fight([s, hurt_self, nop()], [atk, nop()])
    b.step(0, 1); assert b.get('cover', 0) == 30
    b.step(1, 1); assert b.get('cover', 0) == 0
    h = b.hp(0); b.step(2, 0); assert b.hp(0) == h, b.log
    b.step(2, 0); assert b.hp(0) < h


def test_boost_trait_triggers_on_miss():
    """rpid 243298992529（2024-09-30）：被动属性提升特性在对手攻击未命中时也触发。"""
    miss = custom_skill(1, '物理', 80, acc=0, must=False); n = 0
    for i in range(300):
        b = fight([miss], det=False, seed=i + 1, foe=dict(trait='反击', trait_lv=5)); b.step(0, 0)
        n += b.stages(1)[0] > 0
    assert n > 0, n


# ───── 2026-12-28 实战录像：1040、混沌索伦森 728 ─────
def judgment(pct, their=None, hp=None):
    k = custom_skill(1, effects=[(1040, pct, 7, 1)]); b = duel([k], their)
    if hp: b.set_hp(1, hp)
    return b


def test_1040_boost_only_when_roll_fails():
    b = judgment(0); b.step(0, 0); assert b.stages(0) == [1] * 6, (b.stages(0), b.log)
    b = judgment(100); b.step(0, 0); assert b.stages(0) == [0] * 6 and b.status(1, '疲惫') > 0
    b = judgment(100, [custom_skill(2, effects=[(48, 5)], prio=3)]); b.step(0, 0)
    assert b.stages(0) == [1] * 6 and b.status(1, '疲惫') == 0, ('免疫也算未触发', b.stages(0), b.log)


def test_1040_nothing_on_kill():
    k = custom_skill(1, '物理', 200, effects=[(1040, 0, 7, 1)]); b = duel([k]); b.set_hp(1, 5); b.step(0, 0)
    assert b.stages(0) == [0] * 6, (b.stages(0), b.log)


def test_728_reduction_while_boosted():
    """处于能力提升状态时“未触发则减伤 50%”照样生效。"""
    b = Battle([spec(3414, skills=[nop()], stats=A)], [spec(0, skills=[nop()], stats=D)])
    assert b.get('sm', 0) == 728, b.get('sm', 0)
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.get('w', 0, -1, 1) == 1 and b.get('w', 0, -1, 0) == 0


def test_moon_1135_healing_blocked():
    k = custom_skill(1, effects=[(1135, 1)]); b = duel([k])
    block_heal(b); b.set_hp(0, 2000); b.step(0, 0)
    assert (b.hp(0), b.hp(1)) == (2000, 3000), (b.hp(0), b.hp(1))
