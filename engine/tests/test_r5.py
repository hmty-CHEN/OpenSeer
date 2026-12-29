"""第二轮复核（ops 组：fx_a1～a4、adv、b1 上一轮标“抽查”的精灵）。"""
from seer_env import *

FAST, SLOW = [800, 300, 300, 300, 300, 300], [800, 300, 300, 300, 300, 100]


def atk(i, eff=(), power=60, cat='物理', **kw): return custom_skill(i, cat, power, effects=list(eff), **kw)
def nop(i, eff=()): return custom_skill(i, '属性', 0, effects=list(eff))


# 雷伊的觉醒状态“无视对手先制等级”（术语表“觉醒状态”）
def test_2146_awake_ignores_foe_prio():
    b = Battle([spec(4946, stats=FAST, skills=[atk(0)])], [spec(0, stats=SLOW, skills=[atk(1, prio=3)])], det=True, seed=1)
    b.set('v', 4, 0, -1, 0)          # 4 颗点亮的雷辰，回合结束进入觉醒
    b.step(0, 0)
    b.step(0, 0)
    assert b.get('first') == 0


# 天启星魂魂印 1879：“物理攻击技能使用后吸取对手其双防值总和30%的体力”，不要求命中
def test_1879_physical_drain_without_hit():
    b = Battle([spec(4677, stats=FAST, skills=[atk(0, must=False)])], [spec(0, stats=SLOW, skills=[nop(1, [(426, 3, 100)])])], det=True, seed=1)
    b.step(0, 0)                     # 对手本回合开闪避（后出手）
    h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) == 180        # (300+300)*30%


# 盖亚：轨迹逆转后倒序衍化（术语表“轨迹”“默认遵循此轨迹正序进行”；opus1070172637509976069“逆向循环”）
def test_1967_reversed_order():
    b = Battle([spec(4766, stats=SLOW, skills=[nop(0, [(2294,)])])], [spec(0, stats=FAST, skills=[nop(1)])], det=True, seed=1)
    b.set('v', 1, 0, -1, 1)
    b.step(0, 0)
    assert b.get('v', 0, -1, 0) == 2


# 米修莉魂印 1999：攻击技能“使用后”吸取对手最大体力的 50%，不要求命中
def test_1999_drain_without_hit():
    b = Battle([spec(4808, stats=SLOW, skills=[atk(0, must=False)])], [spec(0, stats=FAST, skills=[custom_skill(1, '属性', 0, effects=[(426, 3, 100)], prio=20)])], det=True, seed=1)
    b.step(0, 0)                     # 对手先开闪避，攻击未命中
    assert b.hp(1) == 400            # 仍吸取对手最大体力的 50%


# 无极圣武魂印 2009：“对手没有武诛则使用后为对手附加……武诛”，不要求命中
def test_2009_wuzhu_without_hit():
    b = Battle([spec(4800, stats=SLOW, skills=[atk(0, must=False)])], [spec(0, stats=FAST, skills=[custom_skill(1, '属性', 0, effects=[(426, 3, 100)], prio=6)])], det=True, seed=1)
    b.set('v', 3, 0, -1, 0)
    b.step(0, 0)                     # 登场挂的武诛在本次攻击后被消除
    assert not b.fx(1, 4162)
    b.step(0, 0)                     # 对手仍在闪避，攻击未命中
    assert b.hp(1) == 800 and b.fx(1, 4162)


# “技能无效时”包含被闪避（术语表“闪避”：被闪避的攻击计为无效）
def _dodged(eff, hp=100):
    b = Battle([spec(0, stats=SLOW, skills=[atk(0, eff, must=False)])], [spec(0, stats=FAST, skills=[custom_skill(1, '属性', 0, effects=[(426, 3, 100)], prio=6)])], det=True, seed=1)
    b.set_hp(0, hp)
    b.step(0, 0)
    return b


def test_2570_on_dodge():
    assert _dodged([(2570,)]).hp(0) == 800


def test_1803_on_dodge():
    assert _dodged([(1803,)]).hp(0) == 100 + 266 * 2


def test_2269_on_dodge():
    assert not _dodged([(2269,)]).fx(1, 426)


def test_2501_on_dodge():
    assert _dodged([(2501,)]).hp(1) < 800


# 1801“若上回合自身未受到攻击伤害”：对任何持有该技能的精灵都要看上回合
def test_1801_after_being_hit():
    b = Battle([spec(0, stats=SLOW, skills=[nop(0, [(1801, 3)])])], [spec(0, stats=FAST, skills=[atk(1)])], det=True, seed=1)
    b.step(0, 0)
    assert b.hp(1) == 800 - 266          # 第一回合：没有上回合受击
    b.step(0, 0)
    assert b.hp(1) == 800 - 266          # 上回合受过攻击伤害，不再附加
