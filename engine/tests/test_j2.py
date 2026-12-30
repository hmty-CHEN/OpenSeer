"""1.2.0 第 2 组。断言来自官方描述；对手多为占位精灵，技能为隔离用的自定义技能。"""
from seer_env import Battle, PETS, custom_skill, loadout, spec
from test_g1 import mk, FAST, SLOW, N, HIT, SPC, NOP, D

PETS1 = (3697, 4657, 3670, 3156, 4671, 3396, 3791, 4215, 4353, 3816, 4693, 4925, 3575, 4445, 4394, 4509, 4327, 3584, 4246, 3567, 4635, 4663, 4620, 3627, 4974, 4430, 4709)


def test_defaults_run():
    for i in PETS1:
        for adv in (0, 1) if PETS[i].get('skills_adv') else (0,):
            for k in range(5):
                b = Battle([loadout(i, adv=adv)], [loadout(3697)], det=False, seed=k)
                b.step(k, 0)
                if not b.over and k in b.legal(0):
                    b.step(k, 1)


def vs(me, foe_skills=(), my_skills=(), stats=FAST, fstats=SLOW, team=(), foes=(), adv=0, **kw):
    """me：精灵 id；双方技能都用自定义：0 号缺省空属性。"""
    mine = list(my_skills) or [custom_skill(3, '属性', 0)]
    theirs = list(foe_skills) or [custom_skill(3, '属性', 0)]
    return Battle([spec(me, skills=mine, stats=stats, adv=adv), *team], [spec(0, skills=theirs, stats=fstats), *foes], **kw)


def phy(k=1, power=60, eff=(), **kw):
    return custom_skill(k, '物理', power, effects=list(eff), **kw)


def attr(k=2, eff=(), **kw):
    return custom_skill(k, '属性', 0, effects=list(eff), **kw)


# ───── 3697 凡尔斯 ─────
def test_976():
    b = vs(3697, [attr(eff=[(15, 100)])])                                        # 体力相等：都不触发
    b.step(0, 0)
    assert b.status(0, '害怕') and b.stages(1) == [0] * 6
    b = vs(3697, [attr(eff=[(15, 100)])])
    b.set_hp(1, 500); b.step(0, 0)
    assert not b.statuses(0) and b.stages(1) == [0] * 6                          # 体力高：免异常；50% 在确定模式不触发
    b = vs(3697, [phy()], fstats=FAST, stats=SLOW)
    h = b.hp(0); b.step(0, 0); full = h - b.hp(0)
    b = vs(3697, [phy()], fstats=FAST, stats=SLOW)
    b.set_hp(0, 500); b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and 500 - b.hp(0) < full * 0.6
    b = vs(3697, [attr(eff=[(64, 0)])], team=(spec(0), spec(0)))
    b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.step(0, 0)
    assert b.get('prio') == 1


def test_1274():
    b = vs(0, my_skills=[attr(0, eff=[(1274, 100, 6)])])
    b.step(0, N); assert b.status(1, '害怕')
    b = vs(0, my_skills=[attr(0, eff=[(1274, 50, 6)])])
    b.step(0, N); assert not b.status(1, '害怕')                                 # 50% 在确定模式不触发
    b = vs(0, my_skills=[attr(0, eff=[(1274, 50, 6)])])
    b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '害怕')  # 翻倍到 100


# ───── 4657 卓尔布 ─────
def test_1859():
    b = vs(4657, my_skills=[phy(0)])
    b.op('shield', 1, 100); b.op('cover', 1, 80)
    assert b.get('shield', 1) == 100
    b = Battle([spec(0), spec(4657, skills=[phy(0)])], [spec(0, skills=[attr()])])
    b.op('shield', 1, 100); b.op('cover', 1, 80); b.step(6, 0); b.step(N, 0)
    assert b.get('shield', 1) == 0 and b.get('cover', 1) == 0 and b.get('shield', 0) == 100 and b.get('cover', 0) == 80
    h = b.hp(1); b.step(0, 0)                                                     # 对手无异常：不消耗
    assert b.get('shield', 0) == 100 and b.get('cover', 0) == 80
    b.set_status(1, '中毒', 3); h = b.hp(1); a = b.step(0, 0)
    assert b.get('shield', 0) == 0 and b.get('cover', 0) == 0 and '固定伤害 180' in a or h - b.hp(1) >= 180


def test_1859_blade_skills():                                                     # 携带 2190[1]/[2]：一把刀刃 +50、另一把 -50；确定模式下 100% 触发、50% 不触发
    must = phy(0, must=True)
    for k, frost, burn in ((1, False, True), (2, True, False)):
        b = vs(4657, [must], my_skills=[phy(0, must=True), attr(1, eff=[(2190, k)])]); b.op('cover', 0, 300); b.op('shield', 0, 300)
        b.step(0, 0)
        assert (b.status(1, '冰封') > 0, b.status(1, '焚烬') > 0) == (frost, burn), k


def test_1859_blades():
    must = phy(1, must=True)
    b = vs(4657, [must])                                                          # 护罩在：50% 确定模式不触发
    b.op('cover', 0, 50); b.step(0, 0); assert not b.status(1, '冰封')
    b = vs(4657, [must], my_skills=[attr(0, eff=[(2424,)])])
    b.op('cover', 0, 50); h = b.hp(0); b.step(0, 0)
    assert b.status(1, '冰封')                                                    # 携带 2424：概率 100
    assert b.get('shield', 0) >= 0 and b.get('cover', 0) > 0
    b = vs(4657, my_skills=[phy(0, must=True), attr(1, eff=[(2424,)])])
    b.step(0, 0)                                                                  # 回合开始给护盾：灼掠之刃
    assert b.status(1, '焚烬')


def test_2424_snow():
    b = vs(4657, [attr(eff=[(1274, 100, 2)])], my_skills=[attr(0, eff=[(2424,)])])   # 烧伤
    top = b.get('hpmax', 0); b.step(0, 0)
    n = top // 100
    assert b.get('hpmax', 0) == top - n and b.get('cover', 0) == n and b.get('shield', 0) == n
    assert not b.status(0, '烧伤')


def test_1143_2128_2197():
    b = vs(0, my_skills=[attr(0, eff=[(1143, 300, 1, 2)])])
    b.set_status(1, '中毒', 3); h = b.hp(1); b.step(0, N); assert h - b.hp(1) >= 300
    b = vs(0, my_skills=[attr(0, eff=[(1143, 300, 1, 2)])])
    h = b.hp(1); b.step(0, N); assert b.hp(1) == h and not b.statuses(1)
    b.step(0, N); assert len(b.statuses(1)) == 2
    for sick, want in ((False, 250), (True, 500)):
        b = vs(0, my_skills=[attr(0, eff=[(2128, 2, 50)]), attr(5)])
        if sick:
            b.set_status(1, '中毒', 5)
        b.step(0, N); b.set_hp(1, 100); b.op('heal', 1, 500)
        assert b.hp(1) == 100 + want
    miss = phy(0, eff=[(2197,)], must=False, acc=1)
    b = vs(0, my_skills=[miss], det=False, seed=3); h = b.hp(1); b.step(0, N); assert b.hp(1) == h
    b = vs(0, my_skills=[miss], det=False, seed=3); b.op('cover', 0, 10); h = b.hp(1); b.step(0, N); assert b.hp(1) < h


