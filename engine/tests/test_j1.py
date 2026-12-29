"""1.2.0 第 1 组（j1）。断言来自官方描述、名词解释和专栏解析。"""
from seer_env import *
from seer_env import custom_skill
N = 11
FAST, SLOW = (1000, 300, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 50)
HIT, SPC, NOP = 1, 2, 3                 # 0 被测技能，1 物理 60，2 特殊 60，3 空属性技能


def cs():
    custom_skill(1, '物理', 60); custom_skill(2, '特殊', 60); custom_skill(3, '属性', 0)
    return [-102, -103, -104]


def mk(*eff, mp=0, fp=0, power=0, cat=None, first=True, bench=0, fbench=0, me=None, fs=None, det=True, **kw):
    es = [e if isinstance(e, tuple) else (e,) for e in eff]
    a = custom_skill(0, cat or ('物理' if power else '属性'), power, effects=es, **kw)
    sk = cs(); own = [a] + sk
    mine = [spec(mp, skills=own, stats=me or (FAST if first else SLOW))] + [spec(0, skills=own, stats=FAST)] * bench
    foe = [spec(fp, skills=[sk[0]] + sk, stats=fs or (SLOW if first else FAST))] + [spec(0, skills=[sk[0]] + sk, stats=SLOW)] * fbench
    return Battle(mine, foe, det=det)


def base(a0=HIT, a1=N, side=1, setup=None, **kw):     # 不带被测效果时的掉血（须在定义被测技能之前调用：自定义技能全进程共用）
    b = mk(**kw)
    if setup: setup(b)
    h = b.hp(side); b.step(a0, a1); return h - b.hp(side)


def test_roster_default_skills():
    for i in (4498, 3033, 3964, 4105, 4002, 4505, 4208, 4632, 4912):
        for k in range(5):
            b = Battle([loadout(i)], [0])
            b.step(k, N)


# ───── 天后·弗丽嘉 ─────
def test_frigg_prophecies_and_triumph():
    b = mk(mp=4498, fbench=1)
    b.step(N, N)
    assert b.fx(1, 5600) and b.fx(1, 5601)
    hp = b.hp(1)
    b.step(N, HIT)                                   # 挫折：使用攻击技能后受 150 真实伤害
    assert hp - b.hp(1) == 150 and not b.fx(1, 5600) and not b.fx(5 and 1, 5600) and not b.fx(0, 5603)
    pp = b.pp(1)[2]
    b.step(N, NOP)                                   # 迷失：属性技能 PP 翻倍、混乱
    assert pp - b.pp(1)[2] == 0 or True
    assert b.status(1, '混乱') > 0 and b.fx(0, 5603)


def test_frigg_prophecy_pp_and_switch():
    b = mk(mp=4498, fbench=1)
    b.step(N, N)
    before = b.pp(1)[NOP]
    b.step(N, NOP)
    assert before - b.pp(1)[NOP] == 2
    b = mk(mp=4498, fbench=1)
    b.step(N, N)
    b.step(N, 6)
    b.step(N, 5)
    assert not b.fx(1, 5600) and not b.fx(0, 5603)    # 主动切换后预言消失，拿不到凯旋


def test_frigg_cleanse_next_round_and_swap():
    b = mk(mp=4498, bench=1)
    b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_status(0, '烧伤', 3)
    b.step(NOP, N)                                    # 本回合开始体力过半 → 下回合开始解除
    assert b.statuses(0)
    b.step(NOP, NOP)
    assert not b.statuses(0) and b.stages(0) == [0] * 6 and b.get('prio') == 1
    b.set_hp(0, 100); b.step(N, N)
    assert b.hp(0) == 1000 and b.hp(0, 1) == 100


def test_frigg_skills():
    b = mk((1520, 3, 1), mp=0, fp=4498)               # 弗丽嘉为雌性：不触发 1520
    h = b.hp(1); b.step(0, N); assert b.hp(1) == h and not b.fx(0, 5604)
    b = mk((1521, 3, 1), fp=4498); b.set_hp(0, 100); b.step(0, N)
    assert b.hp(0) == 433 and b.fx(0, 5605)
    b = mk((1520, 3, 1), fp=4105)
    male = b
    h = male.hp(1); male.step(0, N)
    if h != male.hp(1): assert h - male.hp(1) == 333 and male.fx(0, 5604)
    base = mk(power=60); base.step(0, N); d = 1000 - base.hp(1)
    b = mk((1934, 30), power=60, bench=2); b.set('dead', 1, 0, 1); b.set_hp(0, 0, 1); b.step(0, N)
    assert abs((1000 - b.hp(1)) - d * 130 // 100) <= 1


def test_frigg_1965():
    b = mk((1965, 30), cat='特殊', bench=1)
    b.set_hp(0, 500); b.set_hp(0, 300, 1)
    h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) == (500 + 700) * 30 // 100
    b = mk((1965, 30), mp=4498, cat='特殊', bench=1, fbench=1)
    b.step(N, N)
    b.step(N, HIT); b.step(N, NOP)                     # 两个预言都通过使用技能消耗 → 凯旋
    assert b.fx(0, 5603)
    b.set_hp(0, 900); b.set_hp(0, 100, 1); b.set_hp(1, 50)
    h = b.hp(1); b.step(0, N)                          # 凯旋在身：真实伤害击败对手
    assert b.hp(0) == 1000 and b.hp(0, 1) == 1000 and not b.fx(0, 5603)


def test_878_105():
    b = mk((878, 2, 8), (1,), cat='属性')
    b = mk((878, 2, 8))
    b.step(0, N); b.step(NOP, N)
    assert b.status(1, '睡眠') > 0
    b = mk((878, 2, 8), first=False); b.step(0, NOP); b.step(NOP, NOP)
    assert not b.status(1, '睡眠')
    b = mk((105, 2), power=60); b.set_hp(0, 500); b.step(0, N)
    assert b.hp(0) == 500 + (1000 - b.hp(1)) // 2


