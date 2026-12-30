"""官方修复记录逐条核对时查出或补上的场景（docs/机制/08_官方修复记录.md）。"""
from seer_env import *
from seer_env import custom_skill
from seer_env.data import ROSTER

N = 11
ME = (1000, 300, 200, 300, 200, 100)
FAST = (1000, 300, 200, 300, 200, 300)


def heal_after_reflect(hp):
    """927 回合内：出手时被对手的反弹固伤打到 0，行动结束仍应恢复最大体力的 1/3。返回 (我方体力, 是否 927 在场)。"""
    k = custom_skill(0, effects=[(927, 4, 3, 2)]); atk = custom_skill(1, '物理', 1)
    foe = [custom_skill(2, effects=[(1085, 5, 30000, 500)]), custom_skill(3)]
    b = Battle([spec(0, skills=[k, atk], stats=ME), spec(0, stats=ME)], [spec(0, skills=foe, stats=FAST), spec(0)])
    b.step(0, 0)
    on = b.fx(0, 927)
    b.set_hp(0, hp); b.step(1, 1)
    return b.hp(0), on


def test_927_alive():
    hp, on = heal_after_reflect(600)
    assert on and hp > 100, ('对照：存活时受 500 固伤后回血', hp, on)


def test_927_heals_at_zero_hp():
    """官方 2026-11-06（opus1267541640488157200）：该效果体力为 0 时也要能恢复。"""
    hp, on = heal_after_reflect(100)
    assert on and hp > 0, ('0 体力时应回复', hp, on)


def dilu(foe_hp):
    miss = custom_skill(0, '物理', 100, acc=0, must=False)
    b = Battle([spec(4903, skills=[miss], stats=ME)], [spec(0, skills=[custom_skill(1)], stats=FAST)])
    b.set_hp(0, 1); b.set_hp(1, foe_hp); b.step(0, 0)
    return b.hp(0)


def test_2090_full_foe():
    assert dilu(1000) == 1000, '对照：对手满体力时能回满'


def test_2090_drains_current_hp_not_max():
    """官方 2026-05-22（opus1205180837042061335）：“吸取对手体力值”不是吸取最大体力。对手剩 300 时只该回约 300。"""
    hp = dilu(300)
    assert 1 < hp <= 301 + 1, ('应按对手当前体力 300', hp)


def test_revive_after_round_end_true():
    """官方 2025-03-28：希拓回合结束后的真实伤害击败重生之翼，重生之翼仍能复活队友。"""
    b = Battle([spec(2987, skills=[custom_skill(0)], stats=ME), spec(0, stats=ME), spec(0, stats=ME)],
               [spec(next(k for k, p in PETS.items() if p.get("soulmark") == 1829), skills=[custom_skill(1)], stats=FAST)])
    b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set_hp(0, 140); b.set_status(0, "烧伤", 5)
    b.step(0, 0); b.step(0, 0)
    assert '复活' in b.full and b.hp(0, 1) > 0, (b.hp(0), b.hp(0, 1), b.full[-900:])


def test_yuhui_after_death():
    """官方 2026-05-08 / 05-15：梅赫维特阵亡下场后，下只精灵首回合免疫并反弹异常。"""
    foe = custom_skill(1, effects=[(936, 50, 6, 2)]); hit = custom_skill(2, '特殊', 900)
    b = Battle([spec(4853, skills=[custom_skill(0)], stats=ME), spec(0, skills=[custom_skill(0)], stats=ME)], [spec(0, skills=[foe, hit], stats=FAST)])
    b.step(0, 0); b.set_hp(0, 1); b.step(0, 1)
    b.step(6, N)
    b.op('inflict', 0, 6, 2)
    assert b.status(0, '害怕') == 0, ('应免疫', b.statuses(0))


# ───── 登场、下场 ─────
PID = {p['soulmark']: p['id'] for p in ROSTER['pets'] if p and p.get('soulmark')}
QUICK, WEAK = (1000, 300, 200, 300, 200, 300), (900, 100, 200, 100, 200, 100)
KEERDE, XUANWU, LEIYI, NULEI = 3886, 4995, 4946, 4765


def nop():
    return custom_skill(7)


def test_sushuang_voluntary_switch_is_expel_under_xuanwu():
    """肃霜之禁“触发或自身主动下场后减少200”；玄武存活于背包时主动下场视为驱逐，不该减。"""
    def run(xuanwu, switch=True):
        cap = custom_skill(1, effects=[(2266, 100)])                     # 给对手附加 200 点肃霜之禁
        big = custom_skill(2, '物理', 900)
        foes = [spec(0, skills=[nop()], stats=WEAK), spec(0, skills=[big], stats=(900, 900, 200, 900, 200, 100)),
                spec(XUANWU, skills=[nop()], stats=WEAK, adv=1) if xuanwu else spec(0, stats=WEAK)]
        b = Battle([spec(0, skills=[cap, nop()], stats=(30000, 300, 200, 300, 200, 300))], foes)
        if xuanwu:
            assert b.get('sm', 1, 2) == 2144
        b.step(0, 0); assert b.fx(1, 4447)
        b.step(1, 6 if switch else 0); assert b.get('act', 1) == int(switch)
        return b.fx(1, 4447)

    assert run(False, switch=False)                                      # 对照：不下场，肃霜保留
    assert not run(False)                                                # 对照：正常主动下场 200-200，消失
    assert run(True), '玄武在场时的主动下场应视为驱逐，肃霜之禁不应减少'


