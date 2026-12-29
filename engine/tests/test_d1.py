"""第 2 批觉醒形态（fx_d1）：沧岚 1932、霍德尔 1834、苍月影 1718、哈肯萨 1756、格劳瑞 2176。
期望值由官方描述（soulmarks/effects）、术语表和机制解析（cv40852609、opus926981013386559527、cv54329890）推出。"""
from seer_env import *
from seer_env.data import ST
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE
from test_check_a import own, bound

TEAR, WATER, FREF, SEED, ROOT, YU, CAN, LEI, FA, HITF, GC, NC, IGN = 5200, 5201, 5202, 5203, 5204, 5206, 5207, 5208, 5209, 5210, 5211, 5212, 5213
BLOCK, SEAL, NOSW, PRIO, IMMN, LOCKDN = 5141, 478, 4002, 4003, 1440, 1684
SLOW = (1000, 300, 200, 300, 200, 50); BIG = (9000, 300, 200, 300, 200, 100); B = base(100)
G = 3994
def lay(b, side, eid): return b.get('fx_a', side, -1, eid) if b.fx(side, eid) else 0
def dealt(b, side=0): return b.get('atk_dealt', side)
def near(a, b, d=2): assert abs(a - b) <= d, (a, b)
def give(b, side, eid, n, a1=0):                       # 直接给标记层数：借 count_fx 建条目再写层数
    if not b.fx(side, eid): b.op('count_fx', side, eid, 1, n, a1)
    assert lay(b, side, eid) == n
def st(name, turns=2, pct=100): return S((936, pct, ST[name], turns))
def inflict(name): return S((1605, 100, ST[name]))


# ═════════ 沧岚 1932 ═════════
def test_1932_shield_prio_water():
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.get('shield', 0) == 400 and lay(b, 0, WATER) == 1
    near(dealt(b), B * 125 // 100)
    b.step(0, 0); assert b.get('prio', 0) == 1; near(dealt(b), B * 150 // 100)                  # 每道 25%

def test_1932_water_cap_8_kept_after_leaving():
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG, team=(0,)); b.step(0, N); b.step(6, N); b.step(5, N); assert lay(b, 0, WATER) == 0     # 没到 8 道：下场清空
    for i in range(9): b.set('pp', 5, 0, -1, 0); b.step(0, N)
    assert lay(b, 0, WATER) == 8; near(dealt(b), B * 3); b.step(6, N); b.step(5, N); assert lay(b, 0, WATER) == 8                          # 达到 8 道后本场保留

def test_1932_no_shield_no_pp_and_tear():
    b = own(1932, [hit(), NOP], fsk=[NOP], fstats=BIG); b.step(N, N); p = b.pp(0); b.step(0, N); assert b.pp(0)[0] == p[0] - 1 and lay(b, 1, TEAR) == 0      # 有护盾：正常耗 PP、不挂泪
    b.op('clear_shield', 0); p = b.pp(0); w = lay(b, 0, WATER); b.step(0, N); assert b.pp(0)[0] == p[0] and lay(b, 1, TEAR) == 1 and lay(b, 0, WATER) == w
    b.step(1, N); assert b.pp(0)[1] == p[1] and lay(b, 1, TEAR) == 1                            # “所有技能”不耗 PP；属性技能不挂泪
    for _ in range(5): b.step(0, N)
    assert lay(b, 1, TEAR) == 4                                                                # 最高 4 滴

def test_1932_pink_capped_by_this_shield():
    b = own(1932, fsk=[S((1680, 1))], stats=(3000, 300, 200, 300, 200, 300)); b.step(N, N); b.op('pct', 0, 900); assert b.hp(0) == 2600; b.op('fix', 0, 900); assert b.hp(0) == 2200     # 不超过 400
    b.op('fix', 0, 100); assert b.hp(0) == 2100
    b = own(1932, fsk=[hit()], stats=(3000, 300, 200, 300, 200, 50)); b.step(N, 0); left = b.get('shield', 0); assert left == 400 - B; b.op('pct', 0, 900); assert b.hp(0) == 3000 - left   # 随护盾数值下降
    b.op('clear_shield', 0); h = b.hp(0); b.op('pct', 0, 900); assert b.hp(0) == h - 900        # 护盾没了就不锁

def test_1932_battle_end_block_or_moon():
    b = own(1932, fsk=[NOP], stats=SLOW); b.set_hp(0, 500); b.step(N, 0); assert b.hp(0) == 750 and b.hp(1) == 750
    b.set_hp(0, 900); b.step(N, 0); assert b.hp(0) == 1000 and b.hp(1) == 650                   # 按实际恢复量（水王类）
    b = own(1932, fsk=[hit(power=400)], stats=SLOW, fstats=(1000, 300, 200, 300, 200, 100)); b.step(N, 0); assert b.hp(0) < 1000 and b.fx_cnt(0, BLOCK) == 1 and b.hp(1) == 1000
    b.op('clear_shield', 0); h = b.hp(0); b.step(N, 0); assert dealt(b, 1) == 0 and b.hp(0) == min(1000, h + 250)      # 抵挡掉：没受到攻击伤害→恢复
    b.set_hp(0, 1000); b.step(N, 0); assert dealt(b, 1) > 0                                    # 只抵挡 1 次

def test_1932_moon_when_foe_already_dead():                                                   # cv34789644：对手体力为 0 不影响恢复
    b = own(1932, [hit(power=2000)], fsk=[S(prio=5)], stats=SLOW, fteam=(0,)); b.set_hp(0, 500); b.step(0, 0); assert b.get('dead', 1, 0) == 1 and b.hp(0) == 750

def test_1932_foe_cannot_clear_down():
    clr = S((1684, 1))
    b = own(1932, [hit(), NOP], fsk=[S((1232,)), NOP], fstats=BIG); b.step(0, N); b.op('clear_shield', 0); b.step(0, N); assert lay(b, 1, TEAR) and lay(b, 0, WATER) and bound(b, 0, LOCKDN)
    b.set_stages(1, [-1] * 6); b.step(N, 0); assert b.stages(1) == [-1] * 6                     # 反转不掉
    b = own(1932, [hit(), NOP], fsk=[S((1232,)), NOP], fstats=BIG); b.step(0, N); b.set_stages(1, [-1] * 6); b.step(N, 0); assert b.stages(1) == [1] * 6                                  # 只有水没有泪：不锁

def test_tear_3_shield_off_4_ignores_immunity():
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); b.op('shield', 1, 5000); give(b, 1, TEAR, 2); b.op('clear_shield', 1); b.op('shield', 1, 5000); b.step(0, N); assert dealt(b) == 0
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); b.op('shield', 1, 5000); give(b, 1, TEAR, 3); b.step(0, N); assert dealt(b) > 0 and b.get('shield', 1) == 5000                          # 承伤效果失效
    for eid in (816, BLOCK, 5107):                                                              # 免疫并反真伤 / 抵挡 / 回合类免疫伤害
        for n in (3, 4):
            b = own(1932, [hit()], fsk=[NOP], fstats=BIG); give(b, 1, TEAR, n); b.op('count_fx' if eid != 5107 else 'turns_fx', 1, eid, 2); b.step(0, N)
            assert (dealt(b) > 0) == (n == 4) and b.hp(0) == (1000 if n == 4 or eid != 816 else b.hp(0)), (eid, n)
            if n == 4 and eid != 5107: assert b.fx_cnt(1, eid) == 2                             # 不触发也不消耗
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); give(b, 1, TEAR, 4); b.op('count_fx', 1, 570, 1); b.step(0, N); assert dealt(b) > 0 and b.fx_cnt(1, 570) == 1                          # 攻击也不能被免疫；旧精灵的次数盔被无视时保留（opus1272836909956071431）

