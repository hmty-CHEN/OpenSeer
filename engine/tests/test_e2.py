"""第 6 批 B 组精灵的效果和魂印。期望值取自官方描述（soulmarks / skill_effects）、术语表和机制解析。"""
from seer_env import *
from seer_env.data import ST
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE
from test_check_a import own, bound, PID, ADV

SLOW = (1000, 300, 200, 300, 200, 50); BIG = (9000, 300, 200, 300, 200, 100); BIGF = (9000, 300, 200, 300, 200, 300)
FAST = (1000, 300, 200, 300, 200, 300)
def near(a, b, d=2): assert abs(a - b) <= d, (a, b)
def st(name, turns=2, pct=100): return S((936, pct, ST[name], turns))


# ═════════ 3797 混沌魔眼耶里梅斯（魂印 1936） ═════════
def test_1181_fear_or_drop():
    b = mk(0, [S((1181, 3, 70, ST['害怕'], 1)), NOP], fsk=[NOP]); b.step(0, N)          # 70% 在确定模式下不触发 → 全属性 -1
    assert b.stages(1) == [-1] * 6 and b.status(1, '害怕') == 0; b.step(1, N); b.step(1, N); assert b.stages(1) == [-3] * 6; b.step(1, N); assert b.stages(1) == [-3] * 6     # 3 回合
    b = mk(0, [S((1181, 3, 100, ST['害怕'], 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, '害怕') and b.stages(1) == [0] * 6

def test_505_crit_heal():
    b = mk(0, [hit((505, 50), crit=16), hit((505, 50))], fstats=BIG); b.set_hp(0, 100); b.step(1, N); assert b.hp(0) == 100     # 没有致命一击
    b.step(0, N); d = 9000 - b.hp(1) - base(100); assert b.hp(0) == 100 + d // 2 and d > 0

def test_1936_drain_on_hit():
    b = own(1936, fsk=[hit(), S((1680, 100))], stats=(3000, 300, 200, 300, 200, 50), fstats=BIGF); b.set_hp(0, 2000); b.step(N, 0); h = 2000 - base(100) + 300
    assert b.hp(0) == h and b.hp(1) == 9000 - 300
    b.step(N, 1); assert b.hp(1) == 8700 and b.hp(0) == h - 100                  # 固定伤害不算技能伤害

def test_1936_curse_when_not_hit():
    b = own(1936, fsk=[NOP], stats=SLOW, det=False, seed=3); got = 0
    for seed in range(30):
        b = own(1936, fsk=[NOP], stats=SLOW, det=False, seed=seed); b.step(N, 0); got += b.status(1, '诅咒') > 0
    assert 5 < got < 25
    for seed in range(12):
        b = own(1936, fsk=[hit()], stats=(3000, 300, 200, 300, 200, 50), det=False, seed=seed); b.step(N, 0); assert not b.status(1, '诅咒')

def test_1936_first_dodge_and_drain_third():
    b = own(1936, [NOP], fsk=[hit(must=False), NOP], stats=FAST, fstats=(900, 300, 200, 300, 200, 100)); b.step(0, 0)
    assert b.hp(0) == 1000 and b.hp(1) == 900                                          # 闪避；对手攻击过（被闪避）不吸取
    b.step(0, 1); assert b.hp(1) == 600                                                # 对手没有攻击：吸取最大体力 1/3
    b = own(1936, [NOP], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.get('atk_dealt', 1) > 0      # 必中无法闪避

def test_1936_second_prio_and_crit():
    b = own(1936, [hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100) and b.get('prio', 0) == 0      # 自身先手：不暴击、不加先制
    b = own(1936, [hit(), NOP], fsk=[NOP, hit(must=False), S(prio=3)], stats=SLOW, fstats=BIG); b.step(1, 1); assert b.get('atk_dealt', 1) > 0 and b.get('prio', 0) == 0      # 后出手：不闪避
    b.step(0, 0); assert b.get('prio', 0) == 1 and b.get('atk_dealt', 0) == base(100)      # 上回合后手 → 本回合先制 +1（因此先手，不暴击）
    b.step(0, 2); assert b.get('prio', 0) == 0 and b.get('atk_dealt', 0) == 2 * base(100)     # 本回合对手先出手 → 致命一击


# ═════════ 4450 逐界苍星（魂印 1664） ═════════
QI, PARSED, NODIS = 5500, 5501, 5502
def qi(b, side=0): return b.get('fx_a', side, -1, QI) if b.fx(side, QI) else 0

def test_1664_parse_first_skill_and_lock():
    b = own(1664, [NOP], fsk=[NOP, hit()], stats=FAST, team=(0,)); b.step(0, 0); assert qi(b) == 1 and b.fx(0, PARSED)
    assert 0 not in b.legal(1) and 1 in b.legal(1)                                   # 被解析的技能无法选择
    b.step(0, 1); assert qi(b) == 1                                                  # 只在本次登场的首次
    b.step(6, N); assert 0 in b.legal(1) and b.get('act', 0) == 1                  # 下场解放
    b.step(5, N); assert qi(b) == 1; b.step(0, 1); assert qi(b) == 2                 # 再次登场、下场保留

def test_1664_immune_and_last_layer():
    up = S((585, 1, 1, 1, 1, 1, 1))
    b = own(1664, [NOP], fsk=[up, st('害怕'), S((57, 5, 2))], stats=FAST); b.step(0, 0); assert qi(b) == 1; b.step(0, 2); assert b.fx(1, 57)
    b.step(0, 1); assert b.status(0, '害怕') == 0 and qi(b) == 0 and b.stages(1) == [0] * 6 and not b.fx(1, 57)      # 免疫并移除，最后 1 层：消除回合类与提升

def test_1664_attr_leave_pp_and_attack_leave_heal():
    b = own(1664, [NOP, S(prio=1)], fsk=[NOP], stats=FAST, team=(0,)); b.step(0, 0); b.step(1, N); b.set('pp', 2, 0, -1, 1); b.step(6, N)
    assert b.get('pp', 0, 0, 1) == 3                                                 # 解析了属性技能：切下场恢复所有技能 1 点 PP
    b = own(1664, [NOP], fsk=[hit()], stats=FAST, team=(0,)); b.step(0, 0); b.set_hp(0, 300); b.step(6, N); assert b.hp(0, 0) == 300 + 333

def test_1664_death_leave():
    b = own(1664, [NOP], fsk=[hit(), S((456, 9000))], team=(0,), stats=FAST); b.step(0, 0); b.set_hp(0, 100, 1); b.step(0, 1); b.step(6, N)
    assert b.hp(0) == 1000                                                           # 攻击技能：下只体力回满
    b = own(1664, [NOP], fsk=[NOP, S((456, 9000))], team=(0,), stats=FAST); b.step(0, 0); b.set('pp', 0, 0, 1, 0); b.step(0, 1); b.step(6, N)
    assert b.pp(0)[0] == b.get('ppmax', 0, -1, 0)                                    # 属性技能：下只 PP 回满

def layers(n, **kw):
    b = own(1664, **kw); b.op('count_fx', 0, QI, 1, n); return b

def test_1664_stab_no_pp_prio_cap():
    b = layers(1, sk=[hit()], fsk=[NOP], fstats=BIG); b.step(0, N); near(b.get('atk_dealt', 0), base(100) * 3 // 2)
    b = own(1664, [hit()], fsk=[NOP], fstats=BIG); b.step(0, N); near(b.get('atk_dealt', 0), base(100)); assert b.pp(0)[0] == b.get('ppmax', 0, -1, 0) - 1
    b = layers(2, sk=[hit()], fsk=[NOP], fstats=BIG); b.op('shield', 1, 500); b.step(0, N); assert b.get('atk_dealt', 0) > 0 and b.get('shield', 1) == 500 and b.pp(0)[0] == b.get('ppmax', 0, -1, 0)
    b = layers(3, sk=[hit(), NOP], fsk=[S(prio=6)], fstats=BIG); b.set('pp', 1, 0, -1, 0); b.set('pp', 1, 0, -1, 1); b.step(0, 0)
    assert b.get('prio', 1) == 3 and b.pp(0)[0] == 2 and b.pp(0)[1] == 2

def test_1664_speed_up_ignored_and_starlight():
    b = own(1664, [NOP], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 150), fstats=FOE); b.set_stages(1, [0, 0, 0, 0, 2, 0]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = layers(1, sk=[NOP], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 150), fstats=FOE); b.set_stages(1, [0, 0, 0, 0, 2, 0]); b.step(0, 0); assert b.get('prio', 0) == 1
    b = own(1664, [NOP], fsk=[NOP, S(prio=1)], stats=FAST); b.step(0, 0); assert b.stages(0) == [0] * 6          # 体力相等不加属性
    b.set_hp(1, 500); b.step(0, 1); assert b.stages(0) == [1] * 6 and b.get('prio', 0) == 1

def test_4450_skills():
    b = mk(0, [S((1888, 1)), S((1887,), prio=0)], fsk=[NOP]); b.step(1, 0); assert b.get('prio', 0) == 0; b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 1
    for _ in range(4): b.step(0, N)
    assert qi(b) == 3
    b = mk(0, [S((1889, 100, 7, 200))], fsk=[NOP]); b.step(0, N); assert b.status(1, '疲惫') and b.hp(1) == 1000
    b = mk(0, [S((1889, 100, 7, 200))], fsk=[NOP]); b.op('turns_fx', 1, 48, 3); b.step(0, N); assert b.hp(1) == 800        # 免疫异常：未触发 → 200 真实
    b = mk(0, [S((1889, 100, 7, 200))], fsk=[NOP]); b.op('count_fx', 0, 4011, 1); b.step(0, N); assert b.status(1, '疲惫') and b.hp(1) == 600      # 技能无效

def test_4450_1884_1890():
    b = mk(0, [S((1884, 4, 2)), NOP], fsk=[hit(), NOP]); b.step(0, 1); p = b.pp(1); b.step(1, 0); assert b.pp(1)[0] == p[0] - 3 and b.pp(1)[1] == p[1] - 2
    b = mk(0, [S((1890, 4, 1, 100)), NOP], fsk=[hit(), NOP]); b.step(0, 0); assert not b.fx(0, 4526); b.step(1, 1); assert b.fx(0, 4526); h = b.hp(0); b.op('fix', 0, 200); assert b.hp(0) == h; h = b.hp(0); b.op('fix', 0, 200); assert b.hp(0) == h - 200

def test_4450_1891_1893_1896():
    b = mk(0, [S((1891, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = own(1664, [S((1891, 1))], fsk=[NOP, S(prio=1)], stats=FAST); b.step(0, 0); assert b.stages(0) == [1] * 6; b.step(0, 1); assert b.stages(0) == [3] * 6      # 解析到技能后翻倍
    for n, k in ((0, 1), (1, 1.25), (2, 1.5), (3, 2)):
        b = mk(0, [hit((1893,))], fsk=[NOP], fstats=BIG)
        if n: b.op('count_fx', 0, QI, 1, n)
        b.step(0, N); near(b.get('atk_dealt', 0), int(base(100) * k))
    b = own(1664, [S((1896,)), NOP], fsk=[NOP, S(prio=1), S(prio=2)], stats=FAST); b.step(1, 0); assert b.pp(1)[0] > 0; b.step(0, 1); assert b.pp(1)[0] == 0      # 已解析技能：清 PP
    b = mk(0, [S((1896,))], fsk=[NOP]); b.step(0, 0); assert b.fx(0, PARSED)

def test_4450_1811():
    b = mk(0, [hit((1811, 3), power=2000), NOP], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.fx(0, NODIS)
    b.step(N, 6); cut = b.op('turns_fx', 0, 57, 3, 2)
    b = mk(0, [hit((1811, 3), power=10)], fsk=[NOP], fteam=(0,)); b.step(0, N); assert not b.fx(0, NODIS)


# ═════════ 4915 西曼德妮（魂印 2108） ═════════
STAG = '凝滞'
def test_2108_rebirth_once():
    b = own(2108, [NOP], fsk=[hit(power=2000), S((585, 1, 1, 1, 1, 1, 1)), S((57, 5, 2)), NOP], stats=FAST); b.step(0, 1); b.step(0, 2); assert b.fx(1, 57)
    b.step(0, 0); assert b.hp(0) == 1000 and b.stages(1) == [0] * 6 and not b.fx(1, 57)        # 重生并消强、消回合
    b.step(0, 0); assert b.hp(0) == 0                                                            # 只有一次
    b = own(2108, [NOP], fsk=[S((456, 9000))], stats=FAST); b.step(0, 0); assert b.hp(0) == 0     # 秒杀不算致死伤害

def test_2108_record_and_attach():
    b = own(2108, [hit(), NOP], fsk=[NOP, st('焚烬'), st('害怕')], stats=SLOW); b.step(1, 2); assert b.status(0, '害怕') == 0      # 首回合记录到自身异常与对手属性类型，回合结束解除
    b = own(2108, [NOP, S((1,))], fsk=[st('害怕', 3)], stats=SLOW); b.step(0, 0); assert b.status(0, '害怕') == 0 and b.get('v', 0, -1, 0) == ST['害怕'] + 1 and b.get('v', 0, -1, 1) == 3
    b.set_status(0, '中毒', 5); b.step(0, 0); assert b.status(0, '中毒') and b.status(1, '害怕')     # 第 2 回合不再解除；类型相同的命中附加记录的异常

def test_2108_hit_attach_or_stagnate():
    b = own(2108, [NOP], fsk=[NOP], stats=FAST); b.step(N, 0); b.step(0, 0); assert not b.status(0, STAG) and not b.status(1, STAG)     # 没有异常记录：不凝滞（实战 ，）
    b = own(2108, [NOP], fsk=[NOP], stats=FAST); b.step(N, 0); b.set('v', ST['中毒'] + 1, 0, -1, 0); b.set('v', 3, 0, -1, 1); b.step(0, 0); assert b.status(1, '中毒') and not b.status(0, STAG)
    b = own(2108, [hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.step(N, 0); b.set('v', ST['中毒'] + 1, 0, -1, 0); b.set('v', 3, 0, -1, 1); b.step(0, 0); assert not b.status(1, '中毒') and b.status(0, STAG)     # 类型不同
    assert b.get('v', 0, -1, 1) == 1                                                              # 事象观测：使用后记录刷新为自身类型

def test_2108_observe_foe_status():
    b = own(2108, [S((1605, 100, ST['中毒'])), NOP], fsk=[NOP], stats=FAST); b.step(N, 0); b.step(0, 0); assert b.get('v', 0, -1, 0) == ST['中毒'] + 1

def test_2108_battle_end():
    b = own(2108, [NOP], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 300)); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 433 and b.stages(0) == [0] * 6
    b.step(0, 0); assert b.get('prio', 0) == 1
    b = own(2108, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_status(1, '中毒', 6); b.step(0, 0); assert b.stages(0)[2] == 1 and b.stages(0)[4] == 1 and b.get('prio', 0) == 0
    h = b.hp(1); b.step(0, 0); assert h - b.hp(1) >= 300 * 3 // 2 * 60 // 100

def test_1510_switch_trap():
    b = mk(0, [S((1510, 3, 100, 1)), NOP], fsk=[NOP], fteam=(0,)); b.step(0, 0); b.step(1, 6); assert sum(b.status(1, n) > 0 for n in ST) == 1
    b = mk(0, [S((1510, 3, 100, 1)), NOP], fsk=[NOP], fteam=(0,)); b.step(0, 0); b.step(1, 0); assert sum(b.status(1, n) > 0 for n in ST) == 0

def test_1956_prio():
    b = mk(0, [S((1956,))], fsk=[NOP]); b.step(0, 0); assert b.get('prio', 0) == 1; b.set_status(1, '中毒', 3); b.step(0, 0); assert b.get('prio', 0) == 0


# ═════════ 4496 箫澈（魂印 1711） ═════════
THUNDER, DRAGON, SHUT = 5506, 5507, 4306
HUGE = (3000, 300, 200, 300, 200, 50); HUGEF = (9000, 300, 200, 300, 200, 100)
def test_1711_thunder_and_dragon():
    b = own(1711, fsk=[hit(power=300), NOP], stats=HUGE, fstats=HUGEF); b.step(N, 0); assert b.hp(1) == 9000 - 3000 and b.fx(0, THUNDER)
    h = b.hp(0); b.op('pct', 0, 400); assert b.hp(0) == h; b.op('pct', 0, 100); assert b.hp(0) == h - 100        # 免 1 次
    b.set_hp(0, 2000); b.op('fix', 0, 400); assert b.hp(0) == 2600 and b.fx(0, DRAGON)                          # 固伤≥300：回 1/3
    h = b.hp(0); b.step(N, 0); assert b.hp(0) == h and b.get('atk_dealt', 1) == 0                              # 免下 1 次攻击
    b = own(1711, fsk=[hit(power=100)], stats=HUGE, fstats=HUGEF); b.step(N, 0); b.op('fix', 0, 299); assert not b.fx(0, THUNDER) and not b.fx(0, DRAGON)
    b = own(1711, fsk=[hit(power=3000)], stats=HUGE, fstats=HUGEF); b.step(N, 0); assert b.hp(1) == 9000 and not b.fx(0, THUNDER)      # 0 体力不触发

def test_1711_battle_end():
    up = S((585, 1, 1, 1, 1, 1, 1)); b = own(1711, fsk=[up, S((57, 5, 2)), hit()], stats=HUGE, fstats=HUGEF); b.step(N, 0); assert b.stages(1) == [0] * 6 and (b.status(1, '麻痹') or b.status(1, '害怕'))
    b = own(1711, fsk=[NOP], stats=HUGE, fstats=HUGEF); b.step(N, 0); assert not b.status(1, '麻痹') and not b.status(1, '害怕')
    b = own(1711, fsk=[S((57, 5, 2)), hit()], stats=HUGE, fstats=HUGEF); b.set_stages(1, [1] * 6); b.step(N, 1); assert b.stages(1) == [1] * 6      # 受过伤害

def test_4496_skills():
    b = mk(0, [S((1768, 1, 300)), NOP], fsk=[hit(power=300), NOP], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); assert b.hp(0) == 3000 and b.get('shield', 0) == 300
    b.step(1, 0); assert b.hp(0) == 3000 - (base(300) - 300)
    b = mk(0, [S((1961, 1, 300)), NOP], fsk=[NOP], stats=(3000, 300, 200, 300, 200, 300)); b.step(0, 0); b.op('fix', 0, 500); assert b.hp(0) == 3000 and b.get('cover', 0) == 300; b.op('fix', 0, 100); assert b.get('cover', 0) == 200
    b = mk(0, [S((1835, 1))], fsk=[NOP]); b.step(0, 0); assert b.stages(1) == [1] * 6
    b = mk(0, [S((1923, 1)), NOP], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000; b.step(1, 0); assert b.hp(0) < 1000
    b = mk(0, [S((847, 300))], fsk=[NOP]); b.step(0, 0); assert b.get('shield', 0) == 300
    b = mk(0, [hit((1782,), (1870,))], fsk=[NOP], fstats=BIG); b.step(0, 0); assert b.get('prio', 0) == 0 and b.get('atk_dealt', 0) == base(100)
    b.op('shield', 0, 100); b.op('cover', 0, 100); b.step(0, 0); assert b.get('prio', 0) == 2 and b.get('atk_dealt', 0) == 2 * base(100)


# ═════════ 3430 星域之魂（魂印 744） ═════════
PRIO_NEXT = 5510
def test_744_immune_next_turn():
    b = own(744, [hit(), NOP], fsk=[hit(), S((1,), cat='特殊', power=100), NOP], stats=FAST, fstats=BIG)
    b.step(0, 2); h = b.hp(0); b.step(0, 0); assert b.hp(0) == h          # 上回合用了攻击技能：本回合免疫物理攻击
    b.step(1, 1); assert b.hp(0) < h                                        # 特殊不免
    h = b.hp(0); b.step(1, 1); assert b.hp(0) == h                          # 上回合属性技能：免疫特殊攻击
    b.step(1, 0); assert b.hp(0) < h
    h = b.hp(0); b.step(N, 0); b.step(N, 0); assert b.hp(0) < h             # 不出手则没有

def test_744_cut():
    for hp, foe, pct in ((900, 500, 30), (400, 1000, 80)):
        b = own(744, [NOP], fsk=[hit()], stats=(1000, 300, 200, 300, 200, 50)); b.set_hp(0, hp); b.set_hp(1, foe); b.set_status(0, '中毒', 5); b.step(N, 0); near(b.get('atk_dealt', 1), base(100) * (100 - pct) // 100, 2)
    b = own(744, [NOP], fsk=[hit()], stats=(1000, 300, 200, 300, 200, 50)); b.step(N, 0); near(b.get('atk_dealt', 1), base(100), 2)      # 没有异常不减伤

def test_744_kill():
    b = own(744, [NOP], fsk=[NOP, S((57, 5, 2))], stats=FAST, fteam=(0,)); b.set_hp(0, 299); b.set_status(0, '中毒', 5); b.step(0, 1)
    assert b.get('dead', 1, 0) == 1 and b.pp(0) == [0] * 5
    b = own(744, [NOP], fsk=[NOP], stats=FAST); b.set_hp(0, 500); b.set_status(0, '中毒', 5); b.step(0, 0); assert b.hp(1) == 1000 and b.pp(0)[0] > 0       # 体力不低于 30%
    b = own(744, [NOP], fsk=[NOP], stats=FAST); b.set_hp(0, 200); b.step(0, 0); assert b.hp(1) == 1000                     # 没有异常

def test_3430_skills():
    b = mk(0, [S((1230, 1, 2)), NOP], fsk=[NOP]); b.set_hp(0, 500); b.step(0, 0); assert b.get('prio', 0) == 0; b.step(1, 0); assert b.get('prio', 0) == 2; b.step(1, 0); assert b.get('prio', 0) == 0
    b = mk(0, [S((1230, 1, 2))], fsk=[NOP]); b.step(0, 0); assert not b.fx(0, PRIO_NEXT)
    b = mk(0, [hit((853, 20, 10, 40))], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 300), fstats=BIG)
    for k in (20, 30, 40, 40):
        h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == base(100) + (1000 + 300) * k // 100


# ═════════ 3592 幽冥帝尊·修罗（魂印 2169） ═════════
CORPSE = 5511
def corpses(b, side=0): return b.get('fx_a', side, -1, CORPSE)
def test_2169_prio_and_up_down():
    for hp, prio, up in ((1000, 3, 30), (800, 2, 30), (600, 1, 60), (390, 0, 60), (200, 0, 90)):
        b = own(2169, [hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, hp); b.step(0, 0); assert b.get('prio', 0) == prio; near(b.get('atk_dealt', 0), base(100) * (100 + up) // 100)
    b = own(2169, [NOP], fsk=[hit()], stats=FAST); b.step(0, 0); near(b.get('atk_dealt', 1), base(100) * 70 // 100)

def test_2169_corpse_use_and_para():
    b = own(2169, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, 500); assert corpses(b) == 6; b.step(0, 0)
    assert b.hp(1) == 9000 - 1500 and corpses(b) == 5 and b.hp(0) == 1000 and not b.status(1, '麻痹')
    for _ in range(5): b.set_hp(1, 9000); b.step(0, 0)
    b.set_hp(1, 9000); assert corpses(b) == 0; h = b.hp(1); b.step(0, 0); assert b.hp(1) == h and b.status(1, '麻痹')

def test_2169_corpse_on_pp_zero_and_carry():
    b = own(2169, [NOP], fsk=[NOP, S(prio=1)], stats=FAST, fstats=BIG, fteam=(0,)); b.op('pp_zero', 1, 0); assert corpses(b) == 5 and b.hp(1) == 9000 - 1500      # 对手 PP 被清除：吸取 1/6、耗 1 具
    b.step(0, 6)                                                                            # 对手换人：下只出战时吸取之前累计的量（百分比伤害）
    assert b.hp(1) < 541
    b = own(2169, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.op('pp_zero', 0, 4); assert corpses(b) == 6                                    # 自己的 PP 被清除不触发


def test_1024_block_or_reflect():
    b = mk(0, [S((1024, 3, 70, 100)), NOP], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000 - base(100) and b.hp(1) == 1000 - base(100)       # 确定模式 70% 不触发 → 回合结束弹回 100%
    b.step(1, 0); assert b.hp(1) == 1000 - 2 * base(100)
    b = mk(0, [S((1024, 3, 100, 100))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000 and b.hp(1) == 1000

def test_468():
    b = mk(0, [hit((468,))], fsk=[NOP], stats=FAST, fstats=BIG); b.set_stages(0, [-1] * 6); b.step(0, 0); assert b.stages(0) == [0] * 6; near(b.get('atk_dealt', 0), base(200))
    b.step(0, 0); near(b.get('atk_dealt', 0), base(100))


# ═════════ 4875 永烬劫炎·上古炎兽（魂印 2062） ═════════
FLAME, CONV = 5513, 5514
IMMD = S((47, 5))
def test_2062_battle_end_heal_or_flame():
    b = own(2062, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 433 and b.hp(1) == 9000 - 333 and not b.fx(0, FLAME) and b.get('shield', 0) == 0
    b = own(2062, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_status(1, '烧伤', 5); b.step(0, 0); assert b.fx(0, FLAME) and b.fx_turns(0, FLAME) == 2
    b.step(0, 0); assert b.fx_turns(0, FLAME) >= 1 and b.get('prio', 0) == 2

def test_2062_shield_when_pink_blocked():
    b = own(2062, [NOP], fsk=[S((1121, 1, 100))], stats=FAST); b.step(0, 0); assert b.get('shield', 0) == 333 and b.hp(1) == 1000

def test_2062_foe_attack_burn():
    b = own(2062, [NOP], fsk=[hit(power=100), S((57, 5, 2))], stats=FAST); b.step(0, 0); assert b.status(1, '烧伤') and b.get('atk_dealt', 1) < base(100)
    b = own(2062, [NOP], fsk=[S((47, 1)), hit(), S((48, 9))], stats=FAST); b.step(0, 2); b.step(0, 1)          # 对手免控：烧伤未触发 → 消回合，自身获得异常转化
    assert not b.status(1, '烧伤') and b.fx(0, CONV)
    b.op('inflict', 0, ST['害怕'], 3); assert b.status(0, '烧伤') == 2 and not b.status(0, '害怕') and not b.fx(0, CONV)

def test_2062_seen_as_burn():
    b = own(2062, [NOP], fsk=[IMMD, hit()], stats=SLOW, fstats=BIG); b.step(0, 0); b.op('inflict', 1, ST['焚烬'], 0); b.step(0, 1); assert b.get('atk_dealt', 1) <= base(50)      # 攻击威力减半
    b = own(2062, [NOP], fsk=[IMMD], stats=SLOW, fstats=BIG); b.step(0, 0); assert b.fx(0, FLAME) and b.hp(1) == 9000 - 9000 // 8      # 视为烧伤：扣 1/8、给神惧劫炎

def test_2062_flame_effects():
    b = own(2062, [hit(), NOP], fsk=[NOP, hit()], stats=FAST, fstats=BIG); b.set_status(1, '烧伤', 6); b.step(1, 0)
    b.set('pp', b.get('ppmax', 0, -1, 1) - 3, 0, -1, 1); w = b.status(1, '烧伤'); t = b.fx_turns(0, FLAME); b.step(0, 0)
    near(b.get('atk_dealt', 0), 2 * base(100))                                             # 攻击伤害提升 100%
    assert b.get('ppmax', 1, -1, 1) - b.pp(1)[1] == 3      # 对应位置已损失 PP 调到与自身相同
    assert b.status(1, '烧伤') == w and b.fx_turns(0, FLAME) == t - 1     # 先出手：烧伤 +1、劫炎 -1；回合末两者各 -1（烧伤回合末 -1）；战阶结束劫炎 +1

def test_4875_skills():
    b = mk(0, [S((1606, 3))], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.set_stages(0, [-1] * 6); b.step(0, 0); assert b.stages(0) == [1] * 6 and b.hp(0) == 1000 and b.hp(1) == 9000 - 3000
    b = mk(0, [S((2418,))], fsk=[NOP], fstats=BIG); b.op('count_fx', 0, 4011, 1); b.step(0, 0); assert b.get('shield', 0) == 3000 and b.get('cover', 0) == 3000
    b = mk(0, [S((1676, 3, 100, ST['沸涌'], 1))], fsk=[NOP]); b.step(0, 0); assert b.status(1, '沸涌')
    b = mk(0, [S((1676, 3, 100, ST['沸涌'], 1))], fsk=[NOP]); b.op('turns_fx', 1, 48, 3); b.step(0, 0); assert b.stages(0) == [1] * 6

def test_4875_783():
    b = mk(0, [S((783, 3, 2)), NOP], fsk=[S((1232,)), S((931, 2))], stats=FAST, fstats=BIG); b.set_stages(0, [1] * 6); b.step(0, 1); assert b.hp(1) == 9000 - 4500

def test_4875_shield_cover_first_second():
    b = mk(0, [S((2198, 100, ST['烧伤']), (2199, 100, ST['焚烬']))], fsk=[NOP]); b.step(0, 0); assert not b.status(1, '烧伤') and not b.status(1, '焚烬')
    b.op('shield', 1, 10); b.step(0, 0); assert b.status(1, '烧伤'); b = mk(0, [S((2199, 100, ST['焚烬']))], fsk=[NOP]); b.op('cover', 0, 10); b.step(0, 0); assert b.status(1, '焚烬')
    b = mk(0, [S((909, 100, ST['烧伤'], 280))], fsk=[NOP], stats=FAST); b.step(0, 0); assert b.status(1, '烧伤') and b.hp(1) >= 1000 - 1000 // 8
    b = mk(0, [S((909, 100, ST['烧伤'], 280), (919, 2))], fsk=[NOP], stats=SLOW); b.step(0, 0); assert b.hp(1) == 1000 and not b.status(1, '烧伤')      # 后出手：整条不执行
    b = mk(0, [S((909, 0, ST['烧伤'], 280))], fsk=[NOP], stats=FAST); b.step(0, 0); assert b.hp(1) == 720
    b = mk(0, [S((919, 2)), NOP], fsk=[S((1,))], stats=SLOW); b.step(0, 0); assert b.fx(0, 478)

def test_1268():
    b = mk(0, [hit((1268, 3), power=2000), NOP], fsk=[NOP], fteam=(0,)); b.step(0, 0); b.step(N, 6); b.step(1, 0)
    assert b.status(1, '烧伤') and b.status(1, '冻伤') and b.status(1, '中毒')

def test_2419():
    b = mk(0, [S((2419,)), NOP], fsk=[S((57, 5, 2)), NOP], stats=FAST); b.set_status(0, '烧伤', 3); b.set_status(1, '烧伤', 2); b.set_status(1, '中毒', 3); b.step(0, 1)
    assert not b.status(0, '烧伤') and not b.status(1, '中毒') and b.fx(0, FLAME)
    assert b.fx_turns(0, FLAME) == 5 - 1 and b.fx(0, 2419)
    b.set_hp(1, 100); b.step(1, 0); assert b.hp(1) == 100 + 500 - 500 * 33 // 100      # 3 个解除的异常里 1 个不是烧伤：减疗 33%


# ═════════ 3665 厉魇魔王·咤克斯（魂印 951） ═════════
def test_951_full_hp_prio_or_heal():
    b = own(951, [NOP], fsk=[hit(), NOP], stats=FAST); b.step(0, 0); near(b.get('atk_dealt', 1), base(100) * 80 // 100); assert b.get('prio', 0) == 0 and b.hp(0) == 1000      # 受击后未满：回血
    b.step(0, 1); assert b.get('prio', 0) == 3; b.step(0, 1); assert b.get('prio', 0) == 0
    b = own(951, [NOP], fsk=[hit()], stats=(3000, 300, 200, 300, 200, 300)); b.set_hp(0, 1000); b.step(0, 0); assert b.hp(0) > 1800; b.step(0, 0); assert b.get('prio', 0) == 0      # 未满体力受击：不加先制
    b = own(951, [NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100

def test_951_up_kill_and_stack():
    b = own(951, [hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); near(b.get('atk_dealt', 0), base(100) * 120 // 100)
    b.set('v', 2, 0, -1, 0); b.step(0, 0); near(b.get('atk_dealt', 0), base(100) * 140 // 100)
    k = 0
    for seed in range(200):
        b = own(951, [hit()], fsk=[NOP], stats=FAST, fstats=BIG, fteam=(0,), det=False, seed=seed); b.step(0, 0); k += b.get('dead', 1, 0)
    assert 15 < k < 50
    b = own(951, [hit(power=2000)], fsk=[NOP], stats=FAST, fteam=(0,)); b.step(0, 0); assert b.get('v', 0, -1, 0) == 1

def test_1361():
    b = mk(0, [S((1361, 2))], fsk=[NOP]); b.set_hp(0, 100); b.set_stages(1, [1] * 6); b.step(0, 0); assert b.hp(0) == 1000 and b.stages(1) == [0] * 6 and not b.fx(0, 679)
    b = mk(0, [S((1361, 2))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100 and b.fx(0, 679)


# ═════════ 2887 雷神·雷伊（魂印 310） ═════════
def test_310_para_and_heal():
    k = 0
    for seed in range(100):
        b = own(310, [NOP], fsk=[NOP], stats=FAST, det=False, seed=seed); b.step(0, 0); k += b.status(1, '麻痹') > 0
    assert 20 < k < 52
    b = own(310, [hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100 + b.get('atk_dealt', 0) // 4 > 100

def test_2887_skills():
    b = mk(0, [hit((823, 1), power=10), NOP], fsk=[NOP], stats=SLOW); b.step(0, 0); b.step(1, 0); assert '[0] 使用' in b.log.split('[1] 使用')[0]
    b.step(1, 0); assert '[0] 使用' not in b.log.split('[1] 使用')[0]                         # 只有下 1 回合
    b = mk(0, [S((583, 1))], fsk=[NOP, S(prio=1)]); b.step(0, 0); assert sum(x == 0 for x in b.pp(1)[:2]) == 1
    b = mk(0, [S((824, 0, 5))], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(1) == 9000 - 1800
    b.set_status(1, '麻痹', 5); h = b.hp(1); b.step(0, 0); assert b.hp(1) == h
    b = mk(0, [hit((102,))], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100); b.set_status(1, '麻痹', 5); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100) * 2      # 2026-12-28 第三批：早期“威力翻倍”是伤害翻倍


# ═════════ 3142 王·雷伊（魂印 527） ═════════
def test_527_steal_and_one_round():
    b = own(527, [NOP], fsk=[S((57, 5, 2)), NOP], stats=FAST); b.step(0, 0); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 1)
    assert b.stages(1)[0] == 0 and b.stages(0)[0] >= 1 and not b.fx(1, 57)                  # 回合开始：吸强、回合类变 1 回合后自然到期

def test_527_end_steal():
    b = own(527, [NOP], fsk=[S((585, 1, 1, 1, 1, 1, 1))], stats=FAST); b.step(0, 0); assert b.stages(1) == [0] * 6 and b.stages(0) == [1] * 6

def test_527_higher_or_lower():
    b = own(527, [NOP], fsk=[NOP], stats=FAST); b.set_hp(1, 500); b.step(0, 0); assert b.stages(0) == [2, 0, 0, 0, 1, 1]
    b = own(527, [S((57, 5, 2)), NOP], fsk=[S((180,)), NOP], stats=FAST); b.set_hp(0, 100); b.step(0, 0); assert b.fx(0, 57) and b.stages(0) == [0] * 6       # 低体：回合类无法被消除
    b = own(527, [S((57, 5, 2)), NOP], fsk=[S((180,)), NOP], stats=FAST); b.step(0, 0); assert not b.fx(0, 57)

def test_3142_skills():
    b = mk(0, [S((981, 260, 10))], fsk=[NOP], fstats=BIG); b.step(0, 0); d = 9000 - b.hp(1); b.set_stages(0, [1, 1, 0, 0, 0, 0]); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == d * 312 // 260 and d >= 260
    b = mk(0, [hit((983, 1), power=10)], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [1] * 6


# ═════════ 4604 萨芙凯特（魂印 1809） ═════════
def cmd(b): return b.get('v', 0, -1, 0)
def crashed(b): return b.get('v', 0, -1, 1)
def seal_me(b): b.op('count_fx', 0, 4012, 1)        # 下 1 次技能无效

def test_1809_force_consumes_command_then_crash():
    b = own(1809, [hit(), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert cmd(b) == 3
    for left in (2, 1, 0):
        seal_me(b); h = b.hp(1); b.step(0, 0); assert cmd(b) == left and crashed(b) == 0 and b.get('atk_dealt', 0) == 0      # 无效的攻击伤害不恢复
    seal_me(b); b.step(0, 0); assert crashed(b) == 1 and 0 not in b.legal(0)                       # 没有指令：崩溃，不能再用
    b.step(1, 0); h = b.hp(1); assert 0 not in b.legal(0)

def test_1809_damage_up_and_klass():
    b = own(1809, [hit(), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set('v', 0, 0, -1, 0); b.set('v', 2, 0, -1, 1); b.step(0, 0); base_up = b.get('atk_dealt', 0)
    b = own(1809, [hit(), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set('v', 0, 0, -1, 0); b.step(0, 0); near(base_up, b.get('atk_dealt', 0) * 140 // 100, 3)

def test_1809_drain_and_accumulate():
    b = own(1809, [hit(power=100), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, 100); h = b.hp(1); b.step(0, 0)
    assert b.hp(1) == h - b.get('atk_dealt', 0) - 100 and b.hp(0) == 200
    b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 300                                      # 累计上一次的 100
    b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 400                                      # 前两回合 + 本次
    b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 400                                      # 只累计 2 回合

def test_1809_true_when_hp_unchanged():
    b = own(1809, [S(power=0), hit(power=100)], fsk=[NOP, S((1121, 1, 100))], stats=FAST, fstats=BIG); b.step(0, 1); h = b.hp(1); b.step(1, 0); d = b.get('atk_dealt', 0); assert h - b.hp(1) == d + 100 and b.hp(0) == 1000      # 固定吸取被免掉、体力未减少：改由等量真实伤害补上

def test_1809_thresholds():
    up = S((585, 0, 1, 0, 1, 0, 0))
    b = own(1809, [hit(), NOP], fsk=[up, NOP], stats=FAST, fstats=BIG); b.op('shield', 1, 5000); b.step(0, 1); assert b.get('atk_dealt', 0) > 0 and b.get('shield', 1) == 5000     # 3 道：无视护盾
    b = own(1809, [hit(), NOP], fsk=[up, NOP], stats=FAST, fstats=BIG); b.set_stages(1, [0, 2, 0, 2, 0, 0]); b.step(0, 1); assert b.get('atk_dealt', 0) == base(100)          # 2 道：无视提升
    b.set('v', 1, 0, -1, 0); b.step(0, 1); assert b.get('atk_dealt', 0) < base(100) and b.get('prio', 0) == 1     # 1 道：速度高先制+1
    b.set('pp', 0, 0, -1, 0); b.step(N, 1); assert 0 in b.legal(0)                 # 不受 PP 限制
    b.set('v', 0, 0, -1, 0); b.step(N, 1); assert 0 not in b.legal(0)

def test_4604_crash_effects():
    def crash_one(eff, fsk=(NOP,), stats=FAST):
        b = own(1809, [hit(eff, power=10), NOP, S((57, 5, 2))], fsk=list(fsk), stats=stats, fstats=BIG, fteam=(0,)); b.set('v', 0, 0, -1, 0); seal_me(b); b.step(0, 0); assert crashed(b) == 1; return b
    b = crash_one((2111,), fsk=[S((57, 5, 2)), NOP]); assert b.fx(0, 5518) and not b.fx(1, 57)
    b = crash_one((2112,)); b.op('inflict', 0, ST['害怕'], 0); assert not b.status(0, '害怕')
    b = crash_one((2113,)); b.step(1, 0); assert b.get('prio', 0) == 1
    b = crash_one((2114,)); assert cmd(b) == 2

def test_2111_seal_leaves_with_foe():
    b = own(1809, [hit((2111,), power=10), NOP], fsk=[S((57, 5, 2)), NOP], stats=FAST, fstats=BIG, fteam=(0,)); b.set('v', 0, 0, -1, 0); seal_me(b); b.step(0, 1); b.step(1, 0); assert not b.fx(1, 57)
    b.step(1, 6); assert not b.fx(0, 5518)                                   # 对手下场即失效

def test_4604_fifth_and_final():
    fifth = hit((2115,), power=10)
    b = own(1809, [hit((2113,), power=10), NOP, NOP, NOP, fifth], fsk=[NOP], stats=FAST, fstats=BIG); b.set('v', 0, 0, -1, 0); seal_me(b); b.step(4, 0); assert crashed(b) == 1 and 4 in b.legal(0)
    b = own(1809, [hit(power=10), hit(power=10), hit(power=10), hit(power=10), fifth], fsk=[NOP], stats=FAST, fstats=BIG, team=(0,), fteam=(0,)); b.set('v', 0, 0, -1, 0); b.set('v', 15, 0, -1, 1); b.set_stages(1, [1] * 6); b.op('turns_fx', 1, 57, 5, 2)
    seal_me(b); b.step(4, 0); assert b.get('dead', 0, 0) == 1 and b.get('gone', 0, 0) == 1 and b.stages(1) == [0] * 6 and not b.fx(1, 57) and b.hp(1) < 9000 - 800

def test_4604_1169_1832():
    b = mk(0, [hit((1169, 100)), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.set_status(0, '中毒', 5); b.step(0, 0); near(b.get('atk_dealt', 0), 2 * base(100)); assert not b.status(0, '中毒')
    b = mk(0, [hit((1169, 100))], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); near(b.get('atk_dealt', 0), base(100))
    b = mk(0, [hit((1832, 1, 100, 300, 2), power=10), NOP], fsk=[hit(must=False)], stats=FAST, fstats=BIG); b.step(0, 0); assert b.get('atk_dealt', 1) == 0; b.step(1, 0); assert b.get('atk_dealt', 1) > 0
    b = mk(0, [hit((1832, 1, 100, 300, 2), power=400), NOP], fsk=[hit(must=False)], stats=FAST, fstats=BIG); b.step(0, 0); b.step(1, 0); b.step(1, 0); assert b.get('atk_dealt', 1) == 0; b.step(1, 0); assert b.get('atk_dealt', 1) > 0


# ═════════ 4865 超维·瑞泽（魂印 2050） ═════════
HG = (9000, 300, 200, 300, 200, 300); HG2 = (9000, 300, 200, 300, 200, 100)
def test_2050_accel():
    b = own(2050, [hit(), NOP], fsk=[NOP], stats=HG, fstats=HG2); h = b.hp(1); b.step(0, 0)
    assert b.log.count('受到百分比伤害 180') == 1 and b.get('prio', 0) == 0; b.step(0, 0); assert b.get('prio', 0) == 1; b.step(1, 0); assert b.get('prio', 0) == 2; b.step(1, 0); assert b.get('prio', 0) == 1; b.step(1, 0); assert b.get('prio', 0) == 0
    b = own(2050, [NOP], fsk=[NOP], stats=HG, fstats=HG2); b.step(0, 0); assert '百分比伤害 180' not in b.log

def test_2050_vanish():
    b = own(2050, [NOP], fsk=[hit(power=900)], stats=HG, fstats=HG2, fteam=(0,)); b.set('dead', 1, 1, 1); b.set('hp', 0, 1, 1); b.step(0, 0); assert b.get('gone', 1, 1) == 1
    b = own(2050, [NOP], fsk=[hit(power=10)], stats=HG, fstats=HG2, fteam=(0,)); b.set('dead', 1, 1, 1); b.set('hp', 0, 1, 1); b.step(0, 0); assert b.get('gone', 1, 1) == 0      # 伤害不到阵亡者体力上限和的 60%

def test_2050_leap():
    b = own(2050, [NOP], fsk=[NOP], stats=HG, fstats=(30000, 300, 200, 300, 200, 100)); b.set_hp(0, 1000); b.step(0, 0); assert '恢复体力 4800' in b.log and '百分比伤害 4800' in b.log and not b.status(1, '神游')
    b = own(2050, [NOP], fsk=[NOP], stats=HG, fstats=HG2); b.set_status(0, '麻痹', 5); b.step(0, 0); assert b.status(1, '神游') and not b.status(0, '麻痹')     # 满体力：没有恢复高于 200

def test_2050_cross():
    big = (30000, 300, 200, 300, 200, 100)
    b = own(2050, [NOP], fsk=[NOP], stats=HG, fstats=big); h = b.hp(1); b.step(0, 0); assert b.hp(0) == 9000 - 1000 and b.hp(1) == 30000 - 1000 + 1000     # 对手受到 >400：反噬自己、对手回 1000
    b = own(2050, [NOP], fsk=[S((1121, 9, 100))], stats=HG, fstats=big); b.step(0, 0); assert b.hp(0) == 9000 and b.fx(0, 4002) and b.hp(1) == 30000     # 对手受到 <200：锁切换
    b = own(2050, [NOP], fsk=[S((1342, 1000))], stats=HG, fstats=big); b.set_hp(0, 8500); b.step(0, 0); assert b.fx(0, 5519) and b.hp(1) == 29700                  # 200～400：下回合减伤 60%
    b = own(2050, [NOP], fsk=[S((1342, 1000)), hit()], stats=HG, fstats=big); b.set_hp(0, 8500); b.step(0, 0); b.step(0, 1); near(b.get('atk_dealt', 1), base(100) * 40 // 100)

def test_4865_skills():
    b = mk(0, [hit((579, 3), power=10)], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 433
    b = mk(0, [S((54, 1, 3)), NOP], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.get('atk_dealt', 1) == base(100) // 3; b.step(1, 0); assert b.get('atk_dealt', 1) == base(100) // 3; b.step(1, 0); assert b.get('atk_dealt', 1) == base(100)   # 先出手也持续到下回合（rpid 280389651777）
    b = mk(0, [hit((2404, 90, 150))], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.get('atk_dealt', 0) == base(250); b.set_hp(1, 8000); b.step(0, 0); assert b.get('atk_dealt', 0) == base(100)
    b = mk(0, [S((768, 300))], fsk=[NOP], fstats=BIG); b.step(0, 0); assert b.hp(1) == 9000; b.set_status(1, '中毒', 5); b.set_status(1, '流血', 5); h = b.hp(1); b.step(0, 0); assert '固定伤害 600' in b.log
    b = mk(0, [S((762, 2, 60)), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 640; b.step(1, 0); assert b.hp(0) == 856; b.step(1, 0); assert b.hp(0) == 856

def test_2403_2405():
    b = mk(0, [S((2403, 100, ST['束缚'], 2, 2)), NOP], fsk=[NOP], fteam=(0,)); b.step(0, 0); assert b.status(1, '束缚') and b.fx(0, 5520)
    b = mk(0, [S((2403, 100, ST['束缚'], 3, 3)), hit(power=2000)], fsk=[NOP], fteam=(0,)); b.step(0, 0); b.step(1, 0); b.step(N, 6); assert b.status(1, '束缚')     # 下场后下只出战的也束缚
    b = mk(0, [S((2405, 1, 100, ST['混乱'], ST['束缚'])), NOP], fsk=[NOP], fteam=(0,)); b.step(0, 0); assert b.stages(1) == [-1] * 6 and not b.fx(0, 5521)
    b = mk(0, [S((2405, 1, 100, ST['混乱'], ST['束缚'])), NOP], fsk=[NOP], fteam=(0,)); b.set_stages(1, [-6] * 6); b.step(0, 0); b.step(1, 6); assert b.status(1, '混乱') and b.status(1, '束缚')


# ═════════ 3623 鬼面幽蝶（魂印 917 / 1863） ═════════
def dodged(sm, hp0, n=200, must=False):
    k = 0
    for seed in range(n):
        b = own(sm, [NOP], fsk=[hit(must=must, power=10)], stats=FAST, fstats=BIG, det=False, seed=seed); b.set_hp(1, 1000); b.set_hp(0, hp0); b.step(0, 0); k += b.get('atk_dealt', 1) == 0
    return k * 100 // n

def test_917_dodge():
    assert 40 < dodged(917, 1000) < 60 and 70 < dodged(917, 500) < 90 and dodged(917, 500, 20, True) == 0

def test_917_reduce_and_choice():
    b = own(917, [NOP], fsk=[hit()], stats=FAST); b.step(0, 0); near(b.get('atk_dealt', 1), base(100) // 2)
    b = own(917, [hit(), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); s = b.stages(0); assert sum(s) in (2, 6)
    b = own(917, [NOP, hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.stages(0) == [0] * 6 and b.get('prio', 0) == 0; b.step(1, 0); assert b.get('prio', 0) == 2

def test_1863():
    assert 40 < dodged(1863, 1000) < 60 and 70 < dodged(1863, 500) < 90
    b = own(1863, [NOP], fsk=[hit()], stats=FAST); b.step(0, 0); near(b.get('atk_dealt', 1), base(100) // 2)
    b = own(1863, [NOP], fsk=[hit()], stats=FAST, fstats=(500, 300, 200, 300, 200, 100)); b.step(0, 0); near(b.get('atk_dealt', 1), base(100) * 40 // 100)
    b = own(1863, [hit(), NOP], fsk=[NOP, S()], stats=FAST, fstats=BIG); b.step(0, 0); s = b.stages(0); assert sum(s) >= 4 and s[0] >= 1 and s[4] >= 1
    b.step(1, 0); b.step(1, 1); assert b.get('prio', 1) == -2

def test_1863_invalid_unlocks():
    b = own(1863, [S(), hit()], fsk=[NOP, S()], stats=FAST, fstats=BIG); b.op('count_fx', 0, 4012, 1); b.step(1, 0); b.set_stages(0, [0] * 6); b.step(0, 0); assert sum(b.stages(0)) == 5     # 属性技能也吃到攻击、速度+1
    b.step(0, 1); assert b.get('prio', 1) == -2

def test_3623_skills():
    b = mk(0, [S((622, 1, 1, 1, 1, 1, 1, 100))], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [2] * 6
    b = mk(0, [S((622, 1, 1, 1, 1, 1, 1, 0))], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = mk(0, [hit((628, 80, 80))], fsk=[NOP], stats=FAST, fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100; b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.hp(0) == 100 + b.get('atk_dealt', 0) * 80 // 100
    k = 0
    for seed in range(100):
        b = mk(0, [hit((1349,))], fsk=[NOP], stats=FAST, fstats=BIG, det=False, seed=seed); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(0, 0); k += '致命' in b.log or '暴击' in b.log
    assert 65 < k < 95
    # 无光无暗影技能：两边相等
    b = mk(0, [hit((2202, 3), power=10)], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 1000 and b.hp(1) < 9000 - 3000
    b = mk(0, [S((2201, 100))], fsk=[NOP]); b.step(0, 0); assert not b.status(1, '疲惫') and not b.status(1, '害怕')


# ═════════ 4541 莫塔里安（魂印 1751） ═════════
def test_1751_cover_and_round():
    b = own(1751, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.get('cover', 0) == 300 and b.status(1, '束缚')
    b = own(1751, [NOP], fsk=[S((57, 5, 2)), NOP], stats=FAST, fstats=BIG); b.step(0, 0); b.step(0, 1); assert b.stages(0) == [1] * 6
    b = own(1751, [NOP], fsk=[S((585, 0, 0, 0, 0, 0, 0)), hit(power=10)], stats=FAST, fstats=BIG); b.step(0, 1); assert b.stages(1)[4] == -2
    b = own(1751, [NOP], fsk=[st('害怕', 3)], stats=SLOW, fstats=BIG); b.step(0, 0); assert not b.status(0, '害怕')

def test_1751_kill():
    b = own(1751, [hit(power=2000), NOP], fsk=[NOP], stats=FAST, fteam=(0,)); b.step(0, 0); assert b.get('cover', 0) == 300 and b.fx(0, 5522)      # 同源护罩刷新，不叠加
    b = own(1751, [NOP], fsk=[hit(power=10)], stats=FAST, fstats=BIG); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.status(1, '害怕')

def test_4541_skills():
    b = mk(0, [hit((531,), power=10)], fsk=[NOP], stats=FAST, fstats=BIG, det=True); b.step(0, 0); assert b.status(1, '害怕')       # (280-伤害)/2% 在确定模式下按过半判定
    b = mk(0, [S((157, 3)), NOP], fsk=[hit()], stats=FAST); b.step(0, 0); s = b.stages(1); assert s[1] == -1 and s[3] == -1 and s[5] == -1
    b = mk(0, [S((1910, 1))], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [1] * 6; b.op('cover', 0, 100); b.step(0, 0); assert b.stages(0) == [3] * 6
    b = mk(0, [S((602, 3, 1, 0, 0, 0, 0, -1, -1, 0)), hit()], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); b.step(1, 0); assert b.stages(1) == [0, 0, 0, -1, -1, 0]
    b = mk(0, [S((1070,))], fsk=[NOP]); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.get('prio', 0) == 1
    b = mk(0, [S((951, 1))], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(1)[0] == -1 and b.fx(0, 928)
    b = mk(0, [S((1809, 200, 100, ST['害怕'])), NOP], fsk=[hit(power=300), NOP]); b.step(0, 1); assert b.get('cover', 0) == 200 and not b.status(1, '害怕'); b.op('fix', 0, 300); assert b.get('cover', 0) == 0 and b.status(1, '害怕')
    b = mk(0, [hit((793, 300, 3, 300), power=10), NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == 300


# ═════════ 4321 至序圣华（魂印 1547） ═════════
def test_1547_judge():
    b = own(1547, [NOP], fsk=[NOP], stats=FAST, fteam=(0, 0)); b.set('hp', 500, 1, 1); b.step(0, 0); assert b.get('hp', 1, 2) == 900 and b.get('hp', 1, 1) == 500
    b.step(0, 0); b.step(0, 0); b.step(0, 0); assert b.get('hp', 1, 2) == 700 and b.get('w', 0, -1, 1) == 0     # 3 回合

def test_1547_swords():
    b = own(1547, [NOP], fsk=[hit(power=2000), hit()], stats=FAST, fstats=BIG, team=(0,)); b.step(0, 0); assert b.get('dead', 0, 0) == 1 and b.fx(0, 5526)
    b.step(6, N); b.step(0, 1); assert '真实伤害 100' in b.log

def test_1547_revive():
    b = own(1547, [NOP], fsk=[hit(power=2000), NOP], stats=FAST, team=(0,), fteam=(0,)); b.step(0, 0); b.step(6, N); assert b.get('dead', 0, 0) == 1
    b.set_hp(1, 1); b.set_status(1, '中毒', 3); b.step(N, 1); assert b.get('dead', 0, 0) == 0 and b.get('hp', 0, 0) == 1000

def test_1547_order_and_immune():
    b = own(1547, [NOP], fsk=[st('害怕', 1), S((585, 0, 0, 0, 0, 0, 0))], stats=SLOW); b.step(0, 0); assert not b.status(0, '害怕')
    b.step(0, 1); assert b.get('prio', 0) == 1; b.step(0, 0); assert b.status(0, '害怕')

def test_4321_skills():
    b = mk(0, [S((1757, 2, 150)), NOP], fsk=[NOP, st('害怕', 1)], stats=FAST, fstats=BIG); b.step(0, 0); h = b.hp(1); b.step(1, 1); assert not b.status(0, '害怕') and h - b.hp(1) == 150
    b = mk(0, [S((1758, 4, 2, 1)), NOP], fsk=[hit(power=10), NOP, NOP], stats=FAST); b.step(0, 0); assert sum(x == 0 for x in b.pp(1)[:3]) == 2 and b.fx(0, 5526)
    b = mk(0, [S((1760, 1))], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = mk(0, [hit((1360, 100))], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); near(b.get('atk_dealt', 0), base(100)); b.set_hp(1, 900); b.step(0, 0); near(b.get('atk_dealt', 0), 2 * base(100))
    b = mk(0, [S((1765, 25))], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 350 and b.hp(1) == 8750
    b = mk(0, [hit((1247,), power=10)], fsk=[S((43, 2))], stats=FAST); b.set_hp(1, 100); b.step(0, 0); assert b.hp(1) < 100


# ═════════ 4333 哀·拉伯克（魂印 1851） ═════════
def zeros(b, side, n=2): return sum(x == 0 for x in b.pp(side)[:n])
def test_1851_appear():
    b = own(1851, [hit(), NOP], fsk=[NOP, S()], stats=FAST, fstats=BIG); b.step(1, N); assert zeros(b, 1) == 1 and b.fx(0, 5528)

def test_1851_crit_drain():
    b = own(1851, [hit(power=10), NOP], fsk=[NOP, NOP, NOP, NOP], stats=FAST, fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert '致命' in b.log and zeros(b, 1, 4) == 2
    b.step(0, N); assert '致命' in b.log and not b.fx(0, 5528)
    b.set_hp(0, 100); b.step(0, N); assert '致命' not in b.log and b.hp(0) == 1000

def test_1851_matrix():
    b = own(1851, [NOP], fsk=[hit(), S()], stats=FAST); b.set('pp', 0, 1, -1, 0); b.set('pp', 0, 1, -1, 1); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 500 + 333

def test_4333_730():
    b = mk(0, [S((730, 2, 0, 0, 1, 0, 1, 0)), NOP], fsk=[NOP]); b.step(0, 0); assert b.stages(0) == [0] * 6; b.step(1, 0); b.step(1, 0); assert b.stages(0) == [0, 0, 2, 0, 2, 0]; b.step(1, 0); assert b.stages(0) == [0, 0, 2, 0, 2, 0]


# ═════════ 4745 阿尔忒弥斯（魂印 1948） ═════════
def test_1948_mark():
    b = own(1948, [NOP], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.fx(1, 5529) and b.get('shield', 1) == 3600 and b.get('cover', 1) == 3600 and b.hp(1) == 3600

def test_4745_skills():
    b = mk(0, [S((1445, 2, 2, 1)), NOP], fsk=[NOP]); b.step(0, 0); assert not b.fx(0, 478); b.step(1, 0); assert b.get('prio', 0) == 1
    b = mk(0, [S((1445, 2, 2, 1))], fsk=[NOP]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(0)[0] == 1 and b.stages(1)[0] == 0 and b.fx(0, 478)
    b = mk(0, [S((1293, 1, 1)), NOP], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000 and b.stages(0) == [1] * 6; b.step(1, 0); assert b.hp(0) < 1000
    b = mk(0, [S((2009, 2))], fsk=[NOP]); b.step(0, 0); assert not b.fx(0, 478); b.set_status(1, '中毒', 5); b.step(0, 0); assert b.fx(0, 478)
    b = mk(0, [S((481, 2, 2)), hit()], fsk=[NOP]); b.step(0, 0); assert b.get('prio', 0) == 0; b.step(1, 0); assert b.get('prio', 0) == 2
    b = mk(0, [hit((2278, 75, 75, 50))], fsk=[NOP], stats=FAST, fstats=BIG); b.step(0, 0); assert b.hp(1) == 9000
    b = mk(0, [hit((2277,), power=10), hit((2275,), power=10), hit((2278, 75, 75, 50))], fsk=[NOP], stats=FAST, fstats=BIG, fteam=(0,)); b.step(1, 0); assert b.fx(1, 5529); s0 = b.get('shield', 1); b.step(2, 0); near(s0 - b.get('shield', 1), base(175), 3)

def test_2279():
    b = mk(0, [hit((2275,), power=10), hit((2279, 60), power=30000)], fsk=[NOP], stats=FAST, fteam=(0,)); b.step(0, 0); b.step(1, 0); b.step(N, 6); assert b.fx(1, 5529)


def test_2108_record_cleared_on_reappear():                                 # 实战 ：换回场后没记到异常，攻击不凝滞
    b = own(2108, [NOP], fsk=[NOP], stats=FAST, team=(0,)); b.set('v', ST['中毒'] + 1, 0, -1, 0); b.set('v', 1, 0, -1, 1)
    b.step(6, N); b.step(5, N); assert b.get('v', 0, -1, 0) == 0; b.step(0, 0); assert not b.status(0, STAG) and not b.status(1, STAG), b.log