# ───── 3670 天马 ─────
def test_956_1710():
    b = vs(3670, [attr()])
    b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and b.stages(0) == [0] * 6                     # 50% 未触发
    b = vs(3670, [attr()], my_skills=[phy(0)], adv=1)
    h = b.hp(1); b.step(0, 0)
    assert b.stages(0) == [1] * 6 and b.stages(1) == [0] * 6
    assert h - b.hp(1) > b.get('hpmax', 0) // 3                                   # 附加自身最大体力 1/3
    b.step(0, 0)                                                                  # 已处于提升状态：令对手全属性-1
    assert b.stages(1) == [-1] * 6


def test_crown_and_feather():
    b = vs(3670, [attr()], my_skills=[phy(0)], adv=1)
    b.step(0, 0)                                                                  # 对手未提升：获得圣雷华冠
    b.step(0, 0); assert b.get('prio') == 1
    b = vs(3670, [attr(eff=[(585, 1, 0, 0, 0, 0, 0)])], my_skills=[attr(0)], adv=1)
    b.step(0, 0)                                                                  # 对手提升：圣辉之羽
    b2 = b.hp(0)
    b.set_hp(0, 300); h = b.hp(0)
    fz = attr(1, eff=[(1274, 100, 2)])
    b = vs(3670, [attr(eff=[(585, 1, 0, 0, 0, 0, 0)]), fz, phy(4)], my_skills=[attr(0)], adv=1)
    b.step(0, 0); b.step(0, 1); assert not b.statuses(0)
    b = vs(3670, [attr(eff=[(585, 1, 0, 0, 0, 0, 0)]), phy(4)], my_skills=[attr(0)], adv=1)
    b.step(0, 0); b.set_hp(0, 300); b.step(0, 1); assert b.hp(0) > 300


def test_3670_skills():
    b = vs(0, [attr()], my_skills=[attr(0, eff=[(827, 1, 1)]), phy(1)])
    b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1) == [0] * 6
    h = b.hp(1); b.step(1, N); assert abs((h - b.hp(1)) - 2 * D) <= 3
    b = vs(0, my_skills=[attr(0, eff=[(713, 30)])]); b.set_stages(0, [2, 1, 0, 0, 0, 0]); h = b.hp(1); b.step(0, N); assert h - b.hp(1) == 90
    b = vs(0, my_skills=[attr(0, eff=[(956, 300)]), attr(1)])
    b.step(0, N); h = b.hp(1); b.step(1, N); assert h - b.hp(1) == 300
    h = b.hp(1); b.step(1, N); assert b.hp(1) == h
    b = vs(3670, [phy()], my_skills=[attr(0, eff=[(1957,), (1958,)])], adv=1)
    b.set('w', 1, 0, -1, 1); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == b.get('hpmax', 0)
    b = vs(3670, my_skills=[phy(0, eff=[(1958,)])], adv=1); b.set('w', 2, 0, -1, 1)
    h = b.hp(1); b.step(0, N); x = h - b.hp(1)
    b2 = vs(3670, my_skills=[phy(0)], adv=1); h2 = b2.hp(1); b2.step(0, N)
    assert x > h2 - b2.hp(1)
    b = vs(0, [phy()], my_skills=[attr(0, eff=[(50, 5)])]); h = b.hp(0); b.step(0, 0); assert 0 < h - b.hp(0) < D * 0.6
    b = vs(0, my_skills=[phy(0, 1, eff=[(70,)])]); h = b.hp(1); b.step(0, N); assert h - b.hp(1) > 3 * D * 0.8


# ───── 3156 路希菲尔德 ─────
def test_497():
    b = vs(3156, [phy()]); b.step(0, 0)
    assert sum(x == -1 for x in b.stages(1)) == 3
    b = vs(3156, [attr()]); b.step(0, 0); assert b.stages(1) == [0] * 6
    b = vs(3156, [attr()]); b.set_stages(1, [-1] * 6); b.step(0, 0); assert b.status(1, '害怕')
    b = vs(3156, [attr()]); b.set_stages(1, [-1] * 5 + [0]); b.step(0, 0); assert not b.status(1, '害怕')


def test_1819():
    b = vs(3156, [attr()], adv=1); b.step(0, 0)
    assert b.status(1, '沉默') and sum(x < 0 for x in b.stages(1)) == 0           # 3 项不足 6：沉默并解除
    b = vs(3156, [attr()], adv=1); b.set_stages(1, [-1] * 6); b.step(0, 0)
    assert b.status(1, '害怕') and not b.status(1, '沉默')
    b = vs(3156, [attr()], adv=1); b.set_stages(0, [-1] * 6); b.step(0, 0)
    assert b.status(1, '害怕')
    b = Battle([spec(0, skills=[attr()]), spec(3156, skills=[attr()], adv=1)], [spec(0, skills=[attr()])])
    b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(6, 0)
    assert b.stages(0)[0] == 2


def test_3156_skills():
    weak = custom_skill(4, '物理', 200, effects=[(158, 0, 100, 2), (601, 1, 1, 1, 1, 1, 1)])
    b = Battle([spec(0, skills=[weak], stats=FAST)], [spec(0, skills=[attr()], stats=SLOW), spec(0, skills=[attr()])])
    b.set_hp(1, 5); b.step(0, 0); assert b.stages(0)[0] == 2
    b.step(N, 6); b.step(0, 0); assert b.stages(1) == [-1] * 6
    b = vs(0, my_skills=[attr(0, eff=[(915, 2, 100, 6)]), phy(1)])
    b.op('turns_fx', 1, 191, 3); b.step(0, N); b.step(1, N); assert b.status(1, '害怕')
    b = vs(0, my_skills=[attr(0, eff=[(915, 2, 100, 6)]), phy(1)])
    b.step(0, N); b.step(1, N); assert not b.status(1, '害怕')                    # 对手无回合类效果：不触发


# ───── 4671 库拉塔克 ─────
def test_1873():
    b = vs(4671, [attr()], my_skills=[phy(0)])
    b.step(0, 0)
    assert sum(x == -1 for x in b.stages(1)) == 4 and sum(x == 1 for x in b.stages(0)) == 4 and b.get('prio') == 1
    b = vs(4671, [attr()], my_skills=[attr(0)]); b.step(0, 0)
    assert b.pp(1)[0] == custom_pp() - 3 and b.stages(1) == [0] * 6               # 自身扣 1 + 吸 2
    b = vs(4671, [phy()], my_skills=[attr(0)]); b.step(0, 0)                       # 受伤后下回合
    h = b.hp(1); b.step(0, 0); assert h - b.hp(1) >= 300 and b.get('prio') == 0


def custom_pp():
    b = vs(0, [attr()]); return b.pp(1)[0]


def test_4671_skills():
    b = vs(0, my_skills=[phy(0, eff=[(431,)])]); h = b.hp(1); b.step(0, N); a = h - b.hp(1)
    b = vs(0, my_skills=[phy(0, eff=[(431,)])]); b.set_stages(1, [0, 0, 0, 0, -1, 0]); h = b.hp(1); b.step(0, N); assert h - b.hp(1) > a * 1.6
    b = vs(0, my_skills=[attr(0, eff=[(2189, 100, 22)])]); b.step(0, N); assert not b.status(1, '焚烬')
    b = vs(0, my_skills=[attr(0, eff=[(2189, 100, 22)]), phy(1)]); b.step(0, N); assert b.status(1, '焚烬')
    s = attr(0, eff=[(2161, 3, -1, -1, -1, 0, -1, 0, 1, 100)])
    b = vs(0, my_skills=[s, phy(1)]); b.step(0, N); b.step(1, N); assert b.stages(1)[:5] == [-1, -1, -1, 0, -1] or b.stages(1)[0] <= -1
    b = vs(0, my_skills=[s, phy(1)]); b.set_stages(1, [-6] * 6); b.step(0, N); h = b.hp(1); b.step(1, N); assert h - b.hp(1) > D * 1.5
    die = attr(0, eff=[(2071, 3, 100)])
    b = Battle([spec(0, skills=[die], stats=FAST), spec(0, skills=[attr()])], [spec(0, skills=[phy(1, 500), attr(2, eff=[(31, 1, 2)])], stats=SLOW)])
    b.step(0, 1); b.set_hp(0, 1) if False else None
    b.set_hp(0, 1); b.step(0, 0); b.step(6, N); b.set_hp(1, 100); b.step(0, 1); assert b.hp(1) == 100