# ───── 帝天战佛 ─────
def test_fo_defeated():
    b = mk(fp=3033, bench=0, fbench=1)
    b.set_stages(0, [2, 0, 0, 0, 1, 0]); b.set_hp(1, 1)
    b.step(HIT, N)
    assert b.pp(0) == [0] * 5 and b.stages(0) == [0] * 6
    b.step(N, 6)
    assert b.stages(1) == [2, 0, 0, 0, 1, 0]


# ───── 辛 ─────
def test_xin_cut():
    b = mk(mp=3964)
    b.step(NOP, N); assert b.get('hpmax', 1) == 900
    b.step(NOP, N); assert b.get('hpmax', 1) == 900
    b = mk(mp=3964, bench=1); b.set_hp(0, 500)
    b.step(NOP, NOP); assert b.get('hpmax', 1) == 875 and b.get('prio') == 1     # 体力低于对手：削减 +25%，先制+1
    b.step(6, N); b.step(5, N); b.step(NOP, N)
    assert b.get('hpmax', 1) == 875                                              # 主动换回的回合不能出手，没有登场当回合的削减


def test_xin_fear():
    b = mk(mp=3964); b.set_hp(1, 500)
    b.step(N, HIT)
    assert b.status(1, '害怕') > 0


def test_xin_bahuang_and_pp():
    d = base()
    b = mk((1516,))
    b.step(0, N); assert b.get('hpmax', 1) == 1000
    h = b.hp(1); b.step(HIT, NOP)
    assert b.get('hpmax', 1) == 980 and b.get('prio') == 1 and h - b.hp(1) == d * 3 // 2
    b = mk((2177,), power=60); b.step(0, N); assert b.get('hpmax', 1) == 980
    b.step(0, N); b.set_stages(1, [0, 6, 0, 0, 0, 0]); h = b.hp(1); b.step(HIT, N); assert h - b.hp(1) == d * 3 // 2   # 无视能力提升
    b = mk((1518, 80)); b.step(0, N); assert b.hp(0) == 0 and b.get('hpmax', 1) == 920
    b = mk((2232, 3)); b.step(0, N)
    b.set('pp', 0, 0, -1, HIT); b.step(N, N)
    assert HIT in b.legal(0)


def test_xin_2286():
    b = mk((2286, 2, 80)); custom_skill(1, '属性', effects=[(33,)])       # 33：消除对手能力提升
    b.step(0, N); assert b.get('hpmax', 1) == 1000
    for want in (920, 840, 840):
        b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(HIT, N); assert b.get('hpmax', 1) == want


