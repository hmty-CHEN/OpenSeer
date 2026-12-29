"""第 2 批 A 的场景测试。断言依据官方技能/魂印描述。技能效果多数用自定义技能单独挂在占位精灵上（参数取官方值），避免魂印干扰。"""
from seer_env import *
from seer_env import custom_skill

N = 11
ME = (1000, 300, 200, 300, 200, 300)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
PARA, POISON, BURN, FEAR, TIRED, SLEEP, FREEZE, BLEED, OVERCLOCK, DILI = 0, 1, 2, 6, 7, 8, 15, 16, 35, 37
PALSY, ASH, CURSE, BIND, SILENCE, SHENYOU = 19, 22, 23, 28, 30, 39
ATK_, DEF_, SPA_, SPD_, SPE_, ACC_ = range(6)


# ───── 工具 ─────
def S(*effects, cat='属性', power=0, prio=0, must=True, crit=0, type=0):
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def hit(*effects, power=100, **kw):
    return S(*effects, cat='物理', power=power, **kw)


NOP = S()


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1, adv=0):
    """sk / fsk：技能描述（S/hit）或真实技能 id。同一局内的描述统一编号（最多 8 个不同的）。"""
    seen, out = {}, []
    for lst in (sk, fsk):
        row = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            row.append(x)
        out.append(row)
    sk, fsk = out
    a = [spec(me, skills=sk or None, stats=stats, adv=adv)] + [spec(p, stats=ME) if isinstance(p, int) else p for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, stats=FOE) if isinstance(p, int) else p for p in fteam]
    return Battle(a, b, det=det, seed=seed)


def base(power):                         # 攻 300 防 200、无本系克制时的初伤
    return int(42 * power * 300 / 200 / 50 + 2)


def lost(b, side, slot=-1):
    return b.get('hpmax', side, slot) - b.hp(side, slot)


def bench(b, side):
    return [b.hp(side, i) for i in range(b.get('n', side)) if i != b.get('act', side)]


B100 = base(100)


# ═════════ 天启帝君 3550（魂印 849） ═════════
def emp(sk=(NOP,), team=(0, 0), fteam=(0, 0), fsk=(NOP,), **kw):
    return mk(3550, sk, fsk=fsk, team=team, fteam=fteam, **kw)


def test_849_fa_ci_first_third_then_ninth():
    b = emp(team=(0, 0)); b.set_hp(0, 100, 1); b.set_hp(1, 200, 2)
    b.step(N, N)
    assert b.hp(1, 1) == 1000 - 333 and b.hp(1, 2) == 1            # 1/3 真实伤害，致死时留 1
    assert b.hp(0, 1) == 100 + 333 and b.hp(0, 2) == 1000          # 恢复己方场下 1/3
    b.step(6, N); b.set_hp(1, 900, 1); b.set_hp(0, 100, 2); b.step(5, N)
    assert b.hp(1, 1) == 900 - 111 and b.hp(0, 2) == 100 + 111     # 之后改为 1/9


def test_849_yuan_full_hp_priority():
    b = mk(0, [NOP], fsk=[NOP], team=(3550,), stats=ME)             # 帝君在背包
    b.step(0, 0); assert b.get('prio', 0) == 1
    b.step(0, 0); assert b.get('prio', 0) == 0                      # 只在登场当回合
    b = emp([NOP], team=()); b.step(0, 0); assert b.get('prio', 0) == 1
    b = emp([NOP], team=()); b.set_hp(0, 900); b.step(0, 0); assert b.get('prio', 0) == 0


def test_849_yu_immune():
    b = emp([NOP]); b.op('fix', 0, 100); b.op('pct', 0, 100); b.op('inflict', 0, FEAR, 2)
    assert b.hp(0) == 1000 and b.get('status', 0, -1, FEAR) == 0