def test_leiyi_stolen_thunder_not_kept_off_field():
    """作者 2026-10-25：“万雷偷怒雷的雷辰下场保留吗 || 不保留”。"""
    b = Battle([spec(LEIYI, skills=[nop()], stats=QUICK, adv=1), spec(0, skills=[nop()], stats=QUICK)],
               [spec(NULEI, skills=[nop()], stats=WEAK, adv=1)])
    assert b.get('sm', 0) == 2146 and b.get('sm', 1) == 1966
    b.set('v', 3, 1, 0, 0)                                               # 怒雷已点亮 3 颗
    b.step(0, 0)
    assert b.get('v', 0, 0, 0) == 3 and b.get('v', 1, 0, 0) == 0          # 对照：回合开始转化为自身雷辰
    b.step(0, 0)
    assert b.get('v', 0, 0, 0) == 3                                       # 对照：在场时保留
    b.step(6, 0); b.step(5, 0)
    assert b.get('act', 0) == 0
    assert b.get('v', 0, 0, 0) == 0, ('下场再上场后雷辰仍在', b.get('v', 0, 0, 0))


def test_1935_reflects_with_immunity_present():
    """免疫并反弹：身上另有次数免控时，不管谁先挂都要反弹（和其他弹控一致）。"""
    for order in ((0, 1), (1, 0)):
        k = [custom_skill(0, effects=[(1935, 1)]), custom_skill(1, effects=[(1440, 1)]), nop()]
        b = Battle([spec(0, skills=k, stats=QUICK)], [spec(0, skills=[nop()], stats=WEAK)])
        for i in order: b.step(i, N)
        b.op('inflict', 1, 6, 2); assert b.status(0, '害怕') == 0 and b.status(1, '害怕') > 0, order


def test_2050_damage_has_no_source():
    """时空交错的 1000 固伤是无来源伤害：自身的威怯、黑幕、宙变之殢都不减它（作者 2026-04-17）。"""
    for fx in (0, 4161, 5111, 4540):
        b = Battle([spec(PID[2050], skills=[nop()], stats=(999, 100, 300, 100, 300, 500))], [spec(0, skills=[nop()], stats=(2000, 100, 300, 100, 300, 100))])
        if fx == 4540: b.op('count_fx', 0, fx, 3, 1)
        elif fx: b.op('turns_fx', 0, fx, 3)
        b.step(0, 0); assert '[1] 受到固定伤害 1000' in b.log, fx


def test_2265_ignores_speed_drop():
    """王·霜祲霞罚：有 1 道寂杀之魄时无视自身能力下降，含速度（官方 2025-06-20）。"""
    for v, first in ((0, 1), (1, 0)):
        b = Battle([spec(3886, adv=1, skills=[custom_skill(0, '物理', 60, [(2265,)])], stats=QUICK)], [spec(0, skills=[nop()], stats=WEAK[:5] + (WEAK[5] + 60,))])
        b.set_stages(0, [0, 0, 0, 0, -6, 0]); b.set('v', v, 0, 0, 0); b.step(0, 0); assert b.get('first') == first, v


def test_untriggered_when_condition_fails():
    """带前置条件的“未触发则”：前置不成立时整条不执行（2026-12-28 实战：1256、1436、1485、1679 等 9 个效果都是；1092、1401、1570、1799 按同一读法）。1353 是持续效果，使用时没有触发就算。"""
    foe = custom_skill(4, effects=[(576, 4, 300)])
    for fx, kept in (([], True), ([(1353, 3, 100, 6)], False)):
        b = Battle([spec(0, skills=[custom_skill(0, '物理', 100, fx)], stats=WEAK)], [spec(0, skills=[foe], stats=QUICK)])
        b.step(0, 0); assert bool(b.fx(1, 576)) == kept
    b = Battle([spec(0, skills=[custom_skill(0, '物理', 100, [(1401, 100, 1, 2)])], stats=QUICK)], [spec(0, skills=[nop()], stats=WEAK)])
    b.step(0, 0); assert not b.fx(0, 58) and not b.status(1, '中毒')


def test_1600_checks_attacker_type():
    """圣谕之风·岚：“非本系”看出招精灵自己的系别（cv40566800）；技能改系别不影响。"""
    ty = {t[1]: i for i, t in enumerate(ROSTER['types']) if t}
    for pet, own in ((3056, '战斗'), (4648, '水'), (4661, '普通')):
        for t, hurt in ((own, True), ('圣灵', False)):
            b = Battle([spec(pet, skills=[custom_skill(1, '物理', 100, type=ty[t])], stats=(3000, 300, 200, 300, 200, 300))], [spec(4376, skills=[nop()], stats=(3000, 300, 200, 300, 200, 100))])
            b.step(0, 0); assert (b.hp(1) < 3000) == hurt, (pet, t)


def test_switch_lock_binds_foe():
    """“对手 n 回合内无法主动切换”绑定在场那只：它倒下后替补不再被锁（作者 2025-06-10）。"""
    for fx in ((2227, 5), (2367, 1, 5, 3), (1478, 5)):
        k = [custom_skill(2, effects=[fx]), custom_skill(4, '物理', 999)]
        b = Battle([spec(0, skills=k, stats=(3000, 2000, 200, 300, 200, 300))] * 3, [spec(0, skills=[nop()], stats=WEAK)] * 3)
        b.op('inflict', 1, 0, 100, 4); b.op('boost', 1, 0, 1)
        free = lambda: any(5 <= x <= 10 for x in b.legal(1))
        b.step(0, 0)
        if fx[0] != 1478: assert not free(), fx
        b.step(1, 0); b.step(N, [x for x in b.legal(1) if 5 <= x <= 10][0]); assert free(), fx
