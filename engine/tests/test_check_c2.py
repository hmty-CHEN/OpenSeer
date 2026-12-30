"""第 5 批 B（fx_c2）独立核对：期望值直接由机制解析（sources/bilibili）、官方描述和时点表推出。"""
from seer_env import *
from seer_env.data import TRAITS
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE
from test_check_a import own, PID

SLOW = (1000, 300, 200, 300, 200, 50); FAST = (1000, 300, 200, 300, 200, 400); BIG = (9000, 300, 200, 300, 200, 100)
def up(b, side, n=1): b.set_stages(side, [n] * 6)
def dealt(b, side=0): return b.get('atk_dealt', side)
def taken(me_sm, fsk, **kw):
    b = own(me_sm, fsk=[fsk], **kw); b.step(N, 0); return lost(b, 0)


# ───── 怒雷神裁·雷伊 1966（官方描述 + 名词解释“雷辰”） ─────
def test_1966_only_named_skills_in_slots_1_to_4():
    b = own(1966, [hit(), 37906], fsk=[NOP]); b.step(0, N); assert b.get('v', 0, -1, 0) == 0 and b.status(1, '麻痹') == 0     # 非“雷”字技能不点亮
    b.step(1, N); assert b.get('v', 0, -1, 0) == 1 and b.status(1, '麻痹') > 0
    b = own(1966, [NOP, NOP, NOP, NOP, 37908], fsk=[NOP]); b.step(4, N); assert b.get('v', 0, -1, 0) == 0                    # 只有 1～4 号位对应雷辰


# ───── 阿克希亚 2141（cv52952828） ─────
def test_2141_bingzhou_ignores_20_percent_cut():
    g = hit(crit=16)
    b = own(2141, [g], fsk=[NOP]); up(b, 1, 1); b.set_stages(1, [0, 0, 0, 0, 1, 0]); b.op('turns_fx', 1, 599, 3, 50); b.step(0, N); a = dealt(b)
    b2 = mk(0, [g], fsk=[NOP]); b2.op('turns_fx', 1, 599, 3, 30); b2.step(0, N); assert abs(a - dealt(b2)) <= 2            # 50% 减伤只剩 30%

def test_2141_defeated():
    b = own(2141, fsk=[hit(power=900)], team=(0,)); b.set_hp(0, 1); b.op('turns_fx', 1, 679, 3); b.step(N, 0)
    assert not b.fx(1, 679) and b.status(1, '冰封') > 0
    b.step(6, N); assert not b.fx(0, 5101)                       # 对手本来有回合类：不给下一只冰呪
    b = own(2141, fsk=[hit(power=900)], team=(0,)); b.set_hp(0, 1); b.step(N, 0); b.step(6, N); assert b.fx(0, 5101)

def test_1023_heal_even_if_must_hit():                           # 节点总表 05[4]：闪避 100% 时受击即回血
    b = own(2141, [S((1023, 3, 100, 3))], fsk=[hit()], stats=SLOW); b.step(0, N); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) > 100

def test_1101_1023_like_dodge_counts_as_miss():                  # cv52952828：命中值提升不是必中，被闪避仍算 MISS（→自身死亡）
    b = own(2141, [38523], fsk=[NOP, S((1023, 3, 100, 3), must=True)], fteam=(spec(0, stats=FOE, trait='瞬杀'),), stats=SLOW)
    b.set_stages(1, [0] * 6); b.op('turns_fx', 1, 1023, 3, 100, 3, 0); b.step(0, N)
    assert b.hp(0) == 0 and b.hp(1) > 0

def test_1101_with_kill_pet_hits():
    b = own(2141, [38523], fsk=[NOP], fteam=(spec(0, stats=FOE, trait='瞬杀'),)); b.step(0, N); assert b.hp(1) == 0 and b.hp(0) > 0
    b = own(2141, [38523], fsk=[NOP]); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 1000                    # 没有秒杀特性：命中值 0


# ───── 沧岚 1014（opus936805394643157064：水王是“实际恢复体力”类月亮） ─────
def test_1014_moon_follows_actual_heal():
    b = own(1014, fsk=[NOP]); b.set_hp(0, 100); b.op('turns_fx', 0, 5125, 3); b.step(N, 0); assert b.hp(0) == 100 and b.hp(1) == 1000   # 无法恢复体力（四杀鬼囹）：不回也不扣
    b = own(1014, fsk=[NOP]); b.set_hp(0, 900); b.step(N, 0); assert b.hp(0) == 1000 and b.hp(1) == 900

