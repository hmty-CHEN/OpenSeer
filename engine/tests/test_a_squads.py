"""按作者（新萌小山东）评论区回答逐条核对（第 1 批第 2 份）。每条注释写 rpid 和日期。"""
from seer_env import *
from seer_env import custom_skill
from seer_env import ST
from test_j1 import N, HIT, NOP, FAST, SLOW, mk, cs

SEAL_MARK, HOLY, EVIL = 5418, 4140, 4141


# rpid 297416668177（2026-04-26）、297622060305（2026-04-27）：属性技能转化为本系攻击的第五（奥菲、星魂）按转化后的系别算，萨特只锁 1/2
def test_sartre_converted_fifth_locks_half():
    custom_skill(1, '物理', 60); custom_skill(2, '属性', 0); custom_skill(3, '属性', 0)
    sk = [-102, -103, -104, -104, -103]
    huge = (3000, 300, 200, 9000, 200, 300)
    b = Battle([spec(4354, skills=sk, stats=(2000, 300, 200, 300, 200, 50))], [spec(4706, skills=sk, stats=huge)])
    b.step(N, 4)
    assert b.hp(0) == 1000


# rpid 297900263249（2026-04-30）、298105840097（2026-05-02）：教皇挡下暴击后对手改信自己，之后的暴击不再抵挡
def test_pope_blocks_crit_once_per_self_believer():
    b = mk(mp=4898, bench=1)
    custom_skill(1, '物理', 60, crit=16)
    h = b.hp(0); b.step(NOP, HIT)
    assert b.hp(0) == h
    b.step(NOP, HIT)
    assert b.hp(0) < h


# rpid 286005752353（2026-01-10）：伊芙“变容”的受伤回满是回血效果，允许 0 血触发
def test_1793_heals_from_zero():
    b = mk((1793, 1, 300), fs=(1000, 9000, 200, 300, 200, 50))
    b.step(0, HIT)
    assert b.hp(0) == 1000


# rpid 280389651777（2025-11-12）：效果 54 不论先后出手都持续当回合和下回合
def test_54_covers_next_round_when_first():
    base = mk(); h = base.hp(0); base.step(NOP, HIT); full = h - base.hp(0)
    b = mk((54, 1, 2))
    h = b.hp(0); b.step(0, HIT); d1 = h - b.hp(0)
    h = b.hp(0); b.step(NOP, HIT); d2 = h - b.hp(0)
    h = b.hp(0); b.step(NOP, HIT); d3 = h - b.hp(0)
    assert d1 < full and d2 == d1 and d3 == full


# rpid 296599713585（2026-04-18）：效果 1538 取对手的面板值，不受能力等级影响
def test_1538_uses_panel_value():
    b = mk((1538,), power=100, cat='特殊'); h = b.hp(1); b.step(0, N); d0 = h - b.hp(1)
    b = mk((1538,), power=100, cat='特殊'); b.set_stages(1, [0, 0, 6, 0, 0, 0]); h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) == d0


# rpid 298041992129（2026-05-01）：百鬼第五的场下固伤和在场一样能被增幅（星哲）
def test_ghost_bench_damage_is_amplified():
    b = mk((2472,), mp=4444, fbench=2)
    h = b.hp(1, 1); b.set_status(0, '星哲', 3); b.step(0, N)
    assert h - b.hp(1, 1) == 5


# rpid 267346667473（2025-07-12）：神羽给队友增加体力在“回合结束后”，晚于回合结束时
def test_feather_topup_after_turn_end():
    sk = cs()
    b = Battle([spec(4716, skills=sk, stats=FAST), spec(4732, skills=sk, stats=FAST)], [spec(0, skills=sk, stats=SLOW)])
    b.set_hp(0, 520); b.set_status(0, '麻痹', 3)
    b.step(N, N)
    assert b.hp(0) == 1000


# rpid 274417682849（2025-09-12）：堕落泰坦收到反弹回来的异常不能再弹，按未触发处理（回合末对手全属性-1）
def test_titan_bounced_status_counts_as_not_triggered():
    for s in range(20):
        custom_skill(1, '属性', 0, effects=[(191, 4)]); custom_skill(2, '属性', 0, effects=[(936, 100, 2, 1)])
        sk = [-102, -103]
        b = Battle([spec(3532, skills=sk, stats=SLOW)], [spec(0, skills=sk, stats=FAST)], det=False, seed=s)
        b.step(1, 0)
        assert b.stages(1) == [-1] * 6, s


# rpid 279601532385（2025-11-03）：神罗撒印记实际是出战效果（死亡换上时立刻撒）
def test_shenluo_scatters_on_send_out():
    sk = cs()
    b = Battle([spec(0, skills=sk, stats=SLOW), spec(4169, skills=sk, stats=SLOW)], [spec(0, skills=sk, stats=(1000, 9000, 200, 9000, 200, 300))])
    b.set_hp(0, 1); b.step(2, 0)
    assert not b.fx(1, SEAL_MARK)
    b.step(6, N)
    assert b.fx(1, SEAL_MARK)


# 官方名词解释 405“自行动开始至行动结束，所有体力恢复效果减少 100%”；作者 2024-08-13、2026-01-15：出手流程内的魂印回血也会被封
def test_679_blocks_soulmark_heal_in_own_action():
    b = mk(power=100, mp=4829, first=False)
    custom_skill(3, '属性', 0, effects=[(679, 3)])
    b.step(NOP, NOP)
    b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 500)
    b.step(0, NOP)
    assert b.hp(0) == 500


def test_679_still_blocks_skill_heal():
    b = mk((155, 1), first=False)
    custom_skill(3, '属性', 0, effects=[(679, 3)])
    b.step(NOP, NOP); b.set_hp(0, 500); b.step(0, NOP)
    assert b.hp(0) == 500


# rpid 273642448033（2025-09-03）：湮灭后两个印记当回合仍可生效，回合结束时各扣 1 层
def test_annihilated_marks_expire_at_turn_end():
    plain = mk(power=100); h = plain.hp(1); plain.step(0, N); d = h - plain.hp(1)
    b = mk((2066, 1), power=100)
    b.op('count_fx', 1, HOLY, 1); b.op('count_fx', 1, EVIL, 1)
    h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) == 238 + d + d * 70 // 100
    assert not b.fx(1, HOLY) and not b.fx(1, EVIL)


# rpid 273641642769（2025-09-03）：幻影蝶能免疫 698 这类早期击杀控
def test_butterfly_immune_to_old_kill_control():
    for pet, cursed in ((0, True), (2724, False)):
        a = custom_skill(0, '物理', 100, effects=[(698, 100, ST['诅咒'])]); sk = [a] + cs()
        b = Battle([spec(0, skills=sk, stats=(1000, 9000, 200, 300, 200, 300))], [spec(0, skills=sk, stats=SLOW), spec(pet, skills=sk, stats=SLOW)])
        b.step(0, NOP); b.step(N, 6)
        assert (b.statuses(1) != []) == cursed, (pet, b.statuses(1))
