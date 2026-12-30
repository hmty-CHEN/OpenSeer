"""第 6 批交叉核对后改正的判定（docs/核对/第6批_E1.md、第6批_E2.md），以及官方 2026-11-13 对粉转真、无法附加异常的改动。"""
from seer_env.data import ST
from test_a2 import S, hit, NOP, N, ME, FOE, mk, lost
from test_check_a import own

SLOW, FAST, BIG = (1000, 300, 200, 300, 200, 50), (1000, 300, 200, 300, 200, 300), (9000, 300, 200, 300, 200, 100)
IMM_PINK, NOHARM, SEAL_ANY = 4126, 4804, 4012
DIE = (1212, 1, 1, 0)                                                                  # 消耗自身全部体力：让攻击在 0 血时继续结算


# ───── 粉转真的三种判定（cv53904653，2026-11-13） ─────
def conv(eff, prep=lambda b: None, turns=1):
    b = mk(0, [S(eff)], fsk=[NOP], fstats=BIG); b.set('pp', 1, 1, -1, 0); prep(b); h = b.hp(1); [b.step(0, N) for _ in range(turns)]; return b.get('true_taken', 1)

def test_not_received_counts_cover_resist_and_immunity():
    e = (1668, 100)                                                                    # “若对手未受到固定伤害则额外附加等量的真实伤害”
    assert conv(e) == 0
    for prep in (lambda b: b.op('turns_fx', 1, IMM_PINK, 3), lambda b: b.set('r_fix', 100, 1), lambda b: b.set('cover', 30000, 1)): assert conv(e, prep) > 0

def test_immune_only_checks_immunity():
    e = (1693, 2, 10, 77)                                                              # “对手免疫百分比伤害时额外附加真实伤害”
    assert conv(e, lambda b: b.op('turns_fx', 1, IMM_PINK, 3)) == 77
    for prep in (lambda b: None, lambda b: b.set('r_pct', 100, 1), lambda b: b.set('cover', 30000, 1)): assert conv(e, prep) == 0

def test_cannot_deal_never_converts():
    """施加方无法造成固定、百分比伤害时，三种粉转真目前都不触发（作者注明后续可能会修）。"""
    for e in ((1668, 100), (1693, 2, 10, 77)): assert conv(e, lambda b: b.op('turns_fx', 0, NOHARM, 3)) == 0

def test_retained_one_hp_is_received():
    b = mk(0, [S((1668, 100))], fsk=[NOP]); b.set('pp', 1, 1, -1, 0); b.op('count_fx', 1, 4422, 9); b.set_hp(1, 1); b.step(0, N); assert b.get('true_taken', 1) == 0 and b.hp(1) == 1


# ───── 无法附加异常 = 不执行附加（opus1270042050195095561） ─────
def test_cannot_inflict_is_not_an_attempt():
    b = mk(0, [hit((1889, 100, ST['疲惫'], 150), power=10)], fsk=[NOP], fstats=BIG); b.op('turns_fx', 0, NOHARM, 3); b.step(0, N)
    assert not b.status(1, '疲惫') and b.get('true_taken', 1) == 150                    # “未触发”照常


# ───── 强制执行：效果照常，因无效归零的攻击伤害不恢复 ─────
def test_forced_execution_keeps_zero_damage():
    b = own(1809, [hit((1068, 3), (585, 1, 0, 0, 0, 0, 0))], fsk=[NOP], stats=FAST, fstats=BIG); b.op('count_fx', 0, SEAL_ANY, 1); b.step(0, N)
    assert b.stages(0)[0] == 1 and b.get('atk_dealt', 0) == 0
    b.step(0, N); assert b.get('atk_dealt', 0) > 0


# ───── 0 血时的主动续航 ─────
def zero(sm, *eff, prep=lambda b: None, power=100, **kw):
    b = own(sm, [hit(DIE, *eff, power=power)], fsk=[NOP], stats=FAST, fstats=BIG, team=(0,), **kw); prep(b); b.step(0, N); return b

def test_active_drain_at_zero_hp():
    for sm in (777, 310, 1436, 1668, 1809): b = zero(sm); assert b.get('dead', 0, 0) == 0 and b.hp(0) > 0, sm

def test_1851_drain_at_zero_hp():
    b = own(1851, [hit(power=10), hit(DIE)], fsk=[NOP], stats=FAST, fstats=BIG, team=(0,)); b.step(0, N); b.step(0, N); b.step(1, N); assert b.get('dead', 0, 0) == 0 and b.hp(0) > 0      # 前两次必定致命一击，第 3 次才吸取

def test_2110_blood_moon_at_zero_hp():
    b = zero(2110, prep=lambda b: b.op('count_fx', 0, 5401, 9)); assert b.get('dead', 0, 0) == 0 and b.hp(0) >= 900