def test_1014_block_next_attack_and_cap_100():
    b = own(1014, fsk=[hit(power=300), NOP]); b.step(N, N); b.op('clear_shield', 0); b.step(N, 0); b.step(N, 0); assert dealt(b, 1) == 0 and '攻击伤害 0' in b.log     # 上次受击后免疫下 1 次攻击伤害
    b = own(1014, [hit()], fsk=[NOP], fstats=BIG); d = []
    for _ in range(5): b.step(0, N); d.append(dealt(b))
    assert d[3] == d[4] and d[1] > d[0] and abs(d[3] - d[0] * 2 / 1.25) <= 3


# ───── 奥菲利娅 1940 ─────
def test_1940_star_cap_5_and_decay_heal():
    b = own(1940, fsk=[NOP], team=(0,)); b.set('v', 3, 0, -1, 1); b.set_hp(0, 100); b.step(N, N); assert b.get('v', 0, -1, 1) == 2 and b.hp(0) == 300

def test_1850_is_plain_up_and_multiplies_with_extra():          # “提升 100%”是通用增伤，与 842 的“额外提升 50%”相乘：2×1.5
    b = mk(0, [S((1850, 1, 100)), hit((842, 50))], fsk=[NOP], fstats=BIG); b.op('turns_fx', 1, 679, 3); b.step(0, N); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(1, N)
    b2 = mk(0, [hit()], fsk=[NOP], fstats=BIG); b2.step(0, N); assert abs(dealt(b) - dealt(b2) * 3) <= 4

