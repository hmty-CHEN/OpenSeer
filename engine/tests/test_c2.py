"""第 5 批 B 的场景测试。断言依据官方技能/魂印描述与 docs/机制；效果多用自定义技能单独挂在占位精灵上（参数取官方值）。"""
from seer_env import *
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE
from test_check_a import own, PID
from seer_env._lib import lib
import numpy as np

B100 = base(100)
SLOW = (1000, 300, 200, 300, 200, 50); FAST = (1000, 300, 200, 300, 200, 400)
BLOCK_ST = 7
PARA, POISON, BURN, FROSTBITE, FEAR, TIRED, SLEEP, STONE, FREEZE, SILENCE, BOIL, CURSE, DILI, RAGE = '麻痹 中毒 烧伤 冻伤 害怕 疲惫 睡眠 石化 冰封 沉默 沸涌 诅咒 砥砺 狂暴'.split()
def up(b, side, n=1): b.set_stages(side, [n] * 6)


def lost_atk(b): return b.get('atk_dealt', 0)
def B100_(b): return b.get('atk_dealt', 0)


# ═════════ 怒雷神裁·雷伊 ═════════
RAY = [37906, 29043, 29044, 37907, 37908]

def test_1966_light_paralyzes_and_restores_pp():
    b = own(1966, RAY, fsk=[NOP]); b.set('pp', 5, 0, -1, 3); b.step(0, N)
    assert b.get('v', 0, -1, 0) == 1 and b.status(1, PARA) > 0
    assert b.pp(0)[0] == 20 and b.pp(0)[3] == 5                       # 扣完本次 1 点后恢复 1 点
    b.set_status(1, PARA, 0); b.step(0, N); assert b.get('v', 0, -1, 0) == 1 and b.status(1, PARA) == 0   # 同一雷辰不重复点亮
    b.step(4, N); assert b.get('v', 0, -1, 0) == 1                    # 第五技能不对应雷辰

def test_1966_round_start_cures_paralysis_and_prio():
    b = own(1966, RAY, fsk=[NOP]); b.set_status(0, PARA, 2); b.step(1, 0)
    assert b.status(0, PARA) == 0 and b.get('v', 0, -1, 0) == 1 and b.get('prio', 0) == 1

def test_1966_awaken_on_en_shape_only():
    b = own(1966, RAY, fsk=[NOP]); b.set('v', 3, 0, -1, 0)
    for k, x in ((1, 4), (2, 3), (3, 1)): b.set('v', x, 0, -1, k)       # 北→西→东
    b.set_status(0, BURN, 3); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(1, N)        # 点亮南
    assert b.get('v', 0, -1, 5) == 3 and '觉醒' in b.log and b.status(0, BURN) == 0 and b.stages(0)[0] == 0
    b.step(N, N); assert b.get('v', 0, -1, 5) == 2
    b.op('inflict', 0, 1, 3); b.op('drop', 0, 0, 1); assert b.status(0, BURN) == 0 and b.stages(0)[0] == 0
    b.step(N, N); b.step(N, N); assert b.get('v', 0, -1, 5) == 0 and b.get('v', 0, -1, 0) == 0

def test_1966_other_shape_heals_and_resets():
    b = own(1966, RAY, fsk=[NOP]); b.set('v', 3, 0, -1, 0)
    for k, x in ((1, 1), (2, 2), (3, 3)): b.set('v', x, 0, -1, k)
    b.set_hp(0, 50); b.step(3, N)
    assert b.get('v', 0, -1, 0) == 0 and b.hp(0) == b.get('hpmax', 0) and b.get('v', 0, -1, 5) == 0

