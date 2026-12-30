"""第3批 A 的场景测试。断言依据官方技能/魂印描述。多数用自定义技能单独挂一个效果（参数取官方值），对手是占位精灵。
自定义技能编号整个进程共用：同一局的技能都经 ids() 统一分配。"""
from seer_env import *
from seer_env import custom_skill

ME = (1000, 300, 200, 300, 200, 300)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
PARA, BURN, FEAR, TIRED, SLEEP, CONFUSE, FREEZE, PALSY, CURSE, BIND, SILENCE, SUBMIT, JIANDONG, ASH = 0, 2, 6, 7, 8, 10, 15, 19, 23, 28, 30, 31, 43, 22
NOSKILL = 11


def S(k, effects=(), cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def ids(*lists):
    seen, out = {}, []
    for lst in lists:
        row = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            row.append(x)
        out.append(row)
    return out


def base(power):                         # 攻 300 防 200、无本系克制时的初伤
    return int(42 * power * 300 / 200 / 50 + 2)


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1):
    sk, fsk = ids(sk, fsk)
    a = [spec(me, skills=sk or None, stats=stats)] + [spec(p, stats=ME) for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, stats=FOE) for p in fteam]
    return Battle(a, b, det=det, seed=seed)


def nop(k=7):
    return S(k)


def hit(power=100, effects=(), k=6, **kw):
    return S(k, effects, cat='物理', power=power, **kw)


def lost(b, side):
    return b.get('hpmax', side) - b.hp(side)


def tid(n):                              # 官方属性编号 → 引擎下标
    from seer_env._lib import lib
    return next(i for i in range(200) if lib.seer_type_id(i) == n)


def mul(a, d):
    from seer_env._lib import lib
    return lib.seer_type_mul(a, d)


def run(sk, fsk=(), turns=1, **kw):      # 双方都用第一个技能
    b = mk(0, sk, fsk=fsk or [nop()], **kw)
    for _ in range(turns):
        b.step(0, 0)
    return b


# ═════════ 星光·艾欧丽娅 ═════════
def test_766_clear_and_cap():
    b = mk(0, [S(0, [(766, 2, 170)])], fsk=[hit(200)])
    b.set_stages(1, [1, 0, 0, 0, 0, 0])
    b.step(0, 0)
    assert b.stages(1)[0] == 0 and lost(b, 0) == 170


def test_766_no_up_no_cap():
    b = run([S(0, [(766, 2, 170)])], [hit(200)])
    assert lost(b, 0) == base(200)


def test_741_immune_big_damage():
    b = run([S(0, [(741, 2, 400)])], [hit(400)])
    assert base(400) > 400 and lost(b, 0) == 0
    b = run([S(0, [(741, 2, 400)])], [hit(100)])
    assert lost(b, 0) == base(100)