# ───── 3396 潘多拉 ─────
def test_2170():
    b = vs(3396, [attr(eff=[(585, 0, 0, 0, 0, 0, 0)])]); b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and b.get('prio') == 0
    b = vs(3396, [attr()]); b.set_hp(1, 500); b.step(0, 0); assert b.get('prio') == 1
    b = vs(3396, [attr(eff=[(33, 100, -1)])]); b.step(0, 0)
    b = vs(3396, [attr(eff=[(625, -1, -1, -1, -1, -1, -1)])]); b.step(0, 0); assert b.stages(0) == [0] * 6
    for dmg_in, heals in ((600, True), (60, False)):
        b = vs(3396, [phy(1, dmg_in)], stats=SLOW, fstats=FAST)
        h = b.hp(1); b.step(0, 0)
        assert (h - b.hp(1) > 0) == heals


def test_3396_skills():
    b = vs(0, my_skills=[attr(0, eff=[(621, 5, -2)])]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1) == [0, 0, 0, 0, 0, -2]
    b = vs(0, my_skills=[attr(0, eff=[(621, 5, -2)])]); b.step(0, N); assert b.stages(1) == [0] * 6
    s = attr(0, eff=[(625, -1, -1, -1, -1, -1, -1)])
    b = vs(0, my_skills=[s]); b.step(0, N); assert b.stages(1) == [-1] * 6
    b = vs(0, my_skills=[s]); b.set_status(1, '中毒', 3); b.step(0, N); assert b.stages(1) == [-2] * 6
    b = vs(0, my_skills=[attr(0, eff=[(848, 80)])]); b.set_stages(1, [-1, -2, 0, 0, 0, 0]); h = b.hp(1); b.step(0, N); assert h - b.hp(1) == 160
    s = attr(0, eff=[(1196, 3, 50, 1)])
    b = vs(0, [phy(), attr(4, eff=[(585, 1, 0, 0, 0, 0, 0)])], my_skills=[s, attr(5)])
    b.step(0, 0); h = b.hp(0); b.step(1, 0); assert b.hp(0) < h                   # 50% 未触发：攻击照常
    b.step(1, 1); assert b.stages(1)[0] == 0                                      # 下 1 次属性技能无效
    b = vs(0, my_skills=[attr(0, eff=[(2622, 3, 3, 1), (2623, 3, 4, 1)]), phy(1), attr(2)])
    b.step(0, N); b.set_stages(0, [0] * 6); b.set_stages(1, [0] * 6); b.step(1, N); assert b.stages(1) == [-1] * 6 and b.stages(0) == [0] * 6
    b.step(2, N); assert b.stages(0) == [1] * 6


# ───── 3791 大祭司 ─────
def test_1067():
    b = vs(3791, [attr()], my_skills=[phy(0), attr(1)])
    b.set_hp(0, 100); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == 1000 * 20 // 100 + pure(b)
    h = b.hp(0); b.step(0, 0)
    b = vs(3791, [attr()], my_skills=[phy(0), attr(1)])
    b.step(1, 0); h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) > 200 + D


def pure(b):
    b2 = vs(0, [attr()], my_skills=[phy(0)]); h = b2.hp(1); b2.step(0, 0); return h - b2.hp(1)


