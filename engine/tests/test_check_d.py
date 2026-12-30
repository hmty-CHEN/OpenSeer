"""存疑判定复核后的修正（docs/待办.md“存疑判定复核”）：每条一个场景，出处见注释。"""
from seer_env import *
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE, FEAR
from test_check_a import own, bound, PID, ADV
from test_check_b import SLOW, FAST, typed
from test_d1 import give, WATER, TEAR
from test_b1 import ids, nop, hit as b1hit
KILL5 = [NOP] * 4 + [S((456, 9000))]                # 骑士决斗式秒杀放第五


# ───── 旧时代免死（cv53878763） ─────
def test_879_guard():
    b = own(879, fsk=[hit(power=900)] + KILL5[1:], team=(0,), stats=SLOW); b.step(N, N); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 500 and lost(b, 1) == 500
    b.set_hp(0, 100); b.step(N, 0); assert b.hp(0, 0) == 0                              # 挨打时触发：只保到本回合
    b = own(879, fsk=KILL5, team=(0,), stats=SLOW); b.step(N, N); b.set_hp(0, 100); b.step(N, 4); assert b.hp(0) == 500 and lost(b, 1) == 500    # 对手技能结束时首次 0 血也保
    b.step(N, 4); assert b.hp(0, 0) == 0

def late(sm):                                        # 回合结束后的 200 固定伤害（1987）打出致死
    b = own(sm, foe=PID[1987], fsk=[NOP, hit(power=900)], team=(0,), stats=SLOW); b.set_hp(0, 50); b.set_hp(1, 500); b.step(N, 0); return b