def test_tear_4_not_ignoring_cannot_deal_and_cuts():                                            # cv40852609：无法造成攻击伤害、减伤 100% 不能无视
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); give(b, 1, TEAR, 4); b.op('turns_fx', 1, 4710, 2); b.step(0, N); assert dealt(b) == 0
    b = own(1932, [hit()], fsk=[NOP], fstats=BIG); give(b, 1, TEAR, 4); b.op('turns_fx', 1, 599, 2, 100); b.step(0, N); assert dealt(b) == 0

def test_tear_shared_with_team_and_gone_when_canglan_dies():
    b = own(1932, [NOP], fsk=[NOP, hit(power=900)], fstats=BIG, team=(spec(0, skills=[-101], stats=ME),)); give(b, 1, TEAR, 4); b.op('count_fx', 1, 816, 1); b.step(6, N); assert lay(b, 1, TEAR) == 4
    b.step(5, N); b.op('clear_shield', 0); b.set_hp(0, 1); b.step(N, 1); assert b.get('dead', 0, 0) == 1 and not b.fx(1, TEAR)
    b = own(1932, [NOP], fsk=[NOP], fstats=BIG, team=(0, 0)); give(b, 1, TEAR, 2); b.step(6, N); b.op('bench_hurt', 0, 0, 5000); b.step(N, N); assert not b.fx(1, TEAR)                   # 在场下阵亡也消失