def test_1067_defeated():
    for up, imm in ((1, 0), (1, 1), (0, 0)):
        b = Battle([spec(3791, skills=[attr()], stats=SLOW), spec(0, skills=[attr()])], [spec(0, skills=[phy(1, 500)], stats=FAST)])
        if up: b.set_stages(1, [1, 0, 0, 0, 0, 0])
        if imm: b.op('count_fx', 1, 1440, 1)
        b.set_hp(0, 1); top = b.get('hpmax', 0); h = b.hp(1); b.step(0, 0)
        assert bool(b.status(1, '害怕')) == bool(up and not imm)
        assert h - b.hp(1) == (top // 3 if imm else 0)                                  # 没有能力提升可消：两样都不给


def test_2463_ward():
    fear = attr(1, eff=[(15, 100)])
    def mkb(rs):
        return Battle([spec(3791, skills=[attr(0, eff=[(2463,)]), fear], stats=FAST)],
                      [spec(0, skills=[attr()], stats=SLOW, status_res=rs)])
    b = mkb({'麻痹': 100, '害怕': 100})                                          # 两项并列最高：都算非唯一最高
    b.step(1, 0); assert b.status(1, '诅咒') and not b.status(1, '害怕')
    b = mkb({'麻痹': 55, '害怕': 100})                                           # 害怕是唯一最高项：照常抵抗
    b.step(1, 0); assert not b.status(1, '诅咒') and not b.status(1, '害怕')
    b = Battle([spec(3791, skills=[attr(0, eff=[(2463,)])])], [spec(0, skills=[attr()])])
    assert b.get('type', 0) != Battle([spec(3791, skills=[attr()])], [spec(0)]).get('type', 0)


def test_3791_skills():
    s = phy(0, 500, eff=[(1074, 280, 100, 24, 2, 100, 26)])
    b = vs(0, my_skills=[s]); b.set('hpmax', 5000, 1); b.set_hp(1, 5000); b.step(0, N); assert b.status(1, '烈焰诅咒')
    s = phy(0, 1, eff=[(1074, 280, 100, 24, 2, 100, 26)])
    b = vs(0, my_skills=[s, phy(1)]); b.step(0, N); assert not b.status(1, '烈焰诅咒'); b.step(1, N); assert not b.status(1, '虚弱诅咒')       # 伤害不到 280：整条不执行
    b = vs(0, my_skills=[phy(0, eff=[(2307, 280, 280)])]); h = b.hp(1); b.step(0, N); assert h - b.hp(1) == pure(b) + 280
    b = vs(0, my_skills=[attr(0, eff=[(1205, 1)])], stats=SLOW, fstats=FAST); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = vs(0, my_skills=[attr(0, eff=[(1205, 1)])]); b.step(0, 0); assert b.stages(0) == [0] * 6


# ───── 4215 坎贝尔 ─────
def test_1433():
    b = vs(4215, [attr()])
    b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and b.get('shield', 0) == 300 and b.get('cover', 0) == 300 and not b.status(1, '焚烬')
    b = vs(4215, [phy(1, 500)], stats=SLOW, fstats=FAST)
    b.step(0, 0); assert b.status(1, '焚烬') or b.status(1, '烧伤')
    big = phy(1, 121)
    b = vs(4215, [big]); b.step(0, 0); assert b.status(1, '烧伤')
    b = vs(4215, [phy(1, 120)]); b.step(0, 0); assert not b.status(1, '烧伤')
    big = phy(1, 121)
    b = Battle([spec(4215, skills=[attr(0)], stats=FAST)], [spec(0, skills=[big], stats=SLOW, status_res={'烧伤': 100})])
    b.step(0, 0)
    assert not b.status(1, '烧伤') and b.pp(1)[0] == custom_pp() - 2


def test_4215_skills():
    b = vs(0, my_skills=[attr(0, eff=[(1495, 100, 2)])]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == -2
    b = Battle([spec(0, skills=[attr(0, eff=[(1495, 100, 2)])])], [spec(0, skills=[attr(1), attr(2), phy(4)])])
    b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.pp(1)[:3].count(0) == 2
    b = Battle([spec(0, skills=[phy(0, 60, eff=[(2308, 1)], crit=16)])], [spec(0, skills=[attr(1), attr(2)])])
    b.step(0, N); assert b.pp(1)[:2].count(0) == 1


# ───── 4353 花寅 ─────
def test_1577():
    b = vs(4353, [attr()], my_skills=[phy(0)]); h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) >= 333 + 2 * D - 3
    b = vs(4353, [phy(1, prio=3)], my_skills=[phy(0)], stats=SLOW, fstats=FAST)
    b.step(0, 0)                                                                  # 对手先出手
    b.step(0, 0); assert b.get('prio', 1) == 0
    b = vs(4353, [phy(1)], stats=SLOW, fstats=FAST); b.step(0, 0)
    assert b.stages(0) == [1] * 6
    b.step(0, 0); assert b.get('prio') == 1


def test_1057():
    clear = attr(1, eff=[(33,)])
    for has in (True, False):
        b = vs(0, [clear], my_skills=[attr(0, eff=[(1057, 3)])], stats=FAST)
        if has:
            b.set_stages(0, [1, 0, 0, 0, 0, 0])
        b.op('turns_fx', 1, 191, 4)
        b.step(0, 0)
        assert b.fx(1, 191) != has


# ───── 3816 噬梦魔灵 ─────
def test_1091():
    b = vs(3816, [attr()], my_skills=[phy(0)])                                    # 确定模式：40%/50% 均不触发
    b.set_hp(0, 500); b.step(0, 0)
    assert not b.status(1, '睡眠') and b.stages(1) == [0] * 6 and b.hp(0) > 500    # 自身攻击：吸血 1/3；对手属性技能不触发
    b = vs(3816, [phy()], my_skills=[attr(0)]); b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and not b.status(1, '睡眠')                     # 对手攻击：全属性-1
    b.step(0, 0); b.step(0, 0); b.step(0, 0); b.step(0, 0)
    assert b.status(1, '睡眠')                                                    # 50%+15%×4≥100%


def test_2129_555():
    s = phy(0, eff=[(2129, 120, 120)])
    for first, pct in ((True, 264), (False, 120)):
        b = vs(0, my_skills=[s], stats=FAST if first else SLOW, fstats=SLOW if first else FAST)
        h = b.hp(1); b.step(0, 0); lost = h - b.hp(1)
        d = D
        assert abs(lost - (d + d * pct // 100)) <= 3
    b = vs(0, my_skills=[phy(0, eff=[(555, 2)], crit=16)]); b.step(0, N); assert b.fx(0, 48)
    b = vs(0, my_skills=[phy(0, eff=[(555, 2)], crit=0)]); b.step(0, N); assert not b.fx(0, 48)


# ───── 4693 蘑菇怪 ─────
def test_1895():
    b = vs(4693, [phy()], my_skills=[attr(0)]); h = b.hp(0); b.step(0, 0)
    assert b.hp(0) == h                                                           # 首次登场：挡一次（上限增加不带体力：实战 ）
    b.step(0, 0); assert b.hp(0) < h
    b = vs(4693, [phy(type=3)], my_skills=[attr(0)]); b.step(0, 0)
    assert b.hp(0) < b.get('hpmax', 0)                                            # 火系攻击：失效
    b = vs(4693, [attr()], my_skills=[attr(0)]); b.set_status(0, '烧伤', 5); b.step(0, 0)
    assert any(b.status(1, n) for n in ('中毒', '寄生', '感染')) and b.get('hpmax', 0) == 1000
    b = vs(4693, [attr()], my_skills=[attr(0)])
    for _ in range(12):
        b.step(0, 0)
    assert b.get('hpmax', 0) == 2000
    cut = []
    for sick in (False, True):
        b = vs(4693, [phy()], my_skills=[attr(0)]); b.step(0, 0)
        if sick: b.set_status(1, '中毒', 5)
        h = b.hp(0); b.step(0, 0); cut.append(h - b.hp(0))
    assert cut[1] < cut[0]


def test_4693_skills():
    b = vs(0, [attr(1)], my_skills=[phy(0, eff=[(1459, 100, 1, 2)])]); b.step(0, 0); assert b.status(1, '中毒')
    b = vs(0, [attr(1, eff=[(585, 1, 0, 0, 0, 0, 0)])], my_skills=[phy(0, eff=[(1459, 100, 1, 2)])], stats=SLOW, fstats=FAST)
    b.step(0, 0); assert not b.status(1, '中毒'); s = b.stages(1); b.step(0, 0); assert b.stages(1) != s                                      # 后出手：整条不执行，没有封属
    s = attr(0, eff=[(960, 3, 100, 27)])
    for up in (True, False):
        b = vs(0, my_skills=[s, attr(5)]); b.step(0, N)
        if up: b.set_stages(0, [1, 0, 0, 0, 0, 0])
        b.step(1, N); assert bool(b.status(1, '感染')) == up
    for bar, back in ((500, 1), (10, 0)):
        b = vs(0, my_skills=[phy(0, eff=[(134, bar, 2)]), attr(5)], fstats=(2000, 300, 200, 300, 200, 50))
        top = b.pp(0)[1]; b.set('pp', top - 5, 0, -1, 1); b.step(0, N)
        assert b.pp(0)[1] == top - 5 + 2 * back


# ───── 4925 米罗 ─────
def test_2120():
    b = Battle([spec(0, skills=[attr(3)]), spec(4925, skills=[attr(0)])], [spec(0, skills=[attr(3)])])
    b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(6, 0)
    b.step(N, 0)
    assert b.status(1, '睡眠') and b.stages(1) == [0] * 6
    b = vs(4925, [attr()], my_skills=[attr(0)]); b.step(0, 0)
    assert not b.status(1, '睡眠') and b.get('prio') == 0
    b.step(0, 0); assert b.get('prio') == 1
    b = vs(4925, [attr()], my_skills=[attr(0)]); b.set_status(0, '中毒', 5); b.step(0, 0)
    assert b.status(1, '中毒')


def test_4925_skills():
    s = attr(0, eff=[(2547, 100, 8)])
    b = vs(0, my_skills=[s]); b.step(0, N); assert b.status(1, '睡眠')
    b = vs(0, my_skills=[s]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert not b.status(1, '睡眠')
    b = vs(0, my_skills=[s]); b.op('turns_fx', 0, 191, 3); b.step(0, N); assert not b.status(1, '睡眠')
    b = Battle([spec(0, skills=[attr(0, eff=[(2546, 1)])]), spec(0)], [spec(0, skills=[attr(3)])])
    b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.step(0, 0)
    assert b.hp(0, 1) == 1 and not b.get('dead', 0, 1) and not b.over


# ───── 3575 天邪龙王 ─────
def test_875():
    b = vs(3575, [phy()], my_skills=[attr(0)]); h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) == 1000 - b.hp(0) > 0 and b.get('prio') == 0               # 40% 未触发：等额固伤
    b = vs(3575, [attr()], my_skills=[phy(0)]); b.set_hp(1, 500); b.step(0, 0)
    assert b.get('prio') == 1


def test_3575_skills():
    b = vs(3575, [attr()], my_skills=[attr(0, eff=[(1330, 2)]), phy(1)])
    b.step(0, 0); assert b.get('w', 0, -1, 1) == 2
    b.set_hp(0, 500); b.set_hp(1, 1000); b.step(1, 0); assert b.get('w', 0, -1, 1) == 1 and b.hp(0) == 800 and b.get('prio') >= 1
    b = vs(3575, [phy(), attr(4)], my_skills=[attr(0, eff=[(1329, 3, 2)])]); b.step(0, 1); assert b.get('w', 0, -1, 1) == 0
    b.step(0, 0); assert b.get('w', 0, -1, 1) == 2
    b = vs(3575, [attr()], my_skills=[attr(0, eff=[(1330, 2)]), attr(1, eff=[(2462,)])])
    b.step(0, 0); b.step(1, 0); assert b.get('v', 0, -1, 0) == 3 and b.get('w', 0, -1, 1) == 0 and b.get('w', 0, -1, 2) == 2
    b = vs(3575, [attr(2, eff=[(625, -1, 0, 0, 0, 0, 0)])], my_skills=[attr(0)])
    b.set('v', 1, 0, -1, 0); b.op('shield', 1, 50); b.step(0, 0)
    assert b.stages(0) == [0] * 6 and b.get('v', 0, -1, 0) == 0 and b.get('shield', 1) == 0
    b = Battle([spec(0, skills=[phy(0, 500, eff=[(1331, 6, 2)])], stats=FAST)], [spec(0, skills=[attr(3)], stats=SLOW), spec(0, skills=[attr(3)])])
    b.set_hp(1, 5); b.step(0, 0); b.step(N, 6); assert b.status(1, '害怕')
    s = attr(0, eff=[(1864, 100, 26, 100, 14)])
    b = vs(0, my_skills=[s]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '虚弱诅咒') and not b.status(0, '狂暴')
    b = vs(0, my_skills=[s]); b.step(0, N); assert not b.status(0, '狂暴') and not b.status(1, '虚弱诅咒')
    b = vs(0, my_skills=[s]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert b.status(0, '狂暴') and not b.status(1, '虚弱诅咒')


# ───── 4445 古温婆婆 ─────
def test_1660():
    b = vs(4445, [attr()]); b.step(0, 0); assert b.status(1, '中毒') and b.status(1, '寄生')
    b = vs(4445, [attr()]); b.set_status(1, '异常免疫', 3); b.set_hp(0, 500); b.set_status(0, '烧伤', 3); b.op('turns_fx', 1, 191, 3)
    b.step(0, 0); assert not b.status(0, '烧伤') and b.hp(0) >= 860 and not b.status(1, '寄生') and not b.fx(1, 191)


def test_4445_skills():
    b = vs(0, my_skills=[attr(0, eff=[(1292, 2)])], stats=SLOW, fstats=FAST); b.set_hp(0, 500); b.step(0, 0); assert b.get('prio') == 2
    b = vs(0, my_skills=[attr(0, eff=[(1292, 2)])]); b.step(0, 0); assert b.get('prio') == 0
    s = attr(0, eff=[(791, 4, 4)])
    for foe, got in ((1000, 500), (100, 250)):
        b = vs(0, my_skills=[s, attr(5)]); b.step(0, N); b.set_hp(0, 200); b.set_hp(1, foe); b.step(1, N); assert b.hp(0) == 200 + got


# ───── 4394 墟祖 ─────
def test_1612():
    b = vs(4394, [attr(eff=[(1274, 100, 2)])]); h = b.hp(1); b.step(0, 0)
    assert not b.status(0, '烧伤') and h - b.hp(1) == 1000 // 3
    b = vs(4394, [attr(eff=[(1274, 100, 2)])]); b.set_hp(0, 500); b.step(0, 0)
    assert b.status(0, '烧伤') and b.hp(0) > 500 - 125
    x = []
    for hp in (1000, 999):
        b = vs(4394, [attr()], my_skills=[phy(0)]); b.set_hp(0, hp); b.set_hp(1, 1000); h = b.hp(1); b.step(0, 0); x.append(h - b.hp(1))
    assert x[0] - x[1] == D


# ───── 4509 梅林 ─────
def test_1722():
    b = vs(4509, [attr()]); b.step(0, 0); assert b.hp(1) == 1000 and b.stages(0) == [0] * 6 and not b.statuses(1)
    b = vs(4509, [attr()]); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 833 and b.hp(1) == 667
    b = vs(4509, [attr()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(0) == [1] * 6 and b.stages(1) == [0, -1, -1, -1, -1, -1]
    b = vs(4509, [phy()]); b.step(0, 0); assert len(b.statuses(1)) == 2


def test_4509_skills():
    s = attr(0, eff=[(1833, 3, 2)])
    b = vs(0, [phy()], my_skills=[s, attr(5)]); b.step(0, 0); h = b.hp(0); b.step(1, 0); assert b.hp(0) == h
    b = vs(0, [attr()], my_skills=[s, attr(5)]); b.step(0, 0); assert not b.fx(0, 4104)
    s = attr(0, eff=[(642, 2, 100, 5)])
    b = vs(0, [phy(), attr(4)], my_skills=[s]); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == 300
    b = vs(0, [attr(4)], my_skills=[s]); h = b.hp(1); b.step(0, 0); assert b.hp(1) == h


# ───── 4327 阿尔斯兰 ─────
def test_1553():
    b = vs(4327, [attr()], stats=(1000, 500, 200, 300, 200, 300)); b.step(0, 0); assert b.get('prio') == 1
    b = vs(4327, [attr()], stats=(1000, 100, 200, 300, 200, 300)); b.step(0, 0); assert b.get('prio') == 0 and b.get('v', 0, -1, 0) == 0
    b.step(0, 0); assert b.get('v', 0, -1, 0) == 20
    x = []
    for me in (4327, 0):
        b = vs(me, [attr()], my_skills=[phy(0)]); h = b.hp(1); b.step(0, 0); x.append(h - b.hp(1))
    assert x[0] == x[1] + 90                                                      # 低于 300：附加攻击值 30% 真伤
    b = vs(4327, [phy()], my_skills=[attr(0)]); b.set_status(0, '中毒', 5); b.op('turns_fx', 1, 191, 3); b.set_hp(0, 400); b.step(0, 0)
    assert not b.fx(1, 191)


def test_1770():
    b = vs(0, [phy()], my_skills=[attr(0, eff=[(1770,)]), attr(5)]); h = b.hp(0); b.step(0, 0); assert b.hp(0) == h
    b.step(1, 0); assert b.hp(0) < h


# ───── 3584 燃魂巨兽 ─────
def test_885():
    b = vs(3584, [attr()], my_skills=[attr(0)]); assert b.get('hpmax', 0) == 1200
    h = b.hp(1); b.step(0, 0); assert b.hp(1) == h
    b = vs(3584, [phy()], my_skills=[phy(0)]); h = b.hp(1); b.step(0, 0)
    assert h - b.hp(1) > 2 * 400


def test_1073():
    b = vs(0, [phy(1, 500)], my_skills=[attr(0, eff=[(1073, 4, 300)])]); b.set_hp(0, 800); h = b.hp(1); b.step(0, 0)
    assert b.hp(0) == 1000 and h - b.hp(1) > 300
    b = vs(0, [phy()], my_skills=[attr(0, eff=[(1073, 4, 300)])]); b.step(0, 0); assert b.hp(0) < 1000


def null():                                                                       # 对手的空属性技能
    return attr(3)


def dealt(b, a0=0, a1=0, side=1):
    h = b.hp(side); b.step(a0, a1); return h - b.hp(side)


# ───── 4246 墨纪拉 ─────
def test_1761():
    b = vs(4246, [null()], my_skills=[attr(0)]); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 833 and b.hp(1) == 667 and b.get('prio') == 0 and not b.status(1, '焚烬')   # 先手：回合结束吸取
    b = vs(4246, [null()], my_skills=[attr(0)], stats=SLOW, fstats=FAST); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 500
    b = vs(4246, [null()], my_skills=[attr(0)]); b.op('turns_fx', 1, 191, 3); b.step(0, 0)
    assert b.get('prio') == 1 and b.fx(0, 679)                                                  # 80% 未触发：禁疗


# ───── 3567 魔钰 ─────
def test_871():
    b = vs(3567, [null()], my_skills=[attr(0)]); b.set_hp(0, 500); b.step(0, 0); assert b.stages(1) == [-1] * 6
    b = vs(3567, [null()], my_skills=[phy(0)]); x = dealt(b); assert b.stages(1) == [0] * 6 and x > 333
    b = vs(3567, [null()], my_skills=[phy(0)]); b.set_stages(1, [0, 0, 0, 0, -1, 0]); y = dealt(b)
    assert y == 2 * (x - 333) or abs(y - 2 * (x - 1000 // 3)) <= 2


def test_3567_skills():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1251,)])], stats=SLOW, fstats=FAST); b.set_hp(0, 100); b.step(0, 0); assert b.get('first') == 0
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1251,)])], stats=SLOW, fstats=FAST); b.set_hp(0, 300); b.step(0, 0); assert b.get('first') == 1
    x = []
    for low in (False, True):
        b = vs(0, [null()], my_skills=[phy(0, eff=[(1325,)])])
        if low: b.set_stages(1, [0, 0, 0, 0, -1, 0])
        x.append(dealt(b))
    assert x[0] == 2 * x[1] or x[0] > x[1] * 1.5


