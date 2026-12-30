"""内核规则测试：先手、伤害、死亡结算、换人、异常、次数与回合。对手默认是占位精灵（技能见 docs/写效果.md）。"""
from seer_env import *
N = 11   # 不出手
def duel(**k): return Battle([0] * 3, [0] * 3, **k)

def test_priority_and_damage():
    b = duel(); b.step(3, 0); assert b.get('first') == 1                      # 先制 3 > 0
    assert b.hp(0) < 541 and b.hp(1) < 541
def test_same_speed_det_host_first():
    b = duel(host=1); b.step(3, 3); assert b.get('first') == 1
def test_death_then_replace():
    b = duel(); b.set_hp(1, 10); b.step(0, N); assert b.get('phase') == 1 and b.legal(0) == [11] and b.legal(1) == [6, 7]
    b.step(11, 7); assert b.get('act', 1) == 2 and b.get('phase') == 0
def test_first_kill_skips_second():
    b = duel(); b.set_hp(1, 10); b.step(0, 3); assert b.hp(0) == 541          # 先手击杀，后手阶段跳过
def test_mutual_kill_protect_second_phase():
    b = duel(); b.set_hp(0, 5); b.set_hp(1, 5)
    b.set_status(0, '烧伤', 3)                                                # [0] 有烧伤；[1] 行动开始时结算
    b.step(0, N); assert b.get('dead', 1) == 1 and b.get('dead', 0) == 0
def test_switch_resets_stage_and_status():
    b = duel(); b.set_stages(0, [2, 0, 0, 0, 1, 0]); b.set_status(0, '中毒', 3); b.step(6, N); b.step(5, N)
    assert b.stages(0) == [0] * 6 and b.status(0, '中毒') == 0
def test_dot_ticks_on_foe_phase():
    b = duel(); b.set_status(0, '烧伤', 2); b.step(N, N); assert b.hp(0) == 541 - 541 // 8 and b.status(0, '烧伤') == 1
def test_control_blocks_action():
    b = duel(); b.set_status(0, '害怕', 2); b.step(3, N); assert b.hp(1) == 541
def test_immunity_count():
    b = duel(); b.op('count_fx', 0, 1440, 2); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0 and b.fx_cnt(0, 1440) == 1
def test_reflect_status():
    b = duel(); b.step(1, N); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 0 and b.status(1, '害怕') > 0
def test_dispel_round_fx():
    b = duel(); b.step(1, N); assert b.fx(0, 191) and b.fx(0, 57); b.step(N, 4); assert not b.fx(0, 191) and b.fx(1, 679)
def test_next_turn_priority():
    b = duel(); b.step(2, 1); assert b.fx_turns(0, 843) == 2; seq = []
    for _ in range(3): b.step(1, 1); seq.append(b.get('prio', 0))
    assert seq == [2, 2, 0]
def test_shield_and_cover():
    b = duel(); b.op('shield', 0, 100); b.op('cover', 0, 100); b.op('pct', 0, 60); assert b.get('cover', 0) == 40 and b.hp(0) == 541; b.op('true', 0, 41); assert b.hp(0) == 500 and b.get('shield', 0) == 100
def test_resist_round():
    b = duel(); b.set('r_fix', 35, 0); b.op('fix', 0, 101); assert b.hp(0) == 541 - (101 - 35)
def test_pp_zero_cannot_act():
    b = duel()
    for k in range(5): b.set('pp', 0, 0, -1, k)
    assert b.legal(0) == [6, 7, 11, 12, 13, 14]
def test_turn_limit():
    b = duel(max_turn=3)
    for _ in range(3): b.step(N, N)
    assert b.over and b.winner == 2 and b.turn == 3
def test_formula():
    b = duel(); b.step(4, N); a, d = b.get('st', 0, -1, 0), b.get('st', 1, -1, 1); assert 541 - b.hp(1) == int(42 * 160 * a / d / 50 + 2)
def test_clone_and_seed():
    import random
    b = duel(det=False, seed=9); s = b.save(); out = []
    for _ in range(2):
        b.load(s); r = random.Random(3)
        while not b.over: b.step(*(r.choice([a for a in b.legal(i) if a != N] or [N]) for i in (0, 1)))
        out.append((b.winner, b.turn, b.hp(0), b.hp(1)))
    assert out[0] == out[1]
def test_bench_ops_and_guard():
    b = duel(); h, p = b.hp(1, 1), b.get('pp', 1, 1, 0); b.op('bench_hurt', 1, 1, 100, 0); b.op('bench_pp', 1, 1, 0, 2); assert b.hp(1, 1) == h - 100 and b.get('pp', 1, 1, 0) == p - 2
    b.op('bench_hurt', 1, 1, 9999, 1); assert b.hp(1, 1) == 1; b.op('bench_hurt', 1, 1, 9999, 0); assert b.hp(1, 1) == 0 and b.get('dead', 1, 1) == 1 and 6 not in b.legal(1)
    for t in (([0, 4500], [0, 0]), ([0, 0], [0, 4500])):                       # 任一方的武心婵在队且存活：双方场下精灵体力、PP 都不减少
        b = Battle(*t); h, p = b.hp(1, 1), b.get('pp', 1, 1, 0); b.op('bench_hurt', 1, 1, 100, 0); b.op('bench_pp', 1, 1, 0, 2); assert b.hp(1, 1) == h and b.get('pp', 1, 1, 0) == p
    b = Battle([0, 4500], [0, 0]); b.set('dead', 1, 0, 1); b.op('bench_hurt', 1, 1, 100, 0); assert b.hp(1, 1) == 541   # 阵亡但没消逝仍有效
    b.set('gone', 1, 0, 1); b.op('bench_hurt', 1, 1, 100, 0); assert b.hp(1, 1) == 441
def test_no_act_keeps_pp():
    b = duel(); b.set_status(1, '害怕', 2); p = b.pp(1); b.step(11, 0); assert b.pp(1) == p

def test_sleep_wakes_before_skill_effects():                      # 节点 14 受击解除睡眠 < 17 技能效果：攻击技能附加的睡眠保留；已有的睡眠被攻击解除
    custom_skill(0, '物理', 50, [(936, 100, 8, 2)]); custom_skill(1, '物理', 50); custom_skill(2)
    b = Battle([spec(0, skills=[-101, -102, -103]), 0], [spec(0, skills=[-103]), 0]); b.step(0, 0); assert b.status(1, '睡眠') > 0
    b.step(1, 0); assert b.status(1, '睡眠') == 0