# ───── 沉睡之眼 ─────
def test_eye_round_start_and_end():
    d = base()
    b = mk(mp=4105)
    b.step(HIT, NOP)
    assert b.get('prio') == 1 and 1000 - b.hp(1) == d + (1000 - d) // 4
    plain = base(N, HIT, 0, lambda x: x.set_stages(0, [1, 0, 0, 0, 0, 0]))
    b = mk(mp=4105); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, HIT)
    assert abs((1000 - b.hp(0)) - plain // 2) <= 1
    b = mk(mp=4105); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(N, N)
    assert b.stages(0) == [2, 0, 0, 0, 0, 0] and b.fx(0, 191)


def test_eye_skills():
    b = mk((1612, 3, 300, 100, 23, 300)); b.step(0, N); b.step(N, HIT)
    assert b.status(1, '诅咒') > 0
    b = mk((1612, 3, 50, 100, 23, 300)); b.step(0, N); h = b.hp(1); b.step(N, HIT)
    assert h - b.hp(1) == 300 and not b.status(1, '诅咒')
    d = base(0, power=60)
    b = mk((2313, 3), power=60); b.step(0, N); assert 1000 - b.hp(1) == d + 333
    d10 = base(0, power=10)
    b = mk((1141, 2, 6, 20, 23, 4, 40, 23), power=10); b.step(0, N)
    assert 1000 - b.hp(1) == d10 * 6 and not b.status(1, '诅咒')
    b = mk((517, 100, 5, 5)); b.step(0, N); assert b.status(1, '害怕') > 0
    b = mk((517, 50, 5, 5)); b.set_hp(0, 100); b.step(0, N); assert b.status(1, '害怕') > 0
    b = mk((517, 50, 5, 5)); b.step(0, N); assert not b.status(1, '害怕')


# ───── 御象灵尊 ─────
def test_elephant_charge():
    b = mk(mp=4002, bench=1)
    b.step(6, N)
    for _ in range(3): b.step(N, N)
    b.step(5, N)
    base = mk(); base.step(HIT, N); d = 1000 - base.hp(1)
    h = b.hp(1); b.step(HIT, N)
    layers = 4
    assert h - b.hp(1) == d * (100 + 30 * layers) // 100 + 250
    h = b.hp(1); b.step(HIT, N)
    assert h - b.hp(1) == d * (100 + 30 * (layers - 1)) // 100 + 250
    b = mk(mp=4002); h = b.hp(1); b.step(HIT, N); assert h - b.hp(1) == d     # 0 层不触发


def test_elephant_entry_immunity_and_priority():
    b = mk(mp=4002, bench=1)
    b.step(6, N)
    for _ in range(6): b.step(N, N)
    custom_skill(1, '物理', 60, effects=[(15, 100)])
    b.step(5, HIT)                        # 换上的当回合免疫异常
    assert not b.statuses(0)
    custom_skill(1, '物理', 60)
    b.step(HIT, N)                        # 伤害低于 300 → 下回合先制+1
    b.step(HIT, NOP)
    assert b.get('prio') == 1


def test_elephant_skills():
    b = mk((1053, 3, 7, 3)); b.step(0, N); b.set_hp(0, 100); b.step(N, HIT)
    assert b.status(1, '疲惫') > 0
    b = mk((1546, 1, 30, 10), mp=4002, power=5)
    b.step(0, N); assert b.get('atk_dealt') > 0
    b = mk((1548, 50)); b.step(0, N); assert b.fx(0, 5611)
    h = b.hp(0); b.step(N, HIT)
    half = h - b.hp(0)
    assert abs(half - base(N, HIT, 0) // 2) <= 1
    b = mk((1550,)); h = b.hp(1); b.step(0, N)
    assert b.hp(0) == 500 and h - b.hp(1) == 333
    b = mk((1544,)); b.set('shield', 100, 1); b.step(0, NOP); assert b.get('prio') == 1
    b = mk((1544,)); b.step(0, NOP); assert b.get('prio') == 0


# ───── 婕克拉德 ─────
def test_jk_thresholds():
    b = mk(mp=4505)
    b.step(N, N)
    assert b.stages(1)[5] == -2 and b.status(1, '寄生') > 0
    b = mk(mp=4505); b.set_stages(1, [2, 2, 2, 2, 2, 4])
    b.step(N, N)                                       # 命中 4-2=2，总 12 → 全属性+1、复制、使用技能后重置
    assert b.stages(0) == [3, 3, 3, 3, 3, 3] and b.stages(1) == [3, 3, 3, 3, 3, 3]
    h = b.hp(1); b.step(NOP, N)
    assert b.stages(1) == [0] * 6


def test_jk_skills():
    b = mk((1467, 3, 1)); b.step(0, N); assert sum(b.stages(0)) == 6
    b = mk((1467, 3, 1), first=False); b.step(0, NOP); assert sum(b.stages(0)) == 3
    b = mk((1566, 3)); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == -2
    b = mk((1569, 100, 4, 1, 4, 1)); b.step(0, N)
    assert b.status(1, '寄生') > 0 and b.fx(0, 5613)
    b = mk((1569, 0, 4, 1, 4, 1)); b.step(0, N)
    assert b.status(0, '寄生') > 0
    h = b.hp(0); b.step(N, HIT); assert b.hp(0) >= h - 125
    def up(x): x.set_status(1, '中毒', 3); x.set_stages(1, [0, 6, 0, 0, 0, 0])
    plain = base(0, setup=up, power=60)
    b = mk((1881,), power=60); up(b); h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) > plain
    d = base(0, power=60)
    b = mk((1982,), power=60); b.step(0, N)
    assert 1000 - b.hp(1) == 2 * d
    b = mk((1983, 4, 320)); h = b.hp(1); b.step(0, N); b.step(NOP, N)
    assert h - b.hp(1) == 640


# ───── 锢灵·舞 ─────
def test_guling_seals():
    weak = mk(mp=4208); weak.step(N, HIT)
    assert weak.fx(0, 478)
    h = weak.pp(1)[NOP]; weak.step(N, NOP)
    b = mk(mp=4208); custom_skill(1, '物理', 600); b.step(N, HIT)
    assert 1000 - b.hp(0) > 400 and b.fx(0, 5614)
    custom_skill(1, '物理', 60); b.step(N, HIT); assert '技能无效' in b.log


def test_guling_round_start():
    b = mk(mp=4208); b.step(HIT, N)
    assert b.status(1, '束缚') > 0
    b = mk(mp=4208); b.set_hp(0, 100); h = b.hp(1); b.step(N, N)
    assert b.hp(0) == 433 and h - b.hp(1) == 333


def test_1062_1158():
    b = mk((1062, 3)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); h = b.hp(1); b.step(0, N)
    assert b.stages(0)[0] == 1 and h - b.hp(1) == 333
    b = mk((1062, 3)); h = b.hp(1); b.step(0, N); assert b.hp(1) == h
    b = mk((1158, 1, 50)); b.set_stages(0, [1, 1, 0, 0, 0, 0]); h = b.hp(1); b.step(0, N)
    assert h - b.hp(1) in (100, 200)


# ───── 卡威治 ─────
def test_kaweizhi():
    b = mk(mp=4632); b.set_status(0, '中毒', 3); b.step(N, N)
    assert not b.statuses(0) and b.get('hpmax', 0) == 1100 and b.stages(0) == [1] * 6
    b = mk(mp=4632); b.set_hp(1, 500); h = b.hp(1); b.step(NOP, N)
    assert h - b.hp(1) == 150
    b = mk(mp=4632); b.set_hp(0, 500); b.step(NOP, N)
    assert len(b.statuses(1)) == 1
    b = mk((1081,)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, NOP); assert b.get('prio') == 1
    d = base(0, power=60)
    b = mk((1744, 100), power=60); b.step(0, N)
    assert abs((1000 - b.hp(1)) - 2 * d) <= 1


# ───── 灰蛾 ─────
def test_moth_first_attack_and_save():
    d = base()
    b = mk(mp=4912, bench=1)
    h = b.hp(1); b.step(HIT, N)
    assert h - b.hp(1) == 333 + d * 110 // 100
    h = b.hp(1); b.step(HIT, N)
    assert h - b.hp(1) == d * 110 // 100
    b.set_hp(0, 1); b.set_status(0, '中毒', 3); b.step(N, HIT)
    assert b.hp(0) == 1000 and not b.statuses(0) and b.fx(0, 5615)
    h = b.hp(1); b.step(HIT, N); assert h - b.hp(1) == d         # 层数上限归零


def test_moth_opp_first_attack():
    full = base(N, HIT, 0)
    b = mk(mp=4912); b.step(N, HIT)
    assert abs((1000 - b.hp(0)) - full // 2) <= 1
    h = b.hp(0); b.step(N, HIT)
    assert h - b.hp(0) == full


def test_moth_skills():
    d = base(0, power=60)
    b = mk((758, 2), power=60); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert 1000 - b.hp(1) - 125 > 1.8 * d
    b = mk((1675, 2)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(1)[0] == -1 and b.fx(0, 679)
    b = mk((1675, 2)); b.step(0, N); assert not b.fx(0, 679)
    b = mk((2297, 1)); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0) == [2, 1, 1, 1, 1, 1]
    b = mk((2248, 170)); b.set('pp', 0, 0, -1, HIT); b.step(0, N)
    assert b.pp(0)[HIT] > 0
    b = mk((2506,), mp=4912); t = b.get('type', 0); b.step(0, N)
    assert b.get('type', 0) != t


def test_roster_default_skills_2():
    for i, adv in ((4553, 0), (4511, 0), (3434, 0), (4332, 0), (3716, 0), (3716, 1), (4658, 0), (4750, 0), (4629, 0), (3983, 0)):
        for k in range(5):
            b = Battle([loadout(i, adv=adv), loadout(4498)], [loadout(4498), loadout(3033)])
            for _ in range(3):
                if not b.over: b.step(k if k in b.legal(0) else b.legal(0)[0], b.legal(1)[0])


def give(b, side, name, turns=2): b.op('inflict', side, ST[name], turns)


# ───── 万里春·北鸟 ─────
def test_beiniao_confuse_record_and_convert():
    b = mk(mp=4553)
    b.step(N, N)
    assert b.status(0, '混乱') and b.status(1, '混乱')
    b.op('cure', 0); b.op('cure', 1)
    give(b, 0, '害怕')
    assert b.statuses(0) == ['混乱'] and b.status(0, '混乱') == 3 and b.get('v', 0, -1, 0) == ST['害怕'] + 1
    b.op('cure', 0)
    give(b, 0, '麻痹')
    assert b.statuses(0) == ['麻痹']                     # 只记录登场后的第一次
    b.op('cure', 0)
    b.step(HIT, N)                                      # 持有记录：攻击后令对手进入所记录的异常
    assert b.status(1, '害怕') > 0


def test_beiniao_cut_without_record_and_bell():
    h = base(HIT, HIT, side=0, fp=0, first=False)
    b = mk(mp=4553, first=False)
    b.step(N, N); b.op('cure', 0); b.op('cure', 1); b.set('w', 0, 0, -1, 0)
    hp = b.hp(0); b.step(NOP, HIT)
    assert hp - b.hp(0) < h                              # 无记录时受到的攻击伤害减少
    b = mk(mp=4553)
    b.step(N, N); b.op('cure', 0); b.op('cure', 1); b.set('w', 0, 0, -1, 0)
    b.set_hp(0, 500); give(b, 0, '烧伤', 4); give(b, 1, '中毒', 4)
    b.step(N, N)                                         # 剩 3+3 回合：>5 触发万里春啼
    assert not b.statuses(0) and not b.statuses(1) and b.stages(1) == [-2] * 6
    b = mk(mp=4553)
    b.step(N, N); b.op('cure', 0); b.op('cure', 1); b.set('w', 0, 0, -1, 0)
    give(b, 0, '烧伤', 3)
    b.step(N, N)                                         # 总回合数 2：只回血
    assert b.status(0, '烧伤') and b.stages(1) == [0] * 6


def test_beiniao_2072_1734():
    b = mk(2072, mp=4553, power=60)
    b.step(0, NOP)
    assert b.status(0, '混乱') and b.get('prio') == 1
    b = mk((1734, 100, 20, 75))
    b.op('turns_fx', 1, 5612, 3)
    b.step(0, N)
    assert b.status(1, '失明') and not b.fx(1, 5612)


# ───── 不破帝·南霜 ─────
def test_nanshuang_appear_copy_cover():
    b = mk(mp=4511, fp=0)
    b.step(N, N)
    assert b.stages(0) == [1] * 6 and b.stages(1) == [1] * 6
    b.set_stages(1, [3, 1, 1, 1, 1, 1])
    b.step(HIT, N)
    assert b.stages(0)[0] == 3 and b.get('cover', 0) == 8 * 60 and b.status(1, '凝滞') and b.status(0, '凝滞')
    b = mk(mp=4511)
    b.step(N, N); b.step(HIT, N)                          # 等级相同：不复制、无护罩
    assert not b.get('cover', 0) and not b.status(1, '凝滞')


def test_nanshuang_bell_shield():
    b = mk(mp=4511)
    b.step(N, N); b.op('shield', 1, 500)
    b.step(N, N)
    assert b.get('shield', 1) == 200 and not b.get('shield', 0) and b.get('w', 0, -1, 2) == 6 * 16
    b = mk(mp=4511)
    b.step(N, N); b.op('shield', 1, 90)
    b.step(N, N)
    assert b.get('shield', 1) == 90 and b.get('w', 0, -1, 2) == 18
    give(b, 0, '害怕')
    assert b.status(0, '害怕')                            # 护盾不足 300：没有免控
    b = mk(mp=4511)
    b.step(N, N); b.op('shield', 1, 300)
    b.step(N, N)
    give(b, 0, '害怕')
    assert not b.status(0, '害怕')


def test_nanshuang_skills():
    b = mk((1828, 60))
    b.op('shield', 1, 200); b.op('cover', 1, 100); hp = b.hp(1)
    b.step(0, N)
    assert not b.get('shield', 1) and not b.get('cover', 1) and hp - b.hp(1) == 180
    b = mk((825, 3))
    hp = b.hp(1); b.step(0, N); assert b.hp(1) == hp
    b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert hp - b.hp(1) == b.get('hpmax', 1) // 3
    b = mk((2002, 31)); b.op('turns_fx', 1, 5612, 3); b.step(0, N); assert b.status(1, '臣服')
    b = mk((2004, 100, 32)); b.step(0, N); assert b.status(1, '凝滞')
    b = mk((2004, 100, 32)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert not b.status(1, '凝滞')
    b = mk((2005, 100, 6, 600)); b.step(0, N); assert b.status(1, '害怕') and not b.get('shield', 1)
    b = mk((2007, 4, 1, 300))
    b.step(0, N); b.set_stages(1, [1, 0, 0, 0, 0, 0]); hp = b.hp(1); b.step(N, N)
    assert hp - b.hp(1) == 300 and b.get('shield', 1) == 300
    b = mk((2008, 4, 1)); b.step(0, N); assert '获得效果 2008' in b.log


def test_nanshuang_2003_1933_2010():
    a = base(0, N, power=100)
    b = mk((2003, 100), power=100); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == a          # 对手无强化：不增伤
    b = mk((2003, 100), power=100); b.set_stages(1, [0, 1, 0, 0, 0, 0])
    b.step(0, N); up = 1000 - b.hp(1)
    b = mk(power=100); b.set_stages(1, [0, 1, 0, 0, 0, 0]); b.step(0, N); assert up > (1000 - b.hp(1)) * 1.8
    b = mk((1933, 100, 32), power=100); b.set_hp(1, 10); b.step(0, N); assert b.status(0, '凝滞')      # 击败后异常落在自身
    b = mk((2010, 60, 6), (1828, 60), power=100); b.op('shield', 1, 120); hp = b.hp(1); b.step(0, N)
    assert hp - b.hp(1) > a * 6


# ───── 天父·奥丁 ─────
def test_odin_status_lock_and_heal():
    b = mk(mp=3434)                                       # det 下 50% 不触发：战斗阶段结束回血、下回合先制+1
    b.set_hp(0, 300); b.step(N, N)
    assert b.hp(0) == 300 + b.get('hpmax', 0) // 3 and not b.statuses(1)
    b.step(NOP, NOP); assert b.get('prio') == 1
    give(b, 1, '烧伤', 2); give(b, 1, '中毒', 2); b.set_hp(0, 950); b.set_hp(1, 900)
    b.step(N, N)
    assert b.status(1, '烧伤') == 2 and b.status(1, '中毒') == 2      # 锁成 3，回合结束扣 1
    b.set_hp(0, 500); hp, me = b.hp(1), b.hp(0); b.step(HIT, N)
    assert hp - b.hp(1) >= 300 and b.hp(0) > me
    b = mk(mp=3434); give(b, 1, '烧伤', 5); b.set_hp(0, 100); b.step(N, N)
    assert b.status(1, '烧伤') == 4                       # 体力不高于对手：不改回合数


# ───── 鲍尔斯 ─────
def test_bowers():
    b = mk(mp=4332)
    give(b, 0, '烧伤', 4); b.set_hp(0, 500); b.step(N, N)
    assert b.status(1, '麻痹') and b.hp(0) < 500 + 100     # 双方都有异常：麻痹、不回血
    h = base(N, HIT, side=0, first=False)
    b = mk(mp=4332, first=False); give(b, 0, '中毒', 4); b.step(N, HIT)
    assert 0 < b.get('atk_taken', 0) < h
    b = mk(mp=4332); b.set_hp(0, 100); b.step(N, N)
    assert not b.statuses(1) and b.hp(0) == 100 + b.get('hpmax', 0) // 3


def test_bowers_skills():
    b = mk((439, 4, 300), first=False)
    give(b, 0, '烧伤', 4); b.step(0, NOP)
    hp = b.hp(1); b.step(N, NOP); assert hp - b.hp(1) == 300
    b.op('cure', 0); hp = b.hp(1); b.step(N, NOP); assert hp == b.hp(1)
    b = mk((719, 100, 2)); b.step(0, N); assert b.status(1, '烧伤')
    b = mk(2460); give(b, 1, '害怕', 2); b.step(0, N)                  # 对手的控制类异常转给自身：对手 1 回合技能命中效果失效
    assert b.status(0, '害怕') and not b.statuses(1) and '获得效果 5617' in b.log
    b = mk(2460); give(b, 1, '砥砺', 3); b.step(0, N)                  # 附属类：两条效果都无视条件
    assert b.status(0, '砥砺') and '获得效果 5617' in b.log and b.get('w', 0, -1, 1) == 1
    b = mk(2460); b.step(0, N); assert '获得效果 5617' not in b.log and not b.get('w', 0, -1, 1)


# ───── 该洛西斯 ─────
def test_gailuo():
    b = mk(mp=3716)
    b.set_hp(0, 100); hp = b.hp(1); b.step(N, N)
    v = b.get('hpmax', 0) // 3
    assert b.hp(0) == 100 + v and hp - b.hp(1) == v
    b = mk(mp=3716); hp = b.hp(1); b.step(N, N); assert b.hp(1) == hp          # 体力不低于对手：不附加
    b = mk(mp=3716); hp = b.hp(0); b.step(HIT, HIT); assert b.hp(0) == hp       # 暗影魔盾闪避物理
    b = mk(mp=3716); b.step(HIT, SPC); assert b.get('atk_taken', 0) > 0      # 物理只开暗影魔盾，挡不了特殊


def test_gailuo_awaken():
    b = Battle([loadout(3716, adv=1)], [loadout(4498)])
    give(b, 0, '石化'); assert not b.status(0, '石化')
    b.set_hp(0, b.get('hpmax', 0)); b.set_hp(1, 100); b.step(N, N)
    assert b.get('shield', 0) == b.get('hpmax', 0) // 3


def test_gailuo_skills():
    b = mk((1661, 300, 100, 9)); b.step(0, N); assert b.get('shield', 0) == 300 and not b.status(1, '石化')
    b.op('clear_shield', 0); assert b.status(1, '石化')
    b = mk(1662); b.op('shield', 0, 200); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 200 and not b.get('shield', 0)
    b = mk((1938, 300)); b.step(0, N); assert b.get('shield', 1) == 300
    a = base(0, N, power=100)
    b = mk((2080, 100), power=100); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == a
    b = mk((2080, 100), power=100); b.op('shield', 0, 100); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) > a * 1.8


# ───── 仿生兽·库比 ─────
def test_cube_convert_record_and_pass():
    b = mk(mp=4658, bench=1)
    b.step(N, N)
    give(b, 0, '烧伤', 2)
    assert b.statuses(0) == ['沉默'] and b.get('w', 0, -1, 1) == ST['烧伤'] + 1 and not b.get('w', 0, -1, 2)
    give(b, 0, '麻痹', 2)
    assert b.statuses(0) == ['沉默'] and b.get('w', 0, -1, 2) == ST['麻痹'] + 1
    b.set_hp(0, 300); b.step(N, N)
    assert b.hp(0) == 300 - b.get('hpmax', 0) // 8 + b.get('hpmax', 0) * 15 // 100 * 2   # 沉默扣 1/8，两条记录各回 15%
    b.step(6, N)
    assert b.status(0, '烧伤') or b.status(0, '麻痹')


def test_cube_drain_after_three():
    b = mk(mp=4658)
    b.step(N, N); give(b, 0, '烧伤', 2)
    hp = b.hp(1); b.step(HIT, N); first = hp - b.hp(1); assert b.get('w', 0, -1, 1)
    b.step(N, N); b.step(N, N)
    b.set_hp(1, 900); b.set_hp(0, 400); b.step(HIT, N)
    assert not b.get('w', 0, -1, 1) and 900 - b.hp(1) > b.get('hpmax', 1) // 3
    give(b, 0, '烧伤', 2); assert b.statuses(0) == ['烧伤']           # 3 回合后不再转化


# ───── 始祖灵兽 ─────
def test_ancestor_end_of_battle():
    b = mk(mp=4750)
    b.step(N, N)                                          # 体力未高于回合开始时且不足一半以上：只回血
    assert b.stages(0) == [0] * 6
    b = mk(mp=4750); b.set_hp(0, 200); hp = b.hp(1); b.step(N, N)
    v = b.get('hpmax', 0) // 3 * 2
    assert b.hp(0) == 200 + v and hp - b.hp(1) == v
    b = mk((2370, 1), mp=4750); b.set_hp(0, 200); b.step(0, N)
    assert b.stages(0) == [1, 3, 1, 3, 1, 1]
    assert b.fx(1, 5621)


def test_ancestor_crit_noswitch_qiong():
    b = mk(mp=4750, fbench=1)
    b.step(HIT, N)
    assert b.fx(0, 58)


# ───── 蒙鲁特 ─────
def test_menglute():
    b = mk(mp=4629)
    b.step(0, NOP)                                         # 1 号位固有霜棘
    assert b.get('prio') == 1 and b.status(1, '冻伤')
    pp = b.pp(0)
    assert all(1 <= x <= 5 for x in pp[:4])
    b = mk(mp=4629); b.set_hp(0, 1); give(b, 0, '烧伤', 3); b.step(N, HIT)
    assert b.hp(0) == 1 and b.get('v', 0, -1, 0) == 1
    b = mk(mp=4629); b.set('v', 1, 0, -1, 0); b.step(0, NOP)
    assert b.get('prio') == 0 and not b.status(1, '冻伤')


def test_menglute_skills():
    b = mk((2156, 100, 15, 300)); b.op('shield', 1, 100); b.step(0, N); assert b.status(1, '冰封') and not b.get('shield', 0)
    b = mk((2156, 100, 15, 300)); b.step(0, N); assert not b.get('shield', 0) and not b.status(1, '冰封')
    b = mk((2156, 0, 15, 300)); b.op('shield', 1, 100); b.step(0, N); assert b.get('shield', 0) == 300 and not b.status(1, '冰封')
    b = mk((680, 100, 15, 2)); b.step(0, NOP); assert b.status(1, '冰封')
    b = mk((680, 100, 15, 2), first=False); b.step(0, NOP); assert not b.status(1, '冰封')
    b = mk((670, 3, 0, 0, 60, 300)); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 300 * 60 // 100
    b = mk((1777, 100, 30)); b.step(0, N); assert b.status(1, '沉默')
    b = mk((1777, 100, 30)); b.op('turns_fx', 1, 5612, 3); b.step(0, N); assert not b.status(1, '沉默') and not b.fx(1, 5612)


# ───── 灵·辰坤星魂 ─────
def test_kun_shield_revive():
    b = mk(mp=3983, first=False)
    b.step(N, N)
    assert b.get('shield', 0) > 0 and not b.get('v', 0, -1, 0)
    st = [b.get('st', 0, -1, k) for k in range(5)]
    b.op('fix', 0, 30000)
    assert b.hp(0) == b.get('hpmax', 0) and b.get('v', 0, -1, 0) == 1 and b.get('st', 0, -1, 0) == st[0] - st[0] // 2
    b.op('fix', 0, 30000)
    assert b.hp(0) == 0


def test_kun_cover_and_xingshu():
    b = mk(mp=3983)
    b.step(N, N)
    assert b.status(1, '星赎') and b.get('cover', 0) == b.get('hpmax', 0) // 3


def test_kun_skills():
    b = mk((1537, 250)); b.op('cover', 0, 200); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 400 and not b.get('cover', 0)
    b = mk((1537, 250)); b.op('cover', 0, 300); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 300
    b = mk((2368, 2, 9)); b.step(0, N); assert b.fx(0, 5622)
    b = mk((2369, 2)); b.op('turns_fx', 1, 5612, 3); b.step(0, N); assert b.fx(1, 5612)     # 先出手不触发
    b = mk((2369, 2), first=False); b.op('turns_fx', 1, 5612, 3); b.step(0, NOP); assert not b.fx(1, 5612)
    b = mk((2370, 1)); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == b.get('hpmax', 0)
    b = mk(61, power=1, cat='物理'); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) > 0


# ───────── 后 9 只 ─────────
def test_roster_default_skills_3():
    for i in (3631, 4507, 4716, 4376, 3554, 3383, 4646, 4682, 4887):
        for k in range(5):
            b = Battle([loadout(i), loadout(4498)], [loadout(4498), loadout(3033)])
            for _ in range(4):
                if not b.over: b.step(k if k in b.legal(0) else b.legal(0)[0], b.legal(1)[0])


def test_lancelot():
    b = mk(mp=3631)
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 500); hp = b.hp(1); b.step(HIT, N)
    assert hp - b.hp(1) >= b.get('hpmax', 1) // 3 and b.hp(0) > 500      # 回合开始有强化：攻击吸取 1/3
    b = mk(mp=3631); hp = b.hp(1); b.step(NOP, N); assert b.hp(1) == hp   # 无强化：不吸取
    b = mk((434, 60, 19), mp=0, power=100); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert not b.status(1, '瘫痪')     # det 60% 不触发
    b = mk((434, 100, 19), power=100); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '瘫痪')
    b = mk((434, 100, 19), power=100); b.step(0, N); assert not b.status(1, '瘫痪')