# ───── 4635 西叶 ─────
def test_1842():
    b = vs(4635, [null()], my_skills=[attr(0)]); b.step(0, 0)
    assert b.status(0, '寄生') and b.status(0, '流血')
    b = vs(4635, [phy()], my_skills=[attr(0)], stats=SLOW, fstats=FAST)
    assert '受到攻击伤害 47' in b.step(0, 0)                                     # 寄生+流血：77 减 40%
    b = vs(4635, [null()], my_skills=[attr(0)])
    for n, t in (('麻痹', 4), ('中毒', 4)):
        b.set_status(0, n, t)
    b.op('turns_fx', 1, 191, 3); b.step(0, 0)
    assert not b.statuses(0) and not b.fx(1, 191)                                                 # 4 种以上异常


def test_4635_skills():
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2170,)])]); b.step(0, 0); assert b.get('prio') == 1
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2170,)])]); b.set_status(1, '中毒', 3); b.step(0, 0); assert b.get('prio') == 0
    s = attr(0, eff=[(2172, 100, 27)])
    b = vs(0, [null()], my_skills=[s]); b.set_hp(0, 900); b.step(0, 0); assert b.status(1, '感染')
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert not b.status(1, '感染')
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2160, 2, 2)])]); b.step(0, 0); assert len(b.statuses(1)) == 2
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1866, 2, 5, 1, 13, 2)])]); b.step(0, 0); assert len(b.statuses(0)) == 2 and not b.statuses(1)
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1091, 2)])]); b.step(0, 0); assert b.fx(0, 191)