def test_old_guard_extends_when_hit_late():
    for sm, keep in ((879, lambda b: b.get('hpmax', 0) // 2), (881, lambda b: 1)):
        b = late(sm); assert b.hp(0) == keep(b), (sm, b.log)
        b.set_hp(0, 50); b.step(N, 1); assert b.hp(0, 0) > 0, sm                       # 顺延到下回合：这回合的攻击也打不死

def test_881_guard():
    b = own(881, fsk=[hit(power=900)] + KILL5[1:], team=(0,), stats=SLOW); b.step(N, N); b.set_status(0, '中毒', 5); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 1 and b.status(0, '中毒') == 0 and b.fx_cnt(0, 4217) == 3
    b.step(N, 0); assert b.hp(0, 0) == 0
    b = own(881, fsk=KILL5, team=(0,), stats=SLOW); b.step(N, N); b.set_hp(0, 100); b.step(N, 4); assert b.hp(0) == 1 and b.fx_cnt(0, 4217) == 3

def test_1017_rebirth_only_in_foe_move():
    won = {0: 0, 1: 0}
    for seed in range(40):
        b = own(1017, fsk=KILL5, team=(0,), stats=SLOW, det=False, seed=seed); b.step(N, N); b.step(N, 4); won[b.hp(0, 0) > 0] += 1
    assert min(won.values()) > 5                                                        # 被秒杀也能重生（一半概率）
    for seed in range(12):
        b = own(1017, foe=PID[1987], fsk=[NOP], team=(0,), stats=SLOW, det=False, seed=seed); b.set_hp(0, 50); b.step(N, 0); assert b.hp(0, 0) in (0, 50), b.log    # 死在回合结束后不重生


# ───── 尤纳斯 1919（cv40529899）：额外行动打出的属性伤害不会让它失去免疫攻击 ─────
def test_1919_helm_survives_extra_action():
    b = own(1919, foe=PID[1879], fsk=[NOP], team=(0, 0, 0)); b.step(N, N); b.set('v', 3, 1, -1, 0); b.set('v', 1, 1, -1, 1); b.step(N, 0); assert '受到属性' in b.log and b.get('v', 0, -1, 0) == 0
    b = own(1919, fsk=[typed(8)], team=(0, 0, 0)); b.step(N, N); b.set_hp(1, 500); b.step(N, 0); assert b.get('v', 0, -1, 0) == 1     # 技能里的属性直接伤害算


# ───── 薇尔诗 2098（cv50104526、opus1210393020390703123） ─────
def vera(n=5, idx=2, fsk=(NOP,)):
    a = [spec(0, stats=ME)] * n; a[idx] = spec(PID[2098], skills=[custom_skill(0)], stats=ME); return Battle(a, [spec(0, skills=[custom_skill(4 + i) for i in range(len(fsk))], stats=FOE)])

def test_2098_gain_kept_after_teammate_gone():
    b = vera(); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.step(7, N); b.step(N, N); b.set('gone', 1, 0, 1)
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == 0                                   # 相邻的第 2 只阵亡后又消逝，相邻位变成存活的第 1 只，免疫能力下降仍在

def test_2098_mutes_gift():
    for mate, healed in ((0, True), (PID[2098], False)):
        b = Battle([spec(0, stats=ME, skills=[custom_skill(0)]), spec(PID[622], stats=ME), spec(mate, stats=ME)], [spec(0, stats=FOE, skills=[custom_skill(4)])]); b.set_hp(0, 500); b.step(0, N); assert (b.hp(0) > 500) == healed, mate

def test_2098_golden_needs_holder():
    sk, fsk = ids([nop()], [nop(), b1hit(900)])
    for use, win in ((True, 1), (False, 2)):                                            # 唯一的持有者登场时把黄金万象用掉：1 比 2 判负；没用掉：2 比 2
        b = Battle([spec(PID[2098], skills=sk, stats=ME), spec(0, stats=ME)], [spec(0, skills=fsk, stats=FOE), spec(0, stats=FOE)], max_turn=2 if use else 1)
        b.set_hp(0, 1); b.step(N, 1)
        if use: b.step(6, N); b.step(N, N)
        assert b.over and b.winner == win, (use, b.winner)


# ───── 怒涛·沧岚觉醒 1932（cv40852609） ─────
def test_1932_entry_shield_goes_first():
    b = own(1932, [S((1012, 0))], fsk=[hit(power=100), S((897, 1)), S((1922, 1))], team=(0,)); b.step(N, N); assert b.get('shield', 0) == 400 and b.get('w', 0, -1, 0) == 400
    b.op('shield', 0, 400); b.step(N, 0); left = 800 - base(100); assert b.get('shield', 0) == left and b.get('w', 0, -1, 0) == left - 400

def test_1932_lock_cannot_be_dispelled():
    b = own(1932, [NOP, S((1922, 1))], fsk=[NOP, S((1922, 1))], team=(0,)); b.step(N, N); give(b, 0, WATER, 1); give(b, 1, TEAR, 1); b.step(N, N); assert b.fx(0, 1684)
    b.step(1, 1); assert b.fx(0, 1684)


# ───── 帝皇铠甲 2125：水之掩藏只管“场下精灵 → 己方在场精灵”（opus1259736606837833751、opus1261218984726888464） ─────
SHUI = 4122
def test_2125_water_blocks_bench_support():
    for armor in (False, True):
        kw = dict(fsk=[NOP], fteam=(PID[2125],) if armor else (0,), stats=ME)
        b = mk(0, [NOP], team=(PID[849],), **kw); b.step(0, 0); assert b.get('prio', 0) == (0 if armor else 1) and bool(b.fx(0, SHUI)) == armor      # 帝君之援
        b = mk(0, [NOP], team=(PID[1246],), **kw); b.step(N, N); assert b.get('shield', 0) == (0 if armor else 300)                                               # 神照
        b = mk(0, [NOP], team=(PID[622],), **kw); b.set_hp(0, 500); b.step(0, N); assert (b.hp(0) > 500) == (not armor)                             # 星皇之赐
        b = mk(0, [NOP], team=(PID[2141],), **kw); b.op('true', 0, 100); assert b.log is not None
    b = mk(PID[622], [NOP], fsk=[NOP], fteam=(PID[2125],), stats=ME); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) > 500 and not b.fx(0, SHUI)     # 星皇自己在场：不是场下效果
    b = mk(PID[849], [NOP], fsk=[NOP], fteam=(PID[2125],), stats=ME); b.step(0, 0); assert b.get('prio', 0) == 1

def test_2125_water_stays_after_armor_dies():
    b = mk(0, [NOP], team=(PID[849],), fsk=[NOP], fteam=(PID[2125],), stats=ME); b.step(0, 0); b.set_hp(1, 0, 1); b.set('dead', 1, 1, 1)
    b.step(6, N); b.step(5, N); b.step(N, N); assert b.get('prio', 0) == 0             # 印记还在（5 回合）就继续取消

def test_2125_fire_mark_needs_reduced_damage():
    def go(sk=hit(power=100), fsk=NOP, setup=None):
        b = mk(0, [sk], fsk=[fsk], team=(PID[2125],), stats=ME); setup and setup(b); b.step(0, N); return bool(b.fx(0, 4123))
    assert not go() and go(setup=lambda b: b.op('count_fx', 1, 816, 1))                                                  # 抵挡给
    assert not go(setup=lambda b: b.op('count_fx', 1, 570, 1))                                   # 1.2.4：盔不给（rpid 309468825361，2026-08-09）
    assert not go(setup=lambda b: b.op('shield', 1, 5000)) and not go(setup=lambda b: b.set_status(0, '臣服', 2))            # 护盾抵消、臣服不算


# ───── 次数类免疫攻击被无视时：旧精灵保留，重装·派鲁基达及以后消耗（opus1272836909956071431） ─────
def test_570_ignored_keeps_for_old_only():
    for pid, left in ((0, 1), (PID[2125], 0)):
        b = mk(0, [hit((1926, 2)), hit(power=100)], foe=pid, fsk=[S((570, 1))], stats=ME); b.op('count_fx', 0, 1926, 2); b.step(N, 0); assert b.fx_cnt(1, 570) == 1
        b.step(1, N); assert lost(b, 1) > 0 and (b.fx_cnt(1, 570) if b.fx(1, 570) else 0) == left, pid


# ───── 最优系别只拆自己（opus1257052900811603971） ─────
def test_best_mul_splits_one_side():
    import re, pathlib
    from seer_env.data import type_chart, N_TYPE
    M = type_chart(); T = [tuple(map(int, x)) for x in re.findall(r'\{(\d+),(\d+),(\d+)\}', (pathlib.Path(__file__).parents[1] / 'gen/data.inc').read_text().split('TYPES[NTYPE]={', 1)[1].split(';', 1)[0])]
    parts = lambda t: [t] + [i for i in range(1, N_TYPE) if i != t and not T[i][2] and T[i][1] in T[t][1:] and T[i][1]]
    D = [t for t in range(N_TYPE) if T[t][2]]; best = lambda a, d: max(M[x][d] for x in parts(a)); both = lambda a, d: max(M[x][y] for x in parts(a) for y in parts(d))
    a, d = next((a, d) for a in D for d in D if best(a, d) > M[a][d] and both(a, d) > best(a, d)); w = lambda a, d: min(M[a][x] for x in parts(d))
    def eff(atk, dfn, side):                                                            # 伤害之比 = 克制倍数之比；side：挂最优系别的一方
        r = []
        for on in (0, 1):
            b = mk(0, [hit(power=100, type=atk)], fsk=[NOP], stats=ME, fstats=(9000, 300, 200, 300, 200, 100)); b.set('type', dfn, 1)
            if on: b.op('count_fx', side, 5014, 9)
            b.step(0, N); r.append(9000 - b.hp(1))
        return r[1] / r[0]
    assert abs(eff(a, d, 0) - best(a, d) / M[a][d]) < .02
    a, d = next((a, d) for a in D for d in D if w(a, d) < M[a][d] and w(a, d) > 0); assert abs(eff(a, d, 1) - w(a, d) / M[a][d]) < .02


# ───── 执行者（环·源 2139）模仿对手的伤害免疫；不武来自低概率特性 ─────
def test_2139_copies_damage_immunity():
    for foe, kinds in ((PID[2098], 'fp'), (PID[1967], 'a'), (PID[574], 'f'), (PID[1014], 'a'), (0, '')):      # 免粉、武道挡伤、免固伤；水王“下 1 次”起初认不出，官方 2026-09-11 已修
        b = own(2139, foe=foe, fsk=[NOP], team=(0,), stats=ME); b.set('v', 9, 0, -1, 2); b.step(N, N)
        assert b.get('v', 0, -1, 0) == (4 if kinds else 5), foe                              # 回合结束时摧毁 1 架；9：阵列不补
        for k, sk in (('f', S((1084, 50))), ('p', S((831, 10))), ('a', hit(power=100))):
            b = own(2139, [NOP], foe=foe, fsk=[sk], team=(0,), stats=ME); b.step(N, 0); d = '受到固定' in b.log if k == 'f' else '受到百分比' in b.log if k == 'p' else '受到攻击' in b.log
            assert d == (k not in kinds), (foe, k, b.log)
    b = own(2139, foe=PID[2098], fsk=[NOP], team=(0,), stats=ME); b.set('v', 99, 0, -1, 2)
    for i in range(6): b.step(N, N)
    assert b.get('v', 0, -1, 0) == 1                                                         # 只剩 1 架时不再触发

def test_2139_executors_stay_after_death():
    b = own(2139, foe=PID[2098], fsk=[NOP], team=(0,), stats=ME); b.set('v', 99, 0, -1, 2); b.set_hp(0, 0); b.step(N, N); b.step(6, N); n = b.get('v', 0, 0, 0)
    b.step(N, N); assert b.get('v', 0, 0, 0) == n - 1

def test_2147_buwu_from_low_odds_trait():
    TR_VOID, TR_THORNS = 13, 21
    for tr, lv, want in ((TR_VOID, 0, 1), (TR_THORNS, 0, 0)):                                # 虚无 1%：不触发也给；反击 20%：不给
        b = Battle([spec(0, stats=ME, skills=[custom_skill(0, '物理', 100)]), spec(PID[2147], stats=ME)], [spec(0, stats=FOE, skills=[custom_skill(4)], trait=tr, trait_lv=lv)]); b.step(0, N)
        assert bool(b.fx(1, 4718)) == bool(want), tr


# ───── 转化为神灵系的技能不吃宝石（opus1269750666731978753）；暴乱阵亡后延后粉让对手留 1 血（opus1281934522578894867） ─────
def test_god_type_skill_ignores_gem():
    def go(eff, god, gem):
        b = own(2162, [hit(eff, power=100) if eff else hit(power=100)], fsk=[NOP], stats=ME, fstats=(9000, 300, 200, 300, 200, 100))
        if god: b.set('type', GOD, 0)
        b.set('gem', gem, 0, -1, 0); b.step(0, N); return 9000 - b.hp(1)
    from seer_env.data import N_TYPE; import re, pathlib
    T = re.findall(r'\{(\d+),(\d+),(\d+)\}', (pathlib.Path(__file__).parents[1] / 'gen/data.inc').read_text().split('TYPES[NTYPE]={', 1)[1].split(';', 1)[0]); GOD = next(i for i, x in enumerate(T) if x[1] == '223' and x[2] == '0')
    assert go((2603,), 1, 13) == go((2603,), 1, 0)                                      # 13：威力 +30
    assert go((2603,), 0, 13) > go((2603,), 0, 0) and go((), 1, 13) > go((), 1, 0)      # 不是神灵系、或普通技能照常生效

def test_2176_delayed_pink_keeps_one():
    for power, left in ((900, 1), (0, 0)):                                              # 自己被后手打死时对手留 1 血；自己活着就正常打死
        b = own(2176, [NOP], fsk=[hit(power=power) if power else NOP], stats=FAST, team=(0,), fteam=(0,)); b.step(N, N); b.set_hp(0, 100); b.set_hp(1, 100); b.set('w', 500, 0, -1, 5); b.set('w', 1, 0, -1, 6); b.step(0, 0)
        assert b.hp(1, 0) == left and (b.hp(0, 0) == 0) == bool(power), b.log


# ───── “每回合吸取当前体力 1/4”（百鬼强化）：自己技能结束时结算，0 血也触发（opus1197388538014859269） ─────
def test_796_at_own_skill_end():
    b = mk(0, [S((796, 4, 4)), NOP], fsk=[NOP], stats=FAST); b.set_hp(0, 100); b.step(0, 0); assert b.hp(1) == 750 and b.hp(0) == 350 and b.log.index('受到固定') < b.log.index('[1] 使用')
    b.step(N, 0); assert b.hp(1) == 750 - 187                                             # 没出手的回合照样每回合一次
    b = mk(0, [S((796, 4, 4)), S((456, 1))], fsk=[NOP, hit(power=900)], team=(0,), stats=SLOW); b.step(0, 0); b.set_hp(0, 50); h = b.hp(1); b.step(1, 1)
    assert b.hp(0, 0) == 0                                                                 # 先被打死就没有自己的技能可结算


# ───── 万霆神律·雷伊 2146（opus1251514686552145937） ─────
def test_2146_steals_1966_stars():
    b = own(2146, [NOP], foe=PID[1966], fsk=[NOP], stats=ME); b.set('v', 2, 1, -1, 0); b.set('v', 1, 1, -1, 1); b.set('v', 3, 1, -1, 2); b.step(N, N)
    assert b.get('v', 1, -1, 0) == 0 and b.get('v', 0, -1, 0) == 2

def test_down_cap_is_per_item():
    b = own(2146, [hit(power=100)], fsk=[NOP], stats=ME); b.set_status(1, '山神守护', 5); b.op('count_fx', 1, 4700, 3, 60); b.step(0, 0)      # 通用 80%、非通用 60%：各压到 30%
    c = own(2146, [hit(power=100)], fsk=[NOP], stats=ME); c.step(0, 0); assert abs(b.get('atk_dealt', 0) - c.get('atk_dealt', 0) * .49) <= 2, (b.get('atk_dealt', 0), c.get('atk_dealt', 0))

def test_2575_closes_1967_wudao():
    b = own(2147, [hit((2575, 2, 1), power=10), NOP], foe=PID[1967], fsk=[NOP], fteam=(0,), stats=ME); b.set('v', 1, 0, -1, 0); b.step(0, N); assert b.get('v', 1, -1, 0) == 3
    h = b.hp(1); b.step(0, N); assert '受到攻击' in b.log and b.get('v', 1, -1, 0) == 3        # 不再抵挡、不再衍化
    b.step(N, 6); b.step(N, 5); assert b.get('v', 1, -1, 0) == 0