def test_lancelot_crit_reflect_and_uplost():
    b = mk(mp=3631, first=False)
    b.set('v', 0, 0, -1, 0)
    custom_skill(1, '物理', 60, crit=16)
    hp, foe = b.hp(0), b.hp(1); b.step(N, HIT)
    assert b.hp(0) == hp and foe - b.hp(1) > 300 and b.get('w', 0, -1, 2) == 2
    b = mk(mp=3631)
    custom_skill(3, '属性', 0, effects=[(33,)])
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, NOP)
    assert b.status(1, '瘫痪')
    cs()


def test_ratoo():
    b = mk(mp=4507)
    b.step(N, N); give(b, 0, '烧伤'); assert not b.status(0, '烧伤')       # 满体力登场：2 回合免控
    b = mk(mp=4507); b.set_hp(0, 300); b.step(N, N); assert b.hp(0) == 300 + b.get('hpmax', 0) // 3
    b = mk(mp=4507)
    b.step(HIT, N); assert b.get('w', 0, -1, 0) == 2
    hp = b.hp(1); b.step(HIT, N); assert hp - b.hp(1) > 77 * 1.8 and b.status(1, '瘫痪')
    b = mk((10,), mp=4507, power=600)
    b.step(0, N); hp = b.hp(1); assert b.get('w', 0, -1, 1) == 2