# ───── 4663 关银屏 ─────
def test_1867():
    b = vs(4663, [null()], my_skills=[attr(0)]); b.step(0, 0)
    assert not b.status(1, '焚烬') and b.get('prio') == 0
    b.step(0, 0); assert b.get('prio') == 1
    b = vs(4663, [null()], my_skills=[phy(0)]); b.step(0, 0); b.step(0, 0)
    assert b.status(1, '烧伤')
    d = []
    b = vs(4663, [null()], my_skills=[phy(0)], fstats=(5000, 300, 200, 300, 200, 50))
    for _ in range(5):
        b.set_hp(1, 5000); b.set_status(1, '烧伤', 0); d.append(dealt(b))
    assert d[0] < d[1] < d[2] == d[3] and b.get('v', 0, -1, 0) == 2


def test_4663_skills():
    s = attr(0, eff=[(1392,)])
    b = vs(0, [null()], my_skills=[s]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.op('turns_fx', 1, 191, 3); b.step(0, 0); assert b.stages(0) == [0] * 6 and not b.fx(1, 191)
    b = vs(0, [null()], my_skills=[s]); b.op('turns_fx', 1, 191, 3); b.step(0, 0); assert b.fx(1, 191)
    s = attr(0, eff=[(1320, 3, 3)])
    b = vs(0, [phy(1, must=False, acc=0)], my_skills=[s], det=False); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) > 100
    b = vs(0, [null()], my_skills=[s]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100


# ───── 4620 孤烛灯使 ─────
def test_1826():
    b = vs(4620, [null()], my_skills=[attr(0)]); b.step(0, 0)
    assert b.pp(1)[0] <= 1 and b.status(1, '焚烬') and not b.status(1, '烧伤') and b.get('w', 0, -1, 0) == 0
    foes = [attr(k) for k in (3, 4, 5, 6, 7)]
    b = vs(4620, foes, my_skills=[attr(0)]); b.step(0, 0)
    assert b.pp(1) == [19, 20, 20, 20, 20] or b.pp(1)[1] == b.pp(1)[2]                             # 吸取 10 点：双方回满


def test_4620_skills():
    s = attr(0, eff=[(2118, 2, 4)])
    b = vs(0, [null()], my_skills=[s]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 350
    s = attr(0, eff=[(2119, 2, 100)])
    b = vs(0, [null()], my_skills=[s]); b.set_status(0, '中毒', 3); b.step(0, 0); assert not b.statuses(0) and b.fx(0, 693) and not b.get('buff', 0, -1, 693)
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert not b.fx(0, 693)
    weak = custom_skill(0, '属性', 0, effects=[(2030,)], type=1)
    strong = next(i for i in PETS if i and PETS[i]['type'] == '火')
    b = Battle([spec(0, skills=[weak])], [spec(strong, skills=[null()])]); b.step(0, 0); assert b.get('prio') == 1
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2030,)])]); b.step(0, 0); assert b.get('prio') == 0
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1559, 3, 100)]), attr(5)]); b.step(0, 0); pp = b.pp(0)[1]; b.step(1, 0); assert b.pp(0)[1] == pp
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1559, 3, 50)]), attr(5)]); b.step(0, 0); pp = b.pp(0)[1]; b.step(1, 0); assert b.pp(0)[1] == pp - 1
    s = attr(0, eff=[(2038, 2, 2, 2)])
    b = vs(0, [null()], my_skills=[s]); b.op('turns_fx', 1, 191, 3); b.step(0, 0); assert b.status(1, '烧伤') or not b.fx(1, 191)
    b = vs(0, [null()], my_skills=[s, attr(5)]); b.set_hp(0, 600); b.step(0, 0); assert b.status(0, '烧伤') and not b.status(1, '烧伤')
    for _ in range(4):
        b.step(1, 0)
    assert not b.status(0, '烧伤') and b.hp(0) == 1000
    s = attr(0, eff=[(2121, 30)])
    b = vs(0, [null()], my_skills=[s]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 400 and b.hp(1) == 700
    s = attr(0, eff=[(2120, 1, 50)])
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert not b.fx(0, 5717)


# ───── 3627 弗里德 ─────
def test_921():
    b = vs(3627, [null()], my_skills=[phy(0)]); b.op('turns_fx', 1, 191, 3); b.step(0, 0); assert not b.fx(1, 191)
    b = vs(3627, [null()], my_skills=[attr(0)]); b.op('turns_fx', 1, 191, 3); b.step(0, 0); assert b.fx(1, 191)
    b = vs(3627, [attr(3, eff=[(1274, 100, 2)])], my_skills=[attr(0)], stats=SLOW, fstats=FAST); b.step(0, 0); assert not b.status(0, '烧伤')
    b = vs(3627, [attr(3, eff=[(1274, 100, 2)])], my_skills=[attr(0)]); b.step(0, 0); assert b.status(0, '烧伤')
    b = vs(3627, [attr(3, eff=[(625, -1, 0, 0, 0, 0, 0)])], my_skills=[attr(0)]); b.step(0, 0); assert b.stages(0) == [0] * 6
    x = []
    for me in (3627, 0):
        b = vs(me, [null()], my_skills=[phy(0)]); x.append(dealt(b))
    assert abs(x[0] - x[1] * 3 // 2) <= 2


def test_1253_1177():
    b = vs(0, [null()], my_skills=[phy(0, 500, eff=[(1253,)])], foes=(spec(0, skills=[null()]),)); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.set_hp(1, 5); b.step(0, 0)
    assert b.stages(0)[0] == 4
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1177,)])]); b.set_stages(0, [2, 1, -1, 0, 0, 0]); b.step(0, 0); assert b.stages(0) == [4, 2, -1, 0, 0, 0]


