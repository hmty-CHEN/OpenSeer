"""第五特训、特训、能力强化一批（fx_f1.cpp）。断言来自官方描述、术语表和机制解析，不照抄程序输出。"""
from seer_env import *
from seer_env import custom_skill, ST_CLASS
from seer_env.data import SKILL_INDEX
N = 11   # 不出手
CTRL = {n for n, k in ST_CLASS.items() if k == '控制'}; LIMIT = {'瘫痪', '凝滞', '魇昧'}


def S(*eff, k=0, cat='属性', power=0, **kw): return custom_skill(k, cat, power, effects=[e if isinstance(e, tuple) else (e,) for e in eff], **kw)
def nop(k=7): return custom_skill(k, '属性', 0)


def seen(eff, n=400, power=0):                                   # 同一效果在多个种子下出过的全部异常、每次的种数
    out, sizes = set(), set(); sk = S(eff, cat='物理' if power else '属性', power=power)
    for s in range(n):
        b = Battle([spec(0, skills=[sk])], [spec(0, stats=(9000, 100, 200, 100, 200, 50))], seed=s); b.step(0, N)
        out |= set(b.statuses(1)); sizes.add(len(b.statuses(1)))
    return out, sizes


def test_random_status_pool():                                   # 随机异常 = 控制类 + 弱化类（05 §1）；“非限制类”去掉瘫痪、凝滞、魇昧
    assert seen((786, 1)) == (set(ST_CLASS), {1}) and len(ST_CLASS) == 29
    assert seen((2016, 5, 100, 1)) == (CTRL, {1})
    assert seen((2337, 10, 1), power=100) == (set(ST_CLASS) - LIMIT, {1})


# ───── 以下：每个新效果至少触发一次 ─────
from test_a2 import S as E, hit, NOP, mk, base, ME, FOE
from test_check_a import own
SLOW, FAST = (1000, 300, 200, 300, 200, 50), (1000, 300, 200, 300, 200, 300)
BIG, BIGF = (9000, 300, 200, 300, 200, 100), (9000, 300, 200, 300, 200, 300)
GLORY, WARD, CORPSE, RUNE, TREE, ORACLE, EYE = 5455, 5453, 5452, 5454, 5456, 5450, 5451
UP, KILL9 = E((585, 1, 1, 1, 1, 1, 1)), E((456, 9000))       # 全属性 +1；体力低于 9000 秒杀
def near(a, b, d=2): assert abs(a - b) <= d, (a, b)
def st(name, turns=2, pct=100): return E((936, pct, ST[name], turns))
def dealt(b, side=0): return b.get('atk_dealt', side)
def lost(b, side=1): return b.get('hpmax', side) - b.hp(side)
def mark(b, side, eid, a=0): return b.get('fx_a', side, a, eid)
from seer_env.data import ST, type_chart, pet_table
from seer_env._lib import lib


def test_simple_status_and_stat():
    b = mk(0, [E((5, 3, 100, -2), (5, 4, 100, -1))]); b.step(0, N); assert b.stages(1) == [0, 0, 0, -2, -1, 0]          # 苍茫之森：特防 -2、速度 -1
    b = mk(0, [E((10, 100))]); b.step(0, N); assert b.status(1, '麻痹')
    b = mk(0, [E((10, 5))]); b.step(0, N); assert not b.status(1, '麻痹')
    b = mk(0, [E((603, 100, 0, 2))]); b.step(0, N); assert b.status(1, '麻痹') in (1, 2)
    b = mk(0, [hit((36, 100), power=0)]); b.step(0, N); assert b.hp(1) == 0

def test_31_multi_hit():
    b = mk(0, [hit((31, 20, 60), power=5), hit(power=5)], fstats=BIG); b.step(1, N); one = dealt(b); b.step(0, N); assert dealt(b) == one * 60      # 确定模式取最多次数
    for s in range(20):
        b = mk(0, [hit((31, 20, 60), power=5)], fstats=(30000, 300, 200, 300, 200, 100), det=False, seed=s); b.step(0, N); assert one * 217 // 255 * 20 - 20 <= dealt(b) <= 2 * one * 60 + 120