def test_849_zhen_dead_allies_and_alive_foes():
    b = emp([hit()], team=(0, 0), fteam=(0, 0), fsk=[hit()])
    b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set_hp(0, 500)
    hp1 = b.hp(1)
    b.step(0, 0)
    # 己方 1 只阵亡：造成 +10%、受到 -10%；对方场下 2 只：使用技能后回 2/10 并造成等量百分比伤害
    assert b.get('atk_dealt', 0) == int(B100 * 1.1)
    assert b.get('atk_taken', 0) == B100 - B100 // 10
    assert hp1 - b.hp(1) == int(B100 * 1.1) + 200
    assert b.hp(0) == 500 + 200 - (B100 - B100 // 10)


def test_849_wei():
    b = emp([NOP], team=(), fteam=())
    b.op('turns_fx', 0, 821, 3)
    b2 = mk(0, [NOP], foe=3550, fsk=[S((781, 2))])                  # 对手帝君最后一只：回合类无法被消除（换成我方消除它）
    b2.op('turns_fx', 1, 57, 3, 2); b2.step(0, N); assert b2.fx(1, 57)
    b3 = emp([NOP], team=(), fteam=(), fsk=[S((43, 2))]); b3.set_hp(1, 100); b3.step(N, 0); assert b3.hp(1) == 100   # 对手最后一只无法靠技能回血
    b4 = emp([NOP], team=(), fteam=(0,), fsk=[S((43, 2))]); b4.set_hp(1, 100); b4.step(N, 0); assert b4.hp(1) > 100


def test_849_yun_kill_bench():
    died = 0
    for seed in range(40):
        b = emp([NOP], team=(0,), fteam=(0, 0), fsk=[hit(power=900)], det=False, seed=seed)
        b.set_hp(0, 1); b.step(0, 0)
        assert b.get('dead', 0, 0) == 1
        died += sum(b.get('dead', 1, i) for i in (1, 2))
    assert 3 <= died <= 22, died                                  # 30%


def test_1298():
    b = mk(0, [S((1298,))], fsk=[NOP], fteam=(0,)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == 0 and b.hp(1, 1) == 750
    b = mk(0, [S((1298,))], fsk=[NOP], fteam=(0,)); b.set_hp(1, 10, 1); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1, 1) == 1
    b = mk(0, [S((1298,))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.hp(1, 1) == 1000


def test_1299():
    b = mk(0, [S((1299,))], fsk=[hit(power=50), NOP, hit(power=300)], team=(0,), fteam=(0,))
    b.set_hp(0, 500, 1); b.set_hp(1, 150, 1)
    b.step(0, N)
    b.step(N, 0); assert b.hp(1, 1) == 50                          # 攻击伤害低于 300
    b.step(N, 1); assert b.hp(0, 1) == 600                         # 对手用属性技能
    b2 = mk(0, [S((1299,))], fsk=[hit(power=300), hit(power=50)], fteam=(0,))
    b2.set_hp(1, 50, 1); b2.step(0, 0); assert b2.hp(1, 1) == 50   # 伤害 ≥300 不扣
    b2.step(N, 1); assert b2.hp(1, 1) == 1                         # 致死留 1


def test_1300():
    b = mk(0, [S((1300, 3, 50, 280, 2))], fsk=[hit(power=600), hit(power=100), S((57, 5, 2))], det=False, seed=3)
    b.step(0, N); b.set_hp(0, 1000); b.step(N, 0)
    taken = b.get('atk_taken', 0)
    assert taken > 280
    assert sum(b.get('status', 1, -1, k) > 0 for k in range(46)) >= 1          # 随机 2 种异常（可能被抗性等影响，至少 1 种）
    b = mk(0, [S((1300, 3, 50, 280, 2))], fsk=[hit(power=300), S((57, 5, 2))])
    b.step(N, 1); b.step(0, N); b.step(N, 0); assert b.get('atk_taken', 0) == base(300) - base(300) // 2   # 减伤 50%
    b = mk(0, [S((1300, 3, 50, 280, 2))], fsk=[hit(power=100), S((57, 5, 2))])
    b.step(N, 1); assert b.fx(1, 57); b.step(0, N); b.step(N, 0)
    assert not b.fx(1, 57)                                                    # 未超过 280：消除对手回合类效果


def test_1302():
    b = mk(0, [S((1302, 1, 50))], fsk=[NOP]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0) == [3, 1, 1, 1, 1, 1] and b.stages(1)[0] == 0           # 50% 未触发（确定模式）：吸取
    seen = set()
    for seed in range(30):
        b = mk(0, [S((1302, 1, 50))], fsk=[NOP], det=False, seed=seed); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
        seen.add((b.stages(0)[1], b.stages(1)[0]))
    assert seen == {(2, 2), (1, 0)}, seen


def test_1305():
    b = mk(0, [S((1305, 100, 100))], fsk=[NOP], team=(0, 0)); b.set_hp(0, 0, 2); b.set('dead', 1, 0, 2); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 300 and b.hp(1) == 900


def test_1306():
    b = mk(0, [hit((1306,), power=100)], fsk=[NOP], fteam=(0, 0)); b.set_hp(1, 40, 2); b.step(0, N)
    assert b.hp(1, 1) == 900 and b.hp(1, 2) == 1
    b = mk(0, [hit((1306,), power=300)], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.hp(1, 1) == 1000


def test_1307_1308():
    b = mk(0, [S((1307, 100))], fsk=[NOP], team=(0,)); b.set_hp(0, 100, 1); b.step(0, N); assert b.hp(0, 1) == 200
    b = emp([hit((1308,), power=100)], team=(0,), fteam=(0, 0))
    b.step(N, N); b.set_hp(1, 1); b.step(0, N); assert b.get('v', 0, -1, 1) == 1
    b.step(N, 6); b.step(6, N); b.set_hp(1, 900, 2); b.step(5, N)
    assert b.hp(1, 2) == 900 - 333                                             # 击败后下次登场不削弱


# ═════════ 圣光格劳瑞 4004（魂印 1260） ═════════
def test_1260_thunder():
    b = mk(4004, [hit()], fsk=[NOP]); b.step(0, N); assert b.status(1, '麻痹') > 0
    b.set_status(1, '麻痹', 0); b.set_hp(0, 500); b.step(0, N); assert b.status(1, '麻痹') == 0                  # 只有下次攻击（体力 500=1/2，战斗阶段结束不触发）
    b = mk(4004, [NOP, hit()], fsk=[NOP]); b.step(1, N)
    assert b.status(1, '麻痹') > 0
    b = mk(4004, [NOP, hit()], fsk=[NOP], team=(0,)); b.step(N, N); b.step(6, N); b.step(5, N); b.step(1, N)
    assert b.status(1, '麻痹') == 0                                              # 非首次召唤为 50%，确定模式视为未触发


def test_1260_battle_end():
    b = mk(4004, [NOP], fsk=[S((57, 5, 2))]); b.set_hp(0, 400); b.step(N, N); assert b.status(1, '麻痹') > 0
    b = mk(4004, [NOP], fsk=[S((57, 5, 2))]); b.step(N, 0); b.set_hp(0, 400); b.set_status(1, '麻痹', 0)
    b.op('turns_fx', 1, 48, 5); b.step(N, N); assert b.status(1, '麻痹') == 0 and not b.fx(1, 57)   # 麻痹被免疫 → 消回合
    b = mk(4004, [hit()], fsk=[NOP]); b.step(N, N); b.set_hp(1, 1000); b.step(0, N)
    assert b.get('atk_dealt', 0) == base(100) * 2                                 # 高于 1/2：下回合伤害提升（确定模式取 100%）


def test_868_835_968():
    b = mk(0, [S((868, 2)), S(type=1)], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); b.step(1, 0); assert b.get('prio', 1) == -2
    b = mk(0, [S((835,))], fsk=[NOP]); b.set_hp(0, 10); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == 1000 and b.stages(0)[0] == 1
    b = mk(0, [S((968, 100, 0))], fsk=[NOP]); b.step(0, N); assert b.status(1, '麻痹') > 0
    b = mk(0, [S((968, 50, 0), prio=3)], fsk=[NOP]); b.step(0, 0); assert b.status(1, '麻痹') > 0       # 先出手翻倍到 100%
    b = mk(0, [S((968, 50, 0), prio=-3)], fsk=[NOP]); b.step(0, 0); assert b.status(1, '麻痹') == 0


def test_1551():
    b = mk(0, [S((1551, 30, 30))], fsk=[NOP]); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == 1000 and b.pp(1)[0] > 0
    b = mk(0, [S((1551, 100, 0))], fsk=[NOP, hit()], team=(0,)); b.step(0, N)
    assert b.get('dead', 0, 0) == 1 and b.hp(1) == 1000 and b.pp(1)[:2] == [0, 0]
    b = mk(0, [S((1551, 0, 100))], fsk=[NOP], fteam=(0,)); b.step(0, N)
    assert b.get('dead', 1, 0) == 1 and b.hp(0) == 1000 and b.pp(0)[0] == 0


def test_967_910():
    b = mk(0, [hit((967, 35))], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 + (200 + 200) * 35 // 100
    b = mk(0, [hit((910, 2))], fsk=[NOP], fteam=(0,)); b.set_hp(1, 1); b.step(0, N); assert b.fx(0, 478) and b.fx_turns(0, 478) == 2


# ═════════ 乔列尼德 3524（魂印 832） ═════════
def test_832_round_start():
    b = mk(3524, [NOP, S(type=1)], fsk=[NOP]); b.step(0, 0); b.set_hp(0, 500); b.step(0, 0); assert b.get('prio', 0) == 1 and b.hp(1) == 1000 and b.hp(0) == 500
    b = mk(3524, [NOP, S(type=1)], fsk=[NOP]); b.step(0, 0); b.set_hp(0, 500); b.step(1, 0)
    assert b.hp(0) == 833 and b.hp(1) == 667 and b.get('prio', 0) == 0
    b = mk(3524, [NOP, S(type=1)], fsk=[NOP]); b.step(0, 0); b.set_hp(0, 900); b.step(1, 0)
    assert b.hp(0) == 1000 and b.hp(1) == 900                                     # 恢复量与伤害量最高为已损失体力


def test_832_appear_shield_and_halve():
    b = mk(3524, [NOP], fsk=[hit()], team=(0, 0)); b.step(N, N); assert b.get('shield', 0) == 0        # 双方都没用技能：还没获得
    b.step(0, N); assert b.get('shield', 0) == 300
    b = mk(3524, [NOP], fsk=[hit()], team=(0, 0, 0, 0, 0)); b.step(N, 0); assert b.get('shield', 0) == 600 - B100       # 不低于 300：无减伤
    b = mk(3524, [NOP], fsk=[hit(power=300)])
    for i in range(3):
        b.set_hp(0, 1000); b.step(N, 0)
        want = base(300) - base(300) // 2 if i < 2 else base(300)
        assert b.get('atk_dealt', 1) + (100 if i == 0 else 0) == want, (i, b.get('atk_dealt', 1), want)


def test_832_appear_dead_allies():
    b = mk(3524, [hit()], fsk=[S((57, 5, 2)), NOP], team=(0,))
    b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1)
    b.step(N, 0); b.set_hp(1, 1000); b.step(0, N)
    assert not b.fx(1, 57) and b.get('atk_dealt', 0) == B100 * 2 * 110 // 100    # 增伤 10%；不足 30%：消回合且必定致命
    b.set_hp(1, 1000); b.step(0, N); assert b.get('atk_dealt', 0) == int(base(100) * 1.1)


def test_1289():
    b = mk(0, [S((1289, 1))], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, -2, 0, 0]); b.step(0, N)
    assert b.stages(1) == [-2, 0, 0, -4, 0, 0] and b.stages(0) == [0] * 6 and b.fx(1, 4012)


def test_1290():
    b = mk(0, [S((1290, 1, 3))], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 1000 and b.hp(1) == 1000
    b = mk(0, [S((1290, 1, 3))], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.set_hp(0, 200); b.step(0, N)
    assert b.hp(0) == 1000 and b.hp(1) == 3000 - 800


def test_959_1291():
    b = mk(0, [S((959, 1))], fsk=[S((57, 5, 2))]); b.step(N, 0); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S((959, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [0] * 6
    b = mk(0, [hit((1291, 300, 100, 1), power=300)], fsk=[NOP]); b.step(0, N); assert any(b.get('status', 1, -1, k) for k in range(46))
    b = mk(0, [hit((1291, 300, 100, 1), power=100)], fsk=[NOP]); b.step(0, N); assert not any(b.get('status', 1, -1, k) for k in range(46))


def test_582_672():
    b = mk(0, [hit((582, 2)), hit()], fsk=[NOP]); b.step(0, N); b.set_hp(1, 1000); b.step(1, N); assert b.get('atk_dealt', 0) == B100 * 2
    b = mk(0, [hit((672,))], fsk=[NOP], fteam=(0,)); b.set_hp(0, 5); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == 1000


# ═════════ 空元行者 4586（魂印 1791） ═════════
def kong(sk, poems=3, **kw):
    b = mk(4586, sk, **kw); b.set('v', poems, 0, -1, 0); return b


def test_1791_ming_slot1_and_2():
    b = kong([S(), S(type=1), S(type=2), S(type=3), S(type=4)], fsk=[S((585, 1, 1, 1, 1, 1, 1))], poems=0)
    b.step(0, 0); assert b.get('prio', 0) == 1                                       # 仐：先制+1
    b.set('pp', 0, 0, -1, 1); b.set('pp', 0, 0, -1, 2)
    assert 1 in b.legal(0) and 2 not in b.legal(0)                                    # 叵：不受 PP 限制
    pf = b.pp(1)[0]; b.step(1, N); assert b.pp(1)[0] == pf - 1 and b.status(0, '害怕') == 0


def test_1791_ming_slot1_ignore_stages():
    b = kong([hit()], fsk=[NOP], poems=0); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.set_stages(0, [-3, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.get('atk_dealt', 0) == B100


def test_1791_ming_slot3_4_5():
    b = kong([S(), S(type=1), S(type=2)], fsk=[NOP], poems=0); b.set_status(0, '害怕', 3); b.step(2, N); assert b.status(0, '害怕') == 0
    b = kong([S(), S(type=1), S(type=2), S(type=3)], fsk=[hit()], poems=0); b.set_hp(0, 100); b.step(3, N)
    assert b.hp(1) == 600 and b.hp(0) == 500                                          # 卌：吸取 40%
    b.step(N, 0); assert b.get('atk_taken', 0) == B100 - B100 * 40 // 100             # 对手下次攻击 -40%
    b = kong([S(), S(type=1), S(type=2), S(type=3), hit()], fsk=[hit()], fteam=(0, 0), poems=0)
    b.set_hp(1, 1); b.step(4, N)
    assert b.get('hpmax', 0) == 800                                                   # 卪：体力上限 -20%
    b.step(N, 6); b.set_hp(1, 1000); b.step(4, 0)
    assert b.get('atk_dealt', 0) == int(base(100) * 1.1) and b.get('atk_taken', 0) == base(90) - base(90) // 10   # 接替者默认 90 威力


def test_1791_lu_vanish():
    b = kong([NOP], fsk=[NOP], team=(0,), fteam=(0,), poems=0)
    for side in (0, 1): b.set_hp(side, 0, 1); b.set('dead', 1, side, 1)
    b.step(N, N)
    assert b.get('v', 0, -1, 0) == 2 and b.get('gone', 0, 1) and b.get('gone', 1, 1)
    assert b.get('hpmax', 0) == 1000 + 100 + 100
    b = mk(0, [NOP], fsk=[NOP], team=(4586,), fteam=(0,)); b.set_hp(1, 0, 1); b.set('dead', 1, 1, 1); b.step(N, N)
    assert b.get('v', 0, 1, 0) == 1 and b.get('hpmax', 0, 1) == 1100                   # 在背包里同样生效


def test_1791_du():
    b = kong([NOP], fsk=[hit(power=900), S((29, 900))], poems=5); b.set_status(0, '烧伤', 3)
    b.step(N, 0)
    assert b.get('v', 0, -1, 0) == 0 and b.hp(0) >= 1 - 0 and not b.get('dead', 0)
    assert b.get('v', 0, -1, 2) == 1 and b.status(0, '烧伤') == 0
    assert b.get('hpmax', 0) == 800                                                    # 每回合结束后 -200
    b.step(N, N); assert b.get('hpmax', 0) == 600


def test_2086_zi():
    b = kong([S((2086,), (2086,))], fsk=[S((57, 5, 2), (478, 2)), NOP])
    b.step(N, 0); b.step(0, N)                                                       # 属性技能被对手封掉：不补偿（opus881360154234191936）
    assert b.fx(1, 57) and b.get('v', 0, -1, 0) == 3
    b = kong([S((2086,))], fsk=[S((57, 5, 2))]); b.step(N, 0); b.step(0, N)
    assert b.fx(1, 57) and b.get('v', 0, -1, 0) == 3                                 # 技能有效：不发动


def test_2087_du_plating():
    b = kong([S(), S((2087,), type=1)], fsk=[NOP]); b.set_status(1, '害怕', 3); b.step(1, N)
    assert b.fx_cnt(0, 928) == 2 and b.get('v', 0, -1, 0) == 2
    b.op('inflict', 0, TIRED, 2); assert b.status(0, '疲惫') == 0


def test_2088_zhu():
    b = kong([S(), S(type=1), S((2088,), type=2)], fsk=[S((57, 5, 2)), NOP, hit()], fteam=(0,))
    b.step(N, 0); b.set('pp', 1, 1, -1, 2); hp = b.hp(1); b.step(2, N)
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == 120)
    want = int(100 * lib.seer_type_mul(ty, b.get('type', 1)))                          # 2 个技能 PP 不满
    assert hp - b.hp(1) == want and b.get('v', 0, -1, 0) == 2
    assert 6 not in b.legal(1)                                                        # 下回合无法主动切换
    b = kong([S(), S(type=1), S((2088,), type=2)], fsk=[NOP], fteam=(0,)); b.step(2, N)
    assert b.get('v', 0, -1, 0) == 2 and 6 not in b.legal(1)


def test_2089_luo():
    b = kong([S(), S(type=1), S(type=2), S((2089,), type=3)], fsk=[NOP], fteam=(0,), fstats=(3000, 300, 200, 300, 200, 100))
    hp = b.hp(1); b.step(3, N); pp = b.pp(0)[3]
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == 120)
    assert hp - b.hp(1) - 1200 == int(50 * pp * lib.seer_type_mul(ty, b.get('type', 1)))   # 1200 为卌铭文的吸取
    assert b.get('v', 0, -1, 3) == 1
    b.set('pp', 1, 0, -1, 0); b.set_hp(0, 5); b.set_hp(1, 1); b.step(3, N)
    assert b.hp(0) == b.get('hpmax', 0) and b.pp(0)[0] == b.get('ppmax', 0, -1, 0)


def test_2090_jun():
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == 120)
    b = kong([S((2090,))], fsk=[NOP, S(type=1), S(type=2), S(type=3), S(type=4)], fstats=(600, 300, 200, 300, 200, 100))
    b.step(0, N); m = lib.seer_type_mul(ty, b.get('type', 1))
    assert 600 - b.hp(1) == int(200 * m) and b.pp(1)[4] == 0                           # 上限差 400 的 50%，并吸走第五技能 PP
    b = kong([S((2090,))], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, N)
    assert 3000 - b.hp(1) == int(2000 * lib.seer_type_mul(ty, b.get('type', 1)))       # 自身上限低：伤害翻倍


def test_872_1035_2099():
    b = mk(0, [S((872, 2))], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and b.fx_turns(0, 478) == 1
    b = mk(0, [S((1035, 100, 6, 1, 100, 6))], fsk=[NOP]); b.step(0, N); assert b.status(1, '害怕') > 0
    b = mk(0, [S((1035, 100, 6, 1, 100, 6)), hit()], fsk=[NOP]); b.op('turns_fx', 1, 48, 1); b.step(0, N); assert b.status(1, '害怕') == 0
    b.step(1, N); assert b.status(1, '害怕') > 0
    b = mk(0, [S((2099, 3, 3))], fsk=[NOP, hit()]); b.set_hp(0, 100); b.step(0, N); b.step(N, 0)
    assert b.hp(0) == 433 and b.hp(1) == 1000 - 333
    b.step(N, 1); assert b.hp(1) == 667


def test_2092():
    b = mk(0, [S((2092, 1, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = kong([S((2092, 1, 1), prio=3)], fsk=[NOP], poems=0); b.step(0, 0)
    assert b.stages(0) == [1] * 6 and b.get('v', 0, -1, 0) == 5                        # 补到先制等级 4（含仐）再多 1
    b = kong([S((2092, 1, 1), prio=3)], fsk=[NOP], poems=1); b.step(0, 0); assert b.stages(0) == [2] * 6 and b.get('v', 0, -1, 0) == 4


def test_2093():
    b = mk(0, [S((2093, 4, 3, 2, 2, 100))], fsk=[NOP, S((43, 2))]); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(1) == 1000 - 666 and b.hp(0) == 100 + 666                               # 体力低于 1/2 翻倍
    b = mk(0, [S((2093, 4, 3, 2, 2, 100))], fsk=[NOP, S((43, 2))]); b.op('turns_fx', 1, 1475, 3, 100)
    b.step(0, N); b.set_hp(1, 100); b.step(N, 1); assert b.hp(1) == 100                  # 对手体力未减少 → 无法恢复体力


def test_2098():
    b = mk(0, [S((2098, 2, 2, 0, 3)), S(type=1), S(type=2, prio=1)], fsk=[NOP]); b.step(0, 0)
    b.step(1, 0); assert b.get('prio', 0) == 2
    b.step(2, 0); assert b.get('prio', 0) == 4                                          # 先制等级>0 时改为 +3


def test_2094_2095_2097():
    b = kong([hit((2094, 20, 2, 50))], fsk=[NOP], poems=3); b.step(0, N)
    assert lost(b, 1) == int(base(100) * 1.6) + 150
    b = kong([hit((2094, 20, 2, 50))], fsk=[NOP], poems=2); b.step(0, N); assert lost(b, 1) == int(base(100) * 1.4)
    b = mk(0, [S((2095, 100, 28, 2, 1))], fsk=[NOP]); b.step(0, N); assert b.get('status', 1, -1, BIND) > 0 and not b.fx(0, 4004)
    b = mk(0, [S((2095, 100, 28, 2, 1))], fsk=[NOP]); b.set_hp(0, 10); b.step(0, N)
    assert b.get('status', 1, -1, BIND) == 0; b.step(0, 0); assert b.get('prio', 1) == 0           # 不满体力：整条不执行
    b = mk(0, [S((2095, 0, 28, 2, 1))], fsk=[NOP]); b.step(0, N); b.step(0, 0); assert b.get('prio', 1) == -1
    b = mk(0, [S((2097, 2))], fsk=[NOP]); b.step(0, N); assert not b.fx(0, 478); b.set_hp(0, 10); b.step(0, N); assert b.fx(0, 478)


# ═════════ 伽玛星魂 3896（魂印 1959） ═════════
def test_1959_block_crit():
    b = mk(3896, [NOP], fsk=[S(cat='物理', power=100, crit=16), S((585, 0, 0, 0, 0, 0, 0))]); b.set_status(0, '烧伤', 3)
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == 0                                  # 抵挡前免疫能力下降
    b.step(N, 0)
    assert b.hp(0) == 875 and b.status(0, '超频') == 3 - 1 and b.status(0, '烧伤') == 0
    b.op('drop', 0, 0, 1); assert b.stages(0)[0] == -1
    b.set_status(0, '烧伤', 3); b.set_hp(0, 50); b.step(N, 0)
    assert b.hp(0) >= 1 and b.status(0, '烧伤') == 0 and not b.get('dead', 0)          # 超频时保命并解除其他异常


def test_1959_round_start_low():
    b = mk(3896, [hit()], fsk=[NOP]); b.set_hp(0, 500); b.step(0, 0)
    assert b.get('prio', 0) == 1 and lost(b, 1) == B100 + 500 * 70 // 100


def test_1959_round_start_high():
    b = mk(3896, [hit()], fsk=[NOP]); b.set_hp(1, 900); b.step(0, N); assert b.status(1, '害怕') > 0
    b = mk(3896, [hit()], fsk=[S((57, 5, 2))]); b.step(N, 0); b.set_hp(1, 900); b.op('turns_fx', 1, 48, 3); b.step(0, N)
    assert not b.fx(1, 57)


def test_1959_locked_reexec():
    b = mk(3896, [NOP], fsk=[NOP]); b.set('w', 0, 0, -1, 0); b.set_status(0, '瘫痪', 3); b.step(N, N)
    assert b.get('w', 0, -1, 0) == 1 and b.status(0, '瘫痪') == 0 and b.status(1, '瘫痪') > 0


def test_1784_1474():
    b = mk(0, [S((1784, 1))], fsk=[hit()]); b.step(0, 0); assert b.hp(0) == 1000
    b = mk(0, [S((1784, 1))], fsk=[hit(crit=16)]); b.step(0, 0); assert b.hp(0) < 1000
    b = mk(0, [S((1474, 3, 100))], fsk=[S((33,))]); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.step(0, 0); assert b.hp(1) == 800


def test_1470_1106_475():
    b = mk(0, [hit((1470,), power=0)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == base(180)
    b = mk(0, [hit((1106, 300, 100, 19), power=300)], fsk=[NOP]); b.step(0, N); assert b.get('status', 1, -1, PALSY) > 0
    b = mk(0, [hit((1106, 300, 100, 19), power=100)], fsk=[NOP]); b.step(0, N); assert b.get('status', 1, -1, PALSY) == 0
    b = mk(0, [hit((475, 300, 2), power=100), hit()], fsk=[NOP]); b.step(0, N); b.step(1, N); assert b.get('atk_dealt', 0) == B100 * 2


# ═════════ 芳馨·茉蕊儿 3613（魂印 909） ═════════
def test_909_attack_choice():
    b = mk(3613, [NOP], fsk=[hit(power=900), S(type=1)]); before = b.pp(1); b.step(N, 0)
    assert sum(p == 0 for p in b.pp(1)[:2]) == 1
    assert b.hp(0) == 1000 - 500                                 # 清到的正好是所选技能也照常放出（0PP 强制执行）
    for seed in range(20):
        b = mk(3613, [NOP], fsk=[hit(power=900), S(type=1)], det=False, seed=seed); b.step(N, 0)
        if b.pp(1)[1] == 0: assert b.hp(0) == 500; return
    raise AssertionError('没有抽到归零第二技能')


def test_909_attr_choice():
    b = mk(3613, [NOP], fsk=[S((585, 0, 0, 0, 0, 0, 0)), S((29, 1))]); b.step(N, 1)
    b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1); assert b.status(0, '害怕') == 0 and b.stages(0)[0] == 0


def test_909_defeated_charm():
    b = mk(3613, [NOP], fsk=[S((29, 50))], team=(0,)); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    assert b.get('shield', 0) == 500 and b.get('cover', 0) == 500
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2


def test_425_1342():
    b = mk(0, [S((425, 2, -2))], fsk=[NOP]); b.step(0, N); assert sorted(b.stages(0)) == [0, 0, 0, 0, 2, 2] and sorted(b.stages(1)) == [-2, -2, 0, 0, 0, 0]
    b = mk(0, [S((1342, 400))], fsk=[NOP]); b.step(0, N); assert b.get('cover', 0) == 400


def test_1109_799():
    b = mk(0, [S((1109, 3, 3))], fsk=[S((33,))]); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(1) == 667 and b.hp(0) == 433
    b = mk(0, [S((799, 4, 2))], fsk=[NOP]); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 850 and b.hp(1) == 750
    b = mk(0, [S((799, 4, 2))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 600 and b.hp(1) == 500


# ═════════ 圣光灵神SP 13311（魂印 2162） ═════════
GOD = 223


def ling(sk=(NOP,), fsk=(NOP,), **kw):
    return mk(13311, sk, fsk=fsk, **kw)


def godid(b, side=0):
    from seer_env._lib import lib
    return lib.seer_type_id(b.get('type', side))


def test_2162_survive_and_convert():
    b = ling(fsk=[hit(power=900), S((29, 30))]); assert b.get('v', 0, -1, 0) == 4 and godid(b) != GOD
    b.set_hp(0, 500); b.step(N, 0)
    assert b.hp(0) == 500 and godid(b) == GOD and b.get('v', 0, -1, 0) == 3       # 免疫致死，移除固定伤害记录
    b.step(N, 1); assert b.hp(0) == 500 - 30                                      # 固定伤害记录已移除
    b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1); b.op('pct', 0, 50)
    assert b.status(0, '害怕') == 0 and b.stages(0)[0] == 0
    assert b.hp(0) == 470 - 50 * 25 // 100                                        # 百分比仍免疫；已移除 1 项 → 受 25% 真实伤害


def test_2162_true_penalty_on_second():
    b = ling(fsk=[NOP], team=(0,))
    b.set('v', 2, 0, -1, 0); b.set_hp(0, 100); b.op('pct', 0, 150)
    assert b.hp(0) == 100 - 150 * 50 // 100 and b.get('v', 0, -1, 0) == 1
    b.step(6, N); b.step(5, N); assert godid(b) != GOD                             # 下场重置属性


def test_2162_kill_damage_grants_immunity():
    b = ling([hit(power=300)], fsk=[NOP], fteam=(0,)); b.set_hp(1, 10); b.step(0, N); assert b.fx_cnt(0, 570) == 1


def test_2162_free_slots():
    b = ling([S(), S(type=1), S(type=2), S(type=3), S(type=4)], fsk=[NOP]); b.set('v', 2, 0, -1, 0)
    b.step(N, N)
    for k in range(5): b.set('pp', 0, 0, -1, k)
    assert [i for i in b.legal(0) if i < 5] == [0, 1]                               # 2 项记录 → 前 2 个技能不受 PP 限制


def test_2603_2604_2605():
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == GOD)
    b = ling([S(), hit((2603,), power=100)], fsk=[S(prio=3), hit(power=900)]); b.set_hp(0, 500); b.step(N, 1)
    assert godid(b) == GOD
    b.set_hp(1, 1000); b.step(1, 0)
    assert b.get('first') == 0                                                         # 无视对手先制等级
    assert b.get('atk_dealt', 0) == int(base(100) * 1.5 * lib.seer_type_mul(ty, b.get('type', 1)))   # 转化为神灵系（本系）
    b = ling([hit((2604,), power=100)], fsk=[S((57, 5, 2)), hit(power=900)]); b.set_hp(0, 500); b.step(N, 1)
    b.set_hp(1, 1000); b.op('turns_fx', 1, 4429, 3, 50); b.step(0, N)
    assert b.get('atk_dealt', 0) == int(base(100) * 1.5 * lib.seer_type_mul(ty, b.get('type', 1)))   # 无视攻击伤害减少
    b = ling([S((2605,)), S(type=1), S(type=2), S(type=3), hit((2605,), power=10)], fsk=[NOP]); b.set_hp(0, 500); b.step(4, N)
    assert godid(b) == GOD and b.get('v', 0, -1, 0) == 3 and b.hp(0) == 500              # 视为受 1 次致死伤害
    b.set('pp', 0, 0, -1, 4); assert 4 in b.legal(0)                                     # 神灵系：选择不受 PP 限制


def test_2602():
    b = mk(0, [S((2602, 7, 3))], fsk=[S((57, 5, 2))]); b.step(N, 0); b.step(0, N); assert not b.fx(1, 57) and b.status(1, '疲惫') > 0
    b = mk(0, [S((2602, 7, 3), prio=3)], fsk=[S((57, 5, 2)), hit()]); b.op('turns_fx', 1, 57, 9, 2); b.op('turns_fx', 1, 821, 9)
    b.step(0, 1); assert b.hp(0) == 1000 and b.fx(0, 4402)


def test_2444():
    b = mk(0, [S((2444, 2, 2, 1)), hit(type=1)], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and b.fx(0, 478) and not b.fx(0, 4403)
    b = mk(0, [S((2444, 2, 2, 1)), hit(type=1)], fsk=[NOP]); b.step(0, 0); assert not b.fx(0, 478); b.step(1, 0); assert b.get('prio', 0) == 1


def test_924_1886():
    b = mk(0, [S((924, 2, 3)), hit()], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); b.step(1, N)
    assert lost(b, 1) == B100 + 333 and b.hp(0) == 433
    b = mk(0, [S((1886, 3, 1, 100))], fsk=[S((180,)), hit()]); b.step(0, N); b.step(N, 0); assert b.fx(0, 4404)
    b.step(N, 1); assert b.hp(0) == 1000


def test_1840_2619_1963():
    b = mk(0, [hit((1840, 100), crit=16)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 * 2 * 2
    b = mk(0, [hit((2619, 3))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 433
    b = mk(0, [hit((2619, 3), crit=16)], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100
    b = mk(0, [hit((1963,))], fsk=[NOP]); b.set_stages(1, [0, 0, 0, 0, 2, 0]); b.step(0, N); assert b.stages(1)[4] == 0


def test_1167():
    b = mk(0, [S((1167,))], fsk=[NOP]); b.set_hp(0, 1); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == 1000 and b.stages(0)[0] == 0


def test_2606_2609():
    eff = [(2606, 0, 1, 7), (2607, 0, 1, 1), (2609, 0, 1, 20), (2608, 0, 1, 200)]
    b = mk(0, [S(*eff)], fsk=[NOP]); b.step(0, N)
    assert b.status(1, '疲惫') > 0 and b.stages(1) == [-1] * 6 and b.hp(1) == 1000 - 200 - 200
    b = mk(0, [S(*eff)], fsk=[NOP])
    for e in (48, 47): b.op('turns_fx', 0, e, 3)
    b.step(0, N); assert b.status(1, '疲惫') == 0 and b.stages(1) == [0] * 6 and b.hp(1) == 600
    b = mk(849 and 3550, [S(*eff)], fsk=[NOP]); b.step(0, N); assert b.status(1, '疲惫') == 0 and b.hp(1) == 1000


# ═════════ 启灵元神 3986（魂印 1246） ═════════
def test_1246_shenqi():
    b = mk(3986, [NOP], fsk=[S((936, 100, FEAR, 2)), S((5, ATK_, 100, 1))]); b.step(N, 0); assert b.status(0, '害怕') == 0       # 回合开始判定，管到回合数扣减为止
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2
    b = mk(3986, [NOP], fsk=[NOP]); b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2       # 登场时不判定
    b = mk(3986, [NOP], fsk=[NOP])
    b.set_hp(0, 100); b.step(N, N); assert b.get('shield', 0) == 600      # 神照 300 + 神启 300
    b.op('inflict', 0, FEAR, 3); assert b.status(0, '害怕') == 3


def test_1246_shenzhao():
    for kw in (dict(pet=0, team=(3986,)), dict(pet=3986)):
        b = mk(kw.pop('pet'), [NOP], fsk=[NOP], **kw); assert b.get('shield', 0) == 0
        b.step(N, N); assert b.get('shield', 0) == 300


def test_1246_shenyin():
    b = mk(3986, [NOP], fsk=[NOP], fteam=(0,))
    b.step(N, 6); b.step(N, 5); assert b.hp(1) == 1000 - 1000 // 8                # 第一次主动切回首只：1 层
    b.step(N, 6); b.step(N, 5); assert b.hp(1) == 1000 - 125 - 1000 // 6
    b.step(N, 6); b.step(N, 5); assert b.hp(1) == 1000 - 125 - 166 - 1000 // 4
    b = mk(0, [NOP], fsk=[NOP], team=(3986,), fteam=(0,)); b.step(N, 6); assert b.hp(1, 1) == 875      # 在背包里同样生效


def test_1500_1529_1536():
    b = mk(0, [hit((1500, 3, 5, 8), power=20)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == base(20) * 5
    b = mk(0, [hit((1500, 3, 5, 8), power=20)], fsk=[NOP]); b.op('shield', 0, 10); b.step(0, N); assert lost(b, 1) == base(20) * 8
    b = mk(0, [S((1529, 200))], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 800
    b = mk(0, [S((1536, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(3986, [S((1536, 1))], fsk=[NOP], fteam=(0,)); b.step(N, 6); b.step(N, 5); b.step(0, N); assert b.stages(0) == [2] * 6


def test_1532():
    b = mk(0, [hit((1532,))], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 * 2
    b = mk(3986, [hit((1532,))], fsk=[NOP, S(type=1), S(type=2)], fteam=(0,))
    b.step(N, 6); b.step(N, 5); b.step(N, 6); b.step(N, 5); b.set_hp(1, 1000); n = sum(p > 0 for p in b.pp(1)); b.step(0, N)
    assert n == 3 and sum(p > 0 for p in b.pp(1)) == n - 2 and b.get('atk_dealt', 0) == B100   # 2 层神印：不必定致命，归零 2 项


def test_984_1533_1534():
    b = mk(0, [hit((984, 2)), hit()], fsk=[NOP]); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 2
    b = mk(0, [hit((1533, 350))], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 + (350 - B100) * 12 // 10
    b = mk(0, [hit((1533, 350), power=300)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == base(300)
    b = mk(0, [S((1534,))], fsk=[NOP, S(type=1)]); b.step(0, N); assert b.pp(1)[1] == b.get('ppmax', 1, -1, 1) - 1
    b = mk(3986, [S((1534,))], fsk=[NOP], fteam=(0, 0, 0, 0, 0)); full = [b.get('pp', 1, i, 0) for i in range(6)]; b.step(0, N)
    assert sum(full[i] - b.get('pp', 1, i, 0) for i in range(1, 6)) == 1 and b.get('pp', 1, 0, 0) == full[0]   # 只扣被放逐的那只


# ═════════ 讳迹·米修莉 4808（魂印 1999） ═════════
def test_1999_appear_decay():
    b = mk(4808, [hit()], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.set_hp(0, 100)
    prio, drain = [], []
    for _ in range(5):
        b.set_hp(1, 3000); b.set_hp(0, 100); b.step(0, 0); prio.append(b.get('prio', 0)); drain.append(3000 - b.hp(1) - b.get('atk_dealt', 0))
    # 回合开始时自身体力低于对手 → 只有属性技能先制+1；攻击先制 3,2,1,0 且吸取 50%,40%,30%,20%
    assert prio == [3, 2, 1, 0, 0] and drain == [1500, 1200, 900, 600, 600], (prio, drain)


def test_1999_dispel_bleed_and_regen():
    b = mk(4808, [NOP, hit()], fsk=[S((57, 9, 2)), NOP], fstats=(3000, 300, 200, 300, 200, 100))
    b.step(N, 0); assert b.hp(0) == 1000
    b.set_hp(0, 100); b.step(N, 1); assert b.hp(0) == 340
    b = mk(4808, [hit()], fsk=[S((57, 9, 2))], fstats=(3000, 300, 200, 300, 200, 100)); b.step(N, 0); b.step(0, N)
    assert not b.fx(1, 57) and b.status(1, '流血') > 0


def test_1999_round_start():
    b = mk(4808, [hit(), S(type=1)], fsk=[NOP, S(type=1), hit()], fstats=(3000, 300, 200, 300, 200, 100))
    b.set('pp', 1, 0, -1, 0); b.step(1, 0); assert b.get('prio', 0) == 1 and b.pp(0)[0] == 1 + 3     # 恢复 1 点，对手 2 个属性技能再各 +1
    b = mk(4808, [hit()], fsk=[NOP, hit(), hit(power=50)], stats=(2000, 300, 200, 300, 200, 300)); b.step(0, 0)
    assert b.get('prio', 0) == 3 + 1 and b.get('atk_dealt', 0) == int(base(100) * 1.6)             # 20%×(1+2)


def test_1999_not_kill_rumei():
    b = mk(4808, [NOP], fsk=[hit(prio=2), NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.set_status(1, '流血', 3); b.step(N, N)
    assert b.fx(1, 4416)
    hp0 = b.hp(0); b.set_hp(1, 1000); b.step(N, 0)
    assert b.hp(0) == hp0 and b.hp(1) == 1000 - 80 + 331 and b.get('prio', 1) == 0 and not b.get('atk_dealt', 1)
    b = mk(4808, [NOP, hit(must=False)], fsk=[NOP]); b.step(N, N); assert b.fx(0, 4418)


def test_817_1011():
    b = mk(0, [S((817, 1)), hit()], fsk=[hit()]); b.step(0, 0); b.step(1, N); assert b.get('atk_dealt', 0) == B100 * 2
    b = mk(0, [S((1011, 3, 100))], fsk=[hit()]); b.step(0, 0); assert b.hp(0) == 1000 and b.hp(1) == 1000 - B100


def test_545_1254():
    b = mk(0, [S((545, 3, 500, 16))], fsk=[hit(power=900)]); b.step(0, 0); assert b.status(1, '流血') > 0
    b = mk(0, [S((545, 3, 500, 16))], fsk=[hit()]); b.step(0, 0); assert b.status(1, '流血') == 0
    b = mk(0, [S((1254,), prio=3)], fsk=[NOP]); b.op('turns_fx', 1, 57, 3, 2); b.step(0, 0); assert not b.fx(1, 57)
    b = mk(0, [S((1254,), prio=-3)], fsk=[NOP]); b.op('turns_fx', 1, 57, 3, 2); b.step(0, 0); assert b.fx(1, 57)


def test_1686_2328_1522():
    b = mk(0, [hit((1686, 60, 40))], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N); assert lost(b, 1) == int(int(base(100) * 1.4) * 1.6)
    b = mk(0, [hit((2328, 60), prio=-3)], fsk=[NOP]); b.step(0, 0); assert lost(b, 1) == base(160)
    b = mk(0, [hit((1522, 150, 500))], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 + 150
    b = mk(0, [hit((1522, 150, 500), power=900)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == min(1000, base(900) + 300)


def test_2327_978_2326():
    b = mk(0, [hit((2327, 3, 16))], fsk=[NOP]); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(0, N)
    assert lost(b, 1) == B100 + 333 and b.hp(0) == 433 and b.status(1, '流血') > 0
    b = mk(0, [S((978,))], fsk=[NOP]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 2 and b.stages(1)[0] == -2
    b = mk(0, [hit((2326,))], fsk=[NOP, hit()], fteam=(0,)); b.set_hp(1, 1); b.step(0, N); b.step(N, 6); assert b.fx(1, 4416)


# ═════════ 妙时天女 4872（魂印 2059） ═════════
def miao(sk=(NOP,), fsk=(NOP,), **kw):
    return mk(4872, sk, fsk=fsk, **kw)


def test_2059_web_and_state():
    b = miao(fsk=[hit()])
    b.step(N, N); assert b.get('w', 0, -1, 0) == 2
    b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1); assert b.status(0, '害怕') == 0 and b.stages(0)[0] == 0 and b.status(1, '害怕') > 0
    b.step(N, N); b.step(N, N); assert b.get('w', 0, -1, 2) == 1                       # 受伤小于 54%
    b = miao(fsk=[hit(power=500)]); b.step(N, 0); b.step(N, N); b.step(N, N); assert b.get('w', 0, -1, 2) == 2


def test_2059_foe_traits():
    # 特性编号：4 坚硬，17 物理强袭；放在对手场下，百天浮世络期间自身获得（按 5 星）
    b = mk(4872, [hit()], fsk=[hit()], fteam=(spec(0, stats=FOE, trait=4), spec(0, stats=FOE, trait=17)))
    b.step(0, 0)
    assert b.get('atk_dealt', 0) == int(base(100) * 1.5 ** 0 * 1.08)                  # 强袭 +8%
    assert b.get('atk_dealt', 1) == B100 - B100 * 14 // 100                            # 偷来的坚硬 -14%（opus1168886611026378761）


def test_2059_lian_and_nu():
    b = miao([hit()], team=(0,), fsk=[NOP]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 1, 0, -1, 2)
    b.op('turns_fx', 1, 48, 3); b.set_hp(0, 100, 1); b.step(0, N); assert b.hp(0, 1) == 199           # 附加弱化未触发 → 场下恢复 99
    b = miao([hit()], team=(0,), fsk=[NOP]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 1, 0, -1, 2); b.set_hp(0, 100, 1); b.step(0, N)
    assert any(b.get('status', 1, -1, k) for k in range(46)) and b.hp(0, 1) == 100                     # 触发弱化类异常
    b = miao([hit()], fsk=[NOP]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 2, 0, -1, 2); b.set_hp(1, 1000); b.step(0, 0)
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == 222)
    m = lib.seer_type_mul(ty, b.get('type', 1))
    assert b.get('prio', 0) == 1 and b.get('atk_dealt', 0) == int(base(100) * 1.5 * m) * 2 * 2          # 本系、必定致命、伤害提升 100%


def test_2227_2273_2413_2414():
    b = mk(0, [S((2227, 1))], fsk=[NOP], fteam=(0,)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert 6 not in b.legal(1)
    b = mk(0, [hit((2273, 100, 30))], fsk=[hit(type=1), NOP]); b.step(0, 0); assert b.get('prio', 0) == 3 and b.get('status', 1, -1, SILENCE) > 0
    b = mk(0, [hit((2273, 100, 30))], fsk=[hit(type=1), NOP]); b.step(0, 1); assert b.get('prio', 0) == 0 and b.get('status', 1, -1, SILENCE) == 0
    b = mk(0, [S((2413, 39)), S(type=1)], fsk=[NOP]); b.set('pp', 1, 0, -1, 1); b.step(0, N)
    assert b.get('status', 1, -1, SHENYOU) == 0                                       # 第一个技能是满的
    b.set('pp', 1, 0, -1, 0); b.set('pp', 1, 0, -1, 1); b.step(0, N)
    assert b.pp(0)[1] == b.get('ppmax', 0, -1, 1) and b.get('status', 1, -1, SHENYOU) > 0
    b = mk(0, [hit((2414, 99, 99), power=10)], fsk=[NOP]); b.set_hp(0, 1); b.step(0, N); assert b.hp(0) == 991
    b = mk(0, [hit((2414, 99, 99))], fsk=[NOP]); b.set_hp(0, 1); b.step(0, N); assert b.hp(0) == 1


def test_2409_2408_2410():
    for st, name in ((1, '疲惫'), (2, '害怕')):
        b = miao([S((2409,))]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', st, 0, -1, 2); b.step(0, N); assert b.status(1, name) > 0
    b = miao([S((2408,))], fsk=[hit(power=900)]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 1, 0, -1, 2); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 1
    b = miao([S((2408,)), S(type=1)]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 2, 0, -1, 2); b.step(0, 0); b.step(1, 0)
    assert b.get('prio', 0) == 2                                                       # 拒赦怒威态 +1 再 +1
    b = miao([S((2410,))]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 1, 0, -1, 2); b.set_status(1, '烧伤', 3); b.op('shield', 1, 200); b.step(0, N)
    assert b.status(1, '烧伤') == 0 and b.status(1, '疲惫') > 0 and b.get('shield', 0) == 198
    b = miao([S((2410,))]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 2, 0, -1, 2); b.set_status(1, '烧伤', 3); b.set_hp(1, 500); b.step(0, N)
    assert b.status(1, '烧伤') == 0 and b.status(1, '害怕') > 0
    b = miao([S((2410,))], fsk=[S((43, 2))]); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 2, 0, -1, 2); b.set_hp(1, 100); b.step(0, 0)
    assert b.hp(1) == 100 + 5                                                          # 当回合恢复效果减少 99%


def test_2411():
    b = miao([S((2411,))], fteam=(0,)); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 1, 0, -1, 2); b.step(0, N)
    assert b.get('w', 0, -1, 2) == 0 and b.get('w', 0, -1, 0) == 3 and b.fx_turns(0, 478) == 2
    b.step(N, 6); assert b.status(1, '疲惫') > 0
    b = miao([S((2411,))], fsk=[hit()], fteam=(0,)); b.step(N, N); b.set('w', 0, 0, -1, 0); b.set('w', 2, 0, -1, 2); b.step(0, N)
    assert b.fx(0, 4412); hp = b.hp(0); b.step(N, 0); assert b.hp(0) == hp
    b.step(N, 6); assert b.status(1, '害怕') > 0


def test_1882_1366():
    b = mk(0, [S((1882, 1, 100, 37))], fsk=[hit()], team=(0,)); b.step(0, N); b.step(6, 0)
    assert b.hp(0) == 1000 and b.get('status', 0, -1, DILI) > 0
    b = mk(0, [hit((1366, 33, 33, 99))], fsk=[NOP], fstats=(5000, 300, 200, 300, 200, 100))
    got = []
    for _ in range(4):
        b.set_hp(1, 5000); b.step(0, N); got.append(5000 - b.hp(1) - B100)
    assert got == [B100 * k // 100 for k in (33, 66, 99, 99)], got


# ═════════ 冰魄·柯尔德 3886（魂印 1155） ═════════
def test_1155():
    b = mk(3886, [NOP], fsk=[hit(power=900)]); b.step(N, 0)
    big = base(900); assert b.get('atk_dealt', 1) == big - big * 60 // 100
    b = mk(3886, [NOP], fsk=[hit()]); b.step(N, 0); assert b.hp(1) == 1000 - b.get('atk_dealt', 1)
    b = mk(3886, [hit()], fsk=[NOP]); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '冰封') > 0 and b.get('atk_dealt', 0) == B100             # 无视能力提升
    b = mk(3886, [hit()], fsk=[hit(power=300)]); b.step(0, N); assert b.fx(0, 4424); b.step(N, 0); assert b.get('atk_dealt', 1) == 200


def test_1482_1396_1478():
    b = mk(0, [S((1482, 80, 15))], fsk=[NOP]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 2 and b.status(1, '冰封') == 0
    b = mk(0, [S((1482, 100, 15))], fsk=[NOP]); b.step(0, N); assert b.status(1, '冰封') > 0
    b = mk(0, [S((1396, 4, 3, 2, 2))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 667
    b.set_hp(0, 100); b.set_hp(1, 1000); b.step(N, N); assert b.hp(1) == 500 and b.hp(0) == 600
    b = mk(0, [S((1478, 2))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert 6 not in b.legal(1); b.step(N, N); assert 6 not in b.legal(1); b.step(N, N); assert 6 in b.legal(1)


def test_593_1479():
    b = mk(0, [hit((593, 0, 0, 50), power=0)], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 850
    b = mk(0, [hit((1479, 3), power=0)], fsk=[S((57, 9, 2)), NOP], team=(0,))
    b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.op('shield', 1, 100); b.op('cover', 1, 100); b.op('turns_fx', 1, 57, 5, 2)
    b.step(0, N)
    assert b.get('dead', 0, 0) == 1 and b.stages(1)[0] == 0 and not b.fx(1, 57) and b.get('shield', 1) == 0 and b.get('cover', 1) == 0
    b.step(6, N); b.set_hp(1, 500); b.step(N, 0); assert not b.fx(1, 57)               # 对手属性技能无效


# ═════════ 梅赫维特 4853（魂印 2038） ═════════
L1, L2, L3, L4 = (2372,), (2373,), (2374,), (2375,)


def mei(sk=(S(L1), S(L2), S(L3), S(L4)), fsk=(NOP,), **kw):
    return mk(4853, sk, fsk=fsk, **kw)


def lyr(b):
    return [b.get('w', 0, -1, k) for k in range(1, 5)]


def test_2038_yongmu_bao():
    b = mk(0, [NOP], fsk=[S((968, 20, 0))], team=(4853,)); b.set('r_ctl', 55, 1); b.set('r_weak', 45, 1); b.set('r_all', 10, 1)
    b.step(N, 0)
    assert b.fx(1, 4426) and b.get('r_ctl', 1) == 55 and b.get('r_weak', 1) == 25 and b.get('r_all', 1) == 0   # 只减不高于 50% 的抗性
    b = mei(fsk=[S((968, 100, 0))]); b.step(N, 0); assert not b.fx(1, 4426)


def test_2038_bao_vanish():
    b = mei(fsk=[S((968, 20, 0))], fteam=(0,)); b.step(N, 0); b.set_hp(1, 1); b.op('true', 1, 5); b.step(N, N)
    assert b.get('gone', 1, 0) == 1


def zhong(first, fsk=(NOP,), second=NOP, me=0, stats=ME, **kw):
    """场上是占位精灵，2 号位是梅赫维特：first=1 号技能，second=2 号技能"""
    ids = [custom_skill(6 + i, x[1], x[2], list(x[3]), prio=x[4], type=x[5], must=x[6], crit=x[7]) for i, x in enumerate((first, second))]
    return mk(me, [NOP], fsk=fsk, team=(spec(4853, skills=ids, stats=stats),), **kw)


SLOW = (1000, 300, 200, 300, 200, 50)


def test_2038_switch_in_auto_skill():
    b = mk(0, [NOP], fsk=[NOP], team=(spec(4853, stats=ME),))
    b.step(6, N)
    assert b.get('acted', 0) == 1 and sum(lyr(b)) == 1                                  # 切换回合自动用 1 号技能并得 1 句唱词
    b.step(N, 0); assert b.get('acted', 0) == 0                                         # 只有切换的那个回合自动出招


def test_2038_switch_in_is_a_real_move():
    """中切放的技能和正常出招没有区别（cv44160171、opus1150573561999523865）：造成伤害、扣 PP、按先制和速度排先后、对手看到的是“出手了”。"""
    b = zhong(hit(L1), fsk=[hit()]); pp = b.get('ppmax', 0, 1, 0); b.step(6, 0)
    assert lost(b, 1) == B100 and b.pp(0)[0] == pp - 1 and b.get('first') == 0          # 我快：先手
    b = zhong(hit(L1), fsk=[hit()], stats=SLOW); b.step(6, 0); assert lost(b, 1) == B100 and b.get('first') == 1
    b = zhong(hit(L1, prio=3), fsk=[hit()], stats=SLOW); b.step(6, 0); assert b.get('first') == 0
    b = zhong(hit(L1), fsk=[hit(prio=3)]); b.step(6, 0); assert b.get('first') == 1
    b = zhong(hit(L1), fsk=[NOP], fteam=(0,)); b.step(6, 6); assert lost(b, 1) == B100   # 双方同时换人：打在新换上来的身上
    b = zhong(S((968, 100, 0)), fsk=[hit()]); b.step(6, 0); assert lost(b, 0) == 0       # 先手控住对手，对手这回合动不了


def test_2038_switch_in_can_be_stopped():
    b = zhong(hit(L1), fsk=[S((968, 100, FEAR))], stats=SLOW); b.step(6, 0); assert b.get('acted', 0) == 0 and lost(b, 1) == 0     # 被先手控住
    b = zhong(hit(L1), fsk=[hit()], stats=SLOW); b.set_hp(0, 1, 1); b.step(6, 0); assert b.hp(0) == 0 and lost(b, 1) == 0         # 被先手打死
    b = zhong(S((33,), L1), fsk=[NOP]); b.op('turns_fx', 1, 4425, 5); b.step(6, N); assert b.get('acted', 0) == 1                # 封属：算出手了，但技能无效
    b = zhong(hit(L1), fsk=[NOP]); b.set('pp', 0, 0, 1, 0); b.step(6, N); assert b.get('acted', 0) == 0 and sum(lyr(b)) == 0       # 换上场前 1 号技能就没有 PP


def test_2038_switch_in_locked_slot():
    """苍星按技能编号锁：1 号技能已经被锁，中切放不出来；锁的是别的技能就不影响。"""
    for used in (0, 1):
        ids = [custom_skill(6 + i, '属性', 0, [e]) for i, e in enumerate((L1, L2))]
        b = mk(4853, ids, fsk=[NOP], foe=4450, fstats=ME, team=(0,)); b.step(used, 0)
        assert b.fx(1, 5501)                                                            # 对手解析了我刚用的技能
        b.step(6, N); b.step(5, N); assert b.get('acted', 0) == used, used


def test_2038_only_voluntary_switch():
    b = mk(0, [NOP], fsk=[hit()], team=(spec(4853, stats=ME),)); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)                       # 阵亡后补位
    assert b.get('acted', 0) == 0 and sum(lyr(b)) == 0
    b.step(N, 0); assert b.get('acted', 0) == 0 and sum(lyr(b)) == 0
    b = mk(0, [NOP], fsk=[NOP], team=(spec(4853, stats=ME),)); b.set('expel', 1, 0); b.step(N, N)                                # 被驱逐换上来
    assert b.get('act', 0) == 1 and b.get('acted', 0) == 0 and sum(lyr(b)) == 0


def test_2038_switch_in_lyric_after_turn():
    """唱词在当回合结束后才获得：当回合不触发它的效果；一回合只得 1 句。"""
    b = zhong(S((968, 100, BURN), L1), fsk=[NOP]); b.step(6, N); assert b.stages(0) == [0] * 6 and lyr(b) == [1, 0, 0, 0]
    b.step(1, N); assert b.stages(0) == [1] * 6                                         # 下回合起才生效


def test_2038_cut_by_round_start_count():
    b = mei(fsk=[hit()]); [b.set('w', 1, 0, -1, k) for k in (1, 2, 3, 4)]; b.step(0, 0)   # 自己先行动、把 4 句用光，之后挨打仍按回合开始的 4 句减伤
    assert '[0] 先手' in b.log
    assert b.get('atk_dealt', 1) == B100 - B100 * 60 // 100


def test_2038_appear_restore_and_leave():
    b = mk(4853, [NOP], fsk=[S((968, 20, 0)), NOP], team=(0,)); b.step(N, 0); assert b.fx(1, 4426)
    b.step(6, 1)                                            # 下场
    b.set_hp(0, 10, 0); b.set('pp', 0, 0, 0, 0); b.step(5, 1); b.step(N, 1)             # 重新登场时对手有曝
    assert b.hp(0) == b.get('hpmax', 0) and b.pp(0)[0] == b.get('ppmax', 0, -1, 0)       # 换上场前 1 号技能没有 PP，朝曦放不出
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 2                          # 当回合之后不再反弹


def test_2038_yuhui():
    b = mei(fsk=[S((968, 20, 0)), S((968, 100, 0))], team=(0,)); b.step(N, 0); b.step(6, 1)   # 下场时对手有曝
    assert b.status(0, '麻痹') == 0 and b.status(1, '麻痹') > 0


def test_2038_juansong_and_chiyao():
    b = mei(); b.step(1, N); assert lyr(b) == [0, 1, 0, 0]
    b = mei(); b.step(1, 0); assert lyr(b) == [0, 0, 0, 0]                              # 对手使用了技能
    b = mei(fsk=[hit()]); b.set('w', 2, 0, -1, 1); b.step(N, 0); assert b.get('atk_dealt', 1) == B100 - B100 * 30 // 100


def test_2038_chant():
    b = mei(team=(0,));
    for k, v in ((1, 2), (2, 1), (3, 1)): b.set('w', v, 0, -1, k)
    b.set_hp(0, 100, 1); hp = b.hp(1); b.step(N, N)
    from seer_env._lib import lib
    ty = next(i for i in range(250) if lib.seer_type_id(i) == 130)
    assert hp - b.hp(1) == int(150 * lib.seer_type_mul(ty, b.get('type', 1))) and b.hp(0, 1) == 150
    assert lyr(b) == [0, 0, 0, 0] and b.fx(1, 4426)
    for k in (1, 2, 3, 4): b.set('w', 1, 0, -1, k)
    b.step(N, N); assert sum(lyr(b)) == 1                                                # 对手已有曝：得 4 号技能唱词


def test_2038_lyric_effects():
    b = mei(); b.set('w', 2, 0, -1, 1); b.set_status(1, '烧伤', 3); b.step(1, N)
    assert b.stages(0) == [2] * 6                                                       # 莎木斯 ×2
    b = mei(); b.set('w', 1, 0, -1, 2); b.set('pp', 1, 0, -1, 0); b.set_hp(0, 500); b.step(N, N); assert b.pp(0)[0] == 2
    b = mei(fsk=[hit()]); b.set('w', 1, 0, -1, 3); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); b.step(0, 0); assert b.get('prio', 1) == -1
    b = mei(fsk=[S((33,)), S((180,))]); b.set('w', 1, 0, -1, 4); b.set_hp(0, 100); b.op('turns_fx', 0, 57, 5, 2); b.op('turns_fx', 1, 57, 5, 2); b.step(N, 1)
    assert b.hp(0) == 100 + 166
    b = mei(); b.set('w', 1, 0, -1, 1); b.set('w', 1, 0, -1, 2); b.set_hp(0, 500); b.set('pp', 1, 0, -1, 0); b.set_status(1, '烧伤', 3); b.step(N, N)
    assert b.stages(0) == [1] * 6                                                       # 共享时点：战斗阶段结束也触发 1 号唱词


def test_2382_2034_2384():
    b = mk(0, [S((2382,))], fsk=[NOP]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = mk(0, [S((2382,), must=False)], fsk=[NOP]); b.op('turns_fx', 1, 4426, 5); b.step(0, 0); assert b.get('prio', 0) == 1
    b = mk(0, [S((2034, 100, 2, 2, 50))], fsk=[S((57, 5, 2))]); b.step(N, 0); b.step(0, N); assert b.status(1, '烧伤') > 0 and not b.fx(1, 57)
    b = mk(0, [S((2034, 100, 2, 2, 50))], fsk=[NOP, hit()]); b.op('turns_fx', 1, 57, 5); b.op('count_fx', 1, 1440, 1); b.step(0, N); b.step(N, 1); assert b.get('atk_dealt', 1) == B100 - B100 // 2
    b = mk(0, [S((2034, 100, 2, 2, 50))], fsk=[NOP, hit()]); b.step(0, N); b.step(N, 1); assert b.get('atk_dealt', 1) == B100          # 没有回合类可消：什么都不给
    b = mk(0, [S((2384,))], fsk=[NOP]); b.op('turns_fx', 1, 4426, 5); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert b.status(1, '烧伤') == 0 and b.get('status', 1, -1, ASH) > 0


def test_2096_1311_2376():
    b = mk(0, [S((2096, 100, 22, 2, 2))], fsk=[hit()]); b.step(0, 0); assert b.get('status', 1, -1, ASH) > 0 and not b.fx(0, 4430)
    b = mk(0, [S((2096, 100, 22, 2, 2), prio=3)], fsk=[hit()]); b.set_status(1, '烧伤', 3); b.step(0, 0); assert b.fx(0, 4430)
    b = mk(0, [S((2096, 100, 22, 2, 2), prio=3)], fsk=[hit()]); b.op('turns_fx', 1, 48, 5); b.step(0, 0); assert b.hp(0) == 1000
    b = mk(0, [S((1311, 3, 1))], fsk=[NOP]); b.step(0, N); b.step(N, 0); assert b.stages(1) == [-1] * 6
    b = mk(0, [S((2376,))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mei([S((2376,))]); b.step(0, 0); assert b.stages(0) == [2] * 6
    b = mei([S((2376,))]); b.set('w', 1, 0, -1, 1); b.step(0, 0); assert b.stages(0)[0] == 1


def test_955_2377_999():
    b = mk(0, [S((955, 300))], fsk=[NOP]); b.set_hp(0, 100); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == 400 and b.hp(1) == 700
    b = mk(0, [hit((2377, 10))], fsk=[NOP]); b.set_stages(1, [-1, 0, 0, 0, -1, -1]); b.step(0, N); assert lost(b, 1) == base(130)
    b = mk(0, [hit((999, 1, 15))], fsk=[NOP]); b.set_stages(0, [0, 1, 0, 0, 1, 0]); b.step(0, N); assert lost(b, 1) == int(base(100) * 1.3)


def test_2378_2379():
    b = mei([S((2378,))]); [b.set('w', 1, 0, -1, k) for k in (1, 2)]; b.step(0, N); assert lyr(b)[:2] == [1, 1] and sorted(lyr(b)[2:]) == [0, 1]   # 只得未拥有的唱词
    b = mk(0, [S((2379, 15))], fsk=[hit()], team=(0,)); b.step(0, N); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    assert b.get('r_fix', 0) == 15 and b.get('r_pct', 0) == 15 and b.get('r_crit', 0) == 0          # 不含暴击抗性


def test_2383_1372():
    b = mk(0, [hit((2383, 50, 25))], fsk=[NOP]); b.op('shield', 1, 100); b.step(0, N)
    assert lost(b, 1) == B100 and b.get('shield', 1) == 100
    b.set_hp(1, 1000); b.step(0, N); assert lost(b, 1) == int(base(100) * 1.5)
    b = mk(0, [S((1372, 3, 100, 22))], fsk=[hit()]); b.step(0, 0); assert b.get('status', 1, -1, ASH) > 0
    b = mk(0, [S((1372, 3, 100, 22))], fsk=[hit()]); b.op('turns_fx', 1, 57, 5, 2); b.op('turns_fx', 1, 48, 5); b.step(0, 0); assert not b.fx(1, 57)


# ═════════ 觉醒魂印 ═════════
def aw(pid, sk=(NOP,), fsk=(NOP,), **kw):
    return mk(pid, sk, fsk=fsk, adv=1, **kw)


def layers(b, side, eid):
    return b.get('fx_a', side, 0, eid)


RG, HG, SS = 4440, 4443, 4447


def test_2121_appear_thunder():
    b = aw(4004, fsk=[NOP]); assert b.get('sm', 0) == 2121
    b.step(N, N)
    assert b.get('v', 0, -1, 0) == 1 and layers(b, 1, RG) == 1 and [b.get('w', 0, -1, k) for k in range(3)] == [1, 1, 0]   # 第 3 项本回合末已用掉


def test_2121_foe_next_uses():
    b = aw(4004, fsk=[hit(), S(type=1)]); b.set_status(1, '烧伤', 2); b.step(N, 0)
    assert b.status(1, '烧伤') == 0 and b.status(1, '麻痹') == 6 - 1               # 转化为 3 倍回合麻痹
    assert b.get('w', 0, -1, 0) == 0
    b = aw(4004, fsk=[hit(), S(type=1)]); b.step(N, 1); assert b.status(1, '麻痹') == 0 and b.get('w', 0, -1, 1) == 0     # 1 回合麻痹，回合末结束


def test_2121_foe_no_skill_priority():
    b = aw(4004, fsk=[hit(prio=3)]); b.step(N, N); assert b.fx(0, 4441)
    b.step(0, 0); assert b.get('prio', 1) == 0


def test_2121_attack_consumes_thunder():
    b = aw(4004, [hit()], fsk=[NOP]); b.step(0, N)
    assert b.status(1, '麻痹') > 0 and b.get('v', 0, -1, 0) == 0 and b.get('v', 0, -1, 1) == 1
    b = aw(4004, [hit()], fsk=[NOP]); b.op('turns_fx', 1, 48, 3); b.step(0, N)
    assert b.status(1, '麻痹') == 0 and layers(b, 1, RG) == 2                      # 未触发 +1 层荣光之裁


def test_2121_six_layers_kept():
    b = aw(4004, [hit()], fsk=[NOP], team=(0,)); b.set('v', 5, 0, -1, 2); b.step(N, N)
    b.set('v', 6, 0, -1, 0); b.set('v', 6, 0, -1, 2); b.step(0, N); assert b.get('v', 0, -1, 0) == 6      # 6 层不再减少
    b.step(6, N); b.step(5, N); assert b.get('v', 0, -1, 0) == 6                     # 下场保留


def test_2121_rongguang_breaks_immunity():
    b = aw(4004, [hit()], fsk=[S((570, 5))]); b.step(N, 0); assert layers(b, 1, RG) == 1; b.step(0, N)
    assert b.hp(1) < 1000 and not b.fx(1, RG)                                      # 消耗 1 层令免疫失效


def test_2121_battle_end():
    b = aw(4004, [hit()], fsk=[NOP]); b.step(N, N); assert b.fx(0, 4442); b.set_hp(1, 1000); b.step(0, N); assert b.get('atk_dealt', 0) == int(base(100) * 1.5)
    b = aw(4004, [NOP], fsk=[S((57, 5, 2))]); b.set_hp(0, 400); b.set_status(0, '烧伤', 3); b.step(N, 0)
    assert b.status(1, '麻痹') > 0 and b.status(0, '烧伤') > 0                       # 未免疫、未受麻痹：不解控
    b = aw(4004, [NOP], fsk=[S((57, 5, 2))]); b.op('turns_fx', 1, 48, 9); b.set_status(0, '烧伤', 3); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 400); b.step(N, 0)
    assert b.status(0, '烧伤') == 0 and not b.fx(1, 57) and b.stages(1)[0] == 0      # 对手免疫过麻痹 → 回合结束后解控+双消除


def test_2005_type_compare():
    b = aw(3524, [S(), hit()], fsk=[NOP]); assert b.get('sm', 0) == 2005
    b.step(0, 0); assert b.get('v', 0, -1, 0) == 1 and not b.fx(1, HG)              # 无上次技能：对手行动后得逆命之威
    b.set('pp', 1, 0, -1, 1); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.pp(0)[1] == 2 and layers(b, 1, HG) == 1       # 同类型
    b.set_hp(0, 500); b.set_hp(1, 1000); b.step(1, 0)
    assert b.hp(0) == 833 and lost(b, 1) == base(100) + 333 and layers(b, 1, HG) == 2   # 类型不同


def test_2005_clears_before_hit_check():

    b = aw(3524, [hit()], fsk=[S((426, 3, 100)), NOP], team=(0, 0, 0)); b.step(N, N); b.set('v', 3, 0, -1, 0); b.step(N, 0); assert b.fx(1, 426)
    b.step(0, 1); assert not b.fx(1, 426)


def test_2005_weili_and_huanggu():
    b = aw(3524, [hit()], fsk=[hit()], fteam=(0,)); b.step(N, N); b.set('shield', 0, 0); b.set('v', 3, 0, -1, 0); b.set_stages(0, [-1, -1, 0, 0, 0, 0]); b.step(0, 0)
    assert b.get('atk_dealt', 0) == int(42 * 100 * (300 * 5 // 2) / 200 / 50 + 2)    # 攻击下降 1 级视为提升 3 级
    assert b.get('atk_dealt', 1) == int(42 * 100 * 300 / 500 / 50 + 2)               # 防御同理
    b = aw(3524, [hit()], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(0, N); assert layers(b, 1, HG) == 1
    b.set_hp(1, 1000); b.step(N, 6); assert lost(b, 1) == 90                         # 下只出战受 max(90, 9%)


def test_2005_appear_alive():
    b = aw(3524, [hit()], fsk=[S((57, 5, 2)), hit(crit=16), NOP], team=(0, 0))
    b.step(N, 0); assert b.get('shield', 0) == 300 and [b.get('w', 0, -1, k) for k in (2, 3, 6)] == [1, 1, 1]
    b.set_hp(1, 1000); b.step(0, N); assert not b.fx(1, 57) and b.get('atk_dealt', 0) == B100 * 2      # 消回合且必定致命
    b.op('turns_fx', 0, 57, 5, 2); b.step(N, 1); assert b.hp(0) == 1000 and not b.fx(0, 57)           # 抵挡致命并消除自身回合类
    b.set_status(0, '冰封', 3); b.op('inflict', 0, ASH, 2); assert b.get('status', 0, -1, ASH) == 0 and b.get('w', 0, -1, 6) == 0


def test_2005_appear_dead():
    b = aw(3524, [hit()], fsk=[hit()], team=(0, 0, 0))
    for i in (1, 2, 3): b.set_hp(0, 0, i); b.set('dead', 1, 0, i)
    b.step(N, N)
    assert [b.get('w', 0, -1, k) for k in (1, 4, 5)] == [30, 1, 1]
    b.set('w', 0, 0, -1, 3); b.set_hp(0, 1000); b.set('shield', 0, 0); b.step(N, 0); assert b.get('atk_dealt', 1) == B100 - B100 // 2
    b.set_hp(1, 1000); b.step(0, N); assert b.get('atk_dealt', 0) == int(base(100) * 1.3)
    b.step(0, N); assert layers(b, 1, HG) == 2                                       # 阵亡 3：层数 +1


def test_1825_round_start():
    b = aw(3613, [NOP], fsk=[hit(power=900), S((29, 1))]); assert b.get('sm', 0) == 1825
    b.step(N, N); assert b.get('v', 0, -1, 0) == 1                                    # 对手未选技能 → 灵茉之芯
    b.step(N, 1); b.op('inflict', 0, FEAR, 2); b.op('drop', 0, 0, 1); assert b.status(0, '害怕') == 0 and b.stages(0)[0] == 0
    b.op('fix', 1, 100); assert b.hp(1) == 1000 - 110                                  # 灵茉之芯 +10%
    for seed in range(20):
        b = aw(3613, [NOP], fsk=[hit(power=900), hit(power=901)], det=False, seed=seed); b.step(N, 0)
        if b.pp(1)[0] > 0: break
    assert 0 in b.pp(1)[:2] and b.hp(0) >= 1000 - 333                                  # 上限 1/3


def test_1825_bless():
    b = aw(3613, [NOP], fsk=[S((29, 50))], team=(0,)); b.set('v', 1, 0, -1, 0); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    assert b.get('shield', 0) == 500 and b.get('cover', 0) == 500 and b.get('hpmax', 0) == 1500 and b.hp(0) == 1000 and b.fx_turns(0, 4446) == 2
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0
    b.step(N, N); b.step(N, N); assert b.get('hpmax', 0) == 1000 and not b.fx(0, 4446)


def test_1825_bless_kept_after_leaving():
    b = aw(3613, [NOP], fsk=[S((29, 50)), NOP], team=(0, 0)); b.set('v', 3, 0, -1, 0); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    assert b.fx_turns(0, 4446) == 4 and b.get('hpmax', 0) == 1500
    b.step(7, 1); b.step(6, 1); assert b.get('hpmax', 0) == 1500 and b.fx(0, 4446)


def test_1971_ignore_up_when_defending():
    for soul, mul in ((0, 1), (1, 2)):
        b = aw(3886, [NOP], fsk=[hit()]); b.set('v', soul, 0, -1, 0); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(N, 0)
        d = int(42 * 100 * (300 * mul) / 200 / 50 + 2)
        assert b.get('atk_dealt', 1) == d - d * 60 // 100                              # 无魄时受击也无视对手强化


def test_1971_resident():
    b = aw(3886, [NOP], fsk=[hit()]); assert b.get('sm', 0) == 1971
    b.op('true', 0, 10); assert b.get('v', 0, -1, 0) == 1
    b = aw(3886, [NOP], fsk=[hit()]); b.step(N, 0); d = B100 - B100 * 60 // 100; r = B100 - d
    assert b.hp(0) == 1000 - d - r and b.hp(1) == 1000 - r                             # 减免低于 200：双方受等量真实伤害
    b = aw(3886, [NOP], fsk=[hit(power=900)]); b.set('v', 1, 0, -1, 0); b.step(N, 0); assert b.status(1, '冻伤') > 0
    b = aw(3886, [NOP], fsk=[hit(power=900)]); b.step(N, 0); assert b.status(1, '冻伤') == 0


def test_1971_freeze_and_sushuang():
    b = aw(3886, [hit()], fsk=[NOP]); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N)
    assert b.get('atk_dealt', 0) == B100 and b.status(1, '冰封') > 0 and layers(b, 1, SS) == 200      # 回合开始无魄
    b = aw(3886, [hit()], fsk=[NOP]); b.set('v', 1, 0, -1, 0); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N)
    assert b.status(1, '冰封') > 0 and not b.fx(1, SS)
    b = aw(3886, [hit()], fsk=[NOP]); b.set('v', 1, 0, -1, 0); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.op('turns_fx', 1, 48, 3); b.step(0, N)
    assert layers(b, 1, SS) == 200


def test_1971_sushuang_cap_and_leave():
    b = aw(3886, [hit()], fsk=[hit(power=900), NOP], fteam=(0,)); b.set_stages(1, [0, 3, 0, 0, 0, 0]); b.step(0, N)
    b.set_status(1, '冰封', 0); b.set('v', 2, 0, -1, 0); b.step(N, 0)
    assert 0 < b.get('atk_dealt', 1) <= 200
    assert layers(b, 1, SS) == 200 - (200 - 100)                                       # 2 道魄：减少量少 100
    b.step(N, 6); assert not b.fx(1, SS)


def test_1971_ignore_priority():
    b = aw(3886, [NOP], fsk=[S(prio=2)]); b.set('v', 1, 0, -1, 0); b.set_status(0, '烧伤', 3); b.step(0, 0)
    assert b.get('prio', 1) == 0 and b.get('first') == 0                               # 自身异常：效果 3 倍
    b = aw(3886, [NOP], fsk=[S(prio=2)]); b.set('v', 1, 0, -1, 0); b.set_status(1, '烧伤', 3); b.step(0, 0); assert b.get('prio', 1) == 2

def test_1246_banish_blocks_active_switch_only():
    for sd in range(12):
        b = Battle([3986, 0, 0], [0] * 6, seed=sd); b.step(N, N); lg = [a - 5 for a in b.legal(1) if 5 <= a <= 10]; assert 2 <= len(lg) < 5       # 5 只场下放逐 1～3 只
        b.set_hp(1, 1); b.step(0, N)
        if b.hp(1) == 0: assert len([a for a in b.legal(1) if 5 <= a <= 10]) == 5                                                              # 死亡换人不受限
def test_1246_bench_low_hp_protected():
    b = Battle([3986, 0, 0], [0, 0]); b.set_hp(0, 100, 1); b.op('bench_hurt', 0, 1, 50); assert b.hp(0, 1) == 100; b.op('bench_hurt', 0, 2, 50); assert b.hp(0, 2) == b.get('hpmax', 0, 2) - 50
def test_bao_mutes_defeated():
    for bao in (0, 1):                                              # 909：被击败时己方下只精灵出战获得 500 护盾；有曝则不触发并消逝
        b = mk(0, [S((28, 1))], fsk=[NOP]); b = Battle([spec(0), 0], [3613, 0]);
        if bao: b.op('turns_fx', 1, 4426, 9)
        b.set_hp(1, 1); b.step(3, N); assert b.hp(1) == 0 and b.get('dead', 1, 0) == 1 and b.get('gone', 1, 0) == bao; b.step(N, 6); assert b.get('shield', 1) == (0 if bao else 500), bao