def test_1019_2262_2263_2264():
    b = own(1932, [hit((1019, 300, 2), power=200)], fsk=[S((897, 1)), NOP], fstats=BIG, stats=ME); b.step(0, 0); assert dealt(b) > 300 and b.fx(0, SEAL) and b.hp(1) < 9000 and b.stages(1) == [0] * 6
    b.step(N, 0); assert b.stages(1) == [0] * 6; b.step(N, 0); assert b.stages(1) != [0] * 6 or not b.fx(0, SEAL)
    b = own(1932, [hit((1019, 300, 2), power=60)], fsk=[NOP], fstats=BIG); b.step(0, N); assert 0 < dealt(b) <= 300 and not b.fx(0, SEAL)
    b = own(1932, [S((2262,))], fsk=[NOP], fstats=BIG); b.step(N, N); give(b, 1, TEAR, 3); b.step(0, N); assert lay(b, 0, WATER) == 3; b.step(0, N); assert lay(b, 0, WATER) == 3          # 高于才给
    b = own(1932, [hit((2263, 250))], fsk=[NOP], fstats=BIG); b.step(N, N); b.op('shield', 0, 150); b.step(0, N)                                                                           # 550 → 2 次，消耗后无护盾再 +1
    assert b.get('shield', 0) == 0 and lay(b, 1, TEAR) == 3 and b.status(1, '冻伤') > 0 and lay(b, 0, WATER) == 1
    k = S((2264, 25))
    for w, t, tru in ((0, 0, 0), (4, 2, 125), (8, 4, 250)):
        b = own(1932, [k], fsk=[NOP], fstats=BIG); b.step(N, N); b.set_hp(0, 400); b.set_hp(1, 9000)
        if w: give(b, 0, WATER, w)
        if t: give(b, 1, TEAR, t)
        b.op('turns_fx', 1, 4223, 1, 100); b.step(0, N)                                        # 对手百分比伤害减免 100%：只剩真实部分
        assert b.get('true_taken', 1) == tru and b.hp(1) == 9000 - tru and b.hp(0) == min(1000, 400 + 250 * t // 4 + 250), (w, t, b.hp(0), b.hp(1))


# ═════════ 霍德尔 1834 ═════════
def test_1834_fear_reflect_until_next_tick():
    b = own(1834, fsk=[inflict('烧伤'), NOP], fteam=(0,), stats=SLOW, fstats=BIG); b.step(N, 0); assert b.status(0, '烧伤') == 0 and b.status(1, '害怕') > 0 and b.status(1, '烧伤') == 0
    b = own(1834, fsk=[inflict('烧伤'), NOP], stats=SLOW, fstats=BIG); b.step(N, N); assert b.fx_turns(0, FREF) == 1; b.set_hp(0, 400); b.step(N, 0); assert b.status(0, '烧伤') == 0       # 上回合给的管到下回合扣减点
    b.set_status(1, '害怕', 0); b.set_hp(0, 400); b.step(N, 0); assert b.status(0, '烧伤') > 0                                                                                             # 低于一半：不再给

def test_1834_reflect_ignores_resistance_not_immunity():                                        # opus1094388659561431047
    r = spec(0, stats=BIG, res=(0, 0, 0, 100, 100, 100)); c = [custom_skill(0, '属性', 0, [(1605, 100, ST['烧伤'])]), custom_skill(1)]
    b = Battle([spec(3941, skills=c[1:], stats=SLOW, adv=1)], [spec(0, skills=c, stats=BIG, res=(0, 0, 0, 100, 100, 100))]); b.step(N, 0); assert b.status(1, '害怕') > 0
    b = Battle([spec(3941, skills=c[1:], stats=SLOW, adv=1)], [spec(0, skills=c, stats=BIG)]); b.op('turns_fx', 1, 48, 3); b.step(N, 0); assert b.status(1, '害怕') == 0 and b.status(0, '烧伤') == 0

def test_1834_reflect_beats_skill_reflect_and_mirror():
    b = own(1834, [S((191, 4))], fsk=[inflict('烧伤'), NOP], stats=ME, fstats=BIG); b.step(0, 0); assert b.status(1, '害怕') > 0 and b.status(1, '烧伤') == 0                             # 与技能弹控并存：最终仍是害怕
    b = own(1834, [NOP], fsk=[inflict('烧伤'), S((191, 4))], stats=SLOW, fstats=BIG); b.step(N, 1); b.step(N, 0); assert b.status(0, '害怕') == 0 and b.status(1, '害怕') == 0             # 对手也弹控：互相挡住
    c = [custom_skill(0, '属性', 0, [(1605, 100, ST['烧伤'])]), custom_skill(1)]
    b = Battle([spec(3941, skills=c, adv=1)], [spec(3941, skills=c, adv=1)]); b.step(0, N); assert b.status(0, '害怕') == b.status(1, '害怕') == b.status(1, '烧伤') == 0                  # 镜像对局不会无限互弹
    b = own(1834, [inflict('沉默')], fsk=[S((191, 4)), NOP], stats=SLOW, fstats=BIG); b.step(N, 0); b.step(0, N); assert b.status(0, '沉默') == 0                                          # 自己附加的沉默被弹回也免疫

def test_1834_battle_end():
    b = own(1834, fsk=[NOP], stats=SLOW); b.set_hp(0, 400); b.step(N, N); assert b.status(1, '害怕') > 0 and b.hp(1) == 1000 and b.hp(0) == 400
    b = own(1834, fsk=[S((48, 5))], stats=SLOW); b.set_hp(0, 400); b.step(N, 0); assert b.status(1, '害怕') == 0 and b.hp(1) == 1000 - 333 and b.hp(0) == 733                          # 未触发→吸取 1/3
    b = own(1834, fsk=[NOP], stats=SLOW); b.set_hp(0, 600); b.step(N, N); assert b.hp(1) == 1000 and b.hp(0) == 600
    b = own(1834, fsk=[hit(power=900)], stats=SLOW, fteam=(0,), team=(0,)); b.set_hp(0, 10); b.step(N, 0); h = b.hp(1); assert h == 1000                                                   # 先手被击杀：战阶结束整段跳过，没有补偿

def test_seed_grows_and_absorbs_pp():
    b = own(1834, [S((2138,)), NOP], fsk=[NOP, NOP], fstats=BIG); b.set('pp', 0, 0, -1, 1); b.step(0, N); assert lay(b, 1, SEED) == 2 and b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 1      # 初始 1 级，每回合结束后成长
    assert b.pp(0)[1] == 1                                                                      # 霍德尔在场：吸到的 PP 归自己
    b.step(0, N); assert lay(b, 1, SEED) == 3 and lay(b, 0, ROOT) == 0                          # 没成熟不收割，也不重置
    for _ in range(2): b.set_hp(1, 9000); b.step(1, N)
    assert lay(b, 1, SEED) == 5; q = b.pp(1); b.set_hp(1, 9000); b.step(N, N); assert b.pp(1) == q and lay(b, 1, SEED) == 5                                                                               # 5 级后不再吸 PP
    b.set_hp(1, 100); b.op('heal', 1, 1000); assert b.hp(1) == 850                              # 恢复 -25%
    b.step(0, N); assert not b.fx(1, SEED) and lay(b, 0, ROOT) == 1                              # 收割成 1 层根

def test_seed_kept_offfield_only_active_grows():
    b = own(1834, [S((2138,)), NOP], fsk=[NOP], fstats=BIG, fteam=(0,), team=(0,)); b.step(0, N); b.step(N, 6); b.step(N, N); b.step(N, 5); assert lay(b, 1, SEED) == 3                   # 换下的 2 回合不长
    b.set('pp', 0, 0, 1, 0); b.step(6, N); assert b.pp(0)[0] == 0 or b.get('pp', 0, 1, 0) == 0   # 队友在场：不享受回 PP

def test_root_true_damage_and_kill_clear():
    b = own(1834, [hit()], fsk=[NOP], fstats=BIG); give(b, 0, ROOT, 3); b.step(0, N); assert b.get('true_taken', 1) == 240                                                                # 每层 80 真伤
    b = own(1834, [hit(power=900)], fsk=[NOP], fteam=(0, 0)); give(b, 0, ROOT, 2); b.set_hp(1, 10); b.step(0, N); b.step(N, 6); assert sum(x == 0 for x in b.pp(1)[:5]) >= 2
    assert sum(1 for k in range(5) if b.get('sk', 1, -1, k) and b.pp(1)[k] == 0) == 2

def test_2141_root_after_soulmark():                                                            # opus926981013386559527：0 层根击杀先清 PP 后得根，不清下一只
    b = own(1834, [hit((2141,), power=900), S((2138,))], fsk=[NOP], fteam=(0,)); b.step(1, N); b.set_hp(1, 10); b.step(0, N); assert lay(b, 0, ROOT) == 1; b.step(N, 6)
    assert all(b.pp(1)[k] > 0 for k in range(5) if b.get('sk', 1, -1, k))
    b = own(1834, [hit((2141,), power=900)], fsk=[NOP], fteam=(0,)); b.set_hp(1, 10); b.step(0, N); assert not b.fx(0, ROOT)                                                              # 对手没有晦暗之因

def test_1834_defeated():
    b = own(1834, fsk=[hit(power=900)], team=(0,), stats=SLOW); give(b, 1, SEED, 3); b.set_hp(0, 10); b.step(N, 0)
    assert b.status(1, '害怕') > 0 and sum(1 for k in range(5) if b.get('sk', 1, -1, k) and b.pp(1)[k] == 0) == min(3, sum(1 for k in range(5) if b.get('sk', 1, -1, k)))
    seen = 0
    for s in range(40):
        b = own(1834, fsk=[hit(power=900)], team=(0,), stats=SLOW, det=False, seed=s); give(b, 1, SEED, 5); b.set_hp(0, 10); b.step(N, 0); seen += b.status(1, '诅咒') > 0
    assert 18 <= seen <= 36, seen                                                                # 每级 20% → 5 级约 67%

def test_1774_2139_2140():
    for f, n in ((0, 1), (1, 0)): b = own(1834, [S((1774,))], fsk=[hit(), NOP]); b.step(0, f); assert b.get('prio', 0) == n
    g = hit((2139, 30))
    b = own(1834, [g], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.status(1, '害怕') > 0; near(dealt(b), B)
    b = own(1834, [g], fsk=[NOP], fstats=BIG); give(b, 1, SEED, 1); give(b, 0, ROOT, 2); b.step(0, N); assert b.status(1, '诅咒') > 0 and b.status(1, '害怕') == 0; near(dealt(b), B * 160 // 100)
    k = S((2140, 25, 5, 1))
    b = own(1834, [k], fsk=[NOP], fteam=(0,)); give(b, 1, SEED, 5); b.set_hp(0, 400); b.set_status(1, '害怕', 0); b.step(0, N); assert '百分比伤害 500' in b.log and not b.fx(0, NOSW)
    b = own(1834, [k], fsk=[NOP], fteam=(0,)); b.op('cover', 1, 5000); b.step(0, N); assert bound(b, 0, NOSW) and 6 not in b.legal(1); b.step(N, N); assert 6 in b.legal(1)            # 体力没减少：下 1 回合不能换


# ═════════ 苍月影 1718 ═════════
def test_1718():
    b = own(1718, [hit(), NOP], fsk=[NOP], fstats=BIG, stats=(9000, 300, 200, 300, 200, 300)); b.set_hp(0, 1000); b.op('turns_fx', 1, 47, 5); b.step(0, 0); assert b.get('prio', 0) == 1
    assert not b.fx(1, 47) and b.hp(0) == 1000 + 3000 and b.get('pink_taken', 1) == 3000        # 没冰封：断回合、改吸取
    b.set_status(1, '冰封', 3); b.set_hp(1, 9000); h = b.hp(0); b.step(0, N); assert b.get('prio', 0) == 0 and b.get('pink_taken', 1) == 3000 and b.hp(0) == h                         # 冰封中：先制没有、只附加
    b.op('turns_fx', 1, 47, 5); b.set_status(1, '冰封', 0); b.step(1, N); assert not b.fx(1, 47) and b.get('pink_taken', 1) == 0                                                      # 属性技能也判冰封/断回合，不附加伤害
    k = 0
    for s in range(60): b = own(1718, [NOP], fsk=[NOP], det=False, seed=s); b.step(0, N); k += b.status(1, '冰封') > 0
    assert 18 <= k <= 42, k

def test_1718_before_damage():                                                                  # 结构化描述“造成伤害前”：先吸取，再扣攻击伤害
    b = own(1718, [hit()], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.log.index('百分比伤害 3000') < b.log.index('攻击伤害')

def test_770_1980():
    b = own(1718, [S((770,))], fsk=[NOP]); b.set_hp(0, 1); b.step(0, N); assert b.hp(0) == 1; b.set_status(1, '中毒', 3); b.step(0, N); assert b.hp(0) == 1000
    for pw, y in ((100, True), (400, False)): b = own(1718, [hit((1980, 280, 2), power=pw)], fsk=[NOP], fstats=BIG); b.step(0, N); assert (dealt(b) < 280) == y == b.fx(0, 191)


# ═════════ 哈肯萨 1756 ═════════
def test_1756_first_appear_counts_dragons():
    dr = 3022                                                             # 王之哈莫（龙系）
    for ft, n in (((0, 0), 0), ((dr,), 10), ((dr, dr), 20), ((dr, 3809), 40), ((3809, dr, dr), 50)):
        b = own(1756, fsk=[NOP], fteam=ft, team=(0,), stats=SLOW); b.step(N, N); assert lay(b, 0, YU) == n and lay(b, 0, CAN) == (1 if n < 50 else 0), (ft, lay(b, 0, YU), lay(b, 0, CAN))
    b.step(6, N); b.step(5, N); assert lay(b, 0, YU) == 50                                       # 只算首次登场，下场保留

def test_1756_layers():
    b = own(1756, [hit()], fsk=[NOP], fstats=BIG); give(b, 0, YU, 20); b.step(0, N); near(dealt(b), B * 140 // 100); assert '固定伤害 20，' in b.log                                    # 每层余恨 +2%；残怨＝回合数，每层 20 固伤
    b.step(0, N); assert lay(b, 0, CAN) == 2 and b.log.index('固定伤害 40') < b.log.index('初伤')                                                           # 命中前
    b = own(1756, [hit()], fsk=[NOP], fstats=BIG); give(b, 0, YU, 49); b.step(0, N); b.step(0, N); assert lay(b, 0, CAN) == 1                                                             # 合计 50 层

def test_1756_battle_end():
    b = own(1756, fsk=[NOP], stats=SLOW); b.set_hp(0, 500); b.step(N, N); assert b.hp(0) == 833 and b.hp(1) == 667 and not b.fx(0, PRIO)
    b = own(1756, fsk=[NOP], stats=SLOW, fstats=BIG); b.set_hp(0, 900); b.step(N, N); assert b.hp(0) == 1000 and b.hp(1) == 8900                                                         # 最高为已损失体力
    b = own(1756, [NOP], fsk=[NOP], stats=SLOW); b.set_hp(1, 900); b.step(N, N); assert b.hp(1) == 900; b.step(0, 0); assert b.get('prio', 0) == 1                                       # 对手低于自身：下回合先制+1
    b = own(1756, [NOP], fsk=[NOP], stats=SLOW); give(b, 0, YU, 30); b.set_hp(0, 700); b.set_hp(1, 600); b.step(N, N); assert b.hp(0) == 1000 and b.hp(1) == 300                          # 31 层：取消条件（损失 300 封顶）
    b.step(0, 0); assert b.get('prio', 0) == 2                                                   # 且先制 +2

def test_1839_2054_2055_1605_1225_2056():
    b = own(1756, [S((1839, 4, 2, 3)), NOP], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=BIG); b.set_hp(0, 2000); b.set_hp(1, 6000); b.step(0, N)
    assert b.hp(0) == 9000 and b.hp(1) == 3000                                                  # 使用技能回 1/2（4500），回合结束后吸 1/3（对手 -3000）；对手体力低于自身，魂印不回
    b.step(N, N); assert b.hp(1) == 1 or b.hp(1) == 0                                            # 不出手的回合也吸
    b = own(1756, [S((1839, 4, 2, 3)), hit(power=900)], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fteam=(0,)); b.step(0, N); b.set_hp(0, 100); b.set_hp(1, 10); b.step(1, N); assert b.hp(0) == 4600   # 击败对手：不吸取
    b = own(1756, [S((2054, 2, 1)), hit(crit=16)], fsk=[NOP], fstats=BIG); b.step(0, N); b.step(1, N); assert b.fx_cnt(0, IMMN) == 1
    b = own(1756, [S((2054, 2, 1)), hit()], fsk=[NOP], fstats=BIG); b.step(0, N); b.step(1, N); assert not b.fx(0, IMMN)                                                                 # 没打出致命一击
    tc = type_chart(); b = own(1756, [S((2055,))], fsk=[NOP]); my = b.get('type', 0); ty = next(i for i in range(len(tc)) if tc[i, my] > 1); no = next(i for i in range(len(tc)) if tc[i, my] == 1)
    for t, gone in ((ty, True), (no, False)): b = own(1756, [S((2055,))], fsk=[NOP]); b.set('type', t, 1); b.op('turns_fx', 1, 47, 5); b.step(0, N); assert b.fx(1, 47) != gone
    b = own(1756, [S((1605, 100, 6), (1605, 100, 2))], fsk=[NOP]); b.step(0, N); assert b.status(1, '害怕') > 0 and b.status(1, '烧伤') > 0
    for d in (0, -1): b = own(1756, [S((1225, 3))], fsk=[NOP]); b.set_stages(1, [d] * 6); b.step(0, N); assert b.get('pink_taken', 1) == (333 if d else 0)
    b = own(1756, [hit((2056, 1, 1), power=900)], fsk=[NOP], fteam=(0,)); b.step(N, N); b.step(N, N); b.set_hp(0, 10); b.set_hp(1, 5); b.step(0, N); assert b.hp(0) == 1000 and lay(b, 0, YU) == 3 and lay(b, 0, CAN) == 3   # 第 3 回合：3 层残怨→3 层余恨


# ═════════ 暴乱·格劳瑞 2176 ═════════
def crit(p, mul=100): return base(p) * 2 * mul // 100                     # det 模式下初伤×2
def test_2176_appear_lei_and_count():
    b = own(2176, [hit()], fsk=[NOP], fstats=BIG); b.step(0, 0); assert '致命一击' in b.log and lay(b, 0, LEI) == 1 and not b.fx(0, GC)
    near(dealt(b), crit(100, 220)); d = dealt(b)                          # 先手方：60%×2
    assert lay(b, 1, FA) == 0 and b.get('pink_taken', 1) == d // 5         # 雷挂 1 层罚，当次攻击结束就触发 20%
    b.step(0, 0); assert '致命一击' not in b.log                           # 战斗系已消耗、次数已用完

def test_2176_lei_consumes_fight_type_only_this_stay():
    b = own(2176, [hit(), NOP], fsk=[NOP], fstats=BIG, team=(0,)); t0 = b.get('type', 0); b.step(0, N); t1 = b.get('type', 0); assert t1 != t0
    b.step(6, N); assert b.get('type', 0, 0) == t0; b.step(5, N); assert lay(b, 0, LEI) == 2; b.step(0, N); assert '致命一击' in b.log
    b.step(6, N); b.step(5, N); assert lay(b, 0, LEI) == 3 and b.fx_cnt(0, GC) == 2                                # 每有 3 道雷次数 +1

def test_2176_miss_gives_lei_and_six_is_permanent():
    b = own(2176, [hit(), NOP], fsk=[NOP], fstats=BIG, team=(0,)); b.op('shield', 1, 9000); b.step(0, N); assert dealt(b) == 0 and lay(b, 0, LEI) == 2 and lay(b, 1, FA) == 0          # 未造成攻击伤害：攻击后 +1 道
    b = own(2176, [hit(must=False), NOP], fsk=[NOP], fstats=BIG, team=(0,)); b.set_stages(0, [0, 0, 0, 0, 0, -6]); b.step(0, N); assert dealt(b) == 0 and lay(b, 0, LEI) == 2
    b = own(2176, [hit(), NOP], fsk=[NOP], fstats=BIG, team=(0,)); b.step(N, N)
    for i in range(5): b.step(6, N); b.step(5, N)
    assert lay(b, 0, LEI) == 6 and b.fx_cnt(0, GC) == 3; t = b.get('type', 0)
    for i in range(4): b.set_hp(1, 9000); b.step(0, N); assert '致命一击' in b.log, i                               # 6 道：不再消耗系别，每次都暴
    assert b.get('type', 0) == t; b.step(6, N); b.step(5, N); assert b.get('type', 0) == t                          # 本场保持电系

def test_2176_foe_leaves_gets_fa():
    b = own(2176, [NOP], fsk=[NOP], fteam=(0,)); b.step(N, N); b.step(N, 6); b.step(N, 5); assert lay(b, 1, FA) == 1    # 换下的那只带着 1 层罚回来
    b = own(2176, [hit(), NOP], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(N, 6); n0 = lay(b, 1, FA); b.step(N, 5); assert lay(b, 1, FA) == 0                                           # 次数用完就没有

def test_2176_low_hp_and_third_source_doubles():
    b = own(2176, [NOP, hit()], fsk=[NOP], stats=SLOW, fstats=BIG, team=(0,)); b.step(N, N); b.set_hp(0, 400); b.step(1, 0); d = dealt(b); near(d, crit(100))     # 低于一半：没有 60% 增伤
    assert '百分比伤害 360' in b.log                                       # 后手、2 个来源：600×60%
    b = own(2176, [NOP, hit(crit=1)], fsk=[NOP], stats=SLOW, fstats=BIG); b.step(N, N); b.set_hp(0, 400); b.step(1, 0); assert '百分比伤害 720' in b.log                                 # 致命值≥1 算第 3 个来源→翻倍
    b = own(2176, [NOP, hit(crit=1)], fsk=[NOP], stats=SLOW, fstats=BIG); b.step(N, N); b.step(1, 0); near(dealt(b), crit(100, 220))
    b = own(2176, [NOP, hit()], fsk=[NOP], stats=SLOW, fstats=BIG); b.step(N, N); b.step(1, 0); near(dealt(b), crit(100, 160))

def test_fa_any_attacker_and_lethal_turn():
    b = mk(0, [hit(crit=16)], fsk=[NOP], fstats=BIG); give(b, 1, FA, 2); b.step(0, N); assert lay(b, 1, FA) == 1 and b.get('pink_taken', 1) == dealt(b) // 5            # 对手不限格劳瑞
    b = mk(0, [hit()], fsk=[NOP], fstats=BIG); give(b, 1, FA, 2); b.step(0, N); assert lay(b, 1, FA) == 2                                                              # 没暴击不消耗
    b = mk(0, [NOP], fsk=[NOP], fteam=(0,)); give(b, 1, FA, 1); b.op('turns_fx', 1, 1068, 3, 500); b.op('true', 1, 5000); assert b.hp(1) == 500
    b.op('heal', 1, 100); assert b.hp(1) == 560; b.op('pct', 1, 100); assert b.hp(1) == 430                        # 恢复减到 60%、百分比伤害 +30%
    b.op('fix', 1, 100); assert b.hp(1) == 330; b.op('heal', 1, 1); assert b.hp(1) == 330                          # 1 点恢复向下取整为 0
    b.step(N, N); b.op('heal', 1, 100); assert b.hp(1) == 430                                                      # 只限当回合

def test_2635_cancel_crit():
    k = hit((2635,), crit=1)
    b = own(2176, [k, hit()], fsk=[NOP], fstats=BIG); b.step(0, 0); near(dealt(b), B * 220 // 100); assert '取消致命一击' in b.log and '百分比伤害 2700' in b.log and b.fx_cnt(0, NC) == 1   # 含雷：再附加 30%
    assert lay(b, 1, FA) == 1                                               # 挂了罚，但这次不是致命一击，不触发
    b.step(1, 0); assert '致命一击' in b.log and not b.fx(0, NC)
    b = own(2176, [hit(), k], fsk=[NOP], fstats=BIG); b.step(0, 0); b.step(1, 0); assert '取消' not in b.log and not b.fx(0, NC) and b.get('pink_taken', 1) == 0        # 本来就不暴击
    b = own(2176, [k], fsk=[NOP], fstats=BIG); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(1)[1] == 2                                         # 暴击重置的防御等级一并还原

def test_2655_2637_2638():
    s = S((2655, 1, 3, 1))
    b = own(2176, [hit(crit=1), s], fsk=[NOP], fstats=BIG); b.step(0, N); b.step(1, N); assert bound(b, 0, SEAL) and b.fx_turns(0, SEAL) == 1                       # 3 个来源：1+1 回合（本回合已过 1）
    b = own(2176, [hit(), s], fsk=[NOP], fstats=BIG); b.step(0, N); b.step(1, N); assert not b.fx(0, SEAL)
    b = own(2176, [s], fsk=[NOP], fstats=BIG); b.step(0, N); assert not b.fx(0, SEAL)
    f = S((2637, 1, 2))
    b = own(2176, [f, hit()], fsk=[NOP], fstats=BIG)
    for i in range(3): b.step(0, N); assert lay(b, 1, FA) == i + 1 and not b.fx(0, IGN)
    b.step(0, N); assert lay(b, 1, FA) == 3 and b.fx(0, IGN); b.op('count_fx', 1, 570, 5); b.step(1, N); assert dealt(b) > 0
    for h, n in ((999, 1), (1000, 0)): b = own(2176, [S((2638,))], fsk=[NOP]); b.set_hp(1, h); b.step(0, 0); assert b.get('prio', 0) == n

def test_2654_2653():
    b = own(2176, [hit((2654, 2, 1), crit=1)], fsk=[NOP], fstats=BIG); b.step(0, N); assert b.fx_cnt(0, IMMN) == 1; b.step(0, N); assert b.fx_cnt(0, IMMN) == 1         # 3 个来源→1 次
    b = own(2176, [S((2653,))], fsk=[NOP], fstats=BIG); b.set('pp', 2, 0, -1, 0); b.step(0, N); assert b.pp(0)[0] == 1
    b.set('pp', 2, 0, -1, 0); b.op('turns_fx', 1, 47, 5); b.step(0, N); assert b.pp(0)[0] == b.get('ppmax', 0, -1, 0) - 1

def test_2639_triggers_per_source():                                        # cv54329890：登场直接打第五＝3 次 20% ＋罚本身 20%
    k = hit((2639,), crit=1); H = (30000, 300, 200, 300, 200, 100)
    b = own(2176, [k], fsk=[NOP], fstats=H); b.step(0, N); d = dealt(b); assert b.get('pink_taken', 1) == d // 5 * 4 and lay(b, 1, FA) == 0, (b.get('pink_taken', 1), d)
    b.step(0, N); assert b.get('pink_taken', 1) == 0                        # 没有雷
    b = own(2176, [k], fsk=[NOP], fstats=H); give(b, 1, FA, 3); b.step(0, N); assert lay(b, 1, FA) == 2                                                           # 第五触发的不消耗层数，自身那次消耗 1

def test_2639_fifth_multiplier_4_4():                                       # cv54329890：1021 乘算 × 魂印高体 120%
    b = own(2176, [38678], fsk=[NOP], fstats=(30000, 300, 200, 300, 200, 100)); b.step(0, N); a = dealt(b)
    b2 = mk(0, [hit(power=160, crit=16)], fsk=[NOP], fstats=(30000, 300, 200, 300, 200, 100)); b2.step(0, N); near(a, int(dealt(b2) * 1.5 * 4.4), 12)          # 1.5＝本系

def test_2639_late_after_kill():
    k = hit((2639,), crit=1, power=900)
    b = own(2176, [k, NOP], fsk=[NOP], fteam=(spec(0, stats=(30000, 300, 200, 300, 200, 100)),)); b.step(0, N); assert b.get('w', 0, -1, 6) == 3; v = b.get('w', 0, -1, 5)      # 先手击杀：战斗阶段结束被跳过，留到下回合
    b.step(N, 6); h = b.hp(1); b.step(1, N); assert h == 30000 and b.hp(1) == h - 3 * v and b.get('w', 0, -1, 6) == 0

def test_2639_late_double_ko_leaves_foe_1():                                # opus1281934522578894867：对方后出手击杀暴乱、两边都死时，对手应保留 1 血
    b = own(2176, [hit(), NOP], fsk=[NOP, hit(power=3000)], team=(0,), fteam=(0,)); b.step(N, N); b.set('w', 3, 0, -1, 6); b.set('w', 900, 0, -1, 5); b.set_hp(0, 100)
    b.step(1, 1); assert b.get('dead', 0, 0) == 1 and b.hp(1) == 1 and b.get('dead', 1, 0) == 0


def test_tear_4_teammate_attack_ignores_immunity():                         # cv40852609：4 泪能给队友享用
    g = custom_skill(0, '物理', 100); n = custom_skill(1)
    for k, y in ((3, False), (4, True)):
        b = Battle([spec(3740, skills=[n], stats=ME, adv=1), spec(0, skills=[g], stats=ME)], [spec(0, skills=[n], stats=BIG)]); give(b, 1, TEAR, k); b.op('count_fx', 1, 816, 1); b.step(6, N); b.step(0, N); assert (dealt(b) > 0) == y

def test_crit_sources_from_gear_and_gem():                                  # 术语表 607：没打出致命一击也算来源；cv54329890：套装算来源
    def run(prep=lambda b: None, foe_hp=9000, **kw):
        b = own(2176, [NOP, hit()], fsk=[NOP], stats=SLOW, fstats=BIG); b.step(N, N); prep(b); b.set_hp(1, foe_hp); b.step(1, 0); return dealt(b)
    two = run(); near(two, crit(100, 160))                                  # 魂印次数＋雷＝2 个
    near(run(lambda b: b.op('count_fx', 0, 5300, 1, 8)), crit(100, 220))    # 暴击宝石 8% 没触发也算
    near(run(lambda b: b.op('turns_fx', 0, 58, 3)), crit(100, 220))         # “必定打出致命一击”的回合类效果

def test_1021_base_forms():
    k = hit((1021, 100), (842, 0))
    b = mk(0, [k], fsk=[NOP], fstats=BIG); b.op('turns_fx', 0, 4003, 1); b.step(0, N); near(dealt(b), B * 2)
    assert Battle([spec(3994)], [0]).get('sm', 0) == 1253 and Battle([spec(3740)], [0]).get('sm', 0) == 1014