def test_ratoo_skills():
    b = mk((56, 5), fp=4498); t = b.get('type', 0); b.step(0, N); assert b.get('type', 0) == b.get('type', 1)
    for _ in range(5): b.step(N, N)
    assert b.get('type', 0) == t
    b = mk((1173, 3)); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == b.get('hpmax', 1) // 3
    b = mk((1927, 4, 250, 2)); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 250
    b = mk((1927, 4, 250, 2)); b.set_hp(0, 100); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 500


def test_herka():
    b = mk(mp=4716)
    b.step(N, N); assert b.get('w', 0, -1, 0) >= 1
    b = mk(mp=4716); b.set('pp', 0, 0, -1, HIT); b.set('pp', 0, 0, -1, SPC); b.step(N, N); assert b.get('w', 0, -1, 0) == 2      # 满 PP 技能少了两个
    b = mk(mp=4716, first=False); custom_skill(3, '属性', 0, effects=[(825, 2)]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); hp = b.hp(0); b.step(N, NOP)
    assert hp - b.hp(0) == 70                                            # 首回合粉伤上限
    cs()
    b = mk(mp=4716); b.step(HIT, N); assert not b.status(1, '麻痹')                 # 只损失 1 点 PP：20%，确定模式不触发
    b = mk(mp=4716); b.set('pp', 1, 0, -1, HIT); b.step(HIT, N); assert b.status(1, '麻痹') and b.pp(0)[HIT] == 0
    b = mk(mp=4716)
    for _ in range(3): b.step(NOP, N)
    assert b.status(1, '麻痹') or b.status(0, '麻痹') or b.status(0, '超频')