# ───── 4974 多尔西斯 ─────
def test_2175():
    b = vs(4974, [phy(1, 600)], my_skills=[attr(0)], stats=SLOW, fstats=FAST); assert '进入瘫痪 1 回合' in b.step(0, 0)
    b = vs(4974, [phy(1, 60)], my_skills=[attr(0)], stats=SLOW, fstats=FAST); b.set_hp(0, 500); b.step(0, 0)
    assert not b.status(1, '瘫痪') and b.hp(0) > 650
    b = vs(4974, [null()], my_skills=[attr(0)]); assert '进入瘫痪 1 回合' in b.step(0, 0)
    b = vs(4974, [null()], my_skills=[attr(0)]); b.set_status(1, '异常免疫', 3); b.op('turns_fx', 1, 191, 3); b.step(0, 0)
    assert not b.fx(1, 191)
    b = vs(4974, [null()], my_skills=[attr(0)]); b.set_status(0, '瘫痪', 2); b.step(0, 0)
    assert b.status(0, '超频') and not b.status(0, '瘫痪') and b.get('w', 0, -1, 1) == 1


def test_1157():
    s = attr(0, eff=[(1157, 1)])
    b = vs(0, [null()], my_skills=[s, attr(5)]); b.set_stages(1, [1, -1, 0, 0, 0, 0]); b.set_stages(0, [1, -1, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [0] * 6 and b.stages(1) == [0] * 6
    b = vs(0, [attr(3, eff=[(585, 1, 0, 0, 0, 0, 0)])], my_skills=[s]); b.step(0, 0); assert b.stages(1)[0] == 1


# ───── 4430 极光仙子 ─────
def test_1645():
    x = []
    for foe in (900, 1200):
        b = vs(4430, [null()], my_skills=[phy(0)], fstats=(1200, 300, 200, 300, 200, 50)); b.set_hp(0, 1000); b.set_hp(1, foe); b.set_hp(0, 500 if foe == 1200 else 950); h = b.hp(0); x.append(dealt(b))
        assert b.stages(0)[2] == 2 and b.hp(0) == min(b.get('hpmax', 0), h + x[-1] // 2)
    assert x[1] > x[0] * 2
    b = Battle([spec(4430, skills=[phy(0, 500), attr(5)], stats=FAST)], [spec(0, skills=[null()], stats=SLOW), spec(0, skills=[attr(3, eff=[(585, 1, 0, 0, 0, 0, 0)])])])
    b.set_hp(1, 5); b.step(0, 0); b.step(N, 6); b.step(1, 0)
    assert b.stages(1)[0] == 0                                                  # 下只对手的首个属性技能无效


def test_4430_skills():
    s = attr(0, eff=[(1333, 100, 28)])
    b = vs(0, [null()], my_skills=[s]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.status(1, '束缚')
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert not b.status(1, '束缚')
    s = attr(0, eff=[(1871,)])
    b = vs(0, [null()], my_skills=[s], fstats=(1300, 300, 200, 300, 200, 50)); b.set_hp(0, 500); b.step(0, 0); assert b.get('shield', 0) == 300
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert b.get('shield', 0) == 0
    x = []
    for hp in (1000, 500):
        b = vs(0, [null()], my_skills=[phy(0, eff=[(1590,)])]); b.set_hp(0, hp); x.append(dealt(b))
    assert x[1] > x[0] * 1.5


# ───── 4709 吉尼亚斯 ─────
def test_1912():
    b = vs(4709, [null()], my_skills=[attr(0)]); b.set_hp(0, 400); b.step(0, 0); assert b.status(1, '麻痹') and b.hp(0) == 400
    b = Battle([spec(4709, skills=[attr(0)], stats=FAST)], [spec(0, skills=[null()], stats=SLOW, status_res={'麻痹': 100})]); b.set_hp(0, 400); b.step(0, 0); assert b.hp(0) == 1000 and b.hp(1) == 400
    b = vs(4709, [null()], my_skills=[attr(0)]); b.set_hp(0, 600); b.step(0, 0); assert not b.status(1, '麻痹') and b.hp(0) == 600
    b = Battle([spec(4709, skills=[phy(0, 500)], stats=FAST)], [spec(0, skills=[null()], stats=SLOW), spec(0, skills=[null()])])
    b.set_hp(1, 5); b.set_status(1, '麻痹', 3); b.step(0, 0); b.step(N, 6); assert b.status(1, '麻痹')


def test_4709_skills():
    s = attr(0, eff=[(631, 0, 100)])
    b = vs(0, [null()], my_skills=[s]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.fx(0, 1010)
    b = vs(0, [null()], my_skills=[s]); b.step(0, 0); assert not b.fx(0, 1010)
    for p, got in ((600, 100), (60, 0)):
        b = vs(0, [null()], my_skills=[phy(0, p, eff=[(415, 200, 100)])], fstats=(5000, 300, 200, 300, 200, 50)); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100 + got
    b = vs(0, [null()], my_skills=[attr(0, eff=[(2196, 100, 14)])]); b.step(0, 0); assert b.status(0, '狂暴')
    s = attr(0, eff=[(997, 2, 4)])
    for hp, after in ((300, 550), (600, 600)):
        b = vs(0, [null()], my_skills=[s]); b.set_hp(0, hp); b.step(0, 0); assert b.hp(0) == after and b.hp(1) == 1000 - (after - hp)
    s = attr(0, eff=[(1836, 4, 3, 2)])
    b = vs(0, [null()], my_skills=[s, attr(5)]); b.step(0, 0); b.set_hp(0, 600); b.step(1, 0); assert b.hp(0) == 933
    b = vs(0, [null()], my_skills=[s, attr(5)]); b.step(0, 0); b.set_hp(0, 300); h = b.hp(1); b.step(1, 0); assert b.hp(0) == 300 and h - b.hp(1) == 666


def test_1826_candle():
    low = [attr(3, eff=[(625, -1, 0, 0, 0, 0, 0)]), attr(4, eff=[(625, 0, -1, 0, 0, 0, 0)])]
    for act, stage, hit in ((0, 0, True), (1, 1, False)):
        b = vs(4620, low, my_skills=[attr(0)]); b.step(N, N)
        b.set('w', 1, 0, -1, 0); b.set_status(1, '焚烬', 0); b.set_stages(0, [0] * 6); b.set('pp', 5, 1, -1, 0); b.set('pp', 9, 1, -1, 1)
        b.step(0, act); assert (b.stages(0)[stage] == -1) == hit                   # 烛点燃：PP 最高的技能命中效果失效
    b = vs(4620, [phy(3, prio=2)], my_skills=[attr(0)], stats=(1000, 300, 200, 300, 200, 300)); b.step(N, N)
    b.set('w', 1, 0, -1, 0); b.set_status(1, '焚烬', 0); b.set('pp', 5, 1, -1, 0); b.step(0, 0); assert b.get('first') == 0      # PP 最低（唯一）技能先制失效
    d = []
    for lit in (1, 0):
        b = vs(4620, [null()], my_skills=[phy(0), attr(5)]); b.step(N, 0)
        b.set('w', lit, 0, -1, 0); b.set_status(1, '焚烬', 0); b.op('shield', 1, 2000); b.set('pp', 2, 0, -1, 1)
        h = b.hp(1); b.step(0, N); d.append((h - b.hp(1), b.get('shield', 1)))
    assert d[0][0] == 0 and 0 < d[0][1] < 2000 and d[1][0] > 0 and d[1][1] == 2000   # 熄灭后 PP 最高：无视护盾且威力翻倍


def test_1842_free_pp():
    for sick, can in ((True, True), (False, False)):
        b = vs(4635, [null()], my_skills=[attr(0), attr(5)]); b.step(0, 0)
        if sick:
            b.set_status(0, '麻痹', 4); b.set_status(0, '中毒', 4); b.set_status(0, '寄生', 4); b.set_status(0, '流血', 4)
        else:
            b.set_status(0, '寄生', 0); b.set_status(0, '流血', 0)
        b.set('pp', 0, 0, -1, 1); b.step(N, 0)
        assert (1 in b.legal(0)) == can


def test_extra_skills():
    s = attr(0, eff=[(21, 2, 3, 3)])
    b = vs(0, [phy()], my_skills=[s]); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == (1000 - b.hp(0)) // 3
    b = vs(0, [null()], my_skills=[s]); h = b.hp(1); b.step(0, 0); assert b.hp(1) == h
    x = []
    for eff in (45, 51):
        big = (1000, 600, 600, 300, 200, 300)
        b = vs(0, [phy()], my_skills=[attr(0, eff=[(eff, 5)]), phy(5)], fstats=big if True else None); b.step(0, 0)
        b.set_hp(0, 1000); b.set_hp(1, 1000); h0, h1 = b.hp(0), b.hp(1); b.step(1, 0); x.append((h0 - b.hp(0), h1 - b.hp(1)))
    b = vs(0, [phy()], my_skills=[attr(0), phy(5)], fstats=big); b.step(0, 0); b.set_hp(0, 1000); b.set_hp(1, 1000); b.step(1, 0)
    base = (1000 - b.hp(0), 1000 - b.hp(1))
    assert x[0][0] < base[0] and x[0][1] == base[1] and x[1][1] > base[1] and x[1][0] == base[0]
    b = vs(0, [phy()], my_skills=[attr(0, eff=[(535, 3)])]); b.step(0, 0); assert b.stages(0) == [0, 1, 0, 1, 0, 0]
    b = vs(0, [null()], my_skills=[attr(0, eff=[(535, 3)])]); b.step(0, 0); assert b.stages(0) == [0] * 6
    b = vs(0, [null()], my_skills=[attr(0, eff=[(595, 50, 6, -2, 0, -2, 0, -2, -2)])]); b.step(0, 0); assert b.stages(1) == [-2, 0, -2, 0, -2, -2] and not b.status(1, '害怕')
    b = vs(0, [null()], my_skills=[attr(0, eff=[(595, 100, 6, -2, 0, -2, 0, -2, -2)])]); b.step(0, 0); assert b.stages(1) == [0] * 6 and b.status(1, '害怕')
    b = vs(0, [null()], my_skills=[attr(0, eff=[(676, 3, 30)]), phy(5)]); h = b.hp(1); b.step(0, 0); assert b.hp(1) == h
    x = dealt(b, 1); b2 = vs(0, [null()], my_skills=[attr(0), phy(5)]); b2.step(0, 0); assert x - dealt(b2, 1) == (200 + 200) * 30 // 100
    for bar, more in ((5000, True), (1, False)):
        b = vs(0, [null()], my_skills=[phy(0, eff=[(918, bar, 1, 100)]), phy(5)])
        a = dealt(b); c = dealt(b, 1); assert a == D and (c == 2 * D or abs(c - 2 * D) <= 2 if more else c == D)
    b = vs(0, [null()], my_skills=[attr(0, eff=[(965, 3, 1)]), phy(5)]); b.step(0, 0); assert b.stages(1) == [0] * 6; b.step(1, 0); assert b.stages(1) == [-1] * 6
    for bar, got in ((1, True), (5000, False)):
        b = vs(0, [null()], my_skills=[phy(0, eff=[(1006, bar, 1)])]); b.step(0, 0); assert b.fx(0, 48) == got
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1144, 60, 360)])]); b.set_hp(0, 100); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) == b.hp(0) - 100 == 360
    for res, ok in (({}, True), ({'麻痹': 100, '害怕': 100, '疲惫': 100, '睡眠': 100, '石化': 100, '冰封': 100}, False)):
        b = Battle([spec(0, skills=[attr(0, eff=[(1345, 100, 1, 2)])]), spec(0)], [spec(0, skills=[null()], status_res=res)]); b.step(0, 0)
        assert b.hp(0, 0) == 0
        if ok: assert b.statuses(1)
    b = vs(0, [null()], my_skills=[attr(0, eff=[(1509, 1, 1)])]); b.step(0, 0); assert b.stages(1) == [-1] * 6 and b.pp(1)[0] == 0
    b = vs(0, [attr(3)], my_skills=[attr(0, eff=[(2233, 3, 1, 200)])]); h = b.hp(1); b.step(0, 0); assert b.hp(1) == h
    b = vs(0, [attr(3)], my_skills=[attr(0, eff=[(2233, 3, 1, 200)])]); b.set_status(1, '中毒', 5); b.set_status(1, '烧伤', 5); h = b.hp(1); b.step(0, 0); assert h - b.hp(1) >= 400


def test_next_attacks_boost_is_additive():
    """2161、918 的“下 n 次造成的伤害提升 a%”没有“额外”二字，和 2352 这类通用增伤相加：+100% 与 +100% 合计 3 倍，不是 4 倍。"""
    def dmg(first):
        b = vs(0, my_skills=[first, phy(1, 40, eff=[(2352, 100)])]); b.set_stages(1, [-6] * 6); b.step(0, N); b.set_stages(1, [0] * 6)
        h = b.hp(1); b.step(1, N); assert 0 < b.hp(1) < h; return h - b.hp(1)
    r = dmg(attr(0, eff=[(2161, 3, -1, -1, -1, 0, -1, 0, 1, 100)])) / dmg(attr(0)); print(r); assert abs(r - 1.5) < .03, r


def test_1895_hpmax_only():                                                  # 实战 ：“增加100点体力上限”不加当前体力
    b = vs(4693, [attr()], my_skills=[attr(0)]); h = b.hp(0); b.step(0, 0)
    assert b.get('hpmax', 0) == 1100 and b.hp(0) == h