def test_819_low_hp_drain_at_zero_hp():
    b = zero(819); assert b.get('dead', 0, 0) == 0 and b.hp(0) > 0                      # 回合开始时体力低于对手：使用后吸取 1/3


# ───── 魂印和已挂上的回合类效果不受“命中效果失效”影响（cv34855856） ─────
def test_soulmark_ignores_fx_off():
    def dmg(sm, seed, off):
        b = own(sm, [hit()], fsk=[NOP], stats=FAST, fstats=BIG, det=False, seed=seed); b.set_status(0, '中毒', 3); off and b.op('count_fx', 1, 4237, 3); b.step(0, N); return b.get('atk_dealt', 0)
    assert max(dmg(912, k, True) for k in range(12)) > 2 * min(dmg(912, k, True) for k in range(12))


# ───── 其余改正 ─────
def test_2229_retriggers_when_dispelled():
    """2229 自己被消除的那一下也要触发登场效果（重新激活领域）。"""
    b = own(1580, [S((2229, 3)), NOP], fsk=[S((180,)), NOP], stats=FAST); b.step(0, N); b.step(N, N); left = b.fx_turns(0, 5430)
    b.step(N, 0); assert not b.fx(0, 2229) and not b.fx(0, 5449) and b.fx_turns(0, 5430) > left - 1, left

def test_940_counts_seal_times():
    for eid in (5421, 695): b = mk(0, [S((940, 1, 1))], fsk=[NOP]); b.op('count_fx', 0, eid, 5); b.step(0, N); assert b.stages(0)[0] == 2, eid
    b = mk(0, [S((940, 1, 1))], fsk=[NOP]); b.set_status(1, '失神', 3); b.step(0, N); assert b.stages(0)[0] == 2
    b = mk(0, [S((940, 1, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0)[0] == 1

def test_1889_2418_need_invalid():
    """命中效果失效不是“技能无效”。"""
    b = mk(0, [hit((2418,))], fsk=[NOP], fstats=BIG); b.op('count_fx', 0, SEAL_ANY, 1); b.step(0, N); assert b.get('shield', 0) == 3000
    b.step(0, N); assert b.get('shield', 0) == 3000

def test_2050_low_hp_foe_survives():
    """时空交错按结算出的 1000 判断：残血对手被打死后随即恢复 1000（cv44971395“允许对手 0 血触发”）。"""
    b = own(2050, [NOP], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(1, 150); b.step(0, 0); assert b.hp(1) == 1000 and b.hp(0) == 8000

def test_1751_own_cover_only():
    """只有魂印给的那层护罩能续效果；击败对手刷新到 300，不叠加。"""
    b = own(1751, [NOP], fsk=[NOP, S((29, 600))], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.step(0, 1); assert b.get('cover', 0) == 0
    b.set('cover', 200, 0); b.step(0, 0); assert b.get('w', 0, -1, 1) == 0 and b.get('w', 0, -1, 0) == 1     # w0=上次生效的回合：别的护罩续不上

def test_1547_no_sword_after_recast():
    b = own(1547, [NOP], fsk=[NOP], stats=FAST); b.set('v', 1, 0, -1, 0); b.op('turns_fx', 0, 1758, 3); b.step(0, 0); assert not b.fx(0, 5526)

def test_1547_revive_refills_pp():
    b = own(1547, [NOP], fsk=[hit(power=2000), NOP], stats=FAST, team=(0,), fteam=(0,)); b.set('pp', 1, 0, 0, 0); b.step(0, 0); b.step(6, N); b.set_hp(1, 1); b.set_status(1, '中毒', 3); b.step(N, 1)
    assert b.get('dead', 0, 0) == 0 and b.get('pp', 0, 0, 0) == b.get('ppmax', 0, 0, 0)

def test_1948_hpmax_returns_after_switch():
    b = own(1948, [hit((2275,), power=10), NOP], fsk=[NOP], stats=FAST, fstats=BIG, fteam=(0, 0)); b.step(1, 0); assert b.get('hpmax', 1) == 9000
    b.step(0, 6); b.step(1, 7); b.step(1, N); assert all(b.get('hpmax', 1, i) == b.get('hpmax0', 1, i) for i in range(3))

def test_1948_borrows_mortarion_as_own_appear():
    b = own(1948, [hit(power=30000), NOP], fsk=[NOP], stats=FAST, team=(4541,), fteam=(0,)); b.step(0, 0); assert b.get('cover', 0) == 0 and b.fx(0, 5522)

def test_1948_souls_from_official_list():
    b = own(1948, [NOP], fsk=[NOP], stats=FAST, team=(2987, 3941)); b.step(0, 0); assert b.get('w', 0, -1, 0) == 2      # 重生之翼、混沌暗王（官方 2025-04-11）
