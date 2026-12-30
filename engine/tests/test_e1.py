"""第 6 批 A 组精灵的效果和魂印。期望值由官方描述和机制解析推出。"""
from seer_env import *
from seer_env.data import ST
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE, FEAR, TIRED
from test_check_a import own, bound, PID, ADV

BIG = (9000, 300, 200, 300, 200, 100)          # 打不死的对手（速度慢）
ALL = [1] * 6


def sp(pid, **kw):
    return spec(pid, stats=ME, **kw)


# ═════════ 昭烈帝刘备 2512 ═════════
def test_306_heal_per_brother():
    b = own(306, team=(sp(2520), sp(2530))); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 145            # 三种齐全
    b = own(306, team=(sp(1929),)); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 130
    b = own(306, team=(sp(0),)); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 115                      # 只有自己
    b = own(306, team=(sp(1941),)); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 115                   # 同一种不重复计

def test_617_22_sacrifice():
    b = mk(2512, [23478], fteam=(0,), fstats=BIG); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 9000 - 400 and b.status(1, '疲惫') > 0
    b = mk(2512, [23478], team=(0,), fteam=(0,), fstats=BIG); b.set_hp(1, 300); b.step(0, N); assert b.hp(1) == 1                    # 超过对手体力：留 1

def test_533_clear_both():
    b = mk(2512, [16320], fstats=BIG); b.set_stages(0, [2, -1, 0, 0, 0, 0]); b.set_stages(1, [-2, 1, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0) == [0] * 6 and b.stages(1) == [0] * 6


# ═════════ 月冕 4147 ═════════
CTL, BLOOD, COLD, PRIOB = 5400, 5401, 5402, 4003
JD = ST['渐冻'] if '渐冻' in ST else 43


def test_2110_moons_transfer_and_lock():
    b = own(2110, fsk=[NOP]); assert not b.fx(0, BLOOD) and not b.fx(1, BLOOD) and not b.fx(0, COLD) and not b.fx(1, COLD)   # 开局不属于任何一方
    b.set_hp(0, 500); b.step(N, N)                                     # 寒月给低体方（0），回合结束血月给高体方（1）
    assert b.fx(0, COLD) and b.fx(1, BLOOD) and not b.fx(0, BLOOD) and not b.fx(1, COLD)
    b.set_hp(1, 100); b.set_hp(0, 900); b.step(N, N)                   # 寒月转到 1，与血月同侧：锁的是寒月，血月回合末照样转走
    assert b.fx(1, COLD) and b.fx(0, BLOOD)
    for _ in range(3):                                                 # 之后 3 回合不再转移
        b.set_hp(0, 100); b.set_hp(1, 1000); b.step(N, N); assert b.fx(1, COLD) and b.fx(1, BLOOD)
    b.set_hp(0, 100); b.set_hp(1, 1000); b.step(N, N); assert b.fx(0, COLD)


def test_2110_moons_lock_separately():                                    # ：血月回合末转来同侧，只锁血月；寒月下回合开始照样转走
    b = own(2110, fsk=[NOP]); b.set_hp(0, 500); b.step(N, N); assert b.fx(0, COLD) and b.fx(1, BLOOD)
    b.set_hp(0, 900); b.set_hp(1, 1000); b.op('count_fx', 1, COLD, 1); b.set('icon', 0, 0, -1, COLD); assert not b.fx(0, COLD) and b.fx(1, COLD)
    b.set_hp(0, 900); b.set_hp(1, 1000); b.step(N, N); assert b.fx(0, COLD)                                          # 血月没换边、寒月已走：都没锁
    b.set_hp(0, 1000); b.set_hp(1, 900); b.step(N, N); assert b.fx(1, COLD) and b.fx(0, BLOOD)
    b.set_hp(0, 900); b.set_hp(1, 900); b.step(N, N); assert b.fx(1, COLD) and b.fx(0, BLOOD)                       # 持平不转移


def test_2110_lock_renews_without_moving():                               # ：没换边但在同一方，也重新停 3 回合
    b = own(2110, fsk=[NOP]); b.set_hp(0, 1000); b.set_hp(1, 900); b.step(N, N); assert b.fx(1, COLD) and b.fx(0, BLOOD)
    give_moon(b, 1, BLOOD); b.set('icon', 0, 0, -1, BLOOD); b.set_hp(0, 1000); b.set_hp(1, 900); b.step(N, N)         # 寒月执行：没换边、同侧 → 锁 3 回合；血月回合末转回 0
    for _ in range(3): b.set_hp(0, 100); b.set_hp(1, 1000); b.step(N, N); assert b.fx(1, COLD)
    b.set_hp(0, 100); b.set_hp(1, 1000); b.step(N, N); assert b.fx(0, COLD)


def give_moon(b, side, eid):
    if not b.fx(side, eid): b.op('count_fx', side, eid, 1)


def test_2110_cold_attack_freezes():
    b = own(2110, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 500); b.step(0, N); assert b.fx(0, COLD) and b.status(1, '冰封') > 0
    b = own(2110, [hit()], fsk=[NOP]); b.set_hp(1, 500); b.step(0, N); assert b.fx(1, COLD) and not b.status(1, '冰封')      # 寒月在对方：不冰封


def test_2110_blood_drain():
    b = own(2110, [hit()], fsk=[NOP], fstats=BIG); give_moon(b, 0, BLOOD); give_moon(b, 0, COLD); b.set_hp(0, 100); b.set_hp(1, 4000)
    b.step(0, N); assert b.hp(1) == 4000 - b.get('atk_dealt', 0) - 2700


def test_2110_no_blood_halves_priority_attack_damage():
    b = own(2110, [NOP], fsk=[hit(prio=2)], stats=(3000, 300, 200, 300, 200, 300)); b.step(N, 0); assert b.get('atk_dealt', 1) == base(100) - base(100) * 50 // 100
    b = own(2110, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300)); b.step(N, 0); assert b.get('atk_dealt', 1) == base(100)     # 不自带先制：不减


def test_2110_no_cold_halves_priority_attr():
    b = own(2110, [S(prio=2)], fsk=[S(prio=3)]); b.step(0, 0); assert '先制 0:1' in b.full or '先制 2:1' in b.full      # 3 减半向下取整为 1


def test_2110_battle_end():
    b = own(2110, [NOP], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N); p = b.pp(0); b.set('pp', 2, 0, -1, 0); b.step(N, N); assert b.pp(0)[0] == 3 and b.stages(0) == [0] * 6     # 持平：各技能回 1 点
    b = own(2110, [NOP], fsk=[hit()]); b.step(N, 0); assert b.hp(0) < 1000 and b.status(1, '冰封') > 0 and b.fx(0, PRIOB)       # 降低：渐冻 1 回合后转冰封，下回合先制+1


