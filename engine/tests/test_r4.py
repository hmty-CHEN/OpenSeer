"""第二轮复核（第 5 席）：b2、b3、b4、c1。"""
from test_c1 import mk, E, hit, NOP, has
from test_g1 import N

XW = 4995


# ───── 玄武 4995：己方或对方背包里有玄武时，主动下场视为驱逐下场，“主动下场”效果不触发（cv53161127“不会触发关于主动下场的效果”、cv51562529） ─────
def test_xuanwu_blocks_voluntary_leave_of_uranus():
    for fteam, want in (((0,), True), ((XW,), False)):
        b = mk(4126, [NOP], team=(0,), fsk=[NOP], fteam=fteam); b.step(6, N)
        assert b.fx(0, 4724) == want or b.fx(0, 4725) == want, (fteam, b.log)


def test_xuanwu_blocks_voluntary_leave_of_sprinty():
    for fteam, want in (((0,), True), ((XW,), False)):
        b = mk(4600, [NOP], team=(0,), fsk=[NOP], fteam=fteam); b.set_hp(0, 700); b.step(6, N)
        assert (b.hp(0) == 700) == want, (fteam, b.hp(0))


# ───── 1296 进入自然庇佑即回复 200/300/400（opus501830859405807432，提取图鉴数据整理） ─────
def test_1296_heals():
    b = mk(0, [E((1296, 2, 100))], fsk=[hit(10)], det=False); b.set_hp(0, 100)
    b.step(0, 0)
    h = b.hp(0); b.set_hp(0, 100); b.step(0, 0)
    assert 100 < b.hp(0) <= 500, (h, b.hp(0), b.log)


# ───── 1779 只认主动切换和死亡切换：玄武在包时主动下场视为驱逐下场，不触发（cv53161127） ─────
def test_1779_not_on_expel_like_switch():
    for fteam, hit_ in (([0], True), ([XW], False)):
        b = mk(0, [E((1779, 2, 3)), NOP], fsk=[NOP], fteam=fteam); b.set_hp(0, 100); b.step(0, 0)
        b.step(N, 6); assert (b.hp(0) > 100) == hit_, (fteam, b.hp(0), b.log)


# ───── 812 冥腐之沙华：“回合结束时”减少体力，不是出手当时（官方技能原文） ─────
def test_812_at_turn_end():
    b = mk(0, [E((812, 4))], fsk=[E((1005, 4))]); b.set_stages(0, [0, 0, 0, 0, 2, 0]); b.step(0, 0)
    assert b.hp(1) == 500, (b.hp(1), b.log)   # 对手后手回血时还没扣；立即结算的话会变成 750


# ───── 2524 计入的对手攻击值只看面板，不看强化弱化（作者 2026-08-05，opus1224044694214803480#reply308999824881） ─────
def test_2524_uses_panel_of_foe():
    r = []
    for up in (1, 6):
        b = mk(0, [hit(100, (2524,))], fsk=[NOP]); b.set_stages(1, [up, 0, up, 0, 0, 0]); b.step(0, 0); r.append(1000 - b.hp(1))
    assert r[0] == r[1] > 0, r
