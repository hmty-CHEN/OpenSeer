"""官方每周更新公告里的判定修复（docs/机制/08_官方修复记录.md）。同一效果以日期最新的为准。"""
from test_a2 import S, hit, NOP, N, ME, FOE, mk, lost
from test_check_a import own, bound, PID
from test_check_b import SLOW, FAST

IMM_PINK, REFLECT_ST, IMM_DROP, FOE_PRIO = 4126, 191, 47, 4004
SP = 13311                                                                             # 圣光灵神SP


def test_1113_sp_damage_counts_as_lethal():
    """2026-11-13：灵神SP在场时造成的伤害视为致死伤害，能触发“受到致死伤害时”的效果并消耗次数；伤害本身照常扣。"""
    b = mk(SP, [S((1500, 1)), hit(power=10)], fsk=[NOP]); b.op('count_fx', 1, 4422, 2); b.step(1, N)
    assert b.fx_cnt(1, 4422) == 1 and 0 < lost(b, 1) < 200                             # 4422：下 n 次受到致死伤害时余 1 点
    b = mk(0, [hit(power=10)], fsk=[NOP]); b.op('count_fx', 1, 4422, 2); b.step(0, N); assert b.fx_cnt(1, 4422) == 2


def test_sp_mirror_penalty_nonlethal():
    """双方都是灵神SP：不致死的伤害也让对手变为神灵系、移除 1 项记录，并免疫这次伤害。"""
    b = mk(SP, [hit(power=10)], foe=SP, fsk=[NOP]); b.step(0, N); assert b.get('v', 1, -1, 0) == 3 and b.hp(1) == b.get('hpmax', 1)


def test_sp_bench_pierces_fixed_only():
    """场下的灵神SP移除 1 项记录后，己方在场精灵的固定伤害无视免疫，百分比要移除 2 项才无视。"""
    def go(v, sk):
        b = mk(0, [sk], fsk=[NOP], team=(SP,)); b.set('v', v, 0, 1, 0); b.op('turns_fx', 1, IMM_PINK, 5); b.step(0, N); return lost(b, 1)
    fix, pct = S((29, 100)), S((831, 10))
    assert go(4, fix) == 0 and go(3, fix) == 100 and go(3, pct) == 0 and go(2, pct) == 100


def test_sp_bench_pierces_status_and_drop():
    b = mk(0, [S((1035, 100, 6, 1, 100, 6))], fsk=[NOP], team=(SP,)); b.set('v', 1, 0, 1, 0); b.op('turns_fx', 1, 48, 5); b.step(0, N); assert b.status(1, '害怕') == 0
    b = mk(0, [S((1035, 100, 6, 1, 100, 6))], fsk=[NOP], team=(SP,)); b.set('v', 0, 0, 1, 0); b.op('turns_fx', 1, 48, 5); b.step(0, N); assert b.status(1, '害怕') > 0
    b = mk(0, [S((1035, 100, 6, 1, 100, 6))], fsk=[NOP], team=(SP,)); b.set('v', 0, 0, 1, 0); b.op('turns_fx', 1, REFLECT_ST, 5); b.step(0, N)
    assert b.status(1, '害怕') > 0 and b.status(0, '害怕') > 0                          # 免疫被无视、反弹照常：双方都进入
    b = mk(0, [S((1122, 1, 6))], fsk=[NOP], team=(SP,)); b.set('v', 1, 0, 1, 0); b.op('turns_fx', 1, IMM_DROP, 5); b.step(0, N); assert b.stages(1)[0] == -1


def test_1127_lead_shield_does_not_trigger_water():
    """2026-11-27：启灵元神首发时给自己的护盾不再触发水之掩藏；不是首发时照旧被取消。"""
    b = mk(PID[1246], [NOP], foe=0, fsk=[NOP], fteam=(PID[2125],)); b.step(N, N); assert b.get('shield', 0) > 0 and not b.fx(0, 4122)


def test_1120_rong_record_cleared():
    b = own(2149, [hit(power=10), NOP], team=(0,)); b.set('v', 250, 0, -1, 2); b.step(6, N); b.step(5, N); assert b.get('v', 0, -1, 2) == 0


def test_1113_huanyuan_prio_is_round_effect():
    """2026-11-13：源式光垒的先制-1 是回合类、绑定对手；对手换人后新上场的不受影响。"""
    b = own(2139, [NOP], fsk=[hit(power=300), NOP], fteam=(0,), fstats=SLOW); b.step(0, 0); assert lost(b, 0) > 300 and bound(b, 0, FOE_PRIO)
    b.step(0, 1); assert b.get('prio', 1) == -1


def test_0828_2548_both():
    b = mk(0, [hit((2548, 35, 35), power=1)], fsk=[NOP]); b.set_status(1, '烧伤', 3); b.step(0, N); assert b.get('pink_taken', 1) == 140 and b.get('true_taken', 1) >= 140


def test_0508_2472_bench_one_hp():
    """2026-05-08：场下 1 血精灵保留 1 点体力时算受到了伤害。"""
    b = own(2085, [S((2472,))], foe=0, fsk=[NOP], fteam=(0,)); b.set_hp(1, 1, 1); b.step(0, N); assert b.get('v', 0, -1, 0) == 0 and b.hp(1, 1) == 1


def test_0911_executor_sees_counted_immunity():
    """2026-09-11：沧岚、萨瑞卡会被执行者判定为拥有伤害免疫效果。"""
    for sm in (1014, 1474):
        b = own(2139, [NOP], foe=PID[sm], fsk=[NOP]); b.set('v', 9, 0, -1, 2); b.step(N, N); assert b.get('v', 0, -1, 0) < 5, sm