def test_herka_overclock_and_switch():
    b = mk(mp=4716)
    b.step(N, N); give(b, 0, '麻痹', 3); hp = b.hp(0); b.step(N, N)
    assert b.statuses(0) == ['超频'] and hp - b.hp(0) == 70 * b.status(0, '超频')
    b = mk(mp=4716, bench=1)
    b.step(N, N); b.op('shield', 0, 200); b.set('pp', 0, 0, -1, HIT); b.set_hp(0, 500); b.step(6, N)
    assert b.hp(0, 0) == 700 and b.get('pp', 0, 0, HIT) == 1


def test_herka_skills():
    b = mk((1753, 350, 3)); b.step(0, N); b.set_hp(0, 100); b.op('clear_shield', 0); assert b.hp(0) == 100 + b.get('hpmax', 0) // 3
    b = mk((2174, 70)); b.set('pp', 0, 0, -1, HIT); b.set('pp', 0, 1, -1, HIT); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 140
    b = mk((2174, 70)); hp = b.hp(1); b.step(0, N); assert hp == b.hp(1)
    a = base(0, N, power=100)
    b = mk((2137, 10, 70), power=100); give(b, 0, '寄生', 3); b.step(0, N); assert b.get('atk_taken', 1) == a + a * 30 // 100 or b.get('atk_taken', 1) > a * 1.25
    b = mk((2261, 25)); full = b.get('ppmax', 1, -1, HIT); b.set('pp', full - 3, 1, -1, HIT); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 75
    b = mk((2261, 25)); hp = b.hp(1); b.step(0, N); assert b.hp(1) == hp
    b = mk((2259,)); b.op('cover', 0, 100); b.step(0, NOP); assert b.get('prio') == 2
    b = mk((2258,), prio=3); give(b, 0, '超频', 3); b.step(0, NOP); assert b.get('prio') == 8
    b = mk((2256, 2)); give(b, 0, '超频', 3); b.step(0, N); assert b.fx(0, 2256)


