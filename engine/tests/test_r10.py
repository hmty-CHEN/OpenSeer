"""r10：第 2 组后 13 只的交叉复核。来源见 docs/复核/r10.md。"""
from seer_env import Battle
from test_j2 import vs, attr, phy, null, dealt, N, FAST, SLOW


# 1952 影械穿刺：原文“无视成功则{0}%令对手{1}”，参数 100,6 —— 6 是害怕，改前附加的是沉默
def test_1952_fear():
    b = vs(0, [null()], my_skills=[phy(0, eff=[(1952, 100, 6)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.status(1, '害怕') and not b.status(1, '沉默')


# 1073 / 1320 针对对手的行动：后出手附加时回合数 +1（BWIKI“对战机制·回合类效果”），同 1085、1165
def test_1073_late_use():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1073, 4, 300)])], stats=SLOW, fstats=FAST); b.step(0, 0)
    c = vs(0, [null()], my_skills=[attr(0, eff=[(1073, 4, 300)])]); c.step(0, 0)
    assert b.fx_turns(0, 1073) == c.fx_turns(0, 1073) + 1


def test_1320_late_use():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1320, 3, 3)])], stats=SLOW, fstats=FAST); b.step(0, 0)
    c = vs(0, [null()], my_skills=[attr(0, eff=[(1320, 3, 3)])]); c.step(0, 0)
    assert b.fx_turns(0, 1320) == c.fx_turns(0, 1320) + 1


# 2121“吸取后若对手体力未减少则延续至下回合”：改前顺延的效果在下一回合扣回合数时就没了，永远吸不到
def test_2121_carries_over():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2121, 30)]), attr(5)])
    b.set_hp(0, 100); b.op('cover', 1, 300); b.step(0, 0)                       # 护罩挡下 300：对手体力未减少
    assert b.hp(1) == 1000 and b.get('cover', 1) == 0
    b.step(1, 0)
    assert b.hp(1) == 700
    b.step(1, 0)
    assert b.hp(1) == 700                                                         # 扣到了体力就不再顺延


# 1770“若对手使用的攻击技能PP值为满”：PP 在行动后才扣，出手时用过一次的技能不算满
def test_1770_pp_full():
    for used, immune in ((0, True), (1, False)):
        b = vs(0, [phy(1)], my_skills=[attr(0, eff=[(1770,)]), attr(5)])
        if used:
            b.set('pp', b.pp(1)[0] - 1, 1, -1, 0)
        b.step(0, 0)
        assert b.fx(0, 5715) == immune, (used, b.pp(1))


# 2174“若对手未受到固定伤害”：“未受到”按 pk_miss()（cv53904653），被护罩整个挡下也算未受到
def test_2174_shield_counts_as_missed():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2174, 150)]), attr(5)]); b.set('pp', 0, 0, -1, 1)
    b.op('cover', 1, 150); h = b.hp(1); b.step(0, 0)
    assert b.get('cover', 1) == 0 and h - b.hp(1) == 150                        # 固伤被护罩挡下，追加的真伤照样打上