def test_1613_drain():
    b = mk(0, [S(0, [(1613, 260, 260)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert lost(b, 1) == 520 and b.hp(0) == 620           # 先出手额外吸取
    b = mk(0, [S(0, [(1613, 260, 260)])], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 1) == 0


def test_2176_jiandong_or_zero_pp():
    b = run([S(0, [(2176, 100, 43)])])
    assert b.status(1, '渐冻') > 0
    b = mk(0, [S(0, [(2176, 100, 43)])], fsk=[S(1, [(191, 4)]), hit(150, k=2), hit(90, k=3)], stats=(1000, 300, 200, 300, 200, 50))
    b.step(0, 0)                                          # 对手先开免控反弹，渐冻未触发
    assert b.pp(1)[1] == 0 and b.pp(1)[2] > 0


def test_2039_up_lost():
    b = mk(0, [S(0, [(2039, 3, 100, 15, 1)])], fsk=[hit(50, [(33,)]), nop()])
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.status(1, '冰封') > 0
    b = mk(0, [S(0, [(2039, 3, 100, 15, 1)]), S(1, [(48, 5)])], fsk=[nop(), S(2, [(33,)]), S(3, [(48, 5)]), hit(100)])
    b.step(1, 2)                                          # 对手免控
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 1)     # 冰封未触发 → 免疫下 1 次攻击
    assert b.status(1, '冰封') == 0
    b.step(1, 3)
    assert lost(b, 0) == 0
    b.step(1, 3)
    assert lost(b, 0) == base(100)


def test_2247_last_alive_prio():
    b = mk(0, [hit(100, [(2247,)])], fsk=[nop()], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.get('first') == 0
    b = mk(0, [hit(100, [(2247,)])], fsk=[nop()], team=[0], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.get('first') == 1


def test_2142_ignore_foe_positive_prio():
    b = run([hit(100, [(2142,)])], [S(1, prio=3)])
    assert b.get('first') == 0
    b = run([hit(100)], [S(1, prio=3)])
    assert b.get('first') == 1


def test_2503_ignore_down_vs_duel():
    b = mk(0, [hit(100, [(2503,)])], fsk=[S(1, [(1394, 0)]), nop()])
    b.op('count_fx', 1, 4600, -1, 0, -1)                  # 对手处于骑士决斗
    b.op('turns_fx', 1, 4622, 3, 50)                      # 一个通用减伤
    b.step(0, 1)
    assert lost(b, 1) == base(100)
    b = mk(0, [hit(100, [(2503,)])], fsk=[nop()]); b.op('turns_fx', 1, 4622, 3, 50); b.step(0, 0)
    assert lost(b, 1) == base(100) - base(100) * 50 // 100


def test_1099():
    b = mk(0, [S(0, [(1099, 1)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1)[0] == 0 and b.fx_cnt(0, 1440) == 1


def test_1515_by_hpmax():
    sk = [hit(100, [(1515, 1700, 170, 1700, 4, 17)])]
    b = run(sk, fstats=(2000,) + FOE[1:])
    assert lost(b, 1) == int(base(100) * 2.7)
    b = run(sk)
    assert lost(b, 1) == base(100) + 300 * 17 // 100


def test_2505_freeze_limit():
    b = run([S(0, [(2505, 15, 170, 4, 1)])], turns=1)
    assert b.status(1, '冰封') > 0
    b.set_status(1, '冰封', 0); b.step(0, 0)              # 速度 300：本次在场只限 1 次
    assert b.status(1, '冰封') == 0


def test_2097_duel_convert_and_lose():
    fsk = [hit(100, k=1), hit(10, k=2), nop(), nop(), hit(200, k=3)]
    b = mk(4911, [nop(1), nop(2), nop(3), nop(4), nop(5)], fsk=fsk, team=[0], stats=ME)
    b.set_status(1, '烧伤', 3)
    b.step(0, 0)
    assert b.status(1, '烧伤') == 0                       # 进入决斗解除异常
    assert lost(b, 0) == base(200)                        # 对手选第一技能，实际打出第五技能
    assert b.pp(1)[4] == b.get('ppmax', 1, -1, 4) and b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 1
    b.step(11, 0)
    assert lost(b, 0) == base(200) + base(100)            # 只转化一次
    b.step(6, 11)                                         # 艾欧主动下场 → 落败（持续 4 回合），对手决斗解除
    assert not b.fx(1, 4600) and b.get('fx', 0, -1, 4600) == 0


def test_2097_no_fifth_cannot_act():
    b = mk(4911, [nop(1)], fsk=[hit(100, k=1)])
    b.step(0, 0)
    assert lost(b, 0) == 0
    b.step(0, 0)
    assert lost(b, 0) == 0                                # 一直没有第五技能，决斗未消耗


def test_2097_foe_death_gets_lose():
    b = mk(4911, [hit(100, k=1), nop(2), nop(3), nop(4), hit(150, k=5)], fsk=[nop()], fteam=[0])
    b.set_hp(1, 10); b.step(0, 0)
    assert not b.fx(0, 4600)


def noduel(b):                           # 对手挂着落败时不会再开启决斗，单独测其余分句
    b.op('count_fx', 1, 4601, -1)


def test_2097_round_start_high_hp():
    b = mk(4911, [hit(100, k=1)], fsk=[nop()]); noduel(b); b.set_hp(1, 500); b.set('pp', 1, 0, -1, 0); b.step(0, 0)
    assert b.stages(0) == [1] * 6 and b.pp(0)[0] == 1 + 4 - 1      # 回合开始回 4 点，本回合用掉 1


def test_2097_round_start_low_hp():
    b = mk(4911, [hit(100, k=1)], fsk=[S(2, prio=0)], stats=FOE, fstats=ME)
    noduel(b); b.set_hp(0, 500); b.set_stages(1, [0, 6, 0, 0, 0, 0]); b.step(0, 0)
    assert b.get('first') == 0 and lost(b, 1) > 0         # 先制+1
    assert b.stages(0) == [0] * 6
    assert 1000 - b.hp(1) == base(100)                    # 无视对手防御提升


def test_2097_endure_last_alive():
    b = mk(4911, [nop(1)], fsk=[hit(2000)], stats=(1000, 300, 200, 300, 200, 200))
    noduel(b); b.step(0, 0)
    assert b.hp(0) == 1 and b.get('st', 0, -1, 4) == 30
    b.step(0, 0)
    assert b.hp(0) == 1 and b.get('st', 0, -1, 4) == 0
    b.step(0, 0)
    assert b.hp(0) == 0                                   # 速度归零后失效
    b = mk(4911, [nop(1)], fsk=[hit(2000)], team=[0]); noduel(b); b.step(0, 0)
    assert b.hp(0, 0) == 0                                # 不是最后一只


# ═════════ 终末大天使 ═════════
def test_1791_shields():
    b = mk(0, [S(0, [(1791, 50, 600, 100)])], fsk=[nop()]); b.op('shield', 0, 100); b.op('shield', 1, 200); b.step(0, 0)
    assert b.get('shield', 0) == 0 and b.get('shield', 1) == 0 and lost(b, 1) == 150
    b = mk(0, [S(0, [(1791, 50, 600, 100)])], fsk=[nop()]); b.op('shield', 0, 400); b.op('shield', 1, 300); b.step(0, 0)
    assert lost(b, 1) == 700


def test_1209():
    b = mk(0, [S(0, [(1209, 50)])], fsk=[nop()])
    b.set_stages(0, [2, -1, 0, 0, 0, 0]); b.set_stages(1, [1, 0, -2, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [0] * 6 and b.stages(1) == [0] * 6 and lost(b, 1) == 6 * 50


def test_954():
    b = mk(0, [hit(100, [(954,)])], fsk=[nop()], stats=FOE, fstats=ME); b.set_hp(0, 500); b.step(0, 0)
    assert b.get('first') == 0


def test_1695():
    b = mk(0, [S(0, [(1695, 4, 2, 3)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 600 and lost(b, 1) == 500
    b = run([S(0, [(1695, 4, 2, 3)])])
    assert lost(b, 1) == 333                              # 满体力改为 1/3 百分比伤害


def test_1792():
    light_dark = tid(69)
    b = run([S(0, [(1792, 150)])])
    want = int(300 * mul(light_dark, 0))
    assert lost(b, 1) == want and b.get('shield', 0) == 300
    b.step(0, 0)                                          # 有护盾：150，护盾不叠加
    assert lost(b, 1) == want + int(150 * mul(light_dark, 0)) and b.get('shield', 0) == 300


def test_855_reflect():
    b = mk(0, [S(0, [(855, 100)]), nop(1)], fsk=[hit(100)]); b.step(0, 0); b.step(1, 0)
    assert lost(b, 1) == base(100) and lost(b, 0) == 2 * base(100)     # 只反馈下一次


def test_1793_full_heal():
    b = run([S(0, [(1793, 1, 777)])], [hit(700)])
    assert base(700) > 777 and b.hp(0) == 1000
    b = run([S(0, [(1793, 1, 777)])], [hit(100)])
    assert lost(b, 0) == base(100)


def test_1138():
    b = mk(0, [S(0, [(1138, 100, 7, 100, 10)])], fsk=[S(1, [(433, 3, 1, 0, 0, 0, 0, 0)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.status(1, '疲惫') > 0 and b.status(1, '混乱') == 0
    b = run([S(0, [(1138, 100, 7, 100, 10)])])
    assert b.status(1, '混乱') == 0 and b.status(1, '疲惫') == 0                       # 没有回合类可消：什么都不给
    b = mk(0, [S(0, [(1138, 0, 7, 100, 10)])], fsk=[S(1, [(433, 3, 1, 0, 0, 0, 0, 0)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.status(1, '混乱') > 0 and b.status(1, '疲惫') == 0                        # 消掉了但没掷中


def test_1579_dodge_and_punish_on_attack():
    b = mk(4355, [nop(1)], fsk=[hit(100, must=False)])
    b.op('shield', 1, 100); b.op('cover', 1, 50); b.set_stages(1, [0, 1, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 0) == 0                                # 闪避
    assert b.get('shield', 0) == 100 and b.get('cover', 0) == 50 and b.get('shield', 1) == 0
    assert b.stages(1)[1] == -1 and b.stages(1)[3] == -2  # 双防-2
    b = mk(4355, [nop(1)], fsk=[hit(100, must=False)]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 0) == base(100)


def test_1579_punish_zero_atk_when_drop_immune():
    b = mk(4355, [nop(1)], fsk=[S(1, [(47, 5)]), hit(100)])
    b.set_stages(1, [1, 0, 0, 0, 0, 0])
    b.step(0, 0)                                          # 对手先有免弱？先出手的是大天使，战斗阶段结束时触发
    assert b.stages(1)[0] == 0 and b.fx(1, 4604)          # 消强 → 1 回合内攻击特攻归 0
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 1)
    assert lost(b, 0) <= 3


def test_1579_forgive():
    b = mk(4355, [nop(1)], fsk=[nop()]); b.set_hp(0, 300); b.step(0, 0)
    assert b.hp(0) == 300 + 333                           # 战斗阶段结束时
    b = mk(4355, [nop(1)], fsk=[nop()]); b.set_hp(0, 300); b.set_status(0, '害怕', 3); b.step(0, 0)
    assert b.hp(0) == 300 + 666 and b.status(0, '害怕') == 0
    b = mk(4355, [nop(1)], fsk=[hit(100)]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 100 + 333 - base(100)               # 被命中时提前触发：先回血再受伤，每回合一次
    b = mk(4355, [hit(100, k=1)], fsk=[S(1, prio=1)], stats=FOE, fstats=ME); b.set_hp(0, 300); b.step(0, 0)
    assert b.get('first') == 0                            # 半血以下先制+2


# ═════════ 原始黑洞·尤纳斯 ═════════
def test_1919_immune_and_grow():
    b = mk(4717, [nop(1)], fsk=[hit(100)], team=[0, 0, 0]); b.step(0, 0)
    assert b.get('hpmax', 0) == 1010 and b.hp(0) == 1000                        # 上限增加不带体力（实战 ：1016-510=506）


def test_1919_lose_by_half():
    b = mk(4717, [nop(1)], fsk=[hit(100)]); b.step(0, 0)      # 单只队伍：上限即总和
    assert b.get('hpmax', 0) == 900 and lost(b, 0) == base(100)


def test_1919_lose_after_hit():
    b = mk(4717, [nop(1)], fsk=[hit(100, [(699,)])], team=[0, 0, 0]); h = b.hp(0); b.step(0, 0)   # 无视攻击免疫打到
    assert h - b.hp(0) == base(100)                                  # 上限增加不带体力，按受击前体力算
    b.step(0, 0)
    assert b.get('hpmax', 0) == 1010 - 101


def test_1139_silence_heal():
    b = mk(0, [S(0, [(1139, 3, 30, 30)]), nop(1)], fsk=[S(2, [(47, 5)]), nop()])
    b.step(1, 0)
    assert b.fx(1, 47)
    b.set_hp(0, 500); b.step(0, 1)
    assert not b.fx(1, 47) and b.status(0, '沉默') > 0 and b.status(1, '沉默') > 0
    b.step(1, 1)
    assert b.hp(0) < 1000
    b.step(1, 1)
    assert b.status(0, '沉默') == 0 and b.hp(0) == 1000


def test_2253_hp_diff_damage():
    b = mk(0, [S(0, [(2253, 100, 226)])], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0)
    assert lost(b, 1) == int(600 * mul(tid(226), 0))


def test_2254_cost_and_bonus():
    b = mk(0, [S(0, [(2254, 10, 10, 1)]), hit(100)], fsk=[nop()]); b.step(0, 0)
    assert b.hp(0) == 900 and b.get('hpmax', 0) == 900                                       # 减上限；当前体力只被新上限压住（ 第 4 局第 36 步）
    b.step(1, 0)
    assert lost(b, 1) == base(100) * 110 // 100


def test_2254_keeps_current_hp():
    b = mk(0, [S(0, [(2254, 10, 10, 1)])], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 500 and b.get('hpmax', 0) == 900


def test_2240():
    b = mk(0, [hit(100, [(2240, 50)])], fsk=[nop()]); b.set_status(0, '烧伤', 3); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and lost(b, 1) == base(150)


def test_448():
    b = run([S(0, [(448, 2, -1, -1, -1, -1, -1, -1)])])
    assert b.stages(1) == [-1] * 6


# ═════════ 无限·欧根尼克 ═════════
def test_594():
    b = run([hit(100, [(594, 260, 100, 7)])])
    assert b.status(1, '疲惫') > 0
    b = run([hit(300, [(594, 260, 100, 7)])])
    assert b.status(1, '疲惫') == 0


def test_440_pp():
    b = run([S(0, [(440, 3, 20)])], [nop()])
    assert b.pp(1)[0] == max(0, b.get('ppmax', 1, -1, 0) - 20)


def test_440_pp_late_use_no_extra_round():                               # 实战 ：后出手挂上后只管接下来两个回合
    for rounds, hit20 in ((2, True), (3, False)):
        b = mk(0, [S(0, [(440, 3, 20)]), nop()], fsk=[nop()], fstats=(1000, 300, 200, 300, 200, 400))
        b.step(0, 0)
        for _ in range(rounds - 1): b.step(1, 11)
        a = b.pp(1)[0]; b.step(1, 0); assert (a - b.pp(1)[0] > 1) == hit20, (rounds, a, b.pp(1))


def test_125_cap():
    b = run([S(0, [(125, 3, 260)])], [hit(300)])
    assert lost(b, 0) == 260


def test_2060():
    b = run([S(0, [(2060, 3, 100, 8, 3)])])
    assert b.status(1, '睡眠') > 0
    b = mk(0, [S(0, [(2060, 3, 100, 8, 3)]), nop(2)], fsk=[S(1, [(48, 5)])]); b.step(1, 0); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 433 and lost(b, 1) == 333


def test_1562_bind_on_switch():
    b = mk(0, [S(0, [(1562, 100, 28, 2, 100, 28)]), nop(1)], fsk=[nop()], fteam=[0])
    b.step(0, 0)
    assert b.status(1, '束缚') > 0
    b.step(1, 6)
    assert b.status(1, '束缚') > 0


def test_1036():
    b = mk(0, [S(0, [(1036, 2, 260)]), hit(100)], fsk=[S(1, [(433, 3, 1, 0, 0, 0, 0, 0)]), nop()], stats=FOE, fstats=ME)
    b.step(0, 0)
    assert b.fx_cnt(0, 4607) == 2
    for n in (1, 2, 3):
        b.step(1, 1)
    assert lost(b, 1) == 3 * base(100) + 2 * 260


def test_200():
    seen = 0
    for seed in range(1, 30):
        b = mk(0, [S(0, [(200, 70, 19)])], fsk=[nop()], det=False, seed=seed); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
        seen += b.status(1, '瘫痪') > 0
    assert 10 < seen < 28
    b = run([S(0, [(200, 100, 19)])])
    assert b.status(1, '瘫痪') == 0


def test_1810_power_prio_and_up_as_down():
    b = mk(4605, [hit(100, k=1)], fsk=[nop()]); b.step(0, 0)
    assert lost(b, 1) == base(105)
    b.step(0, 0)
    assert lost(b, 1) == base(105) + base(110)
    b = mk(4605, [hit(100, k=1)], fsk=[nop()]); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 1) == int(42 * 105 * 300 / 100 / 50 + 2)   # 防御+2 视为 -2
    b = mk(4605, [hit(100, k=1)], fsk=[S(2, prio=0)], stats=FOE, fstats=ME)
    b.set('turn', 10); b.step(0, 0)
    assert b.get('first') == 0                            # 第 10 回合起先制+1


def test_1810_fix_pct_by_hp():
    b = mk(4605, [nop(1)], fsk=[S(0, [(29, 100)])]); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 460                                 # 体力低：固伤减少 60%
    b = mk(4605, [S(0, [(29, 100)])], fsk=[nop()]); b.set_hp(1, 500); b.step(0, 0)
    assert b.hp(1) == 370                                 # 体力高：造成固伤 +30%


# ═════════ 龙琰 ═════════
def test_1878():
    b = run([S(0, [(1878, 3)])])
    assert lost(b, 1) == 333
    b = mk(0, [S(0, [(1878, 3)])], fsk=[S(1, [(47, 5)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert not b.fx(1, 47) and lost(b, 1) == 0


def test_805():
    b = mk(0, [S(0, [(805, 2)])], fsk=[nop(1), nop(2), nop(3)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1)[0] == 0 and sum(1 for x in b.pp(1)[:3] if x == 0) == 2


def test_966():
    b = run([S(0, [(966, 100, 2, 2)])])
    assert b.status(1, '烧伤') > 0 and b.stages(0)[0] == 0
    b = mk(0, [S(0, [(966, 100, 2, 2)])], fsk=[S(1, [(48, 5)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.stages(0) == [2] * 6


def test_1842():
    b = run([S(0, [(1842, 4, 250, 350)])])
    assert lost(b, 1) == 250
    b = mk(0, [S(0, [(1842, 4, 250, 350)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert lost(b, 1) == 350 and b.hp(0) == 450


def test_1762():
    b = mk(0, [S(0, [(1762, 100, 23, 1)])], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.status(1, '诅咒') > 0 and not b.fx(0, 4003)
    b = run([S(0, [(1762, 100, 23, 1)])])
    assert b.status(1, '诅咒') == 0 and not b.fx(0, 4003)                                    # 体力不低于对手：整条不执行
    b = mk(0, [S(0, [(1762, 0, 23, 1)])], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0); assert b.fx(0, 4003)


def test_1348():
    b = run([S(0, [(1348, 3, 2)])])
    assert any(b.get('status', 1, -1, i) for i in range(17))
    b = mk(0, [S(0, [(1348, 3, 2)]), nop(2)], fsk=[S(1, [(48, 5)]), nop()]); b.step(1, 0)
    assert b.fx(1, 48)
    b.step(0, 1)
    assert not b.fx(1, 48)                                # 未触发 → 断回合


def test_2255():
    b = run([S(0, [(2255, 15)])])
    assert b.get('type', 1) == tid(15) and not b.fx(1, 4012)
    b.step(0, 0)
    assert '技能无效' in b.log                             # 已带龙系：对手下次使用的技能无效（本回合即用掉）
    b = mk(0, [S(0, [(2255, 15)]), nop(1)], fsk=[nop()], fteam=[0]); t0 = b.get('type', 1); b.step(0, 0); b.step(1, 6); b.step(1, 5)
    assert b.get('type', 1) == t0                         # 下场还原


def test_1914_curse():
    b = mk(4712, [S(0, [(3,)]), nop(1)], fsk=[S(2, [(47, 5)]), nop()], stats=FOE, fstats=ME)
    b.set_stages(1, [1, 0, 0, 0, 0, 0])
    b.step(0, 0)                                          # 第 1 次属性技能：断回合 + 250 龙系
    assert not b.fx(1, 47)
    assert lost(b, 1) == int(250 * mul(tid(15), 0)) and b.stages(1)[0] == 1
    b.step(1, 1)                                          # 第 2 次：消强 + 250 邪灵系
    assert b.stages(1)[0] == 0 and lost(b, 1) == int(250 * mul(tid(15), 0)) + int(250 * mul(tid(19), 0))


def test_1914_round_start():
    b = mk(4712, [nop(1)], fsk=[S(0, [(29, 100)]), S(2, [(1047, 100, 2, 99)])])
    b.set_hp(0, 400); b.step(0, 1)                        # 首回合必定满足：免控
    assert b.status(0, '烧伤') == 0
    hp = b.hp(0)
    assert hp > 400                                       # 回合结束后回 1/3
    b.step(0, 0)                                          # 本回合开始体力高于上回合开始：不触发
    assert b.hp(0) == hp - 100
    b.step(0, 1)                                          # 体力未高于上回合开始：再次免控
    assert b.status(0, '烧伤') == 0


def test_1914_pact():
    b = mk(4712, [nop(1)], fsk=[nop()], team=[4373]);
    assert b.get('hpmax', 0, 1) == 1070 and b.hp(0, 1) == 1070 and b.get('st', 0, 1, 0) == 370
    b = Battle([spec(4373, skills=ids([hit(100)])[0], stats=ME), spec(4712, stats=ME)], [spec(0, stats=FOE)])
    b.op('shield', 1, 500); b.step(0, 11)
    assert b.get('shield', 1) == 500 and lost(b, 1) > 0   # 无视护盾


# ═════════ 无为觉者 ═════════
def test_2163():
    b = mk(0, [S(0, [(2163, 5)])], fsk=[S(1, [(821, 5)]), nop()], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.pp(1)[:2] == [0, 0]


def test_39():
    b = mk(0, [S(0, [(39, 100, 1)])], fsk=[hit(100)]); b.set('pp', 1, 1, -1, 0); b.step(0, 0)
    assert b.pp(1)[0] == 0 and lost(b, 0) == 0
    b = run([S(0, [(39, 100, 1)])], [hit(100)])
    assert b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 2 and lost(b, 0) == base(100)


def test_1711():
    b = mk(0, [S(0, [(1711, 100, 31)])], fsk=[nop()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 0 and b.status(1, '臣服') > 0


def test_1868():
    b = run([S(0, [(1868, 100, 31, 100, 28)])])
    assert b.status(1, '束缚') == 0 and b.status(1, '臣服') == 0                                 # 对手没换精灵：整条不执行
    b = mk(0, [S(0, [(1868, 0, 31, 100, 28)])], fsk=[nop()], fteam=[0]); b.step(0, 6); assert b.status(1, '束缚') > 0
    b = mk(0, [S(0, [(1868, 100, 31, 100, 28)])], fsk=[nop()], fteam=[0]); b.step(0, 6)
    assert b.status(1, '臣服') > 0 and b.status(1, '束缚') == 0


def test_185():
    b = mk(0, [hit(100, [(185, 31)])], fsk=[nop()], fteam=[0]); b.set_status(1, '臣服', 3); b.set_hp(1, 10); b.step(0, 0)
    b.step(11, 6)
    assert b.status(1, '臣服') > 0


def test_179_700_1257_1248():
    b = run([hit(100, [(179, 170)])])                     # 占位精灵同属性
    assert lost(b, 1) == base(270)
    b = run([S(0, [(700, 1)])])
    assert b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 2     # 降 1 点 + 自己用掉 1 点
    b = run([S(0, [(1257, 3)])])
    assert lost(b, 1) == 333
    b = mk(0, [S(0, [(1257, 3), (1248, 100, 31)])], fsk=[nop()]); b.set_status(1, '烧伤', 3); b.step(0, 0)
    assert b.status(1, '臣服') > 0 and lost(b, 1) < 333


def wuwei_battle(fsk=(), sk=None, **kw):
    sk = sk or [nop(1)]
    return mk(4661, sk, fsk=fsk or [nop()], **kw)


def test_1862_stats():
    b = wuwei_battle(stats=(600, 100, 100, 100, 100, 200))
    assert b.hp(0) == 600 and b.get('hpmax', 0) == 600 and b.get('st', 0, -1, 0) == 600


def test_1862_pp_reverse_and_cure():
    b = wuwei_battle(); m = b.get('ppmax', 0, -1, 0)
    b.set('pp', 2, 0, -1, 0); b.step(0, 0)
    assert b.pp(0)[0] == m - 2                            # 反转
    assert b.fx_cnt(0, 1440) == 1                         # 免疫下次异常
    b.set('pp', 0, 0, -1, 0); assert 0 in b.legal(0)      # 不受 PP 限制
    b.step(0, 0)
    assert b.pp(0)[0] == m and b.get('v', 0, -1, 2) == 1  # 0PP 技能 → 万相乖离


def test_1862_force_hit():
    b = wuwei_battle(fsk=[S(1, [(570, 9)])], sk=[hit(100, [(585, 1, 0, 0, 0, 0, 0)], k=5)], stats=(60, 10, 10, 10, 10, 10), fstats=ME); b.step(0, 0)
    assert lost(b, 1) == 0 and b.stages(0)[0] == 0
    b.set('pp', 0, 0, -1, 0); b.step(0, 0)
    assert lost(b, 1) == 0 and b.stages(0)[0] == 1        # 强制执行命中效果，因无效归零的伤害不恢复（术语表）


def test_1862_fifth_power_and_lifted_conditions():
    fifth = hit(100, [(700, 1)], k=5)
    b = wuwei_battle(sk=[nop(1), nop(2), nop(3), nop(4), fifth], stats=(600, 300, 200, 300, 200, 50), fstats=FOE)
    b.set('v', 2, 0, -1, 2); pp = b.get('ppmax', 1, -1, 0)
    b.step(4, 0)                                          # 后出手
    assert b.pp(1)[0] == pp - 2                           # 条件“先出手时”已取消
    assert lost(b, 1) > 0
    want = int(42 * 200 * b.get('st', 0, -1, 0) / 200 / 50 + 2)
    assert lost(b, 1) == want                             # 威力 +50×2


def test_1862_level_1083_456():
    fifth = hit(100, [(700, 1), (1083,), (1248, 100, 31), (456, 300)], k=5)
    b = wuwei_battle(sk=[nop(1), nop(2), nop(3), nop(4), fifth], fsk=[S(1, [(47, 5)])])
    b.set('v', 6, 0, -1, 2); b.step(4, 0)
    assert b.hp(1) == 0                                   # 六层：秒杀条件取消


def test_1862_zero_pp_type_condition():                    # 无相谛：0 PP 强制执行时“系别相同”的条件也不看（ 244 对 244、 541 对 540）
    b = wuwei_battle(sk=[nop(1), nop(2), nop(3), nop(4), custom_skill(5, '特殊', 0, [(179, 170)])], stats=(600, 300, 200, 300, 200, 200)); b.step(4, 0); a = lost(b, 1)
    b.set('pp', 0, 0, -1, 4); b.step(4, 0); assert a <= 2 and lost(b, 1) - a > 20


def test_1862_kill_reset_and_vanish():
    b = wuwei_battle(sk=[hit(500, k=1)], fteam=[0]); b.set('v', 3, 0, -1, 2); b.set_hp(1, 1); b.step(0, 0)
    assert b.get('v', 0, -1, 2) == 0 and b.get('gone', 1, 0) == 1


def test_2190_wuwei():
    def w(k):
        return [S(0, [(2190, k)])]
    b = wuwei_battle(sk=w(3)); b.set_status(0, '烧伤', 3); b.step(NOSKILL, 0)
    assert b.pp(0)[0] == 0 and b.fx(0, 4002)
    assert not any(5 <= x <= 10 for x in b.legal(1))
    b = wuwei_battle(sk=w(4), fsk=[nop()]); b.step(NOSKILL, NOSKILL)
    assert b.pp(0)[0] == 0 and b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 2
    b = wuwei_battle(sk=w(5), fsk=[S(1, [(47, 5)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(NOSKILL, 0)
    assert not b.fx(1, 47)
    b = wuwei_battle(sk=w(6)); b.set_hp(0, 10); b.step(NOSKILL, 0)
    assert b.fx(0, 4004) and b.pp(0)[0] == 0
    b = wuwei_battle(sk=w(6)); b.step(NOSKILL, 0)
    assert b.pp(0)[0] > 0                                 # 条件不满足不消耗
    b = wuwei_battle(sk=w(6)); b.set_hp(0, 10); b.step(0, 0)
    assert not b.fx(0, 4004)                              # 当回合使用了技能


# ═════════ 帝皇之御 ═════════
def test_1219():
    b = mk(0, [S(0, [(1219,)])], fsk=[S(1, [(47, 9)]), hit(100)], stats=FOE, fstats=ME)
    b.step(0, 0)
    assert not b.fx(1, 47)
    b.set_hp(0, 500); b.step(0, 1)
    assert b.hp(0) == 500 + base(100)


def test_995():
    b = mk(0, [S(0, [(995, 3)])], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 1) == 333


def test_1117():
    b = mk(0, [hit(100, [(1117,)])], fsk=[S(1, prio=1)], stats=FOE, fstats=ME); b.set_hp(0, 400); b.step(0, 0)
    assert b.get('first') == 0


def test_753():
    b = mk(0, [S(0, [(753, 5)])], fsk=[S(1, [(585, 1, 0, 0, 0, 0, 0)])], team=[0])
    b.step(0, 0)
    assert b.hp(0) == 0
    b.step(6, 11)
    for _ in range(3):
        b.step(11, 0)
    assert b.stages(1) == [0] * 6


def test_1275():
    b = mk(0, [S(0, [(1275, 2)])], fsk=[S(1, prio=3)], team=[0]); b.step(0, 0); b.step(6, 11)
    b.step(0, 0)
    d = lost(b, 1)
    assert b.get('first') == 0 and d > 0                  # 必定先手（对手先制+3）
    assert b.fx_cnt(0, 4615) == 1
    b.step(0, 0)
    assert not b.fx(0, 4615) and lost(b, 1) == 2 * d      # 两次都必定暴击
    b.step(0, 0)
    assert lost(b, 1) == 2 * d + d // 2


def test_1276():
    b = mk(0, [S(0, [(1276, 2)])], fsk=[nop()], team=[0]); b.set_hp(0, 600); b.step(0, 0)
    assert b.hp(0) == 0 and lost(b, 1) == 300


def test_1277():
    b = mk(0, [S(0, [(1277,)])], fsk=[nop()]); b.set_hp(1, 900); b.step(0, 0)
    assert b.hp(0) == 1 and 350 <= 900 - b.hp(1) <= 550
    b = mk(0, [S(0, [(1277,)])], fsk=[nop()], team=[0]); b.set_hp(0, 300); b.step(0, 0)
    assert b.hp(0) == 0 and lost(b, 1) == 300 and b.status(1, '瘫痪') > 0
    b = mk(0, [S(0, [(1277,)])], fsk=[nop()], team=[0]); b.set_hp(0, 300); b.set('hpmax', 1000, 1); b.set_hp(1, 301); b.step(0, 0)
    assert b.hp(1) == 1


def test_821_first_two_turns():
    b = mk(3512, [nop(1)], fsk=[S(0, [(1047, 100, 2, 99)])], stats=(1000, 300, 200, 300, 200, 300))
    b.step(0, 0)
    assert b.status(0, '烧伤') == 0
    b.step(0, 0)
    assert b.status(0, '烧伤') == 0
    b.step(0, 0)
    assert b.status(0, '烧伤') > 0


def test_821_prio_endure_reflect():
    b = mk(3512, [nop(1)], fsk=[hit(2000, prio=1)], stats=FOE, fstats=ME)
    b.step(0, 0)
    assert b.get('first') == 0 and b.hp(0) == 1 and b.hp(1) == 0      # 先制+2；致死攻击伤害以固伤反弹


def test_821_defeated_guard():
    b = mk(3512, [nop(1)], fsk=[hit(2000), S(1, [(29, 100)]), hit(100, k=2)], team=[0])
    b.set('turn', 1); b.step(0, 11); b.step(0, 11); b.step(0, 0)
    assert b.hp(0) == 0
    b.step(6, 11); b.step(11, 2)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100
    b.step(11, 1)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100 + 50


# ═════════ 格劳恩斯 ═════════
def test_1210():
    b = mk(0, [S(0, [(1210, 50, 0)])], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.status(1, '麻痹') > 0
    b = run([S(0, [(1210, 50, 0)])])
    assert b.status(1, '麻痹') == 0


def test_469():
    b = run([S(0, [(469, 3, 100, 0)])])
    assert b.status(1, '麻痹') > 0


def test_552():
    b = mk(0, [S(0, [(552, 100, 350)])], fsk=[nop()]); b.set_status(1, '烧伤', 3); b.set_hp(1, 900); b.step(0, 0)
    assert 900 - b.hp(1) == 350 + 1000 // 8               # 另有烧伤扣血
    b = run([S(0, [(552, 100, 350)])])
    assert lost(b, 1) == 0


def test_722_high_hp():
    b = mk(3407, [hit(100, k=1)], fsk=[S(2, prio=0)], stats=FOE, fstats=ME); b.set_hp(1, 900); b.step(0, 0)
    assert b.get('first') == 0 and 900 - b.hp(1) == base(100) * 150 // 100


def test_722_low_hp_paralyze_burn():
    b = mk(3407, [nop(1)], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.status(1, '麻痹') > 0 and b.status(1, '烧伤') > 0


def test_722_low_hp_compensation():
    got = 0
    for seed in range(1, 15):
        b = mk(3407, [hit(10, k=1)], fsk=[S(2, [(48, 9)])], det=False, seed=seed); b.set_hp(0, 500); b.step(0, 0)
        assert b.fx_cnt(0, 4618) == 2
        b.step(NOSKILL, 11)
        assert b.fx_cnt(0, 4618) == 2
        b.set_hp(0, 1000); b.set_hp(1, 100 + 500)
        b.step(0, 11)
        assert b.fx_cnt(0, 4618) == 1
        got += b.status(1, '焚烬') > 0
    assert got == 0                                       # 对手仍在免控
    for seed in range(1, 25):
        b = mk(3407, [hit(10, k=1)], fsk=[nop()], det=False, seed=seed); b.op('count_fx', 0, 4618, 2); b.step(0, 11)
        got += b.status(1, '焚烬') > 0
    assert 12 < got < 24


def test_722_status_heal():
    b = mk(3407, [nop(1)], fsk=[nop()]); b.set_hp(0, 500); b.set_hp(1, 900); b.set_status(1, '烧伤', 3); b.step(0, 0)
    assert b.hp(0) == 833 and b.hp(1) == 900 - 125 - 333


# ═════════ 修罗铠甲 ═════════
def test_2554():
    b = run([hit(100, [(2554,)])])
    assert lost(b, 1) == int(42 * 100 * 600 / 200 / 50 + 2)


def test_2302_2028():
    b = mk(0, [hit(100, [(2302,)])], fsk=[S(1, prio=1), nop(2)], stats=FOE, fstats=ME)
    b.set('pp', 2, 1, -1, 0); b.set('pp', 0, 1, -1, 1); b.step(0, 0)
    assert b.get('first') == 0                            # 两个技能 PP<3 → +2
    b = mk(4933, [S(0, [(2028,)], cat='物理', power=100, must=False)], fsk=[nop()])
    b.set('type', tid(2), 0); b.set('type', tid(3), 1); b.set('stage', -6, 0, -1, 5); b.step(0, 0)
    assert lost(b, 1) > 0                                 # 水克火：对手天敌 → 必中


def test_2145():
    b = mk(0, [S(0, [(2145, 2)])], fsk=[S(1, [(433, 3, 1, 0, 0, 0, 0, 0)])]); b.set_status(0, '烧伤', 3); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.status(1, '烧伤') > 0
    assert b.stages(1)[0] == 0                            # 对手命中效果失效


def test_1058():
    b = run([S(0, [(1058, 100, 6, 1)])], [hit(100)])
    assert b.status(1, '害怕') > 0
    b = mk(0, [S(0, [(1058, 100, 6, 1)]), nop(1)], fsk=[S(1, [(48, 9)]), hit(100)])
    b.step(1, 0); b.step(0, 1)
    assert b.status(1, '害怕') == 0 and lost(b, 0) == 0


def test_1855():
    b = mk(0, [S(0, [(1855, 4, 2, 3)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 600 and lost(b, 1) == 333
    b = mk(0, [S(0, [(1855, 4, 2, 3)])], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 1) == 0


def test_1771():
    b = mk(0, [S(0, [(1771, 3)]), nop(1)], fsk=[S(2, [(3,)])]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1)[0] == -2
    b.step(1, 0)
    assert b.stages(1)[0] == -2


def test_1477():
    b = mk(0, [S(0, [(1477, 3)])], fsk=[nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 0 and lost(b, 1) == 333
    assert lost(run([S(0, [(1477, 3)])]), 1) == 0


def test_2555_and_2128_yinian():
    b = mk(4933, [hit(500, [(2555, 3)], k=1)], fsk=[nop()], fteam=[0]); b.set_hp(1, 1); b.step(0, 0)
    assert b.fx(0, 4627)
    b.step(11, 6); b.set('v', 90, 0, -1, 2); b.step(11, 11)
    assert b.get('v', 0, -1, 2) >= 90                     # 击败后 3 回合内法之意念不减少


def test_2128_zheng():
    b = mk(4933, [nop(1)], fsk=[hit(100)], team=[0, 0], stats=(1000, 300, 200, 200, 200, 100), fstats=ME)
    b.step(0, 0)                                          # 三只满体力：100% → 减伤 60%
    d = base(100) - base(100) * 60 // 100
    assert lost(b, 0) == d and b.get('v', 0, -1, 0) == 1 and b.get('v', 0, -1, 1) == 7
    cut = base(100) * 60 // 100
    assert b.get('v', 0, -1, 2) == cut                    # 法之意念
    b.set_hp(0, 500, 1); hp = b.hp(0)
    b.step(0, 11)
    assert b.hp(0, 1) == 500 + cut // 3 and b.hp(0) == min(1000, hp + cut // 3) and b.get('v', 0, -1, 2) == 0


def test_2128_xie():
    b = mk(4933, [hit(100, k=1)], fsk=[nop()], team=[0], stats=(1000, 200, 200, 300, 200, 100), fstats=FOE)
    b.set_hp(0, 700); b.step(0, 0)                        # 损失 30% → +45%
    atk = int(42 * 100 * 200 / 200 / 50 + 2)
    assert b.get('v', 0, -1, 0) == 2 and b.get('v', 0, -1, 1) == 1
    assert lost(b, 1) == atk * 145 // 100 and b.get('v', 0, -1, 2) == atk * 145 // 100 - atk
    b.step(0, 0)
    assert lost(b, 1) == 2 * (atk * 145 // 100) + (atk * 145 // 100 - atk)


# ═════════ 枫眠 ═════════
def test_572():
    b = mk(0, [hit(100, [(572, 2, 100, 8)])], fsk=[nop()]); b.set_status(1, '烧伤', 3); b.step(0, 0)
    assert b.status(1, '睡眠') > 0


def test_1084():
    assert lost(run([S(0, [(1084, 200)])]), 1) == 200
    b = mk(0, [S(0, [(1084, 200)])], fsk=[nop()]); b.set_status(1, '麻痹', 3); b.step(0, 0)
    assert lost(b, 1) == 400


def test_703():
    b = run([S(0, [(703, 3, 3)])])
    assert lost(b, 1) == 333


def test_836():
    b = mk(0, [hit(100, [(836, 1)])], fsk=[nop()], stats=FOE, fstats=ME); b.set_hp(1, 900); b.step(0, 0)
    assert b.get('first') == 0


def test_587():
    b = mk(0, [S(0, [(587, 3, 500)])], fsk=[hit(2000)], team=[0]); b.step(0, 0)
    assert b.hp(0) == 0 and lost(b, 1) == 500
    b = mk(0, [S(0, [(587, 3, 500)])], fsk=[hit(2000)], team=[0]); b.set_hp(1, 200); b.step(0, 0)
    assert b.hp(1) == 1


def test_897():
    b = mk(0, [hit(10, [(897, 1, 50)])], fsk=[hit(100)]); b.step(0, 11)
    b.step(11, 0)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100
    b.step(11, 0)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100 + base(100)


def test_1218_crit_or_clear():
    b = mk(3954, [hit(100, k=1)], fsk=[nop()]); b.step(0, 0)
    assert lost(b, 1) == 2 * base(100)
    b = mk(3954, [hit(100, k=1)], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1)[0] == 0 and b.status(1, '烧伤') > 0
    assert lost(b, 1) < 2 * base(100) + 125


def test_1218_pp():
    b = mk(3954, [nop(1)], fsk=[nop()]); b.set_status(0, '烧伤', 3); b.step(0, 0)
    assert b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 3     # 自用 1 + 减 2
    b = mk(3954, [nop(1)], fsk=[nop()]); b.step(0, 0)
    assert b.pp(1)[0] == b.get('ppmax', 1, -1, 0) - 1


# ═════════ 克雷弗德 ═════════
def test_2149_2150_first_only():
    b = mk(0, [S(0, [(2149,)])], fsk=[S(1, [(47, 5)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.fx(1, 47)                                    # 后出手不生效
    b = mk(0, [S(0, [(2150,)])], fsk=[hit(100)]); b.step(0, 0)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100
    b.step(11, 0)
    assert lost(b, 0) == base(100) - base(100) * 50 // 100 + base(100)


def test_2149_dispel():
    b = mk(0, [S(0, [(2149,)])], fsk=[nop()]); b.op('turns_fx', 1, 47, 5); b.step(0, 0)
    assert not b.fx(1, 47)


def test_2151_2152():
    b = run([S(0, [(2151,)])])
    assert b.pp(0)[0] == b.get('ppmax', 0, -1, 0)
    b = run([hit(100, [(2152,)])])
    assert lost(b, 1) == base(100) * 150 // 100
    b = run([hit(100, [(2152,)])], stats=FOE, fstats=ME)
    assert lost(b, 1) == base(100)


def test_1876():
    b = mk(0, [S(0, [(1876, 1)])], fsk=[hit(100)]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 0 and b.stages(1)[0] == -2 and lost(b, 0) == 0
    b = mk(0, [S(0, [(1876, 1)])], fsk=[S(1, [(47, 9)]), hit(100)]); b.step(11, 0); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, 1)
    assert b.stages(0)[0] == 0 and lost(b, 0) == base(100)


def test_1600():
    b = mk(0, [S(0, [(1600, 100, 0, 2, 2, 100, 0)]), nop(1)], fsk=[nop()], fteam=[0]); b.step(0, 0)
    assert b.status(1, '麻痹') > 0 and not b.fx(0, 58)
    b.step(1, 6)
    assert b.status(1, '麻痹') > 0
    b = mk(0, [S(0, [(1600, 100, 0, 2, 2, 100, 0)])], fsk=[S(1, [(48, 9)])], stats=FOE, fstats=ME); b.step(0, 0)
    assert b.fx(0, 58)


KSK = lambda: [hit(100, [(2149,)], k=1), S(2, [(2150,)]), S(3, [(2151,)]), hit(100, [(2152,)], k=4), hit(100, [(2155,), (2153,), (2154,)], k=5)]


def kl(fsk=(), **kw):
    return mk(4644, KSK(), fsk=fsk or [nop()], **kw)


def test_1845_guard_and_excited():
    b = kl(fsk=[hit(100)]); b.set('pp', 1, 0, -1, 0); b.step(11, 0)
    assert lost(b, 0) == base(100) - base(100) * 40 // 100            # 空缺 4 种构造
    assert b.pp(0)[0] == 2                                            # 回合结束后攻击技能 +1
    b = kl(); b.step(1, 0); b.step(2, 0)
    assert b.get('w', 0, -1, 0) == 6                                  # 两种构造 → 激发
    b.step(0, 0)
    assert lost(b, 1) == base(100) * 130 // 100


def test_1845_extra_action_guard():
    b = kl(); b.set_status(0, '害怕', 3); b.step(0, 0)
    assert b.status(1, '麻痹') > 0 and b.get('shield', 0) == 300
    b = kl(); b.set_status(0, '害怕', 3); b.step(11, 0)
    assert b.status(1, '麻痹') == 0                                   # 没选技能


def test_1845_extra_action_excited():
    b = kl(); b.step(1, 0); b.step(2, 0)
    b.set_status(0, '害怕', 3); b.step(0, 0)
    best = max(mul(tid(t), 0) for t in (5, 6, 122))
    assert lost(b, 1) == int(300 * best)


def test_2155_2153_2154():
    b = kl(stats=FOE, fstats=ME); b.step(4, 0)
    assert b.get('first') == 1 and lost(b, 1) >= 333                  # 构造不足：先制-1、吸取 1/3
    assert b.status(1, '麻痹') > 0                                    # 额外行动（守备：激鸣雷封）
    b = kl(stats=FOE, fstats=ME)
    for i in (0, 1, 2, 3):
        b.step(i, 0)
    assert b.get('w', 0, -1, 0) == 15
    b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.set_hp(1, 1000)
    b.op('turns_fx', 1, 47, 5)
    pp = b.pp(0)[4]
    b.step(4, 0)                                                      # 后出手也享受全部构造
    assert not b.fx(1, 47) and b.fx(0, 4622) and b.pp(0)[4] == pp
    d = base(100) * (100 + 50 + 60) // 100                            # 构造 IV +50%、激发 4 构造 +60%
    assert 1000 - b.hp(1) >= d                                        # 无视自身下降与对手提升（另有额外行动）


# ═════════ 尤莉米特 ═════════
def test_1381():
    b = mk(0, [S(0, [(1381, 2)])], fsk=[nop()]); b.op('turns_fx', 1, 47, 5); b.step(0, 0)
    assert not b.fx(1, 47) and b.fx(0, 191)


def test_1800():
    b = mk(0, [S(0, [(1800, 10, 10, 50, 50)])], fsk=[S(1, [(29, 100)])], team=[0, 0]); b.step(0, 0)
    assert b.hp(0) == 1000 - 80                                       # 场下 2 只存活：减 20%
    b = mk(0, [S(0, [(1800, 10, 10, 50, 50)])], fsk=[nop()], team=[0, 0]); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set_hp(0, 500); b.step(0, 0)
    assert lost(b, 1) == 50 and b.hp(0) == 550


def test_1801():
    b = run([S(0, [(1801, 3)])])
    assert lost(b, 1) == 333


def test_1708():
    b = run([S(0, [(1708, 2, 2)])])
    assert b.fx(0, 4004)
    b = run([S(0, [(1708, 2, 2)])], [hit(100)], stats=FOE, fstats=ME)
    assert not b.fx(0, 4004)


def test_1090():
    b = mk(0, [hit(500, [(1090, 2)])], fsk=[hit(100)], fteam=[0]); b.set_hp(1, 1); b.step(0, 0)
    b.step(11, 6); b.step(11, 0)
    assert lost(b, 0) == 0
    b.step(11, 0)
    assert lost(b, 0) == 0
    b.step(11, 0)
    assert lost(b, 0) == base(90)                         # 对手第二只是默认占位精灵（90 威力）


def test_2080_aura_heal_and_consume():
    fsk = [hit(100, k=1), nop(2), S(3)]
    b = mk(4364, [nop(1)], fsk=fsk); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 500 - base(100) + 240                           # 两个与物理不同类型的技能
    assert b.get('w', 0, -1, 4) == 0 and b.fx(0, 4002) and b.fx(0, 4625)   # 消耗群辉加护
    assert not any(5 <= x <= 10 for x in b.legal(1))


def test_2080_dodge_when_round_fx():
    b = mk(4364, [nop(1)], fsk=[S(2, [(47, 9)]), hit(100, k=1, must=False)])
    b.step(0, 0); b.step(0, 1)
    assert lost(b, 0) == 0 and b.get('w', 0, -1, 0) == 1 and lost(b, 1) == 120
    b.step(0, 1)
    assert lost(b, 1) == 120 + 240


def test_2080_bloom():
    b = mk(0, [nop(1)], fsk=[hit(2000, k=2), nop()], team=[4364])
    b.step(6, 1)                                                      # 尤莉米特出战，其他精灵（首发）已首次出战过
    assert b.get('v', 0, -1, 1) == 1
    b.step(11, 1)
    assert b.get('v', 0, -1, 1) == 1
    b = mk(4364, [hit(100, k=1)], fsk=[hit(100, k=2), nop()], team=[0, 0], stats=(1000, 300, 200, 300, 200, 300))
    b.step(6, 1); b.step(5, 1)
    assert b.get('v', 0, -1, 1) == 1
    b.set_hp(0, 800); h1 = b.hp(1); b.step(11, 1)                     # 对手用属性技能：群辉回 120，然后双方各受 1 固伤
    assert b.hp(0) == 800 + 120 - 1 and b.hp(1) == h1 - 1
    b.step(0, 1)
    assert b.get('w', 0, -1, 1) == 0 and b.get('w', 0, -1, 2) == 0    # 体力减少：不叠加


def test_2080_bloom_boost_when_unhurt():
    b = mk(4364, [hit(100, k=1)], fsk=[nop()], team=[0]); b.set('v', 1, 0, -1, 1)
    b.set('r_fix', 100, 0); b.set('r_fix', 100, 1); b.step(0, 0)
    assert b.get('w', 0, -1, 1) == 1 and b.get('w', 0, -1, 2) == 1
    h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) == base(100) * 120 // 100 and b.get('w', 0, -1, 1) == 1    # 每层加护最多 1 次


def test_2080_bloom_consumed_on_defeat():
    b = mk(4364, [nop(1)], fsk=[hit(100, k=1), hit(2000, k=2)], team=[0])
    b.set('v', 2, 0, -1, 1); b.set('pp', 0, 0, 1, 0)
    b.step(0, 0)                                                      # 群辉消耗：记录本回合技能伤害
    b.step(0, 1)
    assert b.hp(0) == 0 and b.get('pp', 0, 1, 0) == 2
    assert b.fx(0, 4626)
    b.step(6, 11); h = b.hp(1); b.step(0, 11)
    assert h - b.hp(1) >= base(100) * 40 // 100


def test_2097_lose_mark():
    b = mk(4911, [nop(1)], fsk=[nop()], team=[0]); b.step(11, 11); b.step(6, 11)
    b.step(5, 11)
    assert b.fx(0, 4601) and b.fx_turns(0, 4601) <= 4     # 艾欧丽娅自身的落败仅持续 4 回合
    for _ in range(4):
        b.step(11, 11)
    assert not b.fx(0, 4601)
    b = mk(4911, [nop(1)], fsk=[hit(100, k=1)], fteam=[0]); noduel(b); b.step(11, 0)
    assert lost(b, 0) == 0                                # 落败且无第五技能：对艾欧丽娅无法行动
    b = mk(4911, [nop(1)], fsk=[hit(100, k=1)]); noduel(b); b.step(11, 0)
    assert lost(b, 0) == base(100)                        # 己方最后一只时落败失效


def test_1862_cure_on_use():
    b = wuwei_battle(); b.set_status(0, '烧伤', 3); b.step(0, 0)
    assert b.status(0, '烧伤') == 0 and b.hp(0) == b.get('hpmax', 0)


def test_722_compensation_prio():
    b = mk(3407, [hit(10, k=1)], fsk=[S(2, prio=1)], stats=FOE, fstats=ME); b.op('count_fx', 0, 4618, 2); b.step(0, 0)
    assert b.get('first') == 0


def test_1845_excited_prio():
    b = kl(fsk=[S(5, prio=0)], stats=FOE, fstats=ME); b.step(1, 0); b.step(2, 0); b.step(0, 0)
    assert b.get('first') == 0                            # 激发：攻击技能先制+1


def test_2080_consume_prio_fail():
    b = mk(4364, [nop(1)], fsk=[hit(100, k=1), S(2, prio=3)], stats=FOE, fstats=ME)
    b.step(0, 0); b.step(0, 1)
    assert b.get('prio', 1) == 0


def test_2080_bloom_fix_boost():
    b = mk(4364, [S(0, [(29, 100)])], fsk=[nop()], team=[0]); b.set('v', 1, 0, -1, 1)
    b.set('w', 1, 0, -1, 2); b.step(0, 0)
    assert lost(b, 1) == 120 + 2                          # 固伤 +20%，外加双方各一次使用技能后的 1 点


def test_late_use_no_extra_round_by_icon():                               # 实战图标：这几个效果后出手也不 +1（同招的 1300、1475 照样 +1）
    fast = (1000, 300, 200, 300, 200, 400)
    for eff, args in ((1299, ()), (1226, (3, 300, 300)), (1023, (3, 70, 3)), (2576, (4, 70)), (1200, (4, 100, 0))):
        b = mk(0, [S(0, [(eff, *args)]), nop()], fsk=[nop()], fstats=fast)
        b.step(0, 0); n = args[0] if args else 3
        assert b.fx_turns(0, eff) == n - 1, (eff, b.fx_turns(0, eff))
    b = mk(0, [S(0, [(1300, 3, 50, 280, 2)]), nop()], fsk=[nop()], fstats=fast); b.step(0, 0); assert b.fx_turns(0, 1300) == 3


def test_2097_lose_adds_crisis():                                        # 术语 525：落败时己方危机感+1（危机感存在琉梦建立的 4728 a[1] 里）
    b = mk(4911, [nop(1), nop(2), nop(3), nop(4), nop(5)], fsk=[hit(100, k=1), nop(), nop(), nop(), nop()], team=[4761])
    b.step(0, 0)
    before = b.get('fx_a', 0, 1, 4728)
    b.step(6, 11)
    assert b.get('fx_a', 0, 1, 4728) == before + 1, (before, b.get('fx_a', 0, 1, 4728))


def test_2149_blocks_foe_gift():                                         # 对面副位完整的帝皇之戎：这边的星皇之赐也指定不了己方精灵
    def gain(foe_team):
        b = mk(0, [nop()], fsk=[nop()], team=[3291], fteam=foe_team); b.set_hp(0, 500); b.step(0, 0); return b.hp(0) - 500
    assert gain([0]) == 125 and gain([4950]) == 0, (gain([0]), gain([4950]))