def test_1850_stacks_additively_with_other_plain_up():          # 与另一个通用增伤（沧岚 +25%）加算：1+1+0.25
    b = own(1014, [S((1850, 1, 100)), hit()], fsk=[NOP], fstats=BIG); b.op('turns_fx', 1, 679, 3); b.step(0, N); b.step(1, N)
    assert abs(dealt(b) - base(100) * 225 // 100) <= 2


# ───── 佩特菲德 1690（opus936805394643157064：1641 按实际恢复量） ─────
def test_1641_pct_follows_actual_heal():
    b = mk(0, [hit((1641, 50, 2))], fsk=[NOP]); up(b, 0); b.set_hp(0, 100); b.op('turns_fx', 1, 679, 3); b.step(0, N); assert b.hp(0) == 100 and lost(b, 1) == dealt(b)

def test_1690_dispelled_and_attack_fix():
    b = own(1690, fsk=[S((33,))]); b.step(N, N); b.step(N, 0); assert b.status(1, '石化') > 0
    b = own(1690, [hit()], fsk=[NOP]); b.step(0, N); assert lost(b, 1) == dealt(b) + 60      # 防御、特防+1：2 级×30


# ───── 涂蝶 2046 ─────
CUR = 5109
def test_2046_colors_and_summon():
    b = own(2046, [38226], fsk=[NOP]); b.step(N, N); assert b.get('fx_a', 0, 0, CUR) == 4 and b.get('fx_a', 1, 0, CUR) == 1

def test_2391_change_heals_at_turn_end():
    b = own(2046, [S((2391, 1, 5))], fsk=[NOP]); b.set_hp(0, 100); b.set('pp', 2, 0, -1, 0); b.step(0, N); assert b.get('fx_a', 1, 0, CUR) == 5 and b.hp(0) == 432 and b.pp(0)[0] == 2


# ───── 霍德尔 1204（opus894270108712566825） ─────
def test_1204_both_branches():
    b = own(1204, fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.status(1, '害怕') > 0
    b = own(1204, fsk=[NOP]); b.step(N, N); b.op('inflict', 0, 1, 2); assert b.status(0, '烧伤') == 0

def test_1501_seed_kill_next():
    b = own(1204, [S((1501,)), hit(power=900)], fsk=[NOP], fteam=(spec(0, stats=FOE, skills=[custom_skill(5)] * 3),)); b.step(0, N); b.step(1, N); b.step(N, 6)
    assert sorted(b.pp(1)[:3]).count(0) == 2


# ───── 堕息·迹 1745（opus933855692656214018） ─────
def test_1745_first_appearance_hen():
    b = own(1745, fsk=[NOP]); b.step(N, N); assert b.fx(1, 5118)


# ───── 萨瑞卡 1474 ─────
def test_1474_stages_and_threshold():
    b = own(1474, fsk=[NOP]); b.step(N, N); assert b.stages(0)[1] == b.stages(0)[3] == b.stages(0)[4] == 1 and b.stages(1)[1] == b.stages(1)[3] == b.stages(1)[4] == -1


# ───── 百罗鬼帝 2085（opus1196947131330461698） ─────
def test_2085_only_attached_statuses_convert():
    for st, conv in (('狂暴', True), ('砥砺', True), ('山神守护', True), ('异常免疫', False)):
        b = own(2085, fsk=[NOP]); b.op('cure', 1); b.set_status(1, st, 3); b.step(N, N); assert (b.status(1, '诅咒') > 0) == conv, st

def test_2085_ignores_every_cut():                            # “可以无视所有的通用减伤，非通用减伤和固定减伤效果”
    def dmg(cursed, op=None):
        b = own(2085, [hit()], fsk=[NOP], fstats=BIG); b.set_status(1, '狂暴' if cursed else '烧伤', 3)
        if op: b.op(*op)
        b.step(0, N); return dealt(b)
    plain, base = dmg(True), dmg(False)
    for op in (('turns_fx', 1, 599, 3, 50), ('count_fx', 1, 4700, 1, 50), ('turns_fx', 1, 408, 3, 100)):   # 通用、额外减少、点数
        assert dmg(True, op) == plain and dmg(False, op) < base, op


# ───── 东辉 / 迹 / 西塔伦 / 杰洛恩 ─────
def test_1898_full_pp_converts():
    b = own(1898, [hit()], fsk=[NOP]); b.set_status(1, '烧伤', 3); b.step(0, N); assert b.status(1, '睡眠') > 0 and b.status(1, '烧伤') == 0
    b = own(1898, [hit()], fsk=[NOP]); b.set_status(1, '烧伤', 3); b.set('pp', 3, 0, -1, 0); b.step(0, N); assert b.status(1, '睡眠') == 0 and b.status(1, '失明') == 0


# ───── 费德约克 707（cv42230860） ─────
def test_707_only_next_pet():
    a, c = custom_skill(5, '物理', 100), custom_skill(6)
    b = own(707, fsk=[hit(power=900), NOP], team=(spec(0, stats=BIG, skills=[a, c]), spec(0, stats=BIG, skills=[a, c]))); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    b.step(N, N); b.step(7, N); b.step(0, 1); assert b.get('prio', 0) == 0        # 换下“下只精灵”后，第三只不继承

def test_707_two_each():
    a, c = custom_skill(5, '物理', 100), custom_skill(6)
    b = own(707, fsk=[hit(power=900), NOP], team=(spec(0, stats=BIG, skills=[a, c]),), fstats=BIG); b.set_hp(0, 1); b.step(N, 0); b.step(6, N)
    pr = []
    for k in (0, 0, 0, 1, 1, 1): b.step(k, 1); pr.append(b.get('prio', 0))
    assert pr == [2, 2, 0, 2, 2, 0]


# ───── 秒杀特性检索 ─────
def test_2569_text_search():
    b = own(2141, [38523], fsk=[NOP], foe=PID[1987]) if 1987 in PID else None
    if b: b.step(0, N); assert b.hp(0) == 0                        # 1987 魂印文字不含“秒杀/瞬杀”

# ───── 霍德尔：战斗阶段中断（opus894270108712566825：改在回合结束后判断） ─────
def test_1204_interrupted_compensates_after_decrement():
    b = own(1204, [hit(power=900)], fsk=[NOP], fteam=(0,), stats=FAST); b.step(0, 0)
    assert b.fx_turns(0, 191) == 1                                  # 回合结束后给，持续到下回合扣减点


# ───── 塔克林 1509（官方描述） ─────
def test_1509_totem_and_guards():
    b = own(1509, [hit()], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N); b.step(N, N)
    assert b.get('cover', 0) == 300 and b.get('shield', 0) == 0      # 威之庇护：回合开始 300 护罩
    b = own(1509, [hit()], fsk=[NOP]); b.set('pp', 0, 0, -1, 0); b.step(N, N); b.step(N, N); assert b.get('shield', 0) == 300   # 霸之庇护


# ───── 迹 1716、西塔伦 1841 ─────
def test_1716_first_turn_only():
    b = own(1716, [hit()], fsk=[NOP]); up(b, 1, 0); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, N); a = dealt(b)
    b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, N); assert a > dealt(b) * 2