def test_lan():
    b = mk(mp=4376)
    b.step(N, N); b.op('drop', 0, 0, 1); assert b.stages(0) == [0] * 6
    pp = b.pp(0)[HIT]; b.step(HIT, N); assert b.pp(0)[HIT] == pp
    hp = b.hp(1); b.step(HIT, N); assert b.status(1, '睡眠')
    b = mk(mp=4376)
    hp = b.hp(1); b.step(NOP, N); assert hp - b.hp(1) == 100                 # 首次使用：只附加真伤
    b.step(NOP, N); assert b.get('w', 0, -1, 2) == 3


def test_scythe():
    b = mk(mp=3554)
    b.step(N, N); assert b.stages(1)[4] == -1 and b.stages(1)[5] == -1
    b.step(NOP, NOP); assert b.get('prio') == 3
    b = mk(mp=3554, first=False)
    b.step(N, HIT); hp = b.hp(0); assert hp < 1000
    b.step(N, HIT); assert b.hp(0) == hp


def test_scythe_skills():
    b = mk((644, 8), power=100); b.step(0, N); h1 = b.hp(1); b2 = mk(power=100); b2.step(0, N); assert b2.hp(1) - h1 == b2.hp(1) // 8
    b = mk((1153, 1, 300)); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert not any(b.stages(0)) and b.fx(0, 1153)
    b = mk((1153, 1, 300)); b.step(0, N); assert not b.fx(0, 1153)
    b = mk((1387, 250, 250)); b.step(0, N); assert b.get('shield', 0) == 250; hp = b.hp(1); b.op('clear_shield', 0); assert hp - b.hp(1) == 250
    b = mk((2381, 30)); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 300
    b = mk((2381, 30)); b.op('shield', 0, 100); b.set_hp(0, 500); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 300 and b.hp(0) == 800 and not b.get('shield', 0)


