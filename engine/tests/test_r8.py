"""第三轮交叉复核（r8：fx_j1、fx_j3）。依据为官方效果文本和术语表。"""
from seer_env import *
from seer_env import custom_skill
from test_j1 import N, HIT, NOP, FAST, SLOW, mk, cs, give

BUFF = (585, 2, 0, 0, 0, 0, 0)


# 1952「无视对手能力提升状态，无视成功则{0}%令对手{1}」：异常按第二个参数（36554 睡眠、38673 害怕、37087 沉默）
def test_1952_status_from_args():
    for st, name in ((8, '睡眠'), (6, '害怕'), (30, '沉默')):
        b = mk((1952, 100, st), power=100)
        b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
        assert b.statuses(1) == [name], (st, b.statuses(1))


# 术语「闪避」：被闪避的攻击计为无效，“技能无效时”应触发
def test_2288_on_dodge():
    b = mk((2288,), power=100, first=False, must=False)
    custom_skill(3, '属性', 0, effects=[(720,)])
    hp = b.hp(1); b.step(0, NOP)
    assert b.hp(1) == hp
    assert any(b.fx(1, e) for e in range(5600, 5700))


def test_2370_on_dodge():
    b = mk((2370, 1), power=100, first=False, must=False)
    custom_skill(3, '属性', 0, effects=[(720,)])
    b.set_hp(0, 100); b.step(0, NOP)
    assert b.statuses(1) == ['石化'] and b.hp(0) > 100


# 4716「自身主动下场时恢复护盾、护罩值之和」：玄武在场时主动下场视为驱逐，不触发
def test_herka_leave_with_xuanwu_is_expel():
    for xw, want in ((False, 700), (True, 500)):
        a = [spec(4716, stats=FAST), spec(0, stats=FAST)]
        f = [spec(4995 if xw else 0, stats=SLOW)]
        b = Battle(a, f, det=True)
        b.step(N, N); b.op('shield', 0, 200); b.set_hp(0, 500); b.step(6, N)
        assert b.hp(0, 0) == want, (xw, b.hp(0, 0))


# 3554 38186「携带此技能时，自身免疫攻击伤害后恢复等量的体力并解除所处的异常状态」
def test_scythe_38186():
    for carry, healed in ((True, True), (False, False)):
        cs()
        own = [38186 if carry else -104, -102, -103]
        b = Battle([spec(3554, stats=SLOW, skills=own)], [spec(0, stats=FAST, skills=[-102, -103, -104])], det=True)
        b.step(N, 0)                       # 被打：下回合免疫攻击伤害
        assert b.hp(0) < 1000
        give(b, 0, '害怕', 3); b.set_hp(0, 500); b.step(N, 0)
        assert (b.hp(0) > 500 and not b.statuses(0)) == healed, (carry, b.hp(0), b.statuses(0))


# 4525「击败对手时触发法天象地·君：…3回合内自身免疫异常状态、所有技能先制+1」：回合末触发，覆盖之后 3 回合
def test_erlang_kill_junjun_three_turns():
    cs()
    a = [spec(4525, stats=FAST, skills=[-102, -103, -104])]
    f = [spec(0, stats=SLOW, skills=[-104, -102, -103]), spec(0, stats=SLOW, skills=[-104, -102, -103])]
    b = Battle(a, f, det=True)
    b.set_hp(1, 1); b.step(0, 0); b.step(N, 6)
    got = []
    for _ in range(4):
        b.step(2, 0); got.append(b.get('prio'))
    assert got == [1, 1, 1, 0], got


# 1460「附加{0}{1}值{2}%的百分比伤害」：第一个参数 0=自身 1=对手（37524「附加对手速度值30%」）
def test_1460_side_from_args():
    mine, foes = (1000, 300, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 100)
    for who, want in ((0, 300 * 30 // 100 * 2), (1, 100 * 30 // 100 * 2)):
        b = mk((1460, who, 4, 30), me=mine, fs=foes)
        hp = b.hp(1); b.step(0, N)
        assert hp - b.hp(1) == want, (who, hp - b.hp(1))