def test_1841_reverse_or_bonus():
    b = own(1841, fsk=[NOP]); b.set_hp(0, 100); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N); assert b.stages(0)[0] == 1 and b.hp(0) == 400
    assert taken(1841, hit()) == base(100) * 75 // 100


# ───── 莫伊莱 1499 ─────
def test_1499_foe_switch_triggers_all_four():
    b = own(1499, fsk=[NOP], fteam=(0,)); b.step(N, 6); assert b.stages(0) == [1] * 6 and b.get('shield', 0) == 200 and b.get('cover', 0) == 200
    assert b.stages(1) == [-1] * 6 and 0 in b.pp(1)


# ───── 艾欧丽娅 1209 ─────
def test_1209_low_hp_bonus():
    b = own(1209, [hit()], fsk=[NOP]); b.step(0, N); a = dealt(b)
    b = own(1209, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 500); b.step(0, N)
    assert abs(dealt(b) - a * 5 // 4) <= 2 and b.hp(0) == 700 and lost(b, 1) == dealt(b) + 200


# ───── 哈肯萨 999、王之哈莫 396 ─────
def test_999_turn_damage_and_battle_end():
    b = own(999, [hit()], fsk=[NOP], fstats=BIG); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 433 and lost(b, 1) == dealt(b) + 18 + 333

def test_396_damage_cut_steps():
    assert taken(396, hit()) == int(int(base(100) * 0.25) * 0.8) or abs(taken(396, hit()) - base(100) * 0.2) <= 1
    b = own(396, fsk=[hit()]); b.set_hp(0, b.get('hpmax', 0) * 45 // 100); b.step(N, 0); assert abs(b.get('atk_taken', 0) - base(100) * 0.8) <= 1   # 低于一半后只剩限定 20%


# ───── 丽莎布布 1847 ─────
def test_1847_entwine():
    b = own(1847, [hit()], fsk=[hit()], fstats=BIG); b.step(0, N); assert b.fx(1, 5140)
    b.step(N, 0); assert b.get('atk_taken', 0) == base(100) // 2          # 持有者造成的攻击伤害 -50%


# ───── 东辉 1639 ─────
def test_1639_pink_cut_and_release():
    b = own(1639, [NOP, NOP], fsk=[NOP]); b.set('pp', 0, 0, -1, 0); b.step(N, N); b.op('fix', 0, 100); assert lost(b, 0) == 80
    b = own(1639, [NOP], fsk=[NOP]); b.set('pp', 0, 0, -1, 0); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(N, N)
    assert b.stages(1)[0] == 0 and b.hp(0) == 433 and b.pp(0)[0] == 1


# ───── 埃斯宾诺 2101（cv48942360） ─────
def test_2101_halving_by_pp_ratio():
    b = own(2101, [NOP] * 2, fsk=[NOP]); b.set('pp', 5, 1, -1, 0); b.set('pp', 5, 0, -1, 0); b.set('pp', 5, 0, -1, 1)   # 10 : 5
    b.op('fix', 0, 400); assert lost(b, 0) <= 200


# ───── 迪斯伯德 1410 ─────
def test_1410_two_branches():
    b = own(1410, fsk=[hit(power=600)]); b.step(N, 0); assert lost(b, 0) == base(600) // 2 and b.status(1, '失明') > 0
    b = own(1410, fsk=[NOP]); b.set_status(0, '烧伤', 3); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(N, N); assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0


# ───── 安卡 1992（cv42610370、opus1098753651981156377） ─────
def test_1992_burning_foe_and_pp():
    b = own(1992, fsk=[NOP]); b.set_status(1, '烧伤', 3); b.set_stages(1, [3, -2, 0, 0, 0, 0]); b.step(N, N); assert b.stages(1) == [-1, -3, -1, -1, -1, -1]
    b = own(1992, fsk=[NOP, NOP, NOP, NOP, NOP]); b.set_hp(0, 100); b.set('pp', 3, 1, -1, 4); b.set('pp', 2, 1, -1, 1); b.step(N, N)
    p = b.pp(1); assert p[4] == 2 and p[1] == 2 and p[0] == p[2] == p[3] == 2        # 第五先 -1，其余高于第五的降到相同