def test_2110_battle_end_hp_up():
    b = own(2110, [S((43, 1))], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.set_status(0, '烧伤', 3); b.set('status', 0, 0, -1, ST['烧伤']); b.set_status(0, '害怕', 0); b.step(0, N)
    assert b.stages(0) == [1] * 6                                     # 体力高于回合开始：全属性+1
    b = own(2110, [S((43, 1))], fsk=[S((1605, 100, ST['中毒']), prio=9)]); b.set_hp(0, 100); b.step(0, 0); assert not b.status(0, '中毒') and b.stages(0) == [1] * 6    # 并解除异常


def test_539():
    b = mk(4147, [34694], fsk=[NOP], fstats=BIG); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert '先制 4:0' in b.full
    b = mk(4147, [34694], fsk=[NOP], fstats=BIG); b.step(0, 0); assert '先制 3:0' in b.full


def test_1633():
    b = mk(0, [S((1633, 100, 20))], fstats=(2000, 300, 200, 300, 200, 100)); b.set_hp(0, 100); b.set_hp(1, 1600); b.step(0, N)
    assert b.hp(0) == 800 and b.hp(1) == 200 and b.status(1, '失明') > 0
    b = mk(0, [S((1633, 100, 20))]); b.set_hp(0, 900); b.set_hp(1, 100); b.step(0, N); assert b.hp(0) == 100 and b.hp(1) == 900 and not b.status(1, '失明')


def test_188():
    k = hit((188,))
    b = mk(0, [k], fsk=[NOP], fstats=BIG); b.set_stages(1, [0, 2, 0, 2, 0, 0]); b.step(0, N); d0 = b.get('atk_dealt', 0); assert b.stages(1)[1] == 2
    b = mk(0, [k], fsk=[NOP], fstats=BIG); b.set_stages(1, [0, 2, 0, 2, 0, 0]); b.set_status(1, '中毒', 3); b.step(0, N)
    assert b.stages(1) == [0, 0, 0, 2, 0, 0] and b.get('atk_dealt', 0) == base(100) * 2      # 2026-12-28 第三批：早期“威力翻倍”是伤害翻倍


# ═════════ 三藏 3409 ═════════
SEALFOE, UP1212 = 5404, 5405


def test_723_drain_when_not_triggered():                               # det：25% 视为不触发 → 吸取 1~100（取最大）
    b = own(723, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert b.get('atk_dealt', 0) == base(100) and b.hp(1) == 9000 - base(100) - 100 and b.hp(0) == 200


def test_723_from_bag_even_dead():
    b = mk(0, [hit()], fsk=[NOP], team=(sp(3409),), fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 - base(100) - 100
    b = mk(0, [hit()], fsk=[NOP], team=(sp(3409),), fstats=BIG); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.step(0, N); assert b.hp(1) == 9000 - base(100) - 100
    b = mk(0, [NOP], fsk=[NOP], team=(sp(3409),), fstats=BIG); b.step(0, N); assert b.hp(1) == 9000            # 不攻击不触发


def test_614_blind_before_foe_attack():
    b = mk(0, [S((614, 3, 20))], fsk=[hit(), NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300))
    b.step(0, 1); assert not b.status(1, '失明'); b.step(N, 0); assert b.status(1, '失明') > 0


def test_1212():
    atk = hit()
    b = mk(0, [S((1212, 1, 2, 50))], fsk=[atk], team=(spec(0, skills=[-101], stats=ME),), fstats=BIG)
    b.step(0, N); assert b.hp(0, 0) == 0
    b.step(6, N); assert b.fx_cnt(0, SEALFOE) == 1 and b.fx(0, UP1212)
    h = b.hp(0); b.step(N, 0); assert b.hp(0) == h and not b.fx(0, SEALFOE)                                    # 下 1 次攻击无效
    b.step(N, 0); assert b.hp(0) < h


def test_1212_damage_up():
    mate = spec(0, skills=[16320], stats=ME)
    b = mk(0, [S((1212, 1, 2, 50))], team=(mate,), fsk=[NOP], fstats=BIG); b.step(0, N); b.step(6, N); b.step(0, N); d = b.get('atk_dealt', 0)
    c = mk(0, [NOP], team=(mate,), fsk=[NOP], fstats=BIG); c.step(6, N); c.step(0, N); e = c.get('atk_dealt', 0)
    assert e > 0 and d == e * 150 // 100
    b.step(0, N); assert b.get("atk_dealt", 0) == d
    b.step(0, N); assert b.get("atk_dealt", 0) == e                                  # 只有 2 回合


# ═════════ 雷神雷伊 2394 ═════════
CHARGE, CRIT461 = 5406, 5407


def test_42_charge_next_turn_electric():
    b = mk(2394, [23244, 15895, 17677], fsk=[NOP], fstats=BIG); b.step(1, N); d = b.get('atk_dealt', 0)
    b.step(0, N); b.step(1, N); assert b.get('atk_dealt', 0) == d * 2
    b.step(1, N); assert b.get('atk_dealt', 0) == d                                  # 只有 1 回合


def test_461_must_crit_from_next_turn():
    b = mk(2394, [15895], fsk=[NOP], fstats=BIG); b.step(0, N); assert not b.fx(0, CRIT461)          # 体力高于 1/3 不触发
    b = mk(2394, [15895], fsk=[NOP], fstats=BIG); b.set_hp(0, 300); b.step(0, N); d = b.get('atk_dealt', 0); b.step(0, N); e = b.get('atk_dealt', 0)
    assert e >= d * 3 // 2 and b.fx(0, CRIT461)


# ═════════ 缔笙 4386 ═════════
BOND, MUSTFIRST = 5408, 5409


def lv(b, side):
    return b.get('fx_a', side, -1, BOND) if b.fx(side, BOND) else 0


def test_1605_wave_after_10_turns():
    b = own(1605, fsk=[NOP], fstats=BIG)
    for _ in range(10): b.step(N, N)
    assert not b.fx(1, BOND); b.step(N, N); assert lv(b, 1) == 10
    b.step(N, N); assert "获得效果 440" in b.log                     # 1 层：对手 PP 消耗翻倍


def bond(b, n):
    b.op('count_fx', 1, BOND, 1, n, 50)


def test_1605_layers():
    b = own(1605, fsk=[hit(), NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 50)); bond(b, 7); p = b.pp(1)[0]; b.step(N, 0)
    assert b.pp(1)[0] == p - 2 and b.get('atk_dealt', 1) == base(100) - base(100) * 30 // 100
    b = own(1605, fsk=[hit(), NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 50)); bond(b, 2); b.step(N, 0); assert b.get('atk_dealt', 1) == base(100)
    b = own(1605, fsk=[S((1680, 100))], stats=(3000, 300, 200, 300, 200, 50)); bond(b, 5); b.step(N, 0)
    b2 = own(1605, fsk=[S((1680, 100))], stats=(3000, 300, 200, 300, 200, 50)); b2.step(N, 0)
    assert 3000 - b.hp(0) in (0, 70) and 3000 - b2.hp(0) in (0, 100)


def test_1605_heal_block_reflect():
    b = own(1605, fsk=[S((43, 2))], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); bond(b, 7); b.set_hp(1, 5000); b.step(N, 0); assert b.hp(1) == 5000 - 9000 // 2 // 3
    b = own(1605, fsk=[S((43, 2))], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); bond(b, 6); b.set_hp(1, 4000); b.step(N, 0); assert b.hp(1) == 8500


def test_1605_full_hp_immune_and_not_full_ignores_up():
    st_ = S((1605, 100, ST['害怕']))
    b = own(1605, fsk=[st_], stats=(3000, 300, 200, 300, 200, 50)); b.step(N, 0); assert not b.status(0, '害怕')
    b = own(1605, fsk=[st_], stats=(3000, 300, 200, 300, 200, 50)); b.set_hp(0, 2000); b.step(N, 0); assert b.status(0, '害怕')
    b = own(1605, [hit()], fsk=[NOP], fstats=BIG); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N); full = b.get('atk_dealt', 0)
    b = own(1605, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 500); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N); assert b.get('atk_dealt', 0) > full * 2


def test_1605_battle_end():
    b = own(1605, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.fx(0, 4003) and b.hp(0) == 100 + 1000 // 3       # 对手持平：两项都触发
    b = own(1605, [hit()], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.fx(0, 4003) and b.hp(0) == 100                  # 对手减少：只先制
    b = own(1605, fsk=[S((43, 2))]); b.set_hp(0, 100); b.set_hp(1, 100); b.step(N, 0); assert not b.fx(0, 4003) and b.hp(0) == 433      # 对手增加：只恢复


def test_1817_1819_1820():
    cut = S((48, 3))
    b = mk(0, [S((1817,)), NOP], fsk=[S((48, 3))], stats=FOE, fstats=ME); b.step(0, 0); assert b.fx(0, MUSTFIRST); b.step(1, 0); assert '[0] 先手' in b.log
    b = mk(0, [S((1817,))], fsk=[NOP]); b.step(0, N); assert not b.fx(0, MUSTFIRST)                          # 对手无回合类效果
    b = mk(0, [S((1819, 100, 15, 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, '冰封') and not b.fx(0, 1440)
    b = mk(0, [S((1819, 100, 15, 1))], fsk=[S((48, 3))], stats=FOE, fstats=ME); b.step(0, 0); assert not b.status(1, '冰封') and b.fx(0, 1440)
    b = mk(0, [hit((1820, 300, 200))], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 - base(100) - 200
    b = mk(0, [hit((1820, 300, 200), power=400)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 - base(400)


# ═════════ 几米 3582 ═════════
def test_884_round_start_and_down():
    b = own(884, fsk=[NOP]); b.step(N, N); assert b.stages(0) == [0, 1, 0, 1, 0, 0]
    b.step(N, N); assert b.stages(0) == [0, 3, 0, 3, 0, 0]                                       # 已处于提升状态：翻倍
    b = own(884, fsk=[hit()]); b.step(N, 0); d = b.get('atk_dealt', 1)
    c = own(884, fsk=[hit()]); c.set_status(0, '中毒', 3); c.step(N, 0); assert c.get('atk_dealt', 1) == d - d * 60 // 100


def test_1316():
    b = mk(0, [S((1316, 3, 1))], fsk=[NOP]); b.step(0, 0); assert sorted(b.stages(0)) == [0, 0, 0, 1, 1, 1]
    b = mk(0, [S((1316, 3, 1))], fsk=[NOP], stats=FOE, fstats=ME); b.step(0, 0); assert b.stages(0) == [0] * 6


def test_1026():
    a = hit(prio=3)
    b = mk(0, [S((1026, 3, 2)), NOP], fsk=[a]); b.step(0, 0); assert '先制 0:3' in b.log                      # 下回合起
    for i in range(3): b.step(1, 0); assert '先制 0:1' in b.log, i
    b.step(1, 0); assert '先制 0:3' in b.log


# ═════════ 伊芙 4816 ═════════
RESON = 5410


def rs(b): return b.get('fx_a', 0, -1, RESON)


def test_2008_resonator_and_boil():
    b = own(2008, [NOP] * 4 + [S((43, 9))], fsk=[NOP] * 4 + [S((43, 9))], stats=(3000, 300, 200, 300, 200, 300)); assert b.fx(0, RESON) and rs(b) == 0
    b.step(0, 0); assert rs(b) == 1 and b.status(0, '沸涌') == 1 and b.hp(0) == 3000 and '技能无效' in b.log          # 登场开启；双方非第五技能无效
    b.step(0, 0); assert b.status(0, '沸涌') == 2 and b.hp(0) == 3000
    b.step(0, 0); assert b.hp(0) == 2700                                                        # 回合数高于 3：300 真实伤害
    b.step(4, N); assert rs(b) == 0 and '技能无效' not in b.log                                   # 使用第五技能关闭且本次生效


def test_2008_end_of_turn_pp():
    b = own(2008, [NOP] * 4 + [NOP], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG)
    b.set('pp', 0, 0, -1, 1); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 1000); b.step(N, N)
    n = b.pp(0)[1]; assert n > 0 and b.stages(1)[0] == -1 and b.hp(0) == 1000 + 50 * n and b.get('shield', 0) == 50 * n and b.hp(1) == 9000 - 50 * n


def test_1344():
    b = mk(0, [S((1344, 1))], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = mk(0, [S((1344, 1))], fsk=[NOP], stats=FOE, fstats=ME); b.step(0, 0); assert b.stages(0) == [2] * 6


def test_2204_2341():
    b = mk(0, [hit((2204, 50, 50), power=300)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.get('atk_dealt', 0) == base(150)
    b = mk(0, [hit((2204, 50, 50), power=300)], fsk=[NOP], fstats=BIG); b.set_status(1, '中毒', 3); b.step(0, N); assert b.get('atk_dealt', 0) == base(450)
    b = own(2008, [hit((2341,))] + [NOP] * 4, fsk=[NOP], fstats=BIG); b.step(4, N); assert rs(b) == 0; b.step(0, N); assert rs(b) == 1


def test_2339():
    k = S((2339,), cat='特殊', power=0)
    b = mk(0, [k], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.step(0, 0)
    assert '先制 -3:0' in b.log and b.get('atk_dealt', 0) == 3 * b.get('atk_dealt', 1)
    b = mk(0, [k], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 1500


def test_2340():
    b = mk(0, [S((2340,))], fsk=[NOP]); b.set_status(0, '中毒', 3); b.step(0, N); assert not b.status(0, '中毒') and b.status(1, '中毒')


def test_2052_675():
    b = mk(0, [S((2052, 3))], fsk=[hit(), NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 1); b.step(N, 0); assert '致命一击' in b.log
    k = hit(must=False)
    b = mk(0, [S((675, 3)), S((2052, 3))], fsk=[k, NOP, hit()], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300))
    b.step(1, 1); b.step(0, 1); h = b.hp(0); b.step(N, 0); assert b.hp(0) == h and '无效' in b.log      # 非必中且致命：无效
    b.step(N, 2); assert b.hp(0) < h                                                             # 必中技能不受影响


# ═════════ 米斯蒂克 3082 ═════════
MISTUP = 5411


def test_424_appear_seal_twice():
    b = own(424, fsk=[S((43, 2))], team=(0,), fstats=BIG); b.set_hp(1, 100); b.step(N, 0); assert b.hp(1) <= 100          # 属性技能无效：没有回血
    b = own(424, fsk=[NOP], team=(0,))
    b.step(N, N); assert b.fx(0, 478); b.step(N, N); assert not b.fx(0, 478)                   # 2 回合
    b.step(6, N); b.step(5, N); assert b.fx(0, 478)                                            # 第 2 次
    b.step(N, N); b.step(6, N); b.step(5, N); assert not b.fx(0, 478)                           # 第 3 次不触发


def test_424_punish_attr_and_double():
    b = own(424, [hit()], fsk=[S(), NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 50)); b.step(N, 0); assert b.hp(1) == 9000 - 350 and b.fx(1, MISTUP)
    b.step(0, N); d = b.get('atk_dealt', 0); assert not b.fx(1, MISTUP)
    assert d == base(100) * 2; b.step(0, N); assert not b.fx(1, MISTUP) and b.get("atk_dealt", 0) < d      # 只增 1 次
    b.step(N, 0); assert not b.fx(1, MISTUP)                                                   # 2 回合之后不再附加


def test_424_drop_two_each_round():
    b = own(424, fsk=[NOP]); b.step(N, N); assert sum(b.stages(1)) == -2 and sorted(b.stages(1))[:2] == [-1, -1]
    b.step(N, N); assert sum(b.stages(1)) == -4


def test_912():
    b = mk(0, [S((912, 1))], fsk=[NOP]); b.step(0, N); assert sum(x == 0 for x in b.pp(1)[:1]) == 0
    b = mk(0, [S((912, 1))], fsk=[NOP]); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.pp(1)[0] == 0


# ═════════ 项羽 3564 ═════════
FXOFF = 4001


def test_912_round_start():
    b = own(912, fsk=[NOP]); b.step(0, 0); assert '先制 1:0' in b.log                              # 对手没有提升：先制+1
    b = own(912, fsk=[NOP]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(1) == [0] * 6 and '先制 0:0' in b.log


def test_912_attack():
    b = own(912, [hit(), NOP], fsk=[NOP], fstats=BIG); b.step(1, N); assert not b.fx(0, FXOFF)     # 属性技能不判定
    b.step(0, N); assert b.fx(0, FXOFF) and b.get('atk_dealt', 0) == base(100)                   # det：40% 视为不触发


def test_957_1049():
    b = mk(0, [S((957, 1, 6, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(1) == [-1] * 6 and b.stages(0) == [0] * 6
    b = mk(0, [S((957, 1, 6, 1))], fsk=[NOP]); b.set_status(1, '害怕', 3); b.step(0, N); assert b.stages(0) == [1] * 6
    k = hit((1049, 1), power=2000)
    b = mk(0, [k], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [hit((1049, 1))], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.stages(0) == [0] * 6


# ═════════ 幻境界皇 3460 ═════════
def test_777_stacking_cut():
    d0 = base(100)
    b = own(777, fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300))
    for pct in (35, 50, 65, 65):
        b.step(N, 0); assert b.get('atk_dealt', 1) == d0 - d0 * pct // 100


def test_777_heal():
    b = own(777, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + base(100) // 2
    b = own(777, [hit(crit=16)], fsk=[NOP], fstats=BIG, det=True); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + b.get('atk_dealt', 0)
    b = own(777, [S()], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100


# ═════════ 铃熙 4517 ═════════
def test_1729_round_start():
    b = own(1729, [NOP, NOP], fsk=[NOP]); b.step(N, N)
    n = 2 * 1 + 1; assert b.get('shield', 0) == 5 * n and b.get('cover', 0) == 5 * n           # 己方 2 个技能、对方 1 个各损失 1 点
    for _ in range(3): b.step(N, N)
    assert b.get('shield', 0) == 5 * (4 * n)                                             # 换成新值、不叠加（：85→140→195）


def test_1729_cap():
    b = own(1729, [NOP] * 5, fsk=[NOP] * 5)
    for _ in range(12): b.step(N, N)
    assert b.get('shield', 0) == 500 and b.get('cover', 0) == 500


def test_1729_battle_end():
    b = own(1729, fsk=[S((43, 2))]); b.set_hp(1, 100); b.step(N, N); assert b.stages(1) == [0, 1, 0, 1, 1, 0]
    b.step(N, 0); assert b.hp(1) <= 100                                                  # 无法通过自身技能恢复
    b = own(1729, [hit()], fsk=[NOP], fstats=BIG); b.set_status(1, '烧伤', 3); b.step(N, N); b.step(0, N); d = b.get('atk_dealt', 0)
    b = own(1729, [hit()], fsk=[NOP], fstats=BIG); b.set_status(1, '流血', 3); b.step(N, N); assert b.stages(1) == [0] * 6 and b.fx(0, 5413)
    b.step(0, N); assert '固定伤害 300' in b.log
    assert d >= 2 * base(100)


def test_2022_1981():
    b = mk(0, [S((2022, 2, 2))], fsk=[NOP]); b.step(0, N); assert not b.fx(0, 4001)
    b = mk(0, [S((2022, 2, 2))], fsk=[NOP]); b.set_status(1, '烧伤', 3); b.step(0, N); assert bound(b, 0, 4001)
    b = mk(0, [S((1981, 16, 2))], fsk=[hit()]); b.step(0, N); assert not b.fx(0, 4730)
    b = mk(0, [S((1981, 16, 2))], fsk=[hit()]); b.set_status(1, '流血', 3); b.step(0, 0); assert bound(b, 0, 4730) and b.hp(0) == 1000


def test_1875_1660():
    b = mk(0, [S((1875, 3, 2, 2))], fsk=[NOP], fstats=BIG); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 1000 and b.hp(1) == 9000 - 400      # 2026-12-28：不超过实际恢复量
    b = mk(0, [S((1875, 3, 2, 2))], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 1000 and b.hp(1) == 8500   # 只翻倍恢复
    b = mk(0, [S((1660, 100, 16, 2))], fsk=[NOP]); b.step(0, N); assert b.status(1, '流血')
    b = mk(0, [S((1660, 100, 16, 2))], fsk=[S((48, 3))], stats=FOE, fstats=ME); p = b.pp(1)[0]; b.step(0, 0); assert not b.status(1, '流血') and b.pp(1)[0] == p - 3


def test_991():
    a = hit(must=False)
    b = mk(0, [hit((991, 1, 100))], fsk=[a], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); h = b.hp(0); assert b.fx(0, 5414)
    b.step(N, 0); assert b.hp(0) == h and '被闪避' in b.log and not b.fx(0, 5414)
    b = mk(0, [hit((991, 1, 100), power=2000)], fsk=[a], fteam=(0,)); b.step(0, 0); assert not b.fx(0, 5414)


def test_2023_2024():
    k = hit((2023, 1, 3), (2024, 10), power=100)
    b = mk(0, [k, NOP], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 - base(100)                 # PP 无损失
    b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 103 // 100 and '固定伤害 10' in b.log


# ═════════ 星礼 4338 ═════════
def test_1564():
    # 星礼为战斗+自然，占位精灵 0 号为普通系：不触发翻倍
    b = own(1564, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 1000)
    b.step(0, 0); d = b.get('atk_dealt', 1); assert b.stages(0) == [1] * 6 and b.hp(0) == 1000 - d + 3000 * 15 // 100        # 战斗阶段结束回 15%


def type_index(official):                                              # 单属性的内部 type 下标
    from seer_env._lib import lib
    return next(i for i in range(1, 200) if lib.seer_type_id(i) == official)


def test_1564_double_on_advantage():                                  # 自身自然系克制水系：全部翻倍
    b = own(1564, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); c = own(1564, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG)
    c.set('type', type_index(2), 1); b.set_hp(0, 1000); c.set_hp(0, 1000); b.step(0, 0); c.step(0, 0)
    assert c.hp(0) - (1000 - c.get('atk_dealt', 1)) == 3000 * 30 // 100


def test_1564_double_and_ignore():
    b = own(1564, [hit()], fsk=[NOP], fstats=BIG); b.step(0, N); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, N); d = b.get('atk_dealt', 0)
    c = own(1564, [hit()], fsk=[NOP], fstats=BIG); c.step(0, N); c.set_stages(1, [0, 0, 0, 0, 0, 0]); c.step(0, N); assert d == c.get('atk_dealt', 0)     # 全能力提升时无视对手提升


def test_828():
    b = mk(0, [hit((828,))], fsk=[NOP]); b.step(0, 0); assert '先制 0:0' in b.log
    b = mk(0, [hit((828,))], fsk=[NOP]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert '先制 1:0' in b.log


# ═════════ 波塞冬 3506 ═════════
SEAPRIO = 5415


def sea(sm, sk=(NOP,), **kw):
    kw.setdefault('stats', (3000, 300, 200, 300, 200, 300)); return own(sm, list(sk), **kw)


def test_819_freeze_and_prio():
    for sm, plus in ((819, 2), (1685, 3)):
        b = sea(sm, fsk=[hit(power=300)], fstats=BIG); b.step(N, 0); assert b.get('atk_dealt', 1) > 0
        big = b.get('atk_dealt', 1) > 300; assert bool(b.status(1, '冰封')) == big
        b = sea(sm, [hit(power=400), NOP], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.get('atk_dealt', 0) > 300 and b.fx_cnt(0, SEAPRIO) == 1
        b.step(1, 0); assert f'先制 {plus}:0' in b.log and not b.fx(0, SEAPRIO)
        b = sea(sm, [hit()], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, N); assert not b.fx(0, SEAPRIO)       # 不高于 300


def test_819_received_high_freezes():
    b = sea(819, fsk=[hit(power=900)], stats=(3000, 300, 200, 300, 200, 300)); b.step(N, 0); assert b.get('atk_dealt', 1) > 300 and b.status(1, '冰封')


def test_819_round_start_high_low():
    b = sea(819, [hit()], fsk=[NOP]); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 2                       # 体力高于对手
    b = sea(819, [hit()], fsk=[hit()], fstats=BIG); b.step(0, 0)
    assert b.get('atk_dealt', 0) == base(100) and b.get('atk_dealt', 1) == base(100) - base(100) * 50 // 100 and b.hp(1) == 9000 - base(100) - 3000


def test_1685_ignore_up():
    b = sea(1685, [hit()], fsk=[NOP]); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 2
    b = sea(819, [hit()], fsk=[NOP]); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, N); assert b.get('atk_dealt', 0) < base(100)


def test_786_1929():
    b = mk(0, [S((786, 2))], fsk=[NOP]); b.step(0, N)
    assert len(b.statuses(1)) == 2
    b = mk(0, [S((1929, 100, 15, 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, '冰封')
    b = mk(0, [S((1929, 100, 15, 1))], fsk=[S((48, 3))], stats=FOE, fstats=ME); b.step(0, 0); assert not b.status(1, '冰封')


# ═════════ 弑序神罗 4169 ═════════
SEALMARK, CRACK, NODISPEL, NOPINK = 5418, 5419, 5417, 5420


def test_1394_scatter():
    b = own(1394, fsk=[NOP] * 5, fteam=(0, 0, 0)); b.step(N, N); assert b.full.count('致命印记') == 15           # 存活 >3
    b = own(1394, fsk=[NOP] * 5, fteam=(0, 0)); b.step(N, N); assert b.full.count('致命印记') == 5
    b = own(1394, fsk=[NOP] * 5); b.step(N, N); b.step(N, N); assert b.full.count('致命印记') == 5             # 只首次


def crack(b, side, n):
    b.op('count_fx', side, CRACK, 1, n)


def test_1394_mark_trigger():
    b = own(1394, fsk=[NOP]); b.step(N, 0); assert b.full.count('致命印记 3') == 1                       # 单技能最多 3 枚
    assert b.hp(1) == 1000 - 1000 // 4


def test_1394_crack_on_defeat():
    b = mk(0, [NOP], fsk=[hit(power=3000)], team=(sp(4169), sp(0)), stats=(1000, 300, 200, 300, 200, 300))
    b.step(N, 0); assert b.fx(1, CRACK) and b.get('fx_a', 1, -1, CRACK) == 1


def test_1394_appear_immunity():
    st_ = S((1605, 100, ST['害怕']))
    b = own(1394, fsk=[st_, hit()], stats=(3000, 300, 200, 300, 200, 50)); b.step(N, 0); assert not b.status(0, '害怕'); b.step(N, 0); assert b.status(0, '害怕')
    for n, taken in ((2, 0), (3, 0), (0, 1)):
        b = mk(0, [NOP], fsk=[hit()], team=(spec(4169, skills=[-101], stats=(3000, 300, 200, 300, 200, 50)),)); crack(b, 1, n) if n else None
        b.step(6, 0); assert (b.get('atk_dealt', 1) > 0) == bool(taken) and b.hp(0) == (3000 - b.get('atk_dealt', 1)), n
    b = mk(0, [NOP], fsk=[hit(crit=16)], team=(spec(4169, stats=(3000, 300, 200, 300, 200, 50)),)); crack(b, 1, 1); b.step(6, 0); assert b.hp(0) == 3000 and '致命一击' in b.log
    b = mk(0, [NOP], fsk=[hit()], team=(spec(4169, stats=(3000, 300, 200, 300, 200, 50)),)); crack(b, 1, 1); b.step(6, 0); assert b.hp(0) < 3000


def test_crack_effects():
    b = mk(0, [hit()], fsk=[NOP], fstats=BIG); crack(b, 1, 1); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 125 // 100
    b = mk(0, [NOP], fsk=[NOP], fstats=BIG); crack(b, 1, 1); b.op('fix', 1, 100); assert b.hp(1) == 9000 - 125
    b = mk(0, [NOP], fsk=[NOP], fstats=BIG); crack(b, 1, 2); b.op('fix', 0, 0); b.op('pct', 1, 100); assert b.hp(1) == 9000 - 125
    b = mk(0, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300)); crack(b, 1, 2); b.step(N, 0); assert b.get('atk_dealt', 1) == base(100) - base(100) // 4
    b = mk(0, [NOP], fsk=[NOP]); crack(b, 1, 3); b.step(0, 0); assert '先制 0:-1' in b.log


def test_crack_pink_out():
    b = mk(0, [NOP], fsk=[NOP]); crack(b, 1, 2); b.op('fix', 0, 100); assert b.hp(0) == 925


def test_1394_battle_end():
    b = own(1394, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert not b.fx(0, NODISPEL) and b.fx(0, NOPINK)
    b = own(1394, [S((43, 1))], fsk=[NOP]); b.set_hp(0, 600); b.step(0, N); assert b.fx(0, NODISPEL) and not b.fx(0, NOPINK)
    b = own(1394, fsk=[hit()]); b.step(N, 0); assert b.fx(0, 4003)


def test_1642_1643_1646_1648():
    b = mk(0, [S((1642, 100, 2))], fsk=[NOP] * 5); b.step(0, N); assert '致命印记' not in b.log
    b = mk(0, [S((1642, 100, 2))], fsk=[NOP] * 5); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.log.count('致命印记') == 2 and b.stages(1) == [0] * 6
    b = mk(0, [S((1643, 100))], fsk=[NOP]); crack(b, 1, 2); b.step(0, N); assert b.hp(1) == 800
    b = mk(0, [S((1646, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S((1646, 1))], fsk=[NOP]); crack(b, 1, 1); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(0, [S((1648, 25))], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 750 and b.hp(1) == 750
    b = mk(0, [S((1648, 25))], fsk=[NOP]); crack(b, 1, 1); b.set_hp(0, 500); b.step(0, N); assert b.hp(1) == 750 and '真实伤害' in b.log


def test_1644_1645():
    b = mk(0, [S((1644, 4, 2, 1))], fsk=[hit(), NOP], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0)
    assert len(b.statuses(1)) == 2 and '致命印记' not in b.log
    b = mk(0, [S((1644, 4, 2, 1))], fsk=[hit(), S((48, 5))], stats=(3000, 300, 200, 300, 200, 50), fstats=FOE); b.step(0, 1); assert not b.fx(1, SEALMARK)
    b.step(N, 0); assert '致命印记' in b.log
    b = mk(0, [S((1645, 4, 1, 50))], fsk=[NOP, hit()], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); b.step(N, 1); assert b.get('atk_dealt', 1) == base(100) // 2
    b.step(N, 1); assert b.get('atk_dealt', 1) == base(100)


def test_1649_1650():
    b = mk(0, [hit((1649, 20, 2, 10, 2))], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.fx(0, 478) and b.get('atk_dealt', 0) == base(100)
    b = mk(0, [hit((1649, 20, 2, 10, 2))], fsk=[NOP], fstats=BIG, det=True); crack(b, 1, 3); b.step(0, N); assert b.fx(0, 478)           # det：50% 仍视为不触发
    b = mk(0, [hit((1650, 100, 1, 2, 1))], fsk=[NOP] * 5, fstats=BIG); b.step(0, N); assert b.log.count('致命印记') == 1
    b = mk(0, [hit((1650, 100, 1, 2, 1))], fsk=[NOP] * 5, fstats=BIG); crack(b, 1, 2); b.step(0, N); assert b.log.count('致命印记') == 2


# ═════════ 圣战瑞尔斯 3482 ═════════
def test_792_seal_attr_after_attack():
    b = own(792, [hit(), NOP], fsk=[S((43, 2)), hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(1, 5000); b.step(0, 0)
    assert '技能无效' in b.log and b.hp(1) < 5000
    b = own(792, [NOP], fsk=[S((43, 2))], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(1, 100); b.step(0, 0); assert b.hp(1) > 100 and '技能无效' not in b.log


def test_792_attr_heal():
    b = own(792, [NOP], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 2000); b.step(0, N); assert b.hp(0) == 3000 and b.hp(1) == 8000
    b = own(792, [NOP], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 2100 and b.hp(1) == 7000     # 低于一半翻倍


def test_792_high_low():
    b = own(792, [hit()], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 2
    b = own(792, [hit()], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 2000); b.step(0, N); d = base(100)
    assert b.get('atk_dealt', 0) == d and b.hp(0) == 2000 + d and b.hp(1) == 9000 - 2 * d


def test_792_reflect():
    b = own(792, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 50), fstats=BIG); b.step(N, 0); d = b.get('atk_dealt', 1); assert b.hp(1) == 9000 - d // 4 and b.stages(0) == [0] * 6
    b = own(792, [NOP], fsk=[hit(power=900)], stats=(3000, 300, 200, 300, 200, 50), fstats=BIG); b.step(N, 0); d = b.get('atk_dealt', 1); assert d // 4 > 100 and b.stages(0) == [1] * 6


# ═════════ 墨影星魂 3932 ═════════
MOONUP = 5423


def test_1436_seal_and_count():
    b = own(1436, fsk=[S((43, 2))], fstats=BIG); b.set_hp(1, 100); b.step(N, 0); assert '技能无效' in b.log and b.get('fx_a', 0, -1, MOONUP) == 10
    b.step(N, 0); assert b.full.count('技能无效') >= 2


def test_1436_high_low():
    b = own(1436, [hit()], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300), fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 - base(100) - 350
    b = own(1436, [hit()], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 50), fstats=BIG); b.set_hp(1, 200); b.step(0, 0)
    assert '致命一击' in b.log and '先制 2:0' in b.log


def test_1436_moon_up():
    b = mk(3932, [NOP, hit()], fsk=[NOP], team=(spec(3866, skills=[-102], stats=(3000, 300, 200, 300, 200, 300)),), fstats=BIG); b.set('sm', 0, 0, 1)
    b.step(N, N); assert b.get('fx_a', 0, -1, MOONUP) == 10
    b.step(6, N); b.step(0, N); assert b.get('atk_dealt', 0) == base(100) * 110 // 100, b.get('atk_dealt', 0)


def test_1483_940():
    b = mk(0, [hit((1483, 2), crit=16)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.fx(0, 478)
    b = mk(0, [hit((1483, 2))], fsk=[NOP], fstats=BIG); b.step(0, N); assert not b.fx(0, 478)
    b = mk(0, [S((940, 1, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S((478, 3)), S((940, 1, 1))], fsk=[NOP]); b.step(0, N); b.step(1, N); assert b.stages(0) == [2, 1, 1, 1, 1, 1]


def test_1493():
    for pid, n in ((0, 3), (3866, 5)):
        second = spec(pid, skills=[-101], stats=ME) if pid else 0
        b = mk(0, [S((1493,))], fsk=[NOP], team=(sp(0), second)); b.step(0, N); assert b.hp(0) == 0
        b.step(7, N); assert b.fx(0, 48) and b.fx_turns(0, 48) == n, (pid, b.fx_turns(0, 48))


# ═════════ 阴灵魂姬 3488 ═════════
HJS = [29402, 31388, 25803, 25804, 31391]


def test_796_drain():
    b = own(796, [NOP], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 8850; b.step(0, N); assert b.hp(1) == 8600


def test_796_kill_fear_and_steal():
    b = own(796, [hit(power=3000)], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.hp(1) == 0; b.step(N, 6); assert b.status(1, '害怕')
    b = own(796, [hit(power=3000)], fsk=[NOP], fteam=(0,)); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[0] == 2; b.step(N, 6); assert b.stages(1)[0] == -2 and not b.status(1, '害怕')
    b = own(796, [hit(power=3000)], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(N, 6); b.step(0, N); assert '150' in b.full


def test_796_forms():
    b = mk(3488, [29402, 31388, 25803, 25804, 31391], fsk=[NOP], fstats=BIG)
    b.step(2, 0); assert '冥妖之悼' in b.full and '先制 1:' in b.log, b.log


def test_1270_839():
    b = mk(0, [S((1270, 100, 6, 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, '害怕')
    b = mk(0, [S((1270, 0, 6, 1)), NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); assert b.get('atk_dealt', 1) == 0 and b.hp(0) == 3000
    b = mk(0, [S((839, 25))], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 750 and b.hp(1) == 750


# ═════════ 坦普瑞 4387 ═════════
def test_1606_round_start():
    b = own(1606, [NOP], fsk=[NOP] * 2); full = b.get('pp', 1, -1, 1); b.step(N, N); assert b.pp(1)[1] == full - 1
    pp = b.pp(1); b.set_status(1, '害怕', 3); b.step(0, N); assert b.pp(1)[1] == pp[1]


def test_1606_end_pp():
    b = own(1606, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.set('pp', 0, 0, -1, 0); b.step(N, N)
    assert b.pp(0)[0] == 1 and b.hp(0) == 100 + 333 and b.hp(1) == 9000 - 333 and not b.status(1, '沉默')
    b = own(1606, [NOP] * 3, fsk=[NOP], fstats=BIG)
    for i in range(3): b.set('pp', 0, 0, -1, i)
    b.step(N, N); assert b.status(1, '沉默') and b.pp(0)[:3] == [1, 1, 1]


def test_1631():
    b = mk(0, [S((1631, 3, 3)), NOP], fsk=[NOP, hit()], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.step(0, N); assert b.hp(1) == 6000
    b.step(N, 1); assert b.hp(1) == 6000; b.step(N, N); assert b.hp(1) == 3000; b.step(N, N); assert b.hp(1) == 3000
    b = mk(0, [S((1631, 3, 3)), S((1493,))], fsk=[NOP], fstats=BIG, team=(0,)); b.step(0, N); b.step(1, N); assert b.hp(0) == 0 and b.hp(1) == 3000


# ═════════ 库坦 4503 ═════════
def test_1717_boost_and_switch():
    b = own(1717, [NOP], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.stages(0) == [2, 2, 0, 0, 0, 0] and 6 in b.legal(1)
    b = own(1717, [NOP], fsk=[NOP], fteam=(0,)); b.set_stages(0, [-4, -4, 0, 0, 0, 0]); b.step(0, N); assert 6 not in b.legal(1)


def test_1717_pp():
    b = own(1717, [NOP, hit()], fsk=[NOP]); b.set('pp', 0, 0, -1, 1); b.step(0, N); assert b.status(1, '流血') and b.pp(0)[1] == 0
    b = own(1717, [NOP, hit()], fsk=[S((48, 3)), hit()], stats=(3000, 300, 200, 300, 200, 50)); b.set('pp', 0, 0, -1, 1); b.step(0, 0)
    assert not b.status(1, '流血') and b.pp(0)[1] > 0 and b.fx(0, 5428)
    b.set_hp(0, 100); b.step(N, 1); assert b.hp(0) < 100


def test_1775():
    b = mk(0, [S((1775, 1))], fsk=[hit(), NOP], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); assert b.pp(1)[0] == 0 and b.pp(1)[1] > 0


# ═════════ 贝狄薇尔 4184 ═════════
BDW = 5430
BD = [38461, 29019, 34890, 27494, 34895]


def test_1580_pp():
    b = own(1580, [NOP], fsk=[NOP] * 2, stats=(3000, 300, 200, 300, 200, 300)); f = b.get('pp', 1, -1, 1); b.step(0, N); assert b.pp(1)[1] == f - 2
    b = own(1580, [NOP], fsk=[NOP, NOP], stats=(3000, 300, 200, 300, 200, 50)); b.step(0, 0); assert 0 in b.pp(1)[:2]


def test_1580_fields():
    b = own(1580, [NOP], fsk=[hit(power=900)], fstats=BIG, stats=(1000, 300, 200, 300, 200, 300)); b.step(N, 0)
    assert b.get('fx_a', 0, -1, BDW) == 1 and b.get('atk_dealt', 1) == 400 and b.fx(0, 4003)
    b = own(1580, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300), fstats=(400, 300, 200, 300, 200, 100)); b.set_hp(0, 2000); b.step(N, 0)
    assert b.get('fx_a', 0, -1, BDW) == 2 and b.hp(1) == 400 - 133 and b.hp(0) == 2000 - base(100) + 133
    b = own(1580, [NOP], fsk=[S((43, 1))], fstats=(400, 300, 200, 300, 200, 100)); b.set_hp(1, 100); b.step(N, 0); assert b.hp(1) == 100


def test_1580_shield_end():
    b = own(1580, [NOP], fsk=[NOP], fstats=BIG); b.step(N, N); b.step(N, N); assert b.get('shield', 0) <= 0; b.step(N, N); assert b.get('shield', 0) == 500 and b.get('cover', 0) == 500


def test_2539_nolimit():
    b = mk(4184, BD, fsk=[NOP], fstats=BIG); b.set('pp', 0, 0, -1, 2); b.step(N, N); assert 2 in b.legal(0)


def test_1666_2540():
    b = mk(0, [hit((1666, 5, 10, 15), power=10)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.get('atk_dealt', 0) >= base(10) * 10 - 10
    b = mk(0, [S((2540, 0, 1, 1))], fsk=[NOP]); b.step(0, 0); b.step(0, 0); assert '先制 0:-2' in b.log


def test_2229():
    b = mk(0, [S((2229, 3)), NOP], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6; b.step(1, N); assert b.stages(0) == [2] * 6


def test_1635_948_1667():
    b = mk(0, [S((1635, 500, 3)), NOP], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300)); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 600
    b.step(1, N); b.step(1, N); assert b.hp(0) == 600; b.step(1, N); assert b.hp(0) == 3000
    b = mk(0, [S((948, 0))], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '麻痹') and b.stages(0)[0] == 1
    b = mk(0, [S((1667,)), NOP], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.status(1, '束缚'); b.step(1, N); assert 6 not in b.legal(1)


# ═════════ 乌瑞娅 3763 ═════════
def test_1816_convert_retrigger():
    b = own(1816, [NOP], fsk=[hit(), NOP], team=(0,), fstats=BIG, stats=(3000, 300, 200, 300, 200, 50)); b.set_hp(0, 1000); b.step(N, 0); assert b.hp(0) > 1000 + base(100) - 5 and b.get('shield', 0) == 0
    b.step(6, N); b.step(5, N); assert b.get('shield', 0) == 0
    b = own(1816, [NOP], fsk=[hit(), NOP], team=(0,), fstats=BIG, stats=(3000, 300, 200, 300, 200, 50)); b.step(N, 1); b.step(6, N); b.step(5, N); assert b.get('shield', 0) == 300


def test_1816_team_and_end():
    b = own(1816, [hit()], fsk=[NOP], team=(0, 0), fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.set_hp(0, 100); b.step(0, N)
    assert b.get('atk_dealt', 0) == base(100) * 140 // 100 and b.hp(0) == 1100 and b.hp(1) == 9000 - base(100) * 140 // 100 - 1000
    b = own(1816, [NOP], fsk=[S((48, 3))], fstats=FOE, stats=(3000, 300, 200, 300, 200, 300)); b.step(N, N); assert b.fx(0, 191)


def test_1422():
    b = mk(0, [S((1422, 300, 300))], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300)); b.set_hp(0, 1000); b.step(0, 0); assert b.get('cover', 0) == 300
    b.op('fix', 0, 500); assert b.get('cover', 0) == 0 and b.hp(0) == 1000 - 200 + 300, (b.get('cover', 0), b.hp(0))


# ═════════ 爵刻·黑沃德 4454 ═════════
def test_1668_appear_and_mark():
    b = own(1668, [NOP], fsk=[NOP], team=(0, 0), fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.set_hp(0, 100); b.step(0, 0)
    assert '进入流血 1 回合' in b.full and '爵刻 1 枚' in b.full and '先制 1:0' in b.log and b.hp(1) == 9000 - 3000


def test_1668_count_and_bench():
    b = mk(0, [NOP], fsk=[NOP], team=(spec(4454, skills=[-101], stats=(3000, 300, 200, 300, 200, 300)), sp(0), sp(0)), fstats=BIG)
    b.set('hp', 500, 0, 2); b.step(6, N); b.step(0, N); assert '爵刻 2 枚' in b.full and b.get('hp', 0, 2) == 600


def test_1668_attack():
    b = own(1668, [hit()], fsk=[NOP], fstats=BIG, stats=(3000, 300, 200, 300, 200, 300)); b.step(0, N); d = b.get('atk_dealt', 0); assert d == base(100)
    assert 9000 - b.hp(1) - d - 3000 in range(200, 401), b.hp(1)


def test_547():
    b = mk(0, [S((547, 16, 3))], fsk=[NOP]); b.step(0, N); assert b.status(0, '流血') and b.status(1, '流血')


# ═════════ 洛基 4361 ═════════
ARC = 5434


def loki(sk=(NOP,), fsk=(), **kw):
    kw.setdefault('stats', (3000, 300, 200, 300, 200, 300)); kw.setdefault('fstats', BIG)
    return mk(0, list(sk), fsk=list(fsk), team=(spec(4361, skills=[-101], stats=(3000, 300, 500, 300, 200, 300)),), **kw)


def test_2055_layers_and_arc():
    b = loki(fsk=[hit()])
    for i in range(4): b.step(N, 0)
    assert b.full.count('堕恶神祇') == 3 and b.get('fx_a', 1, -1, ARC) == 180
    b.step(6, N); assert b.get('shield', 0) == 300 and b.get('cover', 0) == 300


def test_2055_helm():
    b = loki(sk=[NOP], fsk=[hit(), hit(power=900), NOP])
    for i in range(3): b.step(N, 0)
    b.step(6, 1); assert b.get('shield', 0) <= 0                                   # 切入当回合护盾被打掉
    h = b.hp(0); b.step(0, 1); assert b.hp(0) == h and '技能无效' in b.full        # 下回合免疫对手攻击
    assert b.get('fx_a', 1, -1, ARC) <= 0 or b.get('fx_a', 1, -1, ARC) == -9999


def test_arc_execute():
    b = mk(0, [hit()], fsk=[NOP], fstats=BIG); b.op('count_fx', 1, ARC, 1, 8950); b.step(0, N); assert b.hp(1) == 0 and '斩杀' in b.full


def test_1795_1796_1798():
    b = mk(0, [hit((1795, 5, 1), power=10)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.get('atk_dealt', 0) >= base(10) * 5 - 5
    b = mk(0, [S((1796, 30, 3))], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 6300 and '百分比伤害' in b.full
    b = mk(0, [S((1798, 100, 23, 1)), NOP], fsk=[NOP]); b.step(0, N); b.step(1, N); assert b.status(1, '诅咒')
    b = mk(0, [S((1798, 100, 23, 1)), NOP], fsk=[NOP, hit()]); b.step(0, N); b.step(1, 1); assert not b.status(1, '诅咒') and b.fx(1, 4011)


def test_2545_transforms_fifth():
    """登场时：带芳华寂灭 → 邪灵系，第五变为瑰·极天阴谕；带幽冥鬼甲 → 神秘系，第五变为瑰·伏心命朽；两个都带则都不生效。"""
    from seer_env.data import SKILL_INDEX as SKILLS
    ix = {38462: SKILLS[38462], 38463: SKILLS[38463], 31391: SKILLS[31391]}
    for sk, to in (([29402, 31388, 25803, 25804, 31391], 38462), ([29402, 31388, 25415, 25804, 31391], 38463), ([29402, 25415, 25803, 25804, 31391], 31391)):
        b = mk(3488, sk, fsk=[NOP], fstats=BIG); b.step(N, N); assert b.get('sk', 0, -1, 4) == ix[to], to
        h = b.hp(1); b.step(4, N); assert b.hp(1) < h