def test_417_leech():
    b = mk(0, [E((417, 2, 70)), hit()], fstats=BIG); b.set_hp(0, 100); b.step(0, N); b.step(1, N); assert b.hp(0) == 100 + base(100) * 70 // 100
    b.step(1, N); h = b.hp(0); assert h == 100 + 2 * (base(100) * 70 // 100); b.step(1, N); assert b.hp(0) == h             # 含当回合共 3 回合

def test_450_683():
    b = mk(0, [E((450, 100, 200), (683, 100, 200))]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 700 and b.hp(1) == 800
    r = set()
    for s in range(40): b = mk(0, [E((450, 100, 200), (683, 100, 200))], det=False, seed=s); b.set_hp(0, 500); b.step(0, N); r.add((b.hp(0), b.hp(1)))
    assert all(600 <= x <= 700 and 800 <= y <= 900 for x, y in r) and len(r) > 20

def test_491_half_damage():
    b = mk(0, [E((491, 2, 50))], fsk=[hit()], stats=BIGF); b.step(0, 0); near(dealt(b, 1), base(100) // 2)
    b.op('fix', 0, 200); near(lost(b, 0), base(100) // 2 + 100); b.step(N, 0); near(dealt(b, 1), base(100) // 2); b.step(N, 0); near(dealt(b, 1), base(100))         # 2 回合；固定伤害也减半

def test_609_610():
    b = mk(0, [hit((609, 7)), hit()], fstats=BIG); b.step(0, N); assert dealt(b) == base(100); b.set_status(1, '疲惫', 3); b.step(0, N); assert dealt(b) == base(200)
    b = mk(3683, [E((610, 1)), NOP], 0, [NOP]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = mk(3425, [E((610, 1))], 3683, [NOP]); weak = b.get('type', 0), b.get('type', 1); b.step(0, 0); assert b.get('prio', 0) == (1 if type_chart()[weak[1]][weak[0]] > 1 else 0)
    b = mk(2394, [E((610, 1))], 4354, [NOP]); b.step(0, 0); assert type_chart()[b.get('type', 1)][b.get('type', 0)] > 1 and b.get('prio', 0) == 1         # 地面神秘克制电系：对手是天敌

def test_633_heal():
    b = mk(0, [hit((633, 1, 100, 100)), hit((633, 1, 100, 100), power=40)], fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert dealt(b) > 100 and b.hp(0) == 100 + dealt(b)
    b.set_hp(0, 100); b.step(1, N); assert 0 < dealt(b) <= 100 and b.hp(0) == 100

def test_690():
    b = mk(0, [E((690, 3)), UP], fsk=[E((33,)), E((429, 50, 0, 50))]); b.step(0, 1); h = b.hp(0); b.step(1, 1); assert b.stages(0) == [1] * 6      # 提升还在：对手属性技能照常
    b.step(N, 0); assert b.stages(0) == [0] * 6; b.step(N, 0); assert '无效' in b.log                                                  # 提升消失后封属
    b.step(N, 0); assert '无效' not in b.log                                                                                                # 只在 3 回合内

def test_1183():
    b = mk(0, [hit((1183, 2, 100)), hit()], fstats=BIG); b.step(0, N); assert dealt(b) == base(100)
    b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(0, N); assert dealt(b) == 2 * base(100) and b.stages(0)[1] == 0; b.step(1, N); assert dealt(b) == 2 * base(100); b.step(1, N); assert dealt(b) == base(100)

def test_1278():
    sk = E((1278, 100, 8, 1)); b = mk(0, [sk], fsk=[hit()], stats=BIGF); b.step(0, 0); assert b.status(1, '睡眠') and not b.fx(0, 1278)
    b = mk(0, [sk], fsk=[hit()], stats=BIGF, fstats=BIG); b.op('turns_fx', 1, 48, 3); b.step(0, 0); assert b.hp(0) == 9000 and b.hp(1) == 9000 - base(100)        # 未触发：免疫下 1 次攻击伤害并反弹等量固伤
    b.step(N, 0); assert b.hp(0) == 9000 - base(100)

def test_1659():
    b = mk(0, [E((1659, 250, 350, 350, 450)), hit((1659, 250, 350, 350, 450), power=0, crit=16)], fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert b.hp(1) == 8650 and b.hp(0) == 100
    b.step(1, N); assert b.hp(0) == 550 and b.hp(1) == 8650 - 450 - dealt(b)                                                                       # 致命一击：改为吸取 350～450

def test_1804_up_as_down():
    b = mk(0, [E((1804, 2)), hit()], fstats=BIG); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.step(1, N); lo = dealt(b); b.step(0, N)
    want = int(42 * 100 * 300 / (200 * 2 // 4) / 50 + 2)
    b.step(1, N); assert dealt(b) == want > lo; b.step(1, N); assert dealt(b) == want; b.step(1, N); assert dealt(b) == lo                            # 防御 +2 按 -2 算，共 2 次
    b = mk(0, [E((1804, 1)), hit(), NOP], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 60)); b.step(0, 0); b.set_stages(1, [0, 0, 0, 0, 2, 0]); b.step(1, 0); assert b.get('first') == 0     # 选攻击技能时速度提升同样视为下降：100 → 50 < 60

def test_1949_copy():                                                          # 复制到的等级叠加在自身等级上，不是补到对手的等级（：自身 +1、对手 +1 → +2 → +3）
    b = mk(0, [E((1949, 2))], fsk=[st('害怕')]); b.set_stages(1, [2, 0, 1, -1, 0, 3]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0) == [3, 0, 1, 0, 0, 3] and b.stages(1) == [2, 0, 1, -1, 0, 3]
    b.step(N, 0); b.step(N, 0); assert not b.status(0, '害怕'); b.step(N, 0); assert b.status(0, '害怕')                                             # 免疫下 2 次异常
    b = mk(0, [E((1949, 2))], fsk=[st('害怕')]); b.step(0, 0); assert b.status(0, '害怕')

def test_1953_2349():
    b = mk(0, [hit((1953, 60), (2349,))], fsk=[NOP], fstats=BIG); b.step(0, 0); assert dealt(b) == base(100) and b.get('prio', 0) == 0
    b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert dealt(b) == base(160) and b.get('prio', 0) == 3

def test_2083():
    b = mk(0, [E((2083,))], fsk=[NOP, E(must=False)]); b.step(0, 0); assert b.get('prio', 0) == 3; b.step(0, 1); assert b.get('prio', 0) == 0

def test_2166():
    b = mk(0, [hit((2166, 1, 1), power=2000)], fteam=(0,)); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == 1000 and b.stages(0) == [1] * 6
    b = mk(0, [hit((2166, 1, 1), power=10)]); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == 10 and b.stages(0) == [0] * 6

def test_2270():
    b = mk(0, [E((2270, 1, 100, 0))], fsk=[hit()], stats=BIGF); b.step(0, 0); assert b.hp(0) == 9000 and b.status(1, '麻痹'); b.op('cure', 1); b.step(N, 0); assert b.hp(0) < 9000

def test_2272():
    b = mk(0, [hit((2272, 50))], team=(0,), fstats=BIG); b.step(0, N); assert dealt(b) == base(100) * 3 // 2
    b = mk(0, [hit((2272, 50))], fstats=BIG); b.step(0, N); assert dealt(b) == base(100)

def test_2287():
    b = mk(0, [E((2287, 4, 2)), NOP], fstats=BIG); b.set_hp(0, 700); b.step(0, N); assert b.hp(0) == 1000 and b.get('shield', 0) == 200 and b.hp(1) == 8500      # 溢出的 200 转为护盾
    for _ in range(3): b.step(1, N)
    assert b.hp(1) == 7000 and b.get('shield', 0) == 1700; b.step(1, N); assert b.hp(1) == 7000

def test_2312():
    sk = E((2312, 1, 3, 100, 2)); b = mk(0, [sk, NOP], fstats=BIG); b.step(0, N); assert b.hp(1) == 9000 and not b.fx(0, 2312)                              # 满体力：没有恢复成功
    b.set_hp(0, 600); b.step(0, N); b.step(1, N); b.step(1, N); assert b.hp(0) == 1000 and b.hp(1) == 9000 - 3 * 400; b.step(1, N); assert b.hp(1) == 9000 - 1200 and not b.statuses(1)
    b = mk(0, [sk]); b.set_hp(0, 600); b.op('turns_fx', 1, 1121, 3); b.set('r_pct', 100, 1); b.step(0, N); k = b.statuses(1); assert b.hp(1) == 1000 and len(k) == 2 and not set(k) & LIMIT   # 对手未受到百分比伤害

def test_2336():
    f = E((57, 5, 2)); b = mk(0, [hit((2336, 100)), f], fsk=[f], fstats=BIG); b.step(0, N); assert dealt(b) == base(100); b.step(N, 0); b.step(0, N); assert dealt(b) == 2 * base(100) and not b.fx(1, 57)
    b.step(1, 0); b.step(0, N); assert dealt(b) == 3 * base(100) and not b.fx(0, 57) and not b.fx(1, 57)

def test_2496_swap_hp():
    b = mk(0, [hit((2496, 100), power=0)]); b.set_hp(0, 300); b.step(0, N); assert (b.hp(0), b.hp(1)) == (1000, 300)
    b = mk(0, [hit((2496, 100))]); b.set_hp(0, 300); b.step(0, N); assert b.hp(0) == 300 and dealt(b) > 0
    b = mk(0, [hit((2496, 100), power=0)]); b.set_hp(1, 300); b.step(0, N); assert (b.hp(0), b.hp(1)) == (1000, 300)                                       # 体力不低于对手：不换

def test_2562_2563():
    f = E((57, 5, 2)); b = mk(0, [E((2562, 39))], fsk=[f]); b.step(N, 0); b.step(0, N); assert not b.fx(1, 57) and b.status(1, '神游')
    b = mk(0, [E((2562, 39))], fsk=[f, st('烧伤', 3)]); b.step(N, 0); b.step(N, 1); b.step(0, N); assert b.fx(1, 57) and not b.statuses(1)                      # 上回合结束时处于异常：不执行
    b = mk(0, [E((2563, 2, 34, 2))]); b.step(0, N); assert b.statuses(0) == ['星哲'] and not b.fx(0, 4001)


# ───── 3311 圣光灵神 ─────
def god(*sk, foe=(NOP,), fifth=38635, **kw): return mk(3311, [*sk, *[NOP] * (4 - len(sk)), fifth], fsk=list(foe), **{'stats': BIGF, 'fstats': BIG, **kw})
def glory(b, a=0): return mark(b, 0, GLORY, a)
def gain(b, n): b.set('fx_a', n, 0, 1, GLORY)                   # 直接改累计获得层数
def ty(b, side=0, slot=-1): return lib.seer_type_id(b.get('type', side, slot))        # 官方系别编号

def test_glory_needs_fifth_and_first_time_only():
    b = god(E((2611,), (2617,)), E((2611,)), E((2618,))); assert glory(b) == 0; b.step(0, N); assert glory(b, 1) == 4 and glory(b) == 4                      # 两个“首次”各 2 层；没变身时不减半
    b.step(1, N); assert glory(b, 1) == 4; b.step(2, N); assert glory(b, 1) == 6
    b = god(E((2611,)), fifth=30469); b.step(0, N); assert not b.fx(0, GLORY)                                                                             # 没带神诏之诀别：不能储存

def test_glory_decay_7310():
    b = god(E((2611,), (2617,), (2618,), (2611,)), E((2620,))); b.step(0, N); assert (glory(b, 1), glory(b)) == (6, 6); b.step(N, N); b.step(N, N); assert glory(b) == 6 and glory(b, 1) == 6      # 只有处于神灵系时才逐回合减半（2026-12-28 实战图标 227）

POW = [0, 22, 60, 60, 80, 117, 140, 180]
def test_2468_power_and_effects():
    for n, p in enumerate(POW):                                  # 每层依次 +25% 威力：辟邪斩 90、圣世锋芒斩 150、神圣领域 0、诛魔杀阵 80、光辉审判 150、王凌盛世 90、神诏之救赎 160
        b = god(fstats=(30000, 300, 200, 300, 200, 100)); gain(b, n); b.step(4, N); want = int((42 * p * 300 / 200 / 50 + 2) * 1.5) if p else 0
        near(dealt(b), want, 3)
    b = god(foe=[UP, st('害怕'), hit()]); b.step(N, 0); gain(b, 1); b.step(4, N); assert b.stages(1) == [0] * 6 and b.fx(0, 48)                  # 1 层：消强 + 2 回合免疫异常
    b = god(foe=[NOP]); b.set_status(1, '疲惫', 5); gain(b, 2); b.step(4, N); near(dealt(b), int((42 * 120 * 1.5 / 50 + 2) * 1.5), 3)              # 2 层：对手疲惫威力翻倍
    b = god(foe=[hit()]); b.step(N, 0); d = dealt(b, 1); gain(b, 4); h = b.hp(1); b.step(4, N); assert h - b.hp(1) == dealt(b) + d + d // 2 and b.stages(0)[0] == 1    # 4 层：诛魔（技能）附加上次伤害；魂印再附加一半；3 层的每回合攻击 +1
    b = god(foe=[NOP], fstats=(300, 300, 200, 300, 200, 100), fteam=(0,)); gain(b, 7); b.step(4, N); b.step(N, 5 + 1); assert b.fx(1, 4010)        # 7 层：击败对手则下 1 次攻击技能无效

def test_glory_revive_god():
    b = god(E((2611,), (2617,)), NOP, E((429, 200, 0, 200)), foe=[hit(power=2000), hit(), st('害怕')], stats=FAST, team=(0,), fteam=(0,)); t0 = ty(b); b.step(0, 0)
    assert b.hp(0) == 1000 and ty(b) == 223 and 6 not in b.legal(0) and 6 not in b.legal(1)                                                            # 4 层 + 致死 1 层 → 复活成神灵系，双方无法主动切换
    assert glory(b, 1) == 5 and glory(b) == 5                                                  # 变身当回合不减

    b.step(N, N); assert ty(b) == 223 and glory(b) == 2; b.step(N, N); assert ty(b) == 223 and glory(b) == 1; b.step(N, N); assert ty(b) == t0 and glory(b) == 0 and 6 in b.legal(0)      # 层数用完：恢复原系别，可以切换

def test_god_true_damage_pp_and_type():
    b = god(NOP, E((429, 200, 0, 200)), E((57, 5, 2)), foe=[hit(power=2000), NOP], stats=FAST, team=(0,)); b.op('turns_fx', 1, 1121, 9); b.set('r_fix', 100, 1); b.set('r_pct', 100, 1)
    b.set('fx_a', 7, 0, 0, GLORY); b.step(0, 0); assert ty(b) == 223 and glory(b) == 7
    b.set('v', 0, 0, -1, 0); b.set('pp', 0, 0, -1, 1); assert 1 in b.legal(0); h = b.hp(1); b.step(1, 1); assert h - b.hp(1) >= 200 and b.get('true_taken', 1) >= 200          # 固定伤害改为真实伤害；PP 为 0 也能用
    b = god(NOP, E((429, 200, 0, 200)), foe=[NOP], stats=FAST); b.set('pp', 0, 0, -1, 1); assert 1 not in b.legal(0)

def test_glory_bench_revive_keeps_layers():
    b = god(E((2611,), (2617,), (2618,)), foe=[NOP], stats=FAST, team=(0,)); b.set('fx_a', 7, 0, 0, GLORY); b.step(6, N); assert glory(b) == 7                             # 没变身，场下也不减
    b.set_hp(0, 5, 0); b.op('bench_hurt', 0, 0, 50, 0); assert b.hp(0, 0) == 1000 and ty(b, 0, 0) == 223 and glory(b) == 7; b.step(N, N); b.step(N, N); assert glory(b) == 3      # 复活成神灵系：当回合不减，下一回合起场下也减半

def test_638_records_lethal_hit():
    b = mk(3311, [hit(power=10), NOP], fsk=[hit(power=2000), NOP], stats=FAST, fstats=(9000, 300, 200, 300, 200, 100)); b.step(1, 0); d = dealt(b, 1); assert d > 1000 and b.hp(0) == 1000
    h = b.hp(1); b.step(0, 1); assert h - b.hp(1) == dealt(b) + d // 2                                                                                                     # 被打死的那一下也算“上次受到的攻击伤害”

def test_2612():
    b = mk(0, [E((2612, 1, 70))]); b.set_stages(0, [1, -2, 0, 0, 0, 0]); b.set_stages(1, [0, 3, -1, 0, 1, 0]); b.step(0, N); assert b.stages(0) == b.stages(1) == [0] * 6 and b.hp(1) == 1000 - 5 * 70

def test_2613():
    b = mk(0, [E((2613, 3, 2, 180))], team=(0, 0)); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 833; b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 766
    b.set_hp(0, 1000); b.set_hp(0, 300, 1); b.set_hp(0, 900, 2); b.step(0, N); assert (b.hp(0, 1), b.hp(0, 2)) == (480, 1000)

def test_2614_floor():
    b = mk(0, [hit((2614,), power=10)]); b.step(0, N); assert b.hp(1) == 820
    b.op('count_fx', 1, 570, 1); b.step(0, N); assert b.hp(1) == 640                                                                                                        # 打在免疫攻击上也有
    b = mk(0, [hit((2614,), power=10)]); b.op('shield', 1, 100); b.op('count_fx', 0, 4010, 1); b.step(0, N); assert b.hp(1) == 920 and b.get('shield', 1) == 0                # 被封攻击同理，照样先扣护盾
    b = mk(0, [hit((2614,), power=300)], fstats=BIG); b.step(0, N); assert dealt(b) == base(300)

def test_2615_2616():
    b = mk(0, [E((2615, 4, 100, 31)), NOP], fsk=[hit(must=False), hit()], stats=BIGF); b.step(0, 0); assert b.hp(0) == 9000 and not b.statuses(1); b.step(1, 1); assert b.hp(0) == 9000 and b.status(1, '臣服')      # 命中一刻就臣服，这一下没有伤害
    b = mk(0, [E((2616, 100, 7, 2)), NOP], fsk=[NOP]); b.step(0, N); assert b.status(1, '疲惫') and not b.fx(0, 478)
    b = mk(0, [E((2616, 100, 7, 2)), NOP], fsk=[NOP], fteam=(0,)); b.op('turns_fx', 1, 48, 3); b.step(0, 0); assert '无效' in b.log; b.step(1, 6); assert not b.fx(0, 478)      # 绑定对手，换下即失效

def test_2620_2621():
    b = god(hit((2620,), power=2000), foe=[NOP], fstats=FOE, fteam=(0,)); b.step(0, N); assert glory(b, 1) == 2
    b = mk(0, [E((2621, 1))]); b.step(0, N); assert b.stages(0) == [1] * 6
    for side in (0, 1):
        b = mk(0, [E((2621, 1))]); b.set_status(side, '烧伤', 3); b.step(0, N); assert b.stages(0) == [2] * 6 and not b.statuses(0)


# ───── 各精灵的专属联动 ─────
def test_2439_2438_savt():
    b = own(2079, [E((2439,))], stats=BIGF); b.set('v', 0, 0, -1, 0); b.step(0, N); assert b.get('v', 0, -1, 0) == 1
    sk = E((2438, 100, 9, 100, 31, 50)); b = mk(0, [sk], fsk=[E((57, 5, 2))]); b.step(0, N); assert not b.statuses(1); b.step(N, 0); b.step(0, N); assert set(b.statuses(1)) == {'石化', '臣服'} and not b.fx(1, 57)
    b = mk(0, [sk]); b.set_hp(0, 499); b.step(0, N); assert set(b.statuses(1)) == {'石化', '臣服'}                                                                         # 体力低于 50%：取消触发条件

def test_2458_weak_hit_pink_up():
    D = pet_table()[next(i for i in range(200) if pet_table()[i][0] == 3683)][1]; w = next(t for t in range(1, 60) if 0 < type_chart()[t][D] < 1); e = type_chart()[w][D]
    b = mk(0, [hit((2458,), (429, 100, 0, 100), type=w), hit((429, 100, 0, 100), type=w)], 3683, [NOP], fstats=BIG); b.op('turns_fx', 0, 48, 3); b.step(0, N); assert lost(b) == dealt(b) + 100 + int(100 * (1 - e) + .5)
    h = b.hp(1); b.step(1, N); assert h - b.hp(1) == dealt(b) + 100                                                                                                 # 只管当回合
    b = mk(0, [hit((2458,), (429, 100, 0, 100))], fstats=BIG); b.step(0, N); assert lost(b) == dealt(b) + 100

def test_2459():
    b = mk(0, [E((2459, 1, 150)), hit()], fsk=[hit(), NOP], stats=BIGF, fstats=BIG); b.set_stages(0, [-2, 1, 0, 0, 0, 0]); b.set_stages(1, [1, -1, 3, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [1, 1, 3, 0, 0, 0] and b.stages(1) == [-2, -1, 0, 0, 0, 0] and b.hp(0) == 9000                                                               # 只换自身较低的项；对手有下降 → 免疫下 1 次攻击
    b.set_stages(0, [0] * 6); b.set_stages(1, [0] * 6); b.step(1, 1); assert dealt(b) == base(100) * 5 // 2; b.step(1, 1); assert dealt(b) == base(100)

def soul(*sk, **kw): return mk(3847, [*sk, *[NOP] * (4 - len(sk)), 38455], **{'stats': BIGF, 'fstats': BIG, **kw})
def corp(b, a=0): return mark(b, 0, CORPSE, a)

def test_corpse_summon():
    b = soul(NOP, E((2456, 1)), team=(0,), fteam=(0,)); assert corp(b) == 1; b.step(0, N); assert corp(b) == 1                                                       # 登场时自己的 1 具可以作为“阵亡精灵”消逝再召唤 1 具
    b.set_hp(1, 0, 1); b.set('dead', 1, 1, 1); b.step(6, N); b.step(5, N); b.step(0, N); assert corp(b) == 1 and b.get('gone', 1, 1) == 1                            # 双方各令 1 只消逝，合计 +1

def test_corpse_strip_bonus_and_lethal():
    b = soul(E((2284, 1, 300)), hit(power=2000), fsk=[NOP], foe=4258, fteam=(0,)); b.op('turns_fx', 1, 48, 5); b.step(0, N); assert corp(b, 1) == 100 and lost(b) > 0; b.step(2, N)             # 剥离两种单系，每条咒骸魂契 +50 → 300+100；当次行动结束结算第 1 条，下次结算第 2 条
    n = next(t for t in range(1, 60) if lib.seer_type_id(t) == 8); assert ty(b, 1) == 8 and lost(b) == sum(int(400 * type_chart()[next(t for t in range(1, 60) if lib.seer_type_id(t) == x)][n]) for x in (6, 11))
    s0 = [b.get('st', 0, -1, k) for k in range(5)]; b.set_hp(1, 10); b.step(1, N); assert [b.get('st', 0, -1, k) - s0[k] for k in range(5)] == [50] * 5

def test_corpse_exec():
    b = soul(NOP, st('害怕'), fsk=[NOP]);
    for n in ('烧伤', '冻伤', '中毒', '流血', '失明'): b.set_status(1, n, 5)
    b.step(0, N); assert b.hp(1) > 0; b.step(1, N); assert b.hp(1) == 0 and corp(b) == 0                                                                             # 第 6 种由本次出手附加，行动阶段结束时秒杀

def test_2456():
    b = mk(0, [E((2456, 1)), hit(power=2000)], fteam=(0, 0)); b.step(0, N); b.set_hp(0, 10); b.step(1, N); assert b.hp(0) == 1000 and b.pp(0)[0] == b.get('ppmax', 0, -1, 0); b.step(N, 6)
    b.set_hp(0, 10); b.step(1, N); assert b.hp(0) == 10

def test_oscar_seal_100():
    b = mk(3425, [NOP, NOP, NOP, NOP, 37198], fsk=[NOP])
    for _ in range(4): b.step(0, 0); assert '无效' in b.log
    b = mk(3425, [NOP], fsk=[NOP]); b.step(0, 0); assert '无效' not in b.log; b.step(0, 0); assert '无效' in b.log                                                    # 没带：确定模式下 50% 不触发，下次必触发

def test_oscar_wards():
    b = mk(3425, [38525, NOP], team=(0,), fsk=[NOP]); assert mark(b, 0, WARD) == 7
    b.set_status(0, '烧伤', 5); b.set_status(0, '麻痹', 5); b.step(N, N); assert not b.statuses(0) and mark(b, 0, WARD) == 7; b.step(1, 0); assert b.get('prio', 0) == 2; b.step(1, 0); assert b.get('prio', 0) == 0      # 在场：先制各 +1
    b.step(6, N); b.set_status(0, '冰封', 5); b.step(N, N); assert not b.statuses(0) and mark(b, 0, WARD) == 0b101; b.set_status(0, '冻伤', 5); b.step(N, N); assert b.status(0, '冻伤')       # 不在场：该加护失效
    b.step(5, N); assert mark(b, 0, WARD) == 7                                                                                                                                             # 奥斯卡登场恢复

def test_2557_2558():
    b = mk(0, [E((2557, 22, 15, 0))], fsk=[E((57, 5, 2)), UP]); b.step(0, N); assert not b.statuses(1); b.step(N, 0); b.step(0, N); assert set(b.statuses(1)) == {'焚烬', '冰封', '麻痹'}
    b = mk(0, [E((2558, 2, 5, 10))], fsk=[UP]); b.step(N, 0); b.step(0, N); assert set(b.statuses(1)) == {'烧伤', '冻伤', '混乱'} and b.stages(1) == [0] * 6

def test_2415_2416_web():
    for sk, turns, state in (((29267,), 4, 2), ((29268,), 4, 1), ((29267, 29268), 5, 1), ((), 3, 1)):                                                          # 没受伤：本应进入怀生菩怜（1）
        b = mk(4872, [NOP, *sk], stats=BIGF); b.step(0, N); assert b.get('w', 0, -1, 0) == turns - 1
        for _ in range(turns - 1): b.step(0, N)
        assert (b.get('w', 0, -1, 0), b.get('w', 0, -1, 2)) == (0, state), sk

def forest(sk=(29211, NOP), **kw): return mk(3739, list(sk), **{'stats': BIGF, 'fstats': BIG, **kw})
def test_tree_create_forest_guide():
    b = forest(stats=(1000, 300, 200, 300, 200, 300), fsk=[hit(power=100), NOP]); b.step(1, N); assert b.get('hpmax', 0) == 1210 and mark(b, 0, TREE) == 210 and b.stages(1) == [0] * 6
    b = forest(fsk=[hit(power=100, prio=2), NOP]); b.step(1, 1); hm = b.get('hpmax', 0); assert hm == 9000 + 1890 and b.stages(1) == [0, 0, 0, -6, -6, 0]                    # 1890/210=9 次苍茫之森
    assert b.hp(1) == 9000 - 9 * 200                                                                                                                                 # 回合结束 9 次灵魂指引（固伤 200）
    h = b.hp(0); b.set_hp(0, h - 3000); b.set('pp', 0, 0, -1, 0); b.op('cure', 1); b.step(1, 0); assert b.pp(0)[0] == 2                                              # 每回合结束回 2 PP

def test_tree_power_true_damage_dispel_and_vanish():
    b = forest(stats=(1000, 300, 200, 300, 200, 300), fsk=[UP, E((57, 5, 2)), hit(power=100)]); b.step(1, 0); b.step(1, 1); assert b.fx(1, 57)
    h = b.hp(0); b.step(1, 2); assert '真实伤害 100' in b.log and not b.fx(1, 57) and b.stages(1)[0] <= 0                                                                    # 受到等同威力的真伤 → 双消
    b.set_hp(0, 900); b.step(1, N); b.set_hp(0, 700); b.step(1, N); assert not b.fx(0, TREE) and b.get('hpmax', 0) == 1000                                           # 临时体力上限里没有体力：消失

def test_tree_on_bench():
    b = forest(stats=(1000, 300, 200, 300, 200, 300), team=(0,), fsk=[hit(power=50), NOP]); b.step(1, N); h = b.hp(0); b.step(6, N); assert b.get('hpmax', 0, 0) == 1210 and b.hp(0, 0) == h and b.fx(0, TREE)      # 换下后保留
    d = b.stages(1); b.set_hp(0, 500); b.step(N, 0); assert b.hp(0, 0) == h - 50 and b.stages(1)[3] == max(-6, d[3] - 2) and 500 - dealt(b, 1) < b.hp(0) and lost(b) > 0    # 场下的玛洛迪斯受伤，替在场精灵触发
    b.step(5, N); assert mark(b, 0, TREE) == 210                                                                                                                     # 已有树海：再次登场不重复获得上限

def test_rune_curse_mark():
    b = mk(3741, [29246, NOP], fsk=[NOP, hit()], stats=BIGF, fstats=BIG); b.op('count_fx', 0, 4011, 1); b.step(0, N); assert b.fx(0, RUNE)                               # 技能无效 → 符文咒印
    b.step(1, 0); assert '无效' in b.log and not b.fx(0, RUNE)
    b = mk(3741, [29246, NOP], fsk=[NOP, hit()], stats=BIGF, fstats=BIG); b.op('count_fx', 0, 4011, 1); b.step(0, N); h = b.hp(1); b.step(1, 1); assert b.get('true_taken', 1) == dealt(b, 1) > 0 and not b.fx(0, RUNE)
    b = mk(3741, [29246, NOP], fsk=[NOP], stats=BIGF, fstats=BIG); b.op('count_fx', 0, 4011, 1); b.step(0, N); [b.step(N, N) for _ in range(3)]; assert not b.fx(0, RUNE)    # 3 回合

def test_2393_2388():
    b = mk(0, [E((2388, 35, 50, 18)), E((2393, 3, 50)), hit()], stats=BIGF, fstats=BIG); b.set_status(0, '烧伤', 3); b.step(0, N); assert not b.statuses(0) and b.hp(0) == 9000 - 9000 * 35 // 100 and lost(b) == 4500
    b = mk(0, [E((2393, 3, 50), (2388, 35, 50, 18)), hit()], stats=(1000, 300, 200, 300, 200, 300), fstats=BIG); b.op('count_fx', 1, 4011, 3); b.op('turns_fx', 0, 478, 3); b.step(0, N); assert lost(b) == 1000      # 两种封属：+100%
    b.op('count_fx', 0, 4011, 1); b.step(1, N); assert dealt(b) == base(100) * 5 // 2                                                                                    # 双方都计：再加自身 1 种 → +150%

def gen(sk, **kw): return mk(4258, [sk, NOP, NOP, NOP, NOP], **{'stats': BIGF, 'fstats': BIG, **kw})
EXEC = 4732
def test_2566_conditions():
    src = hit((2566,), (2565,), (2240, 40)); b = gen(src, fsk=[E((57, 5, 2)), NOP]); b.set_stages(1, [0, 2, 0, 2, 0, 0]); b.step(0, N); one = dealt(b); atk = b.get('st', 0, -1, 0); near(one, 42 * 100 * atk // 200 // 50 + 2); assert b.fx(0, 191)      # 先出手弹控 2 回合；无视提升
    assert lost(b) >= one + 3000                                                                                                                                     # 附加最大体力 1/3
    b = gen(src, stats=(9000, 300, 200, 300, 200, 50), fsk=[NOP]); b.step(0, 0); near(dealt(b), 2 * (42 * 100 * atk // 200 // 50 + 2), 3); assert not b.fx(0, 191)                          # 后出手 +100%，不弹控
    b = gen(src, fsk=[E((57, 5, 2)), NOP]); b.step(N, 0); b.set_stages(0, [0, -2, 0, 0, 0, 0]); b.op('count_fx', 0, EXEC, 1, 3); b.step(0, N)                             # 有执行者给的免疫：全部无条件
    assert b.stages(0)[1] == 2 and not b.fx(1, 57) and b.fx(0, 191); near(dealt(b), 2 * (42 * 140 * atk // 200 // 50 + 2), 4)

def test_2565():
    b = mk(0, [E((2565,))], fsk=[E((57, 5, 2))]); b.set_stages(0, [-1, 0, 0, -3, 0, 0]); b.step(N, 0); b.step(0, N); assert b.stages(0) == [1, 0, 0, 3, 0, 0] and b.fx(1, 57); b.step(0, N); assert not b.fx(1, 57)

def sleepy(*sk, **kw): return mk(3491, [29330, *sk], **{'stats': BIGF, 'fstats': BIG, **kw})
def test_2441_reflect_flips():
    b = sleepy(hit(), NOP, fsk=[st('疲惫'), hit(), st('害怕')]); b.step(2, 0); assert b.status(1, '疲惫') and not b.statuses(0) and b.get('w', 0, -1, 2) == 1
    b.op('cure', 1); b.step(1, 1); assert dealt(b) == base(100) * 7 // 4 and dealt(b, 1) == base(100)                                                                  # 减伤 75% 改为增伤 75%
    b = sleepy(hit(), NOP, fsk=[st('疲惫'), hit()]); b.op('turns_fx', 1, 48, 5); b.step(2, 0); assert b.get('w', 0, -1, 2) == 0; b.step(1, 1); assert dealt(b) == base(100) and dealt(b, 1) < base(100) // 3       # 对手没进入异常：不算反弹成功
    b = sleepy(NOP, fsk=[st('害怕')]); b.step(1, 0); assert b.status(0, '害怕')                                                                                     # 只管睡眠、疲惫

def test_2193_2445_2461():
    b = mk(0, [E((2193, 100, 14, 3, 0, 1, 1, 1, 1, 1, 1, 2)), NOP], fsk=[NOP]); b.step(0, N); assert b.status(1, '狂暴') and b.stages(0) == [1] * 6; b.step(1, N); b.step(1, N); b.step(1, N); assert b.stages(0) == [3] * 6
    b = mk(0, [E((2193, 100, 14, 3, 0, 1, 1, 1, 1, 1, 1, 2)), NOP], fsk=[NOP]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert not b.statuses(1) and not b.get('fx', 0, -1, 478)          # 处于提升：整条不执行，也没有封属（ 五次）
    lose = E((33,)); b = mk(0, [E((2445, 100, 8, 3)), NOP], fsk=[lose]); b.set_stages(0, [1] * 6); b.step(0, 0); assert b.status(0, '睡眠') and b.stages(0) == [0] * 6                                       # 处于提升：自己睡眠
    b = mk(0, [E((2445, 100, 8, 3)), UP], fsk=[lose]); b.step(0, N); b.step(1, 0); assert not b.statuses(0) and b.stages(0) == [0] * 6     # 不处于提升：同样整条不执行                                                                  # 未触发：提升无法被消除
    b = sleepy(NOP); b.set_stages(0, [1] * 6); b.step(0, N); assert b.status(1, '睡眠') and not b.status(0, '睡眠') and b.get('w', 0, -1, 2) == 1                                                     # 自己的 2441 把它反弹给对手
    b = mk(0, [E((2461, 5, 3)), NOP], fstats=BIG); b.step(0, N); assert lost(b) == 6000; b.set_hp(1, 9000); b.set_stages(0, [1] * 6); b.step(1, N); assert lost(b) == 3000

def test_oracle():
    b = mk(3683, [NOP, E((786, 1)), NOP, NOP, 38526], team=(0,), fsk=[NOP]); assert ty(b) == 13 and b.fx(0, ORACLE)                                                    # 混沌 暗影 → 暗影
    b.step(0, 0); assert '诅咒' in ''.join(b.statuses(1)) and len(b.statuses(1)) >= 2                                                                                # 范围含诅咒：改为诅咒类，且多 1 种
    b.step(6, N); b.step(5, N); assert ty(b) == 13                                                                                                                 # 换下再上也不恢复
    for s in range(20):
        b = mk(3683, [NOP, E((786, 1)), NOP, NOP, 38526], team=(0,), fsk=[NOP], det=False, seed=s); b.step(0, N); assert set(b.statuses(1)) <= {'诅咒', '诅咒·炎火', '诅咒·致命', '诅咒·虚弱', '诅咒之炎', '诅咒死亡', '诅咒虚弱'} | {x for x in ST if '诅咒' in x}

def test_oracle_seal():
    b = mk(3683, [NOP, NOP, NOP, NOP, 38526], fsk=[NOP]); b.op('turns_fx', 1, 48, 3); b.step(0, 0); assert '无效' in b.log                                         # 登场时对手没进入控制类 → 下 1 次属性技能无效
    b = mk(3683, [NOP], fsk=[NOP]); b.op('turns_fx', 1, 48, 3); b.step(0, 0); assert '无效' not in b.log

def test_eye():
    b = mk(3797, [29446, E((936, 50, ST['诅咒'], 0)), hit(type=0), NOP], fsk=[hit(), st('诅咒'), NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=BIG, team=(0,)); assert ty(b) == 11 and b.fx(0, EYE)
    b.step(3, 1); assert not b.status(0, '诅咒')                                                                                                                # 免疫诅咒
    b = mk(3797, [29446, E((936, 50, ST['诅咒'], 0))], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=BIG); b.step(1, N); assert b.status(1, '诅咒')                                                                                  # 首次执行提升到 100%（确定模式下 50% 本不触发）
    b = mk(0, [NOP], 3797, [E((936, 100, ST['诅咒'], 0)), 29446], stats=BIGF, fstats=BIG); b.step(N, 0); assert b.status(0, '诅咒'); b.op('cure', 0); b.step(N, 0); assert not b.status(0, '诅咒')      # 之后降为 0%
    b = mk(0, [hit()], 3797, [E((936, 100, ST['诅咒'], 0)), 29446], stats=BIGF, fstats=(9000, 300, 200, 300, 200, 400)); b.step(N, 0); b.op('cure', 0); b.step(0, N); b.step(N, 0); assert b.status(0, '诅咒')      # 受到技能伤害后重置

def test_eye_stab():
    from seer_env._lib import lib as L
    cz = next(t for t in range(1, 200) if L.seer_type_id(t) == 222); b = mk(3797, [29446, hit(type=cz)], stats=BIGF, fstats=BIG); b.step(1, N); k = type_chart()[cz][b.get('type', 1)]; near(dealt(b), int((42 * 100 * 1.5 / 50 + 2) * 1.5 * k), 3)

def test_2560():
    b = mk(0, [E((2560, 3, 100, 6, 3)), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.status(1, '害怕') and b.hp(0) == 100; b.op('turns_fx', 1, 48, 5); b.step(1, N); assert b.hp(0) == 433

def test_2037():
    sk = E((2037, 24, 15, 24)); b = mk(0, [sk]); b.set_stages(0, [2, -2, 0, 0, 0, 0]); b.set_stages(1, [6, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 1000 - 14 * 15 and b.get('true_taken', 1) == 210
    b = mk(0, [sk, NOP], fsk=[E((429, 100, 0, 100))]); b.set_stages(0, [6] * 6); b.step(0, N); assert b.fx(0, 5013) and b.hp(1) == 1000; b.step(0, 0); assert b.hp(0) == 1000; b.step(1, 0); b.step(1, 0); assert b.hp(0) == 1000; b.step(1, 0); assert b.hp(0) == 900

def test_titan_100():
    b = mk(3532, [NOP, NOP, NOP, 38064], fsk=[st('害怕')]); b.step(0, 0); assert b.status(1, '害怕') and not b.status(0, '害怕')
    b = mk(3532, [NOP], fsk=[st('害怕')]); b.step(0, 0); assert b.status(0, '害怕')

def test_2323_2324():
    b = mk(4219, [E((2323,)), hit()], stats=BIGF, fstats=BIG); b.step(1, N); assert '致命一击' in b.log; b.step(1, N); assert '致命一击' not in b.log; b.step(0, N); b.step(1, N); assert '致命一击' in b.log
    b = mk(0, [E((2324, 50, 25))], fsk=[NOP, NOP, NOP, NOP], fstats=BIG); b.op('shield', 1, 300); b.op('cover', 1, 500); b.step(0, N); assert (b.get('shield', 1), b.get('cover', 1)) == (0, 0) and lost(b) == 400
    b = mk(0, [E((2324, 50, 25))], fsk=[NOP, NOP, NOP, NOP], fstats=BIG); [b.set('pp', 1, 1, -1, k) for k in (0, 1)]; b.op('shield', 1, 800); b.step(0, N); assert lost(b) == 600                             # 两个技能 PP 不满：+50%

def star(*sk, foe=(NOP,), **kw): return mk(4450, [*sk, *[NOP] * (4 - len(sk)), 36303], fsk=list(foe), **{'stats': BIGF, 'fstats': BIG, **kw})
def test_1894_replay():
    b = star(NOP); b.set_hp(0, 100); b.step(4, N); assert lost(b) == 300 + dealt(b) and b.hp(0) == 400 and dealt(b) > 0                                                              # 还没解析：300 真伤 + 等量恢复，自身仍是 160 威力攻击
    b = star(NOP, foe=[hit(power=80, prio=0)]); b.step(0, 0); p = b.pp(0)[4]; h = b.hp(1); b.step(4, N); near(dealt(b), int(base(80) * 1.5 * 1.5), 3); assert '#-10' in b.log and h - b.hp(1) == dealt(b)       # 再现攻击技能：用它的威力、类型，伤害 +50%（另有 1 层未来奇点给的本系加成）
    b = star(NOP, foe=[UP]); b.step(0, 0); b.set('pp', 1, 0, -1, 0); b.set('pp', 1, 0, -1, 1); b.step(4, N); assert b.stages(0) == [1] * 6 and dealt(b) == 0 and b.pp(0)[:2] == [2, 2]             # 再现属性技能：恢复自身其他技能 1 PP
    b = star(NOP); b.op('count_fx', 0, 4010, 1); b.step(4, N); assert b.hp(1) == 8700                                                                                   # 固有效果：技能无效也有

def test_2507_moon_stay():
    CTL, BLOOD, COLD = 5400, 5401, 5402
    for use in (0, 1):
        b = mk(0, [E((2507,)), NOP], 4147, [hit(power=300)], stats=(1000, 300, 200, 300, 200, 300), fstats=BIG); b.op('turns_fx', 0, 48, 20); b.set_hp(1, 900); b.step(1, 0); assert b.fx(1, COLD) and b.fx(1, BLOOD)      # 回合开始时体力较低得寒月、回合结束时较高得血月
        b.set_hp(1, 500); b.step(1 - use, N)                                            # 回合开始时寒月没有换边、两者同侧：停 3 回合
        for _ in range(4): b.set_hp(0, 900); b.set_hp(1, 8000); b.step(1, N)
        assert b.fx(1, COLD) == bool(use) and b.fx(1, BLOOD)                            # 对方同时拥有两者时使用：本场战斗不再转移；否则 3 回合后照常转移


# ───── 备选技能进随机阵容 ─────
def test_random_teams_extras():
    from seer_env import PETS, random_teams
    ids = [i for i, p in PETS.items() if p['extra_skills']]; s, _ = random_teams(300, pets=ids, weighted=False, seed=3, extras=.7); got = {(int(x[0]), int(k)) for x in s.reshape(-1, s.shape[-1]) for k in x[1:6]}
    want = {(i, k) for i in ids for k in PETS[i]['extra_skills']}; assert len(want - got) <= len(want) // 10                                # 每个备选技能基本都会出现
    for x in s.reshape(-1, s.shape[-1]):
        if x[1]: p = PETS[int(x[0])]; assert len(set(x[1:6])) == 5 and all(k not in p['extra_fifth'] for k in x[1:5])                       # 不重复；第五特训只在第五位
    s, _ = random_teams(20, pets=ids, seed=3); assert not s[..., 1:6].any()                                                               # 默认仍是默认配招


# ───── 普通备选技能补漏 ─────
def test_every_skill_is_fully_implemented():
    from seer_env.data import skill_table, SKILL_NAMES
    rare = {k for i in tail_pets() for f in ('skills', 'extra_skills', 'learn', 'fifths', 'learn_adv', 'fifths_adv', 'skills_adv') for k in PETS[i].get(f) or ()}
    assert [(int(r[0]), SKILL_NAMES.get(int(r[0]))) for r in skill_table() if r[0] > 0 and r[10] != r[20] and int(r[0]) not in rare] == []          # 收录的每个技能（含备选、只被引用的）每个效果都要有代码

def test_1078():
    b = mk(0, [E((1078, 2, 2, 1)), hit(), NOP], fsk=[NOP]); b.step(0, N); assert len(b.statuses(1)) == 2; b.op('cure', 1); b.step(2, 0); assert b.get('prio', 0) == 0
    b = mk(0, [E((1078, 2, 2, 1)), hit(), NOP], fsk=[NOP]); b.op('turns_fx', 1, 48, 5); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 0; b.step(2, 0); assert b.get('prio', 0) == 1; b.step(2, 0); assert b.get('prio', 0) == 0      # 只加属性技能，下 2 回合

def test_1214_1530():
    b = mk(0, [hit((1214, 200))], fstats=BIG); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 and lost(b) == dealt(b); b.set_status(1, '烧伤', 3); h = b.hp(1); b.step(0, N); assert b.hp(0) == 300 and h - b.hp(1) >= dealt(b) + 200
    b = mk(0, [hit((1530, 200))], fstats=BIG); b.step(0, N); assert b.get('true_taken', 1) == 0
    b = mk(2394, [hit((1530, 200))], 4354, [NOP], fstats=BIG); b.step(0, N); assert b.get('true_taken', 1) == 200                          # 地面系克制电系

def test_1689():
    for crit, d in ((0, 1), (16, 0)):
        b = mk(0, [hit((1689, 1, 1), crit=crit), NOP], fsk=[NOP, hit()], fstats=BIG); [b.set('pp', 5, 0, -1, k) for k in (0, 1)]; p = b.pp(1); b.step(0, N)
        assert b.pp(0)[:2] == [4 + d, 5 + d] and b.pp(1)[:2] == [p[0] - d, p[1] - d]

def test_1802():
    f = [hit(power=40), hit(power=300)]; b = mk(0, [E((1802, 1)), NOP], fsk=f, stats=BIGF, fstats=BIG, team=(0,)); b.step(1, 0); v = dealt(b, 1); b.step(0, 1); assert dealt(b, 1) == v; b.step(1, 1); assert dealt(b, 1) > 3 * v         # 下 1 次
    b = mk(0, [E((1802, 1)), NOP], fsk=f, stats=BIGF, fstats=BIG); b.step(1, N); b.step(0, 1); assert dealt(b, 1) > 1000 or dealt(b, 1) == base(300)                                                                               # 上回合没受到攻击伤害：无效
    b = mk(0, [NOP], fsk=[hit(power=2000), hit(power=300)], team=(0,), stats=FAST, fstats=BIG); b.step(0, 0); b.step(6, N); assert b.get('atk_last', 0) == 0                                                                    # 上回合被打的是另一只


# ───── 第 7 批独立核对改正的地方（docs/核对/第7批_F1.md、第7批_F2.md） ─────
def test_check_late_attack_buff_is_not_extended():               # 术语表“回合类效果”：当次就用上了，后出手也不多给 1 回合
    b = mk(0, [hit((1183, 2, 100), power=20), hit(power=20)], stats=(9000, 300, 200, 300, 200, 50), fstats=BIGF, fsk=[NOP]); b.set_stages(0, [0, 0, 0, 0, 0, -1])
    d = [];
    for k in (0, 1, 1): b.step(k, 0); d.append(dealt(b))
    near(d[0], 2 * d[2]); near(d[1], 2 * d[2])
    b = mk(0, [E((1183, 2, 100)), hit(power=20)], stats=(9000, 300, 200, 300, 200, 50), fstats=BIGF, fsk=[NOP]); b.set_stages(0, [0, 0, 0, 0, 0, -1]); d = []
    for k in (0, 1, 1, 1): b.step(k, 0); d.append(dealt(b))
    near(d[1], 2 * d[3]); near(d[2], 2 * d[3])                    # 属性技能后手给的：当回合用不上，仍多 1 回合

def test_check_2461_judged_when_action_starts():                 # 术语表“使用技能时”＝行动开始时，早于技能自己给的提升
    b = mk(0, [E((585, 1, 1, 1, 1, 1, 1), (2461, 5, 3)), NOP], fstats=BIG); b.step(0, N); assert b.stages(0) == [1] * 6 and lost(b) == 6000
    b.set_hp(1, 9000); b.step(1, N); assert lost(b) == 3000

def test_check_2615_own_dodge_survives_switch():                 # 自身的闪避：对手换人不失效
    b = mk(0, [E((2615, 4, 100, 31)), NOP], fsk=[hit(must=False)], stats=BIGF, fteam=(0,)); b.step(0, N); b.step(1, 6); assert b.fx(0, 2615)
    b.step(1, 0); assert b.hp(0) == 9000

def test_check_2614_submit():                                    # 臣服：造不成攻击伤害，打盔的保底也没有
    for imm in (0, 1):
        b = mk(0, [hit((2614,), power=10)]); b.set_status(0, '臣服', 3)
        if imm: b.op('count_fx', 1, 570, 1)
        b.step(0, N); assert lost(b) == 0, imm

def test_check_tree_pp_on_bench():                               # 术语表“苍茫树海”：恢复 PP 的是己方玛洛迪斯，场下也算
    b = forest(team=(0,), fsk=[NOP]); b.step(1, N); assert b.fx(0, TREE); b.step(6, N); b.set('pp', 0, 0, 0, 0); b.step(N, N); assert b.get('pp', 0, 0, 0) == 2

def test_check_kubesa_keeps_both_buffs():                        # opus1158470117083840548：实时满足即获得当回合效果，可同时拿到高体、低体
    b = mk(3741, [hit(power=20), NOP, NOP, NOP, 29246], stats=BIG, fsk=[hit(power=300, prio=1)], fstats=BIG); b.set_hp(0, 6000); b.set_hp(1, 5900); b.step(0, 0)
    assert 6000 - dealt(b, 1) < 5900; near(dealt(b), base(20) * 1.5)                                                  # 挨打后已低于对手，高体增伤仍在
    assert 200 <= b.hp(0) - (6000 - dealt(b, 1)) <= 400                                                               # 战斗阶段结束另有低体回复
    b = mk(3741, [hit(power=20), NOP], stats=BIG, fsk=[hit(power=300, prio=1)], fstats=BIG); b.set_hp(0, 6000); b.set_hp(1, 5900); b.step(0, 0); assert b.hp(0) == 6000 - dealt(b, 1)      # 没带新技能：按回合开始时算，只有高体

def test_check_2284_with_oracle():                               # 术语表“堕灵神谕”：改从诅咒类里随机且种数 +1
    want = lambda o: len(soulcurse(o)); assert (want(0), want(1)) == (2, 3)

def soulcurse(oracle):
    b = mk(0, [E((2284, 2, 250))], fsk=[NOP], fstats=BIG)
    from test_b2 import pet_type_of
    b.set('type', pet_type_of(3541), 1)                          # 双系
    if oracle: b.op('count_fx', 0, ORACLE, 9)
    b.step(0, N); s = b.statuses(1); assert not oracle or all('诅咒' in x for x in s), s; return s

def test_491_pct_not_halved():                                            # 百分比伤害不吃 491（录像 ）
    b = mk(0, [E((491, 2, 50))], fsk=[NOP]); b.step(0, N); hp = b.hp(0); b.op('pct', 0, 200); assert hp - b.hp(0) == 200, hp - b.hp(0)