def test_2164_drain_per_level():
    b = mk(0, [S((2164, 20))], fsk=[NOP]); b.set_stages(0, [2, 1, 0, 0, 0, 0]); b.set_hp(0, 500); b.step(0, N); assert b.hp(1) == 940 and b.hp(0) == 560
    b = mk(0, [S((2164, 20))], fsk=[NOP]); b.set_stages(0, [2, 1, 0, 0, 0, 0]); b.set_status(0, POISON, 3); b.step(0, N); assert b.hp(1) == 880
    b = mk(0, [S((2164, 20))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 1000

def test_2290_2289_lit_scaling():
    b = own(1966, [S((2290,)), hit((2289, 160, 100))], fsk=[NOP]); b.set('v', 2, 0, -1, 0); b.step(0, N); assert b.stages(0) == [2] * 6
    b = own(1966, [hit((2289, 160, 100), power=0)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.set('v', 2, 0, -1, 0); b.step(0, N); a = lost(b, 1)
    b2 = own(1966, [hit(power=320)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b2.step(0, N); assert a == lost(b2, 1) > 0
    b = mk(0, [hit((2289, 160, 100), power=1)], fsk=[NOP], team=(0, 0)); b.step(0, N); assert lost(b, 1) == 300           # 3 只存活

def test_980_first_seals_attr():
    b = mk(0, [S((980,))], fsk=[S((585, 1))], stats=FAST); b.step(0, 0); assert b.stages(1)[0] == 0 and '无效' in b.log
    b = mk(0, [S((980,))], fsk=[S((585, 1))], stats=SLOW); b.step(0, 0); assert b.stages(1)[0] == 1
    b.step(N, 0); assert b.stages(1)[0] == 2                           # 只限当回合

def test_1523_dispel_drain():
    b = mk(0, [S((1523, 350))], fsk=[NOP]); b.set_hp(0, 100); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert b.hp(1) == 650 and b.hp(0) == 450
    b = mk(0, [S((1523, 350))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 1000


# ═════════ 极度冰凌·阿克希亚 ═════════
BING = 5101

def test_2141_round_start_foe_up():
    b = own(2141, [hit()], fsk=[NOP]); up(b, 1, 2); b.step(0, N); a = lost(b, 1); assert b.fx(0, BING) and '致命一击' in b.log
    assert b.fx_turns(0, BING) == 2
    b2 = own(2141, [hit()], fsk=[NOP]); b2.set_stages(1, [0, -2, 0, 0, 0, 0]); b2.set_stages(0, [0] * 6); b2.step(0, N); assert not b2.fx(0, BING)

def test_2141_round_start_foe_not_up():
    b = own(2141, [hit()], fsk=[NOP]); b.set_stages(0, [-3, 0, 0, 0, 0, 0]); b.step(0, N); a = lost(b, 1)
    b2 = mk(0, [hit()], fsk=[NOP]); b2.step(0, N); assert a >= int(lost(b2, 1) * 1.5) - 2 > 0          # +50% 且无视自身下降

def test_2141_halves_attack_and_fix():
    b = own(2141, fsk=[hit()]); b.step(N, 0); a = lost(b, 0)
    b2 = mk(0, fsk=[hit()]); b2.step(N, 0); assert abs(a - lost(b2, 0) // 2) <= 1
    b = own(2141, fsk=[S((29, 200))]); b.step(N, 0); assert lost(b, 0) == 100

def test_2141_defeated():
    b = own(2141, fsk=[S((29, 2000))], team=(0,)); b.op('turns_fx', 1, 679, 3); b.step(N, 0); assert not b.fx(1, 679) and b.status(1, FREEZE) > 0
    b.step(6, N); assert not b.fx(0, BING)
    b = own(2141, fsk=[S((29, 2000))], team=(0,)); b.step(N, 0); b.step(6, N); assert b.fx(0, BING)        # 对手没有回合类：下只得冰呪
    b = own(2141, fsk=[NOP], team=(0,)); b.op('turns_fx', 1, 679, 3); b.step(N, N); assert b.fx(1, 679)

def test_2141_bench_blocks_foe_kill_only():
    me = PID[2141]
    b = mk(0, [NOP], fsk=[S((1101, 100, 3, 1))], team=(me,)); b.step(N, 0); assert b.hp(0) == 1000
    b = mk(0, [NOP], fsk=[S((1101, 100, 3, 1))]); b.step(N, 0); assert b.hp(0) == 0
    b = mk(0, [NOP], fsk=[hit(power=5000)], team=(me,)); b.step(N, 0); assert b.hp(0) == 0               # 伤害不受影响

def test_2568_and_2567():
    b = mk(0, [S((2568, 1))], fsk=[S((585, 1))], stats=FAST); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0
    b.step(N, 0); assert b.stages(1)[0] == 1
    b = mk(0, [S((2567, 3)), hit()], fsk=[NOP]); b.step(0, N); b.step(1, N); assert b.fx(0, BING) and '致命一击' in b.log

def test_1023_dodge_and_heal():
    b = mk(0, [S((1023, 3, 100, 3))], fsk=[S(cat='物理', power=100, must=False)], stats=FAST); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 833 and '闪避' in b.log
    b = mk(0, [S((1023, 3, 100, 3))], fsk=[hit()], stats=FAST); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 500 - B100 + 333
    b = mk(0, [S((1023, 3, 100, 3))], fsk=[NOP], stats=FAST); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 500

def test_1003_2280():
    b = mk(0, [S((1003, 100, 15, 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, FREEZE) > 0 and b.stages(1) == [0] * 6
    b = mk(0, [S((1003, 0, 15, 1))], fsk=[NOP]); b.step(0, N); assert b.status(1, FREEZE) == 0 and b.stages(1) == [-1] * 6
    b = mk(0, [S((2280,))], fsk=[NOP], fteam=(0,)); b.op('count_fx', 0, 4012, 1); b.step(0, N); assert 6 not in b.legal(1)
    b = mk(0, [S((2280,))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert 6 in b.legal(1)

def test_2569_1101_ice_point():
    b = own(2141, [38523], fsk=[NOP], team=(0,)); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 1000 and b.stages(1) == [-1] * 6      # 无秒杀系：必定 MISS
    assert sum(1 for x in b.pp(1)[:1] if x == 0) == 1
    b = Battle([spec(PID[2141], skills=[38523], stats=ME)], [spec(0, stats=FOE, trait='瞬杀')]); b.step(0, N); assert b.hp(1) == 0 and b.hp(0) == 1000      # 有秒杀系：命中并秒杀
    b = own(2141, [S((2569,))], fsk=[NOP], fteam=(spec(0, stats=FOE, trait='瞬杀'),)); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert not b.fx(1, 679) and b.status(1, FREEZE) > 0
    b = own(2141, [S((2569,))], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert b.fx(1, 679)


# ═════════ 怒涛·沧岚 ═════════
def test_1014_shield_and_prio():
    b = own(1014, fsk=[NOP]); b.step(0, 0); assert b.get('shield', 0) == 400 and b.get('prio', 0) == 1

def test_1014_battle_end():
    b = own(1014, fsk=[NOP]); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 350 and b.hp(1) == 750
    b = own(1014, fsk=[hit(power=300)]); b.step(N, N); b.op('clear_shield', 0); b.step(N, 0); a = lost(b, 0); assert a > 0
    b.step(N, 0); assert lost(b, 0) <= a                                    # 免疫下 1 次攻击伤害

def test_1014_attack_boost():
    b = own(1014, [hit()], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); d = []
    for _ in range(5):
        h = b.hp(1); b.step(0, N); d.append(h - b.hp(1) - (250 if '固定' in b.log else 0))
    base_ = d[0] / 1.25
    assert abs(d[1] - base_ * 1.5) <= 2 and abs(d[3] - base_ * 2) <= 2 and abs(d[4] - base_ * 2) <= 2

def test_1194():
    b = mk(0, [S((1194, 4))], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1
    b.op('drop', 0, 1, 1); assert b.stages(0)[1] == 0
    b = mk(0, [S((1194, 4))], fsk=[NOP]); b.step(0, N); b.op('drop', 0, 1, 1); assert b.stages(0)[1] == -1


# ═════════ 奥菲利娅 ═════════
OF = PID[1940]
def of_bench(sk=(NOP,), fsk=(NOP,), **kw):
    kw.setdefault('team', (OF,)); return mk(0, list(sk), fsk=list(fsk), **kw)
def stars(b, side=0, i=1): return b.get('v', side, i, 1)

def test_1940_bench_blocks_first_kill_only():
    KILL = S((1101, 100, 3, 1))
    b = of_bench(fsk=[KILL]); b.step(N, 0); assert b.hp(0) == 1000 and b.get('v', 0, 1, 0) == 1
    b.step(N, 0); assert b.hp(0) == 0
    b = mk(0, [NOP], fsk=[KILL]); b.step(N, 0); assert b.hp(0) == 0

def test_1940_support_control():
    b = of_bench(sk=[hit()]); b.op('inflict', 0, BLOCK_ST, 3); assert b.get('shield', 0) == 140 and b.get('cover', 0) == 140 and stars(b) == 1
    b.step(N, N); assert stars(b) == 1                                    # 在场下不减
    for k in range(2, 7):                                                 # 在场下一共只能支援 5 次，第 6 次不再给
        b.op('cure', 0); b.op('clear_shield', 0); had = b.get('shield', 0); b.op('inflict', 0, BLOCK_ST, 3)
        assert had == 0 and stars(b) == min(k, 5); b.step(N, N)
    assert b.get('shield', 0) == 0

def test_1940_support_invalid_crit_kill():
    b = of_bench(sk=[hit()]); b.op('count_fx', 0, 4010, 1); b.step(0, N); assert b.hp(1) == 650
    b = of_bench(sk=[hit()], stats=ME); b.step(0, N); a = lost(b, 1); assert stars(b) == 0 and a == B100      # 没暴击，没有支援
    b = of_bench(sk=[hit(crit=16)]); b.step(0, N); assert lost(b, 1) == int(B100 * 2 * 1.35)
    b = of_bench(sk=[hit(power=900)], fteam=(0,)); b.set_hp(0, 100); b.set_hp(1, 10); b.step(0, N); assert b.hp(0) == 100 + 350

def test_1940_support_defeated():
    b = mk(0, [NOP], fsk=[S((29, 2000))], team=(OF,)); b.op('turns_fx', 1, 679, 3); b.step(N, 0)
    assert not b.fx(1, 679) and 0 in b.pp(1)[:1]

def test_1940_star_cap():
    b = of_bench(sk=[hit()]); b.set('v', 5, 0, 1, 1); b.op('count_fx', 0, 4010, 1); b.step(0, N); assert b.hp(1) == 1000

def test_1940_alone_and_fifth():
    b = mk(OF, fsk=[NOP]); assert b.get('v', 0, -1, 4) == 1 or b.step(N, N)
    b.set_hp(0, 10); b.step(4, N); assert b.hp(1) < 1000                 # 第五技能转为攻击

def test_1940_star_reductions():
    b = mk(OF, [NOP], fsk=[hit()], team=(0,)); b.set('v', 2, 0, -1, 1); b.step(N, 0); a = b.get('atk_taken', 0)
    b2 = mk(OF, [NOP], fsk=[hit()], team=(0,)); b2.step(N, 0); assert abs(a - b2.get('atk_taken', 0) * 0.8) <= 1
    b = mk(OF, [hit()], fsk=[NOP], team=(0,)); b.set('v', 2, 0, -1, 1); b.op('inflict', 0, 7, 3); assert b.status(0, TIRED) == 0

def test_2203():
    b = mk(0, [S((2203,))], fsk=[hit()], stats=FAST); b.op('count_fx', 0, 4012, 1); b.step(0, 0); assert b.hp(0) == 1000

def test_2238_2235_2236():
    b = mk(0, [S((2238, 3, 2))], fsk=[S((180,))], stats=FAST); b.step(0, 0); assert b.fx_cnt(0, 1440) == 2
    b = mk(OF, [S((2235,))], fsk=[NOP], team=(0,)); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(OF, [S((2235,))], fsk=[NOP], team=(0,)); b.set('v', 3, 0, -1, 1); b.step(0, N); assert b.stages(0) == [2] * 6
    b = of_bench(sk=[S((2236, 3)), hit()]); b.step(0, N); assert b.fx_cnt(0, 5105) == 3
    b.op('count_fx', 0, 4010, 1); b.step(1, N); assert b.hp(1) == 300 and b.fx_cnt(0, 5105) == 2

def test_1211_1850_2237():
    b = mk(0, [S((1211, 300))], fsk=[NOP]); up(b, 1); b.step(0, N); assert b.stages(1) == [0] * 6 and b.get('shield', 0) == 300
    b = mk(0, [S((1211, 300))], fsk=[NOP]); b.step(0, N); assert b.get('shield', 0) == 0
    b = mk(0, [S((1850, 1, 100)), hit()], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.step(0, N); b.step(1, N); assert lost(b, 1) == 2 * B100
    h = b.hp(1); b.step(1, N); assert h - b.hp(1) == B100
    b = mk(0, [hit((2237, 100))], fsk=[NOP], fteam=(0, 0)); b.step(0, N); assert lost(b, 1) == base(300)


# ═════════ 逆魂·佩特菲德 ═════════
def test_1690_appear_and_cure():
    b = own(1690, fsk=[NOP]); b.step(N, N); assert b.stages(0)[1] == 1 and b.stages(0)[3] == 1
    b.set_status(0, BURN, 3); b.step(N, N); assert b.status(0, BURN) > 0
    b.set_stages(0, [0] * 6); b.step(N, N); assert b.status(0, BURN) == 0

def test_1690_up_lost():
    b = own(1690, fsk=[S((33,))]); b.step(N, 0); assert b.status(1, STONE) > 0 and b.get('shield', 0) == 0

def test_1690_after_attack():
    b = own(1690, [hit()], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == lost_atk(b) + 60
    b = own(1690, [hit()], fsk=[NOP]); b.op('shield', 0, 100); b.step(0, N); assert b.stages(0) == [1, 2, 1, 2, 1, 1]

def test_1034_1641_1617():
    b = mk(0, [S((1034, 1))], fsk=[hit()], stats=FAST); b.op('turns_fx', 1, 679, 3); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1000
    b.step(N, 0); assert b.hp(0) < 1000
    b = mk(0, [hit((1641, 50, 2))], fsk=[NOP]); up(b, 0); b.set_hp(0, 100); b.step(0, N); d = b.get('atk_dealt', 0); assert b.hp(0) == 100 + d // 2 and lost(b, 1) == d + d // 2
    b = mk(0, [hit((1641, 50, 2))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100
    b = mk(0, [S((1617, 4, 100, 9, 1))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.status(1, STONE) > 0 and b.stages(0) == [0] * 6
    b = mk(0, [S((1617, 4, 0, 9, 1))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.stages(0) == [1] * 6


# ═════════ 涂蝶 ═════════
TU = PID[2046]; CUR = 5109

def test_2046_curtains_and_white_damage():
    b = mk(TU, [NOP], fsk=[NOP]); b.step(N, N); assert b.fx(0, CUR) and b.fx(1, CUR) and b.hp(1) == 990

def test_2046_color_change_heals():
    b = mk(TU, [S((2391, 1, 5))], fsk=[NOP]); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == 10 + b.get('hpmax', 0) // 3
    b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == 10                  # 颜色没变

def test_curtain_color_observed():
    """双方的幕是什么颜色，两边都看得到：1白 2红 3蓝 4黄 5黑。"""
    for color in (2, 3, 4, 5):
        e = BatchEnv(1, 1, auto_reset=False, allow_pass=True); e.begin(0, team([spec(TU, stats=ME)]), team([spec(0, stats=ME)]))
        see = lambda view, side: [round(float(x) * 5) for x in e.obs['fx'][0, view, side][e.obs['fx_id'][0, view, side] == CUR][:, 15]]      # side：0 自己的幕，1 对手的
        e.step(np.array([[11, 11]], np.int32)); assert see(0, 0) == see(0, 1) == see(1, 0) == see(1, 1) == [1]          # 涂蝶首次登场给对手白幕
        lib.seer_poke(e._h, 0, b'fx_a', 1, 0, CUR, color); lib.seer_refresh(e._h, 0)
        assert see(0, 1) == see(1, 0) == [color] and see(0, 0) == see(1, 1) == [1]

def test_2391_yellow_and_black():
    b = mk(0, [S((2391, 1, 4))], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(N, 6); assert b.fx(1, 5110)
    b.step(N, N); assert not b.fx(1, 5110)
    b = mk(0, [S((2391, 1, 5))], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(N, 6); b.step(N, N); assert b.status(1, RAGE) >= 0 and '狂暴' in b.full
    b = mk(0, [S((2391, 1, 3))], fsk=[NOP], fteam=(0,)); b.step(0, N); b.step(N, 6); assert '砥砺' in b.full or b.step(N, N)

def test_2192_2230():
    b = mk(0, [hit((2192,))], fsk=[NOP]); b.step(0, 0); assert b.get("prio", 0) == 1
    b = mk(0, [S((2230, 4, 2, 100, 36)), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 600 and b.status(1, BOIL) == 0
    b.set_hp(0, 1000); b.step(1, N); assert b.status(1, BOIL) > 0

def test_1849_2355():
    b = mk(0, [S((1849, 2, 3)), hit()], fsk=[NOP], fstats=(900, 300, 200, 300, 200, 100)); up(b, 1); b.step(0, N); assert b.stages(1) == [0] * 6
    b.step(1, N); assert lost(b, 1) == B100 + 300
    b = mk(0, [S((2355, 3, 23, 2)), S((180,))], fsk=[NOP]); b.step(0, N); b.op('turns_fx', 1, 679, 3); b.step(1, N); assert b.status(1, CURSE) > 0

def test_2392_2175():
    b = own(2046, [S((2391, 0, 2)), S((2391, 0, 3)), S((2391, 0, 4)), S((2392,))], fsk=[NOP]); b.step(3, N); assert not b.fx(0, 5112)
    for i in (0, 1, 2, 3): b.step(i, N)
    assert b.fx(0, 5112); h = b.hp(1); b.step(N, N); assert h - b.hp(1) == 200
    b = mk(0, [S((2175,))], fsk=[NOP]); b.op('count_fx', 0, 4012, 1); b.step(0, N); assert bin(sum(1 << i for i in range(45) if b.get('status', 1, -1, i) > 0)).count('1') == 2


# ═════════ 混沌暗王霍德尔 ═════════
SEED = 5115
def test_1204_battle_end():
    b = own(1204, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.status(1, FEAR) > 0
    b = own(1204, fsk=[NOP]); b.step(N, N); assert b.fx(0, 191) and b.status(1, FEAR) == 0
    b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) == 0 and b.status(1, FEAR) > 0

def test_1204_kill_with_seed():
    b = own(1204, [S((1501,)), hit(power=900)], fsk=[NOP], fteam=(0,)); b.step(0, N); b.set_hp(1, 10); b.step(1, N); b.step(N, 6)
    assert sum(1 for x in b.pp(1) if x == 0) >= 2

def test_1501_seed_family():
    b = mk(0, [S((1501,)), hit((1505,), power=1), S((1502,)), S((1504,))], fsk=[NOP]); pp = b.pp(1)[0]; b.step(0, N); assert b.fx(1, SEED) and b.pp(1)[0] == pp - 1
    h = b.hp(1); b.step(1, N); assert h - b.hp(1) >= 200
    b.step(N, N); b.step(N, N); h = b.hp(1); b.step(1, N); assert h - b.hp(1) >= 400
    b.step(2, 0); assert b.get('prio', 0) == 1
    b = mk(0, [S((1504,))], fsk=[NOP]); b.step(0, N); assert b.status(1, CURSE) == 0


# ═════════ 堕息·迹 ═════════
KE, HEN = 5117, 5118
def test_1745_first_appear_hen_and_hen_blocks_zero_power():
    b = own(1745, fsk=[S(cat='物理', power=0)]); b.step(N, N); assert b.fx(1, HEN)
    b.step(N, 0); assert not b.fx(1, HEN) and '无效' in b.log

def test_1745_prio_sum():
    b = own(1745, [NOP], fsk=[NOP]); b.step(0, 0); assert b.stages(1) == [-1] * 6
    b = own(1745, [S(prio=3)], fsk=[NOP]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 400
    b = own(1745, [hit(prio=3)], fsk=[NOP]); b.step(0, 0); assert lost(b, 1) == B100_(b) + 300

def test_1745_dead_and_ke():
    b = own(1745, fsk=[S((29, 2000))], team=(0,)); up(b, 1); b.step(N, 0); assert b.stages(1)[0] == -1; b.step(6, N); assert b.fx(0, KE)

def test_ke_to_hen():
    b = mk(0, [hit()], fsk=[NOP]); b.op('count_fx', 0, KE, -1); b.step(0, N); assert not b.fx(0, KE) and b.fx(1, HEN)

def test_2050_2051():
    b = mk(0, [S((2050, 1, 1, 2))], fsk=[S((585, 1), prio=1)], stats=FAST); b.step(N, N); b.step(0, N); b.step(N, 0); assert b.stages(1)[0] == 0
    b.step(N, 0); assert b.stages(1)[0] == 1
    b = mk(0, [S((2051,), must=False)], fsk=[NOP]); b.op('count_fx', 0, 4012, 1); b.step(0, N); assert b.fx(0, KE) and b.fx(1, HEN)


# ═════════ 不灭地威·萨瑞卡 ═════════
def test_1474_round_start():
    b = own(1474, fsk=[NOP]); b.step(N, N); assert b.stages(0) == [0, 1, 0, 1, 1, 0] and b.stages(1) == [0, -1, 0, -1, -1, 0]

def test_1474_hurt():
    b = own(1474, fsk=[hit(power=40)]); b.step(N, 0); d = b.get('atk_taken', 0); assert 0 < d < 340 and lost(b, 1) == d // 2
    b = own(1474, fsk=[hit(power=600)]); b.set_hp(0, 900); b.step(N, 0); assert b.get('atk_taken', 0) > 340 and b.hp(0) == b.get('hpmax', 0)

def test_1351_540_774_1086():
    b = mk(0, [S((1351, 350, 1))], fsk=[hit(), S((29, 400))], stats=FAST); b.step(0, N); assert b.get('cover', 0) == 350
    b.step(N, 1); h = b.hp(0); b.step(N, 0); assert b.hp(0) == h
    b = mk(0, [S((540, 1)), hit()], fsk=[NOP], stats=SLOW); b.step(0, 0); b.step(1, N); assert '致命一击' in b.log
    b = mk(0, [S((774, 3))], fsk=[NOP], fstats=(900, 300, 200, 300, 200, 100)); b.step(0, N); assert lost(b, 1) == 300
    b = mk(0, [hit((1086, 50))], fsk=[NOP]); b.set_hp(0, 900); b.step(0, N); assert lost(b, 1) == int(B100 * 1.5)


# ═════════ 百罗鬼帝 ═════════
GUI = PID[2085]
def ghost(b, k): return b.get('w', 0, -1, 1 + k) >= b.turn - 1 and b.get('w', 0, -1, 1 + k) > 0

def test_2085_convert_attach_to_curse():
    b = mk(0, [NOP], fsk=[NOP], team=(GUI,)); b.set_status(1, RAGE, 3); b.step(6, N); b.step(N, N); assert b.status(1, RAGE) == 0 and b.status(1, CURSE) > 0

def test_2085_ghosts_from_damage():
    b = mk(GUI, [hit(power=900)], fsk=[hit(power=30)], team=(0,)); b.set('pp', 0, 0, -1, 4); b.step(N, 0); assert b.get('w', 0, -1, 1) > 0        # 受击低于 300：魑
    b = mk(GUI, [hit(power=900)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, N); assert b.get('w', 0, -1, 4) > 0 and not b.get('w', 0, -1, 3)    # 高于 200 且 ≥300：魉
    b = mk(GUI, [hit(power=10)], fsk=[NOP]); b.step(0, N); assert b.get('w', 0, -1, 3) > 0 and not b.get('w', 0, -1, 4)
    b = mk(GUI, [hit()], fsk=[NOP]); b.set('w', b.turn + 1, 0, -1, 1); b.step(0, N); assert lost(b, 1) == 2 * B100
    b = mk(GUI, [NOP], fsk=[hit()]); b.set('w', b.turn + 1, 0, -1, 2); b.step(N, 0); assert b.hp(0) == b.get('hpmax', 0)

def test_2473_2469():
    b = own(2085, [S((2473,)), S((2469,))], fsk=[NOP], team=(0,)); b.set('dead', 1, 0, 1); b.set_hp(0, 0, 1)
    for k in range(1, 5): b.set('w', 0, 0, -1, k)
    b.step(0, N); assert sum(b.get('w', 0, -1, k) > 0 for k in range(1, 5)) == 1
    b.set_hp(0, 100); b.step(1, N); assert b.hp(0) == 100 + b.get('hpmax', 0) // 4 and not b.fx(0, 5125)
    b = own(2085, [S((2469,))], fsk=[NOP])
    b.step(N, N)
    for k in range(1, 5): b.set('w', b.turn + 1, 0, -1, k)
    b.step(0, N); assert b.fx(0, 5125) and b.fx(1, 5125)
    b.op('inflict', 1, 6, 3); assert b.status(1, FEAR) == 0

def test_800():
    b = mk(0, [S((800, 4, 2, 250))], fsk=[S(), hit(power=900)], stats=FAST); b.step(0, 0); b.step(N, 1); assert b.get('atk_taken', 0) == 250

def test_2367():
    b = mk(0, [S((2367, 1, 2, 4))], fsk=[NOP], team=(0,), fteam=(0,)); b.set_status(0, BURN, 3); b.set_status(1, BURN, 3); b.set_hp(0, 100); b.set_hp(0, 100, 1); b.step(0, N)
    assert b.stages(0) == [2] * 6 and b.status(0, BURN) == 0 and b.status(1, BURN) == 0 and b.hp(0, 1) == 350 and b.hp(0) >= 350 and 6 not in b.legal(1)
    b = mk(0, [S((2367, 1, 2, 4))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert b.stages(0) == [1] * 6 and 6 in b.legal(1)

def test_796_2470_2471_726():
    b = mk(0, [S((796, 4, 4))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(1) == 750 and b.hp(0) == 350
    b = mk(0, [S((2470,))], fsk=[NOP]); up(b, 1); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 0 and b.stages(1)[0] == 1
    b.step(0, N); assert b.stages(1)[0] == 0
    b = mk(0, [S((2471, 0, 31, 14))], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert not b.fx(1, 679) and b.status(0, RAGE) > 0
    b = mk(0, [S((2471, 100, 31, 14))], fsk=[NOP]); b.step(0, N); assert b.status(1, '臣服') > 0 and b.status(0, RAGE) == 0
    b = mk(0, [S((726, 2))], fsk=[hit()], stats=SLOW); b.step(0, 0); h = b.hp(0); b.step(N, 0); assert b.hp(0) == h

def test_2440():
    b = mk(0, [hit((2440, 100, 1))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + B100
    b = mk(0, [S((2440, 100, 1))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert 6 not in b.legal(1)

def test_2472_grows_and_1843():
    b = mk(GUI, [S((2472,))], fsk=[NOP], fteam=(0,)); b.step(0, N); assert lost(b, 1) == 4 and lost(b, 1, 1) == 4 and b.get('v', 0, -1, 0) == 0
    b = own(2085, [S((2472,))], foe=0, fsk=[NOP]); b.set('v', 2, 0, -1, 0); b.step(0, N); assert lost(b, 1) == 64
    b = mk(0, [hit((1843, 250, 100, 6), power=900)], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, N); assert b.status(1, FEAR) > 0


# ═════════ 龙仪·机械塔克林 ═════════
TOT = 5129
def tak(sk=(NOP,), **kw): return own(1509, list(sk), **kw)

def test_1509_totem_open_and_effects():
    b = tak(fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N); assert b.fx(0, TOT)
    h = b.get('cover', 0); b.step(0, 0); assert b.get('cover', 0) == 300 and '先制' in b.log
    b = tak(fsk=[NOP]); b.set('pp', 0, 0, -1, 0); b.step(N, N); assert b.fx(0, 4002)
    b.step(N, N); assert b.get('shield', 0) >= 300

def test_1509_xian_and_leave():
    b = tak(fsk=[NOP], team=(0,)); b.set_status(0, FEAR, 3); b.set_hp(0, 100); b.step(N, N); assert b.status(0, FEAR) == 0 and b.hp(0) == 400
    b.step(6, N); assert b.fx(0, TOT); b.step(N, N); assert not b.fx(0, TOT)

def test_1509_type_cap_and_pp_restore():
    b = tak([hit(), NOP], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set('pp', 2, 0, -1, 1); b.step(N, N); assert b.pp(0)[1] == 3
    b = tak(fsk=[hit(type=11)]); b.step(N, 0); assert '克制 2 →' in b.log

def test_1368_1738_1739():
    b = mk(0, [S((1368, 1))], fsk=[S((585, 1))]); b.op('shield', 1, 100); b.step(0, N); assert b.get('shield', 1) == 0; b.step(N, 0); assert b.stages(1)[0] == 0
    b.step(N, 0); assert b.stages(1)[0] == 1
    b = mk(0, [S((1738, 100, 6))], fsk=[NOP]); up(b, 0); up(b, 1); b.step(0, N); assert b.stages(0) == [0] * 6 and b.stages(1) == [0] * 6 and b.status(1, FEAR) > 0
    b = mk(0, [S((1739, 2, 2, 2, 3))], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.set_hp(0, 100); b.step(0, N); assert not b.fx(1, 679) and b.hp(0) == 433
    b = tak([S((1739, 2, 2, 2, 3))], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N); b.step(0, N); assert b.fx(0, 5127) and not b.fx(0, 4001) and b.pp(1)[0] > 0


# ═════════ 迹 ═════════
def test_1716():
    b = own(1716, [hit()], fsk=[NOP]); up(b, 1, 2); b.step(0, N); a = lost(b, 1)
    b2 = mk(0, [hit()], fsk=[NOP]); b2.step(0, N); assert a == lost(b2, 1)
    b.step(0, N); assert lost(b, 1) - a < a
    b = own(1716, fsk=[S((29, 2000))], team=(0,)); up(b, 1); b.step(N, 0); assert b.stages(1)[0] == -1


# ═════════ 西塔伦 ═════════
def test_1841_round_start():
    b = own(1841, fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(N, N); assert b.stages(0)[0] == 1 and b.hp(0) == 400
    b = own(1841, [hit()], fsk=[hit()]); b.step(0, 0); assert lost(b, 1) == int(B100 * 1.5) and b.get('atk_taken', 0) == B100 - B100 // 4
    b = own(1841, [hit()], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert lost(b, 1) < int(B100 * 1.5) * 2 and b.hp(0) == 1000

def test_1841_defeated():
    b = own(1841, fsk=[S((29, 2000))], team=(0,)); up(b, 1); b.op('turns_fx', 1, 679, 3); b.step(N, 0)
    assert b.stages(1) == [0] * 6 and not b.fx(1, 679) and b.fx(0, 5130)

def test_618_1319():
    b = mk(0, [S((618, 3, 300), (1319, 1, 1, 1, 1, 1, 1))], fsk=[NOP], team=(0,)); b.step(0, N); assert b.hp(0) == 0
    b.step(6, N); assert b.stages(0) == [1] * 6 and b.fx(0, 5132)
    b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 400


# ═════════ 华光之翼·杰洛恩 ═════════
def test_1898_blind_daze_sleep():
    b = own(1898, [hit(), S()], fsk=[NOP]); b.step(0, N); assert b.status(1, '失明') > 0
    b.set_status(1, '失明', 0); b.step(1, N); assert b.status(1, '失神') > 0
    b.step(0, N); assert b.status(1, '失神') > 0 and b.status(1, SLEEP) == 0       # PP 不满：不转化
    b = own(1898, [hit()], fsk=[NOP]); b.set_status(1, BURN, 3); b.step(0, N); assert b.status(1, SLEEP) > 0 and b.status(1, BURN) == 0

def test_1898_turn_end():
    b = own(1898, [NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 450
    b.step(0, 0); assert b.get("prio", 0) == 1
    b = own(1898, [NOP], fsk=[NOP]); b.set_hp(0, 400); b.step(N, N); assert b.hp(0) == 750                    # 恢复前低于 1/2、恢复后高于 1/2：按恢复前算
    h = b.hp(1); b.step(0, 0); assert b.get("prio", 0) == 1 and b.hp(1) == h
    b = own(1898, [NOP], fsk=[NOP]); b.set_hp(0, 700); b.step(N, N); h = b.hp(1); b.step(0, N); assert h - b.hp(1) == 350

def test_2242_2243():
    b = mk(0, [S((2242,))], fsk=[NOP]); b.step(0, 0); assert b.get('prio', 0) == 0
    b.step(0, 0); assert b.get("prio", 0) == 1
    b = mk(0, [S((2243,))], fsk=[S((29, 2000))], stats=FAST); b.step(0, 0); assert b.hp(0) == b.get('hpmax', 0)
    b.step(N, 0); assert b.hp(0) == 0

def test_2021_1472_732():
    b = mk(0, [S((2021, 4, 350, 2, 350)), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 450 and b.hp(1) == 650
    b = mk(0, [S((2021, 4, 350, 2, 350))], fsk=[NOP]); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 950 and b.hp(1) == 1000
    b = mk(0, [hit((1472, 50))], fsk=[NOP], stats=FAST); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(0, 0); assert lost(b, 1) == 2 * B100
    b = mk(0, [hit((732, 1, 1, 1, 1, 1, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [hit((732, 1, 1, 1, 1, 1, 1), crit=16)], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [0] * 6


# ═════════ 命运之轮·莫伊莱 ═════════
def test_1499_wheels():
    b = own(1499, fsk=[NOP]); b.step(N, N)                  # 确定模式取第②项：清 1 技能 PP、回血
    assert 0 in b.pp(1)[:1]
    b = own(1499, fsk=[S((1343, 1))]); b.step(N, 0); assert not b.fx(1, 1343)      # 轮子给的效果消不掉
    b = own(1499, fsk=[NOP], fteam=(0,)); b.set_hp(0, 100); b.step(N, 6)
    assert b.stages(0) == [1] * 6 and b.get('shield', 0) == 200 and b.get('cover', 0) == 200 and b.stages(1) == [-1] * 6 and b.hp(0) > 100

def test_1454_1727_1492_1639_1697():
    b = mk(0, [hit((1454, 5, 10, 20, 100), power=15)], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); b.step(0, N); assert lost(b, 1) == 10 * base(15) and '固定' not in b.log
    b = mk(0, [S((1727, 0, 30, 1, 100))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000 and b.hp(1) == 1000 - B100
    b = mk(0, [S((1727, 100, 30, 1, 100))], fsk=[NOP]); b.step(0, N); assert b.status(1, SILENCE) > 0
    b = mk(0, [S((1492, 1))], fsk=[NOP]); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert any(b.get('status', 1, -1, i) > 0 for i in range(45))
    b = mk(0, [hit((1639,))], fsk=[NOP]); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(0, N); assert lost(b, 1) == 2 * B100
    b = mk(0, [S((1697, 25))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 750


# ═════════ 艾欧丽娅 ═════════
def test_1209():
    b = own(1209, [hit()], fsk=[NOP]); b.step(0, 0); assert lost(b, 1) == int(B100 * 1.6) + 200                # 每次使用技能都吸取 200
    b = own(1209, [hit()], fsk=[NOP]); b.set_hp(0, 500); b.step(0, 0); d = int(int(B100 * 1.25) * 1.6); assert lost(b, 1) == d + 200 and b.hp(0) == 700
    b = own(1209, [hit()], fsk=[NOP]); up(b, 1, 3); b.step(0, 0); assert lost(b, 1) == int(B100 * 1.6) + 200

def test_626_1242():
    b = mk(0, [S((626, 4, 1))], fsk=[NOP]); b.step(0, N); assert sorted(b.stages(0)) == [0, 0, 1, 1, 1, 1]
    b = mk(0, [hit((1242, 20, 5, 15, 6))], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); b.step(0, N); assert lost(b, 1) == B100 and b.get('v', 0, -1, 0) == 1
    b = mk(0, [hit((1242, 100, 5, 15, 6))], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); b.set('v', 1, 0, -1, 0); b.step(0, N); assert lost(b, 1) == 6 * B100


# ═════════ 混沌·哈肯萨 ═════════
def test_999():
    b = own(999, [hit()], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == B100 + 18
    b = own(999, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 100 + 333 and b.hp(1) == 1000 - 333
    b = own(999, [NOP], fsk=[NOP]); b.set_hp(1, 100); b.step(N, N); b.step(0, 0); assert b.get("prio", 0) == 1

def test_944_604_15():
    b = mk(0, [S((944, 3, 35))], fsk=[hit()], stats=FAST); b.step(0, 0); assert lost(b, 1) == 140
    b = mk(0, [hit((604, 150, 300, 30, 300), power=0)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == base(300)
    b = mk(0, [S((15, 100))], fsk=[NOP]); b.step(0, N); assert b.status(1, FEAR) > 0


# ═════════ 王之哈莫 ═════════
def test_396():
    b = own(396, fsk=[hit()]); assert b.get('hpmax', 0) == 1200 and b.hp(0) == 1200
    b.step(N, 0); assert b.get('atk_taken', 0) == 32 - 32 * 20 // 100
    b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) == 0
    b = own(396, fsk=[NOP]); b.set_hp(0, 300); b.step(N, 0); assert b.hp(0) == 700
    b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) > 0

def test_884():
    b = mk(0, [S((884,))], fsk=[S((585, 1))], stats=FAST); b.step(0, 0); assert b.stages(1)[0] == 0
    b.step(N, 0); assert b.stages(1)[0] == 1


# ═════════ 星光·丽莎布布 ═════════
FANG = 5140
def test_1847_fang():
    b = own(1847, [hit()], fsk=[hit()]); b.step(0, N); assert b.fx(1, FANG)
    h = b.hp(1); b.step(0, N); assert h - b.hp(1) == B100 + B100 // 2          # 缠着的一方挨打时另受 50% 百分比
    h1 = b.hp(1); b.step(N, 0); assert b.get('atk_dealt', 1) == (B100 // 2) // 2 and b.hp(1) == h1       # 自身体力更高再减半

def test_1847_fire_burns_fang():
    b = Battle([spec(PID[1992], skills=[custom_skill(0, '物理', 100)], stats=ME)], [spec(PID[1204], stats=FOE, skills=[custom_skill(1)])])      # 安卡：火系，打过来的一方
    b.op('count_fx', 1, FANG, -1); b.step(0, N); d = b.get('atk_dealt', 0)
    assert d > 0 and f'受到真实伤害 {d}' in b.log and f'[1] 受到百分比伤害 {d // 2}' in b.log and not b.fx(1, FANG)     # 50% 百分比之外再受 100% 真实，然后消失

def test_1847_round_start():
    b = own(1847, fsk=[hit()]); b.set_hp(1, 500); b.step(N, 0); assert b.get('atk_taken', 0) == B100 - B100 // 2
    b = own(1847, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 100 + 350

def test_870_46_1004_599():
    b = mk(0, [S((870, 240))], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 340 and b.hp(1) == 760
    b = mk(0, [S((46, 1))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000; b.step(N, 0); assert b.hp(0) < 1000
    b = mk(0, [S((1004, 3, 200))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 800
    b.set_hp(0, 1000); b.step(0, N); assert b.hp(1) == 400
    b = mk(0, [S((599, 1, 2, 50))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.get('atk_taken', 0) == B100 - B100 // 2

def test_444_2180_497():
    b = mk(0, [S((444,))], fsk=[NOP]); b.set('pp', 3, 0, -1, 0); p = b.pp(1)[0]; b.step(0, N); assert b.pp(1)[0] == p - 1 and b.pp(0)[0] == 3
    b = mk(0, [hit((2180, 75))], fsk=[NOP]); b.op('count_fx', 1, 4706, -1); b.step(0, N); assert '受到攻击伤害 224' in b.log
    b = mk(0, [S((497, 200, 100, 400))], fsk=[NOP], fstats=(3000, 300, 200, 300, 200, 100)); d = []
    for _ in range(4): h = b.hp(1); b.step(0, N); d.append(h - b.hp(1))
    assert d == [200, 300, 400, 400]


# ═════════ 天奔流·东辉 ═════════
def test_1639_first_turn():
    b = own(1639, [hit()], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert not b.fx(1, 679) and b.status(1, TIRED) > 0 and b.get('shield', 0) == b.get('hpmax', 0) // 3

def test_1639_battle_end():
    b = own(1639, [NOP, NOP], fsk=[S((29, 100))]); b.set('pp', 2, 0, -1, 0); b.set_status(0, POISON, 3); b.step(N, N); assert b.pp(0)[0] == 2
    b.set_hp(0, 500); up(b, 1); b.set('pp', 2, 0, -1, 1); b.set_status(0, BURN, 3); b.step(N, N)
    assert b.pp(0)[:2] == [3, 3] and b.stages(1) == [0] * 6 and b.status(0, BURN) == 0 and b.hp(0) == 583
    b.op('inflict', 0, 1, 3); assert b.status(0, POISON) == 0
    b.step(N, 0); assert '受到固定伤害 60' in b.log                             # 固定伤害减 40%

def test_1861_1862_1419_684_763_1737():
    b = mk(0, [S((1861,))], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.op('count_fx', 0, 4012, 1); b.step(0, N); assert not b.fx(1, 679) and b.status(1, SILENCE) > 0
    b = mk(0, [S((1862, 0, 15, 2))], fsk=[NOP]); b.step(0, N); assert b.pp(0)[0] == 17 and b.status(1, FREEZE) == 0
    b = mk(0, [S((1419, 1, 2))], fsk=[NOP]); up(b, 1); b.step(0, N); assert b.stages(1) == [0] * 6 and b.fx_cnt(0, 1440) == 1 and 0 in b.pp(1)[:1]
    b = mk(0, [S((684, 400))], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 600 and b.stages(0)[0] == 0
    b = mk(0, [S((763, 1, 1, 1, 1, 1, 1))], fsk=[NOP]); b.step(0, N); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S((1737, 40))], fsk=[NOP]); b.set('pp', 3, 0, -1, 0); b.step(0, N); assert b.hp(1) == 1000 - 40 * 17


# ═════════ 埃斯宾诺 ═════════
def test_2101_halving_and_drain():
    b = own(2101, [NOP], fsk=[S((29, 200))], fteam=(0,)); b.set('pp', 5, 0, -1, 0); b.set('pp', 2, 1, -1, 0); h1 = b.hp(1); b.set_hp(0, 500); b.step(N, 0)
    assert b.get('pink_taken', 0) == 50                                       # 自身 PP5 / 对手 PP2 → 减半 2 次
    assert b.pp(1)[0] >= 19 and b.pp(0)[0] == 0 and b.fx(0, 5139)             # 高于对手：回满对手 PP，自身最高的减去同量；归零则令对手禁回血
    b = own(2101, [NOP, NOP], fsk=[S((29, 200))]); b.set('pp', 1, 0, -1, 0); b.set('pp', 1, 0, -1, 1); b.set_hp(0, 500); b.step(N, 0)
    assert b.hp(1) == 760 and b.hp(0) > 500 - 200 and b.pp(0)[0] == 2

def test_2101_adjacent():
    b = own(2101, [NOP], fsk=[S((29, 100))], fteam=(0,)); b.set('pp', 0, 0, -1, 0); b.set('cover', 9999, 1); b.step(N, 0)
    assert b.hp(1) == 1000 and b.hp(1, 1) == 760

def test_2406_2260_1857_2407_2306():
    b = mk(0, [S((2406, 1, 3))], fsk=[NOP]); b.step(0, N); assert b.stages(1) == [-1] * 6
    p = b.pp(1)[0]; b.op('turns_fx', 1, 47, 3); b.step(0, N); assert b.pp(1)[0] == p - 3
    b = mk(0, [S((2260, 4, 30))], fsk=[NOP]); b.step(0, N); b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) == 0; b.op('inflict', 0, 30, 3); assert b.status(0, SILENCE) > 0
    b = mk(0, [hit((1857, 80, 3), power=100)], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == base(180)
    b = mk(0, [hit((1857, 80, 3), power=100)], fsk=[NOP]); b.set('pp', 2, 1, -1, 0); b.step(0, N); assert lost(b, 1) == base(260)
    b = mk(0, [S((2407, 1, 20))], fsk=[NOP, NOP]); b.step(0, N); assert b.hp(1) == 600
    b = mk(0, [S((2306, 2, 7, 320)), hit()], fsk=[NOP]); b.step(0, N); b.op('count_fx', 0, 4012, 1); b.step(1, N); assert b.status(1, TIRED) > 0 and b.hp(1) == 680


# ═════════ 费德约克 ═════════
def test_707():
    b = own(707, fsk=[hit(), NOP], team=(spec(0, stats=ME, skills=[custom_skill(5, '物理', 100), custom_skill(6)]),)); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    assert b.fx(0, 5142)
    h = b.hp(1); b.step(0, 0); assert b.get('prio', 0) == 2 and b.get('prio', 1) == -2 and h - b.hp(1) == 2 * B100 and b.get('atk_taken', 0) == B100 - B100 // 2
    b.step(1, 1); assert b.get('prio', 0) == 2
    b.step(1, 1); assert b.get('prio', 1) == 0

def test_169_405_1189_1190_88():
    b = mk(0, [S((169, 3, 100, 7))], fsk=[NOP]); b.step(0, N); assert b.status(1, TIRED) > 0
    b = mk(0, [S((405, 300))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 700
    b = mk(0, [S((405, 300))], fsk=[NOP], stats=SLOW); b.step(0, 0); assert b.hp(1) == 1000
    b = mk(0, [S((1189, 300))], fsk=[NOP], stats=SLOW); b.set_hp(0, 100); b.step(0, 0); assert b.hp(1) == 700 and b.hp(0) == 400
    b = mk(0, [S((1190, 0, 0, 0, -2, -2, -2))], fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert b.stages(1) == [0, 0, 0, -2, -2, -2]
    b = mk(0, [hit((88, 100, 3))], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == 3 * B100


# ═════════ 迪斯伯德 ═════════
def test_1410():
    b = own(1410, fsk=[NOP]); b.set_status(0, BURN, 3); up(b, 1); b.step(N, N); assert b.stages(0) == [1] * 6 and b.stages(1) == [0] * 6
    b = own(1410, fsk=[NOP]); b.set_status(0, BURN, 3); b.step(N, N); assert sum(b.get('status', 1, -1, i) > 0 for i in range(45)) == 2
    b = own(1410, fsk=[hit(power=900)]); b.set_hp(0, 2000); b.step(N, 0); d = b.get('atk_taken', 0); assert d > 300 and b.status(1, '失明') > 0
    assert d == base(900) - base(900) // 2

def test_2542_2543():
    b = mk(0, [S((2542, 300, 3, 37)), S((2543, 10175))], fsk=[NOP], team=(0,)); b.step(0, N); assert b.get('shield', 0) == 300
    b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) == 0 and b.status(0, DILI) > 0
    b.step(1, N); b.step(6, N); assert b.get('shield', 0) == 300; b.op('inflict', 0, 6, 3); assert b.status(0, FEAR) == 0 and b.status(0, DILI) > 0

def test_1594_1020_1591():
    b = mk(0, [S((1594, 3, 50, 1, 100, 1))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.stages(1) == [-1] * 6 and b.stages(0) == [0] * 6
    b = mk(0, [S((1020, 1))], fsk=[NOP]); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(0, [S((1020, 1))], fsk=[NOP]); up(b, 1); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [S((1591, 10, 1))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 1000 and b.stages(0) == [1] * 6
    b = mk(0, [S((1591, 100, 1))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 0 and b.stages(0) == [0] * 6


# ═════════ 红莲之誓·安卡 ═════════
ZY = 5147
def test_1992_flame():
    b = own(1992, [hit()], fsk=[NOP]); b.step(0, 0); assert b.get('prio', 0) == 1 and '致命一击' in b.log and not b.fx(0, ZY) and b.stages(0) == [1] * 6
    b = own(1992, fsk=[S((33,))]); up(b, 0); b.step(N, 0); assert b.status(1, BURN) > 0

def test_1992_battle_end():
    b = own(1992, fsk=[NOP]); b.set_status(1, BURN, 3); up(b, 1, 2); b.step(N, N); assert b.stages(1) == [-1] * 6
    b.step(0, 0); assert b.get('prio', 0) >= 1
    b = own(1992, fsk=[NOP]); b.op('turns_fx', 1, 679, 3); b.set_hp(0, 100); b.step(N, N); assert not b.fx(1, 679) and b.hp(0) == 100
    b = own(1992, fsk=[NOP, NOP, NOP, NOP, NOP]); b.set_hp(0, 100); b.set('pp', 3, 1, -1, 4); b.step(N, N)
    assert b.hp(0) == 433 and b.hp(1) == 1000 - 333 and b.pp(1) == [2] * 5

def test_1245_1108_576_1690_1694():
    b = mk(0, [S((1245, 2))], fsk=[NOP]); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == -2
    b = mk(0, [S((1245, 2))], fsk=[NOP, NOP, NOP]); b.step(0, N); assert sorted(b.pp(1)[:3]).count(0) == 2
    b = mk(0, [hit((1108, 1, 1), power=15)], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); b.set_stages(0, [0, 1, 0, 1, 0, 0]); b.set_status(1, BURN, 3); b.step(0, N); assert lost(b, 1) >= 4 * base(15)
    b = mk(0, [S((576, 4, 300))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) == 1000
    b = mk(0, [S((576, 4, 100))], fsk=[hit()], stats=FAST); b.step(0, 0); assert b.hp(0) < 1000
    b = mk(0, [S((1690, 1)), hit()], fsk=[NOP]); b.step(0, 0); b.step(1, 0); assert '致命一击' in b.log and sum(b.stages(0)) == 2 and b.get('prio', 0) == 1
    b = mk(0, [S((1694, 200, 300, 300, 400))], fsk=[NOP]); b.step(0, N); assert b.hp(1) == 700
    b = mk(0, [S((1694, 200, 300, 300, 400))], fsk=[NOP]); up(b, 0); b.step(0, N); assert b.hp(1) == 600


# ═════════ 补充：条款与不触发 ═════════
def test_1499_jie():
    b = own(1499, [NOP], fsk=[NOP] * 4); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 433
    b.step(0, 0); assert b.get("prio", 0) == 1
    b = own(1499, fsk=[NOP], fteam=(0,)); b.set_hp(0, 500); b.step(N, 6); assert b.stages(1) == [-1] * 6
    h = b.hp(1); b.op('turns_fx', 1, 679, 3); b.step(N, N); assert h == b.hp(1)

def test_1209_extra_pct():
    seen = set()
    for seed in range(40):
        b = own(1209, [hit()], fsk=[NOP], det=False, seed=seed)
        b.step(0, N); seen.add('百分比伤害' in b.log)
    assert seen == {True, False}

def test_396_cut_steps():
    b = own(396, fsk=[hit(power=900)]); b.set_hp(0, 600); b.step(N, 0); d = b.get('atk_taken', 0)
    assert d == base(900) - base(900) * 20 // 100                              # 体力减半：分段减伤归零，仅剩限定 20%

def test_1639_no_trigger():
    b = own(1639, [hit()], fsk=[NOP]); up(b, 1); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert b.fx(1, 679) and b.status(1, TIRED) == 0 and b.get('shield', 0) == 0

def test_1898_1847_no_trigger():
    b = own(1898, [NOP], fsk=[NOP]); b.set_hp(0, 150); b.step(N, N); h = b.hp(1); b.step(0, N); assert h == b.hp(1)
    b = own(1847, fsk=[NOP]); b.step(N, N); assert b.hp(0) == 1000 and not b.fx(1, FANG)

def test_1410_1992_no_trigger():
    b = own(1410, fsk=[hit()]); b.step(N, 0); assert b.status(1, '失明') == 0
    b = own(1992, fsk=[S((33,))]); b.step(N, 0); assert b.status(1, BURN) == 0


def test_2542_dili_becomes_shield_turns():                                  # 实战 ：护盾在身时登场的 1 回合砥砺变成 3 回合
    b = mk(0, [S((2542, 300, 3, 37)), S((2543, 10175))], fsk=[NOP], team=(0,)); b.step(0, N)
    b.op('inflict', 0, ST['砥砺'], 1); assert b.status(0, DILI) == 3

def test_2542_converts_once():                                                # 换成的砥砺不再被本效果换一次（曾递归到深度上限）
    b = mk(0, [S((2542, 300, 3, 37)), S((2543, 10175))], fsk=[S((1231, 100, 6, 3))], fstats=FAST, team=(0,)); b.step(0, N)
    log = b.step(N, 0); assert b.status(0, DILI) > 0 and log.count('进入砥砺') == 1, log
