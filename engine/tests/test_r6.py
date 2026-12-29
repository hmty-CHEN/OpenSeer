"""r6 复核：公共效果（fx_c0、g1、g2）和 1809 护盾失效的场景测试，断言来自官方描述。复用 test_common 的 duel。"""
from seer_env import *
import importlib.util, pathlib
def _load(name):
    sp = importlib.util.spec_from_file_location('_r6_' + name, pathlib.Path(__file__).with_name(name + '.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
C = _load('test_common'); duel, FA, H, N = C.duel, C.FA, C.H, C.N
E2 = _load('test_e2')

def test_1809_three_commands_void_shield_effects():
    # “对手护盾效果失效”含护盾的附加效果（官方 2026-03-06 修复）：1326 的“处于护盾状态时翻倍”在 3 道时不生效
    up = E2.S((1326, 1))
    b = E2.own(1809, [E2.NOP], fsk=[up], stats=E2.FAST, fstats=E2.BIG); b.op('shield', 1, 100); b.step(0, 0); assert b.stages(1) == [1] * 6
    b = E2.own(1809, [E2.NOP], fsk=[up], stats=E2.FAST, fstats=E2.BIG); b.set('v', 0, 0, -1, 0); b.op('shield', 1, 100); b.step(0, 0); assert b.stages(1) == [2] * 6

def test_1823_both_fail_branches():
    # 用真实技能（自定义技能最多存 10 个参数，1823 有 11 个）：28648 均未触发降对手，37304 均未触发改自身
    for sid, side, want in ((28648, 1, [-2, 0, -2, 0, -2, 0]), (37304, 0, [0, 1, 1, 1, -1, 1])):
        def run(immune):
            b = Battle([spec(0, skills=[sid, custom_skill(1)]), 0], [spec(0, skills=[custom_skill(4)]), 0])
            if immune: b.op('count_fx', 1, 1440, 2)
            b.step(0, 0); return b.stages(side)
        assert run(True) == want and run(False) == [0] * 6        # 任一异常附加成功则不再改能力

def test_1688_needs_something_to_clear():
    b = duel((1688, 3, 100, 2), foe=FA); b.step(0, 0); assert b.hp(1) == H and not b.status(1, '烧伤')
    b = duel((1688, 3, 100, 2), foe=FA); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.status(1, '烧伤') and b.hp(1) < H - H // 3 + 1 and b.stages(1) == [0] * 6

def test_1563_threshold():
    b = duel((1563, 500, 500, 500), foe=FA); b.set_hp(1, H); b.step(0, 0); assert b.hp(0) == H - 500 and b.hp(1) == H - 500
    b = duel((1563, 300, 400, 500), foe=FA); b.set_hp(0, 400); b.step(0, 0); assert b.hp(1) == 0 and '消耗伤害 400' in b.log and '固定伤害 800' in b.log      # 不足 500：损失全部，固伤翻倍（双亡时留 1）

def test_1653_1072():
    b = duel((1653, 10, 30), foe=FA); b.step(0, 0); assert b.hp(1) == H - 300
    b = duel((1653, 10, 30), foe=FA); b.set_hp(1, 300); b.step(0, 0); assert b.hp(1) == 300 - 150
    b = duel((1072, 30, 15, 60), foe=FA); h = H
    for pct in (30, 45): b.set_hp(0, H); b.set_hp(1, H); b.step(0, 0); assert b.hp(1) == H - H * pct // 100

def test_920_next_turn_only():
    def dealt(e):
        b = duel(e, cat='物理', power=10, foe=FA); r = []
        for a in (0, 2, 2): b.set_hp(1, H); b.step(a, 0); r.append(H - b.hp(1))
        return r
    x, y = dealt((920, 100)), dealt((920, 0))
    assert y[1] == y[2] and abs(x[1] - 2 * y[1]) <= 1 and x[2] == y[2]

def test_181_cap_is_on_the_increase():
    # “连续攻击每次提高 n%，最多提高 m%”：m 限增加量，不是总概率（存在 [40,0,10,30] 这样基础值高于 m 的实例）。确定模式下只有 100% 才触发
    b = duel((181, 100, 7, 10, 30), foe=FA); b.step(0, 0); assert b.status(1, '疲惫')
    def run(n):
        b = duel((181, 90, 7, 10, 30), foe=FA)
        for _ in range(n): b.step(0, 0)
        return b.status(1, '疲惫')
    assert not run(1) and run(2)
