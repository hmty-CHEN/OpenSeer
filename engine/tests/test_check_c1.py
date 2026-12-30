"""第5批 A 的独立核对：期望值直接由资料推出，出处写在注释里。按热度排列。"""
from seer_env import *
from seer_env.data import team as _team
from test_c1 import (E, hit, spe, mk, base, dmg, has, S, NOP, BUFF, TURNS, SEAL_ATTR, N, ME, FOE, FAST,
                     PARA, POISON, BURN, FEAR, SLEEP, STONE, FREEZE, ATK, DEF, SPD, SPEED)
from test_b1 import tid

LOW = (1000, 300, 200, 300, 200, 50)


def alld(b, side):
    return 1000 - b.hp(side)


# ───── 蒂朵 4377（0.582）：魂印描述、流程表 11[117]；无机制解析 ─────
def test_tiduo_keeps_existing_field_and_stage_turns():
    b = mk(4377, [NOP]); b.step(N, N); left = b.fx_turns(0, 5000); b.step(N, N); assert b.fx_turns(0, 5000) == left - 1   # 持续 5 回合，扣一次
    assert left == 4
    for _ in range(4): b.step(N, N)
    assert not has(b, 0, 5000)


# ───── 腐坏幽魔·克劳里菲 4633（0.545）：cv34971216、术语表“未触发” ─────
def test_klo_not_triggered_includes_condition_false():
    # “若自身处于能力下降状态则令对手寄生，未触发则恢复200点体力”；未触发 = 前置结果没有发生（术语表、写效果.md：含前提不成立）
    b = mk(4633, [NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 300
    b = mk(4633, [NOP], fsk=[NOP]); b.set_hp(0, 100); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, 0); assert b.status(1, '寄生') > 0 and b.hp(0) <= 100 + 125


def test_klo_513_after_2165():
    # 技能效果按描述顺序结算（节点总表 03[327]）：先把对手的烧伤转给自己，再判“处在烧伤时威力翻倍”
    b = mk(0, [spe(100, (2165, 300), (513,))]); b.set_status(0, '异常免疫', 0); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert dmg(b, 1) == base(100) * 2 and b.status(0, '烧伤') == 0      # 2026-12-28 第三批：早期“威力翻倍”是伤害翻倍


# ───── 混沌魔尊 3683（0.524）：魂印描述；无机制解析 ─────
def test_mozun_no_buff_on_miss():
    b = mk(3683, [hit(100, must=False)], stats=LOW); b.set_stages(0, [0, 0, 0, 0, 0, -6]); b.step(N, N); b.step(0, N)
    assert dmg(b, 1) == 0 and b.get('w', 0, -1, 0) == 0


# ───── 莱布缇 4902（0.45）：魂印、技能 38389 描述 ─────
def test_laibu_1668_counts_foe_lost_pp():
    # “附加对手当前已损失技能PP值总和×10的固定伤害”（同款措辞 2261 为对手的 PP；自身的写作“附加自身…”1737）
    b = mk(0, [E((1668, 10))], fsk=[NOP, hit()]); b.set('pp', 1, 1, -1, 0); n = b.get('ppmax', 1, -1, 0) - 1; b.step(0, N); assert alld(b, 1) == n * 10
    b = mk(0, [E((1668, 10)), NOP], fsk=[NOP]); b.set('pp', 0, 0, -1, 1); b.step(0, N); assert alld(b, 1) == 0      # 自己损失的 PP 不算


# ───── 天堂极龙兽 4921（0.403）：opus1223299882415030305 ─────
def test_tiantang_resist_slot_order():
    # “异常状态抗性的1/2/3号位”是这只精灵自己配的抗性栏：控制类、弱化类各自从上往下数
    def dragon(res):
        a = [spec(4921, stats=ME, status_res=res)]; return Battle(a, [spec(0, stats=FOE)])
    for res, st, what in (({'睡眠': 1, '石化': 1, '害怕': 1}, '睡眠', 1), ({'睡眠': 1, '石化': 1, '害怕': 1}, '石化', 2), ({'睡眠': 1, '石化': 1, '害怕': 1}, '害怕', 3),
                          ({'中毒': 1, '失明': 1, '烧伤': 1}, '中毒', 1), ({'中毒': 1, '失明': 1, '烧伤': 1}, '烧伤', 3)):
        b = dragon(res); b.set('pp', 0, 0, -1, 0); b.op('inflict', 0, st_id(st), 3)
        assert (b.pp(0)[0] > 0) == (what == 1), (st, what)
        assert has(b, 0, SEAL_ATTR) == (what == 2), (st, what)
        assert has(b, 0, 4306) == (what == 3), (st, what)


def st_id(n):
    from seer_env.data import ST
    return ST[n]


def test_tiantang_default_slots():
    # 没配抗性时按解析图示：控制 害怕/焚烬/冰封，弱化 烧伤/中毒/失明
    b = Battle([spec(4921, stats=ME)], [spec(0, stats=FOE)]); b.op('inflict', 0, POISON, 3); assert has(b, 0, SEAL_ATTR)


def test_tiantang_hpmax_and_battle_end():
    # 开局体力上限 -20%、其他能力 +等量；战斗阶段结束恢复最大体力（含临时上限）的 1/4
    b = mk(4921, [NOP]); assert b.get('hpmax', 0) == 800 and b.get('st', 0, -1, 0) == 500
    b.step(N, N); assert b.get('hpmax', 0) == 1000                                     # 溢出 200 全部转为临时上限（不超过记录值 800）
    b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 100 + 1000 // 4 * 5 // 4       # 第二次提升 1/4（按 ×5/4 解释，见近似记录）


# ───── 黄月英 4971（0.362）：opus1275248946367692807、术语表天机/变天机 ─────
def test_yueying_variable_tianji_usable():
    # “变天机：自身PP值最高的攻击技能可以响应天机的效果且忽略效果条件”。回合数含当回合：原有 1 点 +1 点 → 2 回合，下回合可用、再下回合没有
    b = mk(4971, [E((2624,)), hit(10)], fsk=[hit(100, type=tid(1)), hit(100, type=tid(2))]); b.set('w', 1, 0, -1, 1)
    b.step(0, N); b.step(1, 0); assert b.hp(0) == 1000 and b.status(1, '害怕') > 0; assert b.get('w', 0, -1, 2) == 0


# ───── 始皇帝·嬴政 4468（0.343） ─────
def test_yingzheng_appear_bonus_on_foe_switch():
    b = mk(0, [NOP], team=(4468,), fteam=(0,)); b.step(N, 6); b.step(6, N); assert b.get('v', 0, -1, 1) == 4 + 1      # 上回合对手主动切换 +4，本回合对手未用技能 +1
    b = mk(0, [NOP], team=(4468,), fteam=(0,)); b.step(N, N); b.step(6, N); assert b.get('v', 0, -1, 1) == 2 + 1


# ───── 倪克斯 4329（0.305） ─────
def test_nyx_cuts_pink():
    b = mk(4329, [NOP], fsk=[E((1772, 15))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(N, 0); assert '受到固定伤害 15' in b.log


# ───── 霍光 4515（0.292）：术语表形态与北冥狂刃 ─────
def test_huoguang_wuwang_floor():
    # 无罔：克制倍数至少 1，持有狂刃时翻倍
    for mad, k in ((0, 1), (3, 2)):
        b = mk(4515, [hit(100, type=tid(1))], foe=0); b.set('v', 2, 0, -1, 2); b.set('v', mad, 0, -1, 0); b.set('v', 0, 0, -1, 1)
        b.step(0, N); assert dmg(b, 1) >= base(100) * 2 * k


# ───── 重生之翼 2987（0.277）：cv41134800 ─────
def test_chongsheng_keeps_layers_on_switch():
    b = mk(2987, [NOP], team=(0,)); b.set('v', 4, 0, -1, 0); b.step(6, N); b.step(5, N); assert b.get('v', 0, -1, 0) == 4


# ───── 斯布林蒂 4600（0.233）：cv31074633 ─────
def test_sibulin_own_link_spent_last():
    # 并列时扣在场这只自己的 1 级（2026-12-28 实战图标 79）
    b = mk(4600, [NOP], team=(0, 0), fsk=[hit(10)]); b.step(N, N); b.step(6, 0); a = b.get('fx_a', 0, 0, 5019)
    b.step(N, 0); assert b.get('fx_a', 0, 0, 5019) == a - 1


def test_sibulin_link_spends_lowest():
    # 术语表“未来链接”：取带链接精灵里被克制系数最低的那只（含挨打这只），扣的也是它的（图标 79）
    b = mk(4600, [NOP], team=(0, 5000), fsk=[hit(10, type=1)]); b.step(N, N); b.step(6, 0); a = b.get('fx_a', 0, 0, 5019)
    b.step(N, 0); assert b.get('fx_a', 0, 0, 5019) == a


# ───── 幻影蝶 2724（0.222）：cv28561752 ─────
def test_butterfly_no_guard_after_switch_out():
    b = mk(2724, [NOP], team=(0,), fsk=[hit(900)]); b.step(N, N); b.step(6, N); b.step(5, 0); assert b.get('dead', 0) == 1        # 免死下场不保留


# ───── 星光·魔焰猩猩 4649（0.203） ─────
def test_orangutan_special_uses_own_hp():
    # “附加自身最大体力1/3的百分比伤害”
    b = mk(4649, [spe(10)], fstats=(1500, 300, 200, 300, 200, 100)); b.step(0, N); assert 1500 - b.hp(1) == dmg(b, 1) + 333


# ───── 鬼神无双·吕布 3940（0.189） ─────
def test_lvbu_surge_once():
    b = mk(3940, [NOP]); b.set_hp(0, 200); b.step(N, N); assert b.fx_cnt(0, 5032) == 3
    for _ in range(3): b.step(0, N)
    b.set_hp(0, 200); b.step(N, N); assert not has(b, 0, 5032)


# ───── 大威势明王 3237（0.168） ─────
def test_mingwang_threshold():
    b = mk(3237, [NOP], fsk=[NOP]); b.set_hp(0, 100); b.op('fix', 0, 100); assert b.hp(0) == 0                       # 被击败才结算对手 1 血
