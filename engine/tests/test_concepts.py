"""按通用概念横向排查（2026-12-28）查出的漏洞：登场时与出战时、无法提升时的吸取和反转、封回血的范围。"""
from seer_env import *
from seer_env import custom_skill

N = 11
ME = (1000, 300, 200, 300, 200, 300)
FOE = (1000, 300, 200, 300, 200, 100)

def noup(effects):
    """对手换上混沌魔君索伦森(728)：登场消除我方强化成功，2 回合内我方“无法处于能力提升状态”。"""
    atk = custom_skill(0, '物理', 1, effects=effects)
    b = Battle([spec(0, skills=[atk, custom_skill(1)], stats=ME)],
               [spec(0, skills=[custom_skill(2)], stats=FOE), spec(3414, skills=[custom_skill(3)], stats=FOE)])
    b.set_stages(0, [1, 0, 0, 0, 0, 0])
    b.step(1, 6)
    if not b.fx(1, 4521):
        b.step(1, N)
    assert b.fx(1, 4521), '前置：无法提升效果应在场'
    return b

def test_steal_up_under_no_up():
    """名词 434/能力提升状态：无法进行能力提升的发起者无法进行吸取（对手的强化应原样保留）。"""
    b = noup([(859, 100)])          # 吸取对手能力提升状态
    b.set_stages(0, [0, 0, 0, 0, 0, 0]); b.set_stages(1, [0, 2, 0, 0, 0, 0])
    b.step(0, N)
    assert b.stages(0)[1] == 0, ('我方不应获得提升', b.stages(0))
    assert b.stages(1)[1] == 2, ('吸取应失败，对手强化保留', b.stages(1))

def test_reverse_down_under_no_up():
    """处于“无法处于能力提升状态”时，反转自身能力下降不应得到能力提升。"""
    b = noup([(1054, 6)])           # 反转自身能力下降，成功则令对手害怕
    b.set_stages(0, [0, -2, 0, 0, 0, 0]); b.set_stages(1, [0, 6, 0, 0, 0, 0])        # 对手防御+6，避免索伦森压制遮住结果
    b.step(0, N)
    assert b.stages(0)[1] <= 0, ('不应反转出能力提升', b.stages(0))

def test_skill_heal_block_covers_soulmark_heal():
    """名词 405（官方 2026-01-10）：行动开始到结束，“所有体力恢复效果”减少 100%，魂印在行动中的回血也算。"""
    a = [spec(3550, skills=[custom_skill(0, '物理', 1)], stats=FOE)]                       # 天启帝君：攻击后按对手场下存活数回血
    foe = [spec(0, skills=[custom_skill(1, effects=[(679, 3)])], stats=ME), spec(0, stats=ME)]
    b = Battle(a, foe)
    b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 100, ('行动中的魂印回血应被挡住', b.hp(0))

SKILL, SWITCH2, POTION = 0, 6, 12                                 # 动作号：第 1 技能、换到第 2 只、修的神奇药水（解除异常）

def game():
    nop = custom_skill(0)
    mine = [spec(0, skills=[nop]), spec(4589, skills=[nop])]        # 第 2 位是文森特
    return Battle(mine, [spec(0, skills=[nop])] * 2)                 # host=0：己方先操作

def test_1864_control():                                             # 对照：对手只用空技能时烧伤确实挂得上（应当通过）
    b = game(); b.step(SWITCH2, SKILL)
    assert b.status(1, '烧伤') > 0

def test_1864_appear_after_potion():
    b = game(); b.step(SWITCH2, POTION)                                    # 己方换上文森特，对手同回合嗑药
    assert b.status(1, '烧伤') > 0, '登场时晚于药剂，烧伤不应被当回合的药解掉'

def test_1864_appear_after_double_switch():
    b = game(); b.step(SWITCH2, SWITCH2)                                         # 双方同回合换人
    assert b.status(1, '烧伤') > 0, '登场时应作用于对手换上来的精灵，不是已经离场的那只'



def test_no_attack_damage_comes_before_block():
    """12 节点 30（无法造成伤害）早于 31（挡伤）：被臣服、封攻的一方打上反伤盔、转盾盔，对方拿不到伤害。"""
    nop, atk = custom_skill(0), custom_skill(1, '物理', 200)
    for eff, back in (((816, 1), True), ((1011, 4, 100), True), ((1768, 1, 9999), False)):
        def run(submit):
            b = Battle([spec(0, skills=[nop, atk], stats=(3000, 300, 200, 300, 200, 300))], [spec(0, skills=[nop, custom_skill(2, effects=[eff])], stats=(3000, 300, 200, 300, 200, 100))])
            b.step(0, 1)
            if submit: b.op('inflict', 0, 31, 3)
            h = b.hp(0); b.step(1, 0); return h - b.hp(0) if back else b.get('shield', 1)
        assert run(False) > 0 and run(True) == 0, eff