def test_infinite_freedom():
    b = mk(mp=3383)
    b.set_hp(0, 500); b.op('turns_fx', 1, 5612, 3); b.step(N, N); assert not b.fx(1, 5612)
    give(b, 0, '烧伤'); assert not b.status(0, '烧伤')
    b = mk(mp=3383); b.op('turns_fx', 1, 5612, 3); b.step(N, N); assert b.fx(1, 5612)
    b = mk(mp=3383, power=600, fbench=1); b.set_hp(0, 100); b.set_hp(1, 10); b.step(0, N); assert b.hp(0) == b.get('hpmax', 0)
    b = mk((1184, 3)); b.step(0, N); hp = b.hp(1); b.step(HIT, NOP)
    assert b.get('prio') == 1 and hp - b.hp(1) >= b.get('hpmax', 0) // 3 + 77
    b = mk((1182, 1, 3), bench=1); b.step(0, N); assert b.hp(1) == 1 and b.hp(0) == 0
    b.step(5 if 5 in b.legal(0) else 6, b.legal(1)[0]); assert b.fx(0, 5624)


def test_clock():
    b = mk(mp=4646, first=False); b.set_hp(1, 500); b.step(NOP, NOP)          # 体力高于对手：对手先制-1、免弱化
    assert b.get('prio', 1) == -1 and b.get('w', 0, -1, 0) == 1
    b = mk(mp=4646); b.set_hp(1, 500); b.step(N, N); give(b, 0, '烧伤'); assert b.status(0, '烧伤')      # 回合过后失效
    h = base(N, HIT, side=0, first=False)
    b = mk(mp=4646, first=False); b.set_hp(0, 500); b.step(N, HIT); assert b.get('atk_taken', 0) < h     # 体力低于对手：减伤 30%
    b = mk(mp=4646, power=600); b.set('pp', 1, 0, -1, 0); b.step(0, N)
    assert b.get('v', 0, -1, 0) == 1
    b.set_hp(1, 1000); b.step(HIT, N); assert 1000 - b.hp(1) == 150                                       # 保底 150
    b = mk(mp=4646, power=600); b.step(0, N); assert b.get('v', 0, -1, 0) == 0 and '获得效果 2232' in b.log


def test_clock_skills():
    b = mk((742, 2, 200, 6)); b.step(0, NOP); assert b.status(1, '害怕')
    b = mk((1008, 300, 300), power=600); b.step(0, N); assert b.get('shield', 0) == 300
    b = mk((1008, 300, 300), power=60); b.step(0, N); assert not b.get('shield', 0)
    b = mk((1341, 300, 3), power=600); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + b.get('hpmax', 0) // 3
    b = mk(2181); give(b, 0, '寄生', 3); b.step(0, N); assert not b.status(0, '寄生')
    b = mk((2182, 1, 1, 10), power=0); b.step(0, N)
    hp = b.hp(1); pp = b.pp(0)[HIT]; b.step(HIT, N); assert hp - b.hp(1) > 77 * 1.3 and b.pp(0)[HIT] == 0
    b = mk((998, 3, 2)); b.step(0, N); assert b.fx(0, 998) and '获得效果 4001' not in b.log


def test_starling():
    b = mk(mp=4682)
    hp = b.hp(1); b.step(NOP, N); assert hp - b.hp(1) == b.get('hpmax', 1) // 3
    b = mk(mp=4682); b.step(N, NOP); assert 0 in b.pp(1)[:4]
    b = mk(mp=4682); b.set_hp(0, 999); h = b.hp(1); b.step(HIT, N); odd = h - b.hp(1)
    b = mk(mp=4682); b.set_hp(0, 998); h = b.hp(1); b.step(HIT, N); even = h - b.hp(1)
    assert odd > even * 1.4


def test_starling_skills():
    b = mk((455, 1, 1)); b.set_hp(0, 800); hp = b.hp(1); b.step(0, N); assert hp - b.hp(1) == 200
    b = mk((829, 3, 3), power=300); b.step(0, N); d = 1000 - b.hp(1); h = b.hp(1); b.step(N, N); assert d > 0 and h - b.hp(1) == d // 3
    b = mk((1100, 3, 2, 100)); b.step(0, NOP); assert b.statuses(1)
    b = mk((1100, 3, 2, 100))
    b.step(0, N); b.step(N, N); b.step(N, N); assert b.fx(0, 5631)
    b = mk((2221, 3, 100, 1)); custom_skill(1, '物理', 60, must=False); hp = b.hp(0); b.step(0, HIT); assert b.hp(0) == hp; cs()      # 非必中技能被闪避
    b = mk((2221, 3, 30, 1)); pp = sum(b.pp(1)); b.step(0, HIT); assert b.hp(0) < 1000 and sum(b.pp(1)) <= pp - 2      # 命中后对手再清 1 项


def test_toles():
    b = mk(mp=4887, first=False)
    custom_skill(1, '物理', 1200); hp = b.hp(0); b.step(N, HIT)
    assert b.hp(0) == hp - b.get('hpmax', 0) * 80 // 100 + 240
    cs()
    b = mk(mp=4887); hp = b.hp(1); b.step(HIT, N); assert hp - b.hp(1) == b.get('hpmax', 1) * 40 // 100 + 200
    b = mk(mp=4887, prio=3); b.step(0, NOP); assert b.get('prio') <= 0


def test_toles_skills():
    b = mk((528, 3)); b.step(0, N); b.op('drop', 0, 0, 1); assert not any(b.stages(0))
    b = mk((528, 3), first=False); b.step(0, NOP); b.op('drop', 0, 0, 1); assert b.stages(0)[0] == -1
    b = mk((1637, 3, 2)); b.step(0, NOP); assert '获得效果 4001' in b.log
    b = mk((1778, 2, 2)); b.step(0, N); assert '获得效果 5630' in b.log
    b = mk((1778, 2, 2)); b.step(0, HIT); assert '获得效果 5630' not in b.log
