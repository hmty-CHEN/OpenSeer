"""第三轮交叉复核（ops：第 2 组前 14 只）。"""
from seer_env import *
from test_j2 import vs, attr, phy, N

DEF_IX = 1


# 4657 魂印 1859“自身使用必中攻击技能时……触发灼掠之刃”：由效果给出的必定命中（2197）也算
def test_1859_blade_with_granted_must_hit():
    b = vs(4657, my_skills=[attr(0, eff=[(847, 200), (1342, 200)]), custom_skill(1, '物理', 40, must=False, effects=[(2197,), (2424,)])])
    b.step(0, 0); b.step(1, 0)
    assert b.status(1, '焚烬')


# 3156 魂印 1819“每解除一方自身抵挡 1 次对手的攻击”：抵挡只挡伤害，对手技能仍命中
def test_1819_block_not_immune():
    b = vs(3156, [custom_skill(0, '物理', 80, effects=[(5, DEF_IX, 100, -1)])], adv=1, fstats=[800, 300, 300, 300, 300, 100])
    hp = b.hp(0); b.step(0, 0)
    assert b.hp(0) == hp and b.stages(0)[DEF_IX] == -1
