"""可学普通技能一批，编号 700 以下（fx_g1.cpp）。每个效果至少真正触发一次；断言来自官方描述和内置公式资料。"""
from seer_env import *
from seer_env import custom_skill
N = 11
FAST, SLOW = (1000, 300, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 50)
TY = {t: next(i for i in PETS if i and PETS[i]['type'] == t) for t in ('草', '火', '水', '电', '王') if any(PETS[i]['type'] == t for i in PETS if i)}
HIT, SPC, NOP = 1, 2, 3                                            # 双方都带：0 被测技能，1 物理 60，2 特殊 60，3 空属性技能


def mk(*eff, power=0, cat=None, first=True, det=True, seed=1, me=None, fs=None, mp=0, fp=0, bench=0, prio=0, **kw):
    es = [e if isinstance(e, tuple) else (e,) for e in eff]
    a = custom_skill(0, cat or ('物理' if power else '属性'), power, effects=es, prio=prio, **kw); custom_skill(1, '物理', 60); custom_skill(2, '特殊', 60); custom_skill(3, '属性', 0)
    sk = [-102, -103, -104]
    return Battle([spec(mp, skills=[a] + sk, stats=me or (FAST if first else SLOW))] + [spec(0, skills=[a] + sk, stats=FAST)] * bench, [spec(fp, skills=sk[:1] + sk, stats=fs or (SLOW if first else FAST))] * (1 + bench), det=det, seed=seed)


def dmg(*eff, power=60, pre=None, foe=N, **kw):                     # 用一次被测技能，对手掉多少血
    b = mk(*eff, power=power, **kw)
    if pre: pre(b)
    h = b.hp(1); b.step(0, foe); return h - b.hp(1)


D = dmg()                                                           # 威力 60 的基准伤害
assert 70 < D < 85
def P(p, **kw): return dmg(power=p, **kw)
def freq(f, n=300): return sum(bool(f(s)) for s in range(n)) / n


# ───── 威力 ─────
def test_power():                                      # 2026-12-28 第三批：2、30、37、40、96、511 的“翻倍”是伤害翻倍
    half = lambda b: b.set_hp(1, 499); low = lambda b: b.set_hp(0, 300)
    assert dmg(2, pre=half) == 2 * D and dmg(2) == D
    assert dmg(30) == D and dmg(30, first=False, foe=NOP) == 2 * D
    assert dmg(40) == 2 * D and dmg(40, first=False, foe=NOP) == D
    assert dmg((37, 3, 2), pre=low) == 2 * D and dmg((37, 3, 2)) == D
    assert dmg(96, pre=lambda b: b.set_status(1, '烧伤', 3)) >= 2 * D and dmg(96) == D
    st = lambda b: b.set_stages(1, [2, 0, 3, 0, 0, 0]); assert dmg(35, pre=st) == P(100)                      # 物理：攻击 +2 → 60+20×2
    assert dmg(35, cat='特殊', pre=st) == P(120, cat='特殊')
    assert dmg(100, power=1, pre=lambda b: b.set_hp(0, 500)) == P(165 - 32) and dmg(100, power=1) == P(100)
    assert dmg((118, 0, 255), power=1) == P(255)
    assert dmg((511, 100, 2, 0)) == 2 * D and dmg((511, 60, 2, 40), pre=low) == 2 * D and dmg((511, 60, 2, 40)) == D
    assert dmg((612, 100, 5), power=30) == 5 * P(30)


def test_consecutive():                                             # 连续使用才增加，中途换技能清零
    b = mk((9, 20, 130), power=60, fs=(9000, 300, 200, 300, 200, 50)); d = []
    for a in (0, 0, 0, 0, 0, HIT, 0): h = b.hp(1); b.step(a, N); d.append(h - b.hp(1))
    assert d[:5] == [P(60), P(80), P(100), P(120), P(130)] and d[6] == P(60)
    b = mk((411, 8, 4, 20), fs=(1000, 1, 200, 1, 200, 50)); b.step(0, N); assert b.hp(1) == 920; b.step(0, N); assert b.hp(1) == 920 - 920 * 12 // 100
    b = mk((181, 40, 2, 60, 100)); b.step(0, N); assert not b.status(1, '烧伤'); b.step(0, N); assert b.status(1, '烧伤')


def test_gender():                                                  # 129、131、600：1 雄 2 雌
    m = next(i for i in PETS if i and PETS[i]['gender'] == 1); f = next(i for i in PETS if i and PETS[i]['gender'] == 2)
    for who, g in ((m, 1), (f, 2)):
        o = 3 - g; big = (2000, 300, 200, 300, 200, 50); kw = dict(fp=who, fs=big)
        assert dmg((129, g), **kw) == P(120, **kw) and dmg((129, o), **kw) == P(60, **kw)
        b = mk((131, g), prio=20, **kw); assert '攻击伤害 0' in b.step(0, HIT)
        b = mk((131, o), prio=20, **kw); assert '攻击伤害 0' not in b.step(0, HIT)
        assert abs(dmg((600, g, 100, 0, 7), **kw) - 2 * P(60, **kw)) <= 2
        b = mk((600, o, 100, 100, 7), power=60, **kw); b.step(0, N); assert b.status(1, '疲惫') or '免疫' in b.log
    b = mk((131, 1)); b.step(0, HIT); assert b.hp(0) < 1000          # 占位精灵无性别


# ───── 先制、致命 ─────
def first_of(b, a=0, f=NOP): b.step(a, f); return b.get('first')
def test_priority():
    kw = dict(first=False); low = lambda b: (b.set_hp(0, 300), b)[1]
    assert first_of(mk((482, 100, 1), **kw)) == 0 and first_of(mk((482, 50, 1), **kw)) == 1
    assert first_of(low(mk((616, 3, 2), **kw))) == 0 and first_of(mk((616, 3, 2), **kw)) == 1
    b = mk((629, 0, 1), **kw); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, NOP); assert first_of(b, NOP) == 0 and first_of(b, NOP) == 1
    b = mk((629, 0, 1), **kw); b.step(0, NOP); assert first_of(b, NOP) == 1
    b = mk((635, 1), **kw); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, NOP); assert b.stages(0)[0] == 2 and first_of(b, NOP) == 0


def test_crit():
    def rate(b0, act): return freq(lambda s: '致命一击' in (lambda b: (b0(b), b.step(act, N))[1])(mk(*E, det=False, seed=s, power=PW)), 1200)
    PW = 0
    E = [(32, 3)]; assert .03 < rate(lambda b: b.step(0, N), HIT) < .1
    E = [(498, 5, 2)]; assert .43 < rate(lambda b: b.step(0, N), HIT) < .57
    E = [(620, 3, 8)]; assert .43 < rate(lambda b: b.step(0, N), HIT) < .57
    PW = 60
    E = [(441, 50, 60)]; assert .43 < rate(lambda b: None, 0) < .57 and .53 < rate(lambda b: b.step(0, N), 0) < .67
    b = mk((652, 2)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert '致命一击' in b.step(HIT, N) and '致命一击' in b.step(HIT, N) and '致命一击' not in b.step(HIT, N)
    b = mk((662, 2)); b.step(0, N); b.op('turns_fx', 1, 58, 1); assert '致命一击' in b.step(NOP, HIT) and b.hp(0) == 1000
    b = mk((662, 2)); b.step(0, HIT); assert b.hp(0) < 1000
    b = mk((160, 2)); b.step(0, N); b.op('turns_fx', 0, 432, 1); custom_skill(1, '物理', 60, must=False); b.step(NOP, HIT); assert '致命一击' in b.step(HIT, N); custom_skill(1, '物理', 60)


# ───── 异常 ─────
def got(*eff, pre=None, foe=N, who=1, **kw):
    b = mk(*eff, **kw)
    if pre: pre(b)
    b.step(0, foe); return set(b.statuses(who))


def test_status():
    assert got((11, 100)) == {'中毒'} and got((14, 100)) == {'冻伤'} and got((16, 100)) == {'睡眠'} and got((13, 5)) == {'寄生'}
    b = mk((13, 5), power=0); b.step(0, N); b.step(NOP, NOP); assert b.hp(1) == 875
    if '草' in TY: assert got((13, 5), fp=TY['草']) == set()
    b = mk((20, 100, 1)); b.step(0, N); assert b.status(0, '疲惫') == 1; b.step(HIT, N); assert '无法行动' in b.log and not b.status(0, '疲惫')
    for e, pool in ((74, {'中毒', '烧伤', '冻伤'}), ((176, 50), {'烧伤', '冻伤', '中毒', '麻痹', '害怕', '睡眠'})):
        r = [got(e, det=False, seed=s) for s in range(400)]; assert set().union(*r) == pool and all(len(x) < 2 for x in r); p = sum(map(bool, r)) / 400; assert abs(p - (.3 if e == 74 else .5)) < .08
    assert got((147, 100, 8), first=False, foe=NOP) == {'睡眠'} and got((147, 100, 8)) == set()
    assert got((152, 5, 100, 5), foe=NOP) == {'冻伤'} and got((152, 5, 100, 5), foe=HIT) == set()
    b = mk((155, 2)); b.set_hp(0, 10); b.set_stages(0, [-1] * 6); b.step(0, N); assert b.hp(0) == 1000 and b.stages(0) == [0] * 6 and b.status(0, '睡眠') == 2
    assert len(got((451, 100, 1))) == 1 and got((451, 100, 3)) == {'烧伤', '冻伤', '中毒'}
    assert got(544, who=0, pre=lambda b: [b.set_status(0, x, 5) for x in ('烧伤', '冻伤', '中毒', '失明')]) == {'失明'}
    assert set().union(*(got((549, 1), det=False, seed=s) for s in range(200))) == {'烧伤', '冻伤', '中毒', '害怕', '疲惫', '麻痹'}
    assert len(got((559, 3), foe=HIT)) == 1 and got((559, 3), foe=NOP) == set()
    b = mk((563, 3)); b.step(0, N); b.step(HIT, N); assert not b.statuses(1); b.step(SPC, N); assert '烧伤' in b.statuses(1)
    b = mk((592, 3, 100, 15)); b.step(0, N); assert not b.statuses(1); b.step(NOP, N); assert not b.statuses(1); b.step(HIT, N); assert len(b.statuses(1)) == 1
    b = mk((640, 100, 7, 2)); b.step(0, N); assert b.status(1, '疲惫') == 1
    b = mk((471, 2)); b.step(0, N); b.op('inflict', 0, 0, 3); assert not b.statuses(0)
    b = mk((471, 2), first=False); b.step(0, NOP); assert not b.fx(0, 48)


def test_nemesis():                                                 # “遇到天敌时”：对手系别克制自身
    if not {'火', '草'} <= set(TY): return
    kw = dict(mp=TY['草'], fp=TY['火'], me=FAST, fs=(3000, 300, 200, 300, 200, 50)); no = dict(kw, mp=TY['火'], fp=TY['草'])
    assert '灼烧' not in got((464, 100), **kw) and ('烧伤' in got((464, 100), **kw) or PETS[TY['火']]['soulmark'])
    assert dmg((428, 300), power=0, **kw) >= 1 and dmg((428, 300), power=0, **no) == 0
    b = mk((640, 50, 7, 2), **kw); b.step(0, N); assert '疲惫' in b.log


def test_kill():
    b = mk((495, 0, 100)); b.set_status(1, '麻痹', 3); b.step(0, N); assert b.hp(1) == 0
    b = mk((495, 0, 100)); b.step(0, N); assert b.hp(1) == 1000
    b = mk((691, 100)); b.step(0, N); assert b.hp(1) == 0
    b = mk((62, 2)); b.step(0, N); b.step(NOP, N); assert b.hp(1) == 1000; b.step(NOP, N); assert b.hp(1) == 0


# ───── 能力等级 ─────
def st(*eff, pre=None, foe=N, who=0, **kw):
    b = mk(*eff, **kw)
    if pre: pre(b)
    b.step(0, foe); return b.stages(who)


def test_stages():
    dn = lambda b: b.set_stages(0, [-1, 0, -2, 0, 0, 0]); up = lambda b: b.set_stages(1, [1, 0, 2, 0, 0, 0])
    b = mk(63); dn(b); b.step(0, N); assert b.stages(1) == [-1, 0, -2, 0, 0, 0] and b.stages(0) == [0] * 6
    b = mk(79); b.step(0, N); assert b.hp(0) == 500 and sum(b.stages(0)) > 0
    b = mk(85); up(b); b.step(0, N); assert b.stages(0) == [1, 0, 2, 0, 0, 0] and b.stages(1) == [0] * 6
    b = mk((126, 3, 1)); b.step(0, N); b.step(NOP, N); b.step(NOP, N); b.step(NOP, N); assert b.stages(0) == [3, 0, 0, 0, 3, 0]
    b = mk(137); b.step(0, N); assert b.hp(0) == 500 and b.stages(0) == [2, 0, 0, 0, 2, 0]
    assert st(143, pre=up, who=1) == [-1, 0, -2, 0, 0, 0]
    assert st((148, 5, 100, -3), first=False, foe=NOP, who=1) == [0, 0, 0, 0, 0, -3] and st((148, 5, 100, -3), who=1) == [0] * 6
    b = mk((156, 3)); b.set_stages(1, [6] * 6); b.step(0, HIT); assert 1000 - b.hp(0) == D
    assert st((166, 3, 5, 100, -2), foe=NOP, who=1)[5] == -2 and st((166, 3, 5, 100, -2), foe=HIT, who=1)[5] == 0
    assert st((186, 4, 100, 1), first=False, foe=NOP)[4] == 1 and st((186, 4, 100, 1))[4] == 0
    b = mk((190, 5)); b.set_stages(1, [6, 0, 0, 0, 0, 0]); b.step(0, HIT); assert b.stages(1) == [0] * 6 and 1000 - b.hp(0) == D   # 命中前就消强
    assert sorted(st((198, 2, 2), who=1)) == [-2, -2, 0, 0, 0, 0]
    assert st((403, 100, 2)) == [0, 0, 4, 0, 4, 0]                    # 双方都是占位精灵，属性相同：翻倍
    b = mk((407, 0, 1, 3)); b.step(0, N); assert b.stages(0)[0] == 0; [b.step(N, N) for _ in range(5)]; assert b.stages(0)[0] == 3
    assert st((430, 0, 1), pre=up)[0] == 1 and st((430, 0, 1))[0] == 0
    assert sorted(st(446)) == [0, 0, 0, 1, 1, 1]
    assert st((474, 0, 100, 1))[0] == 1 and st((474, 0, 100, 1), first=False, foe=NOP)[0] == 0
    b = mk((477, 2, -1, 0, -1, 0, 0, 0)); b.step(0, NOP); assert b.stages(1) == [0] * 6; b.step(NOP, HIT); assert b.stages(1) == [-1, 0, -1, 0, 0, 0]
    assert st((473, 300, 0, 2), power=60)[0] == 2 and st((473, 10, 0, 2), power=60)[0] == 0
    assert st((501, 300, 1, 2), power=60, who=1)[1] == -2 and st((501, 10, 1, 2), power=60, who=1)[1] == 0
    assert st((538, 3, 0, 0, 0, 3, 0), pre=up) == [3, 0, 0, 0, 3, 0] and st((538, 3, 0, 0, 0, 3, 0)) == [0] * 6
    fr = lambda b: b.set_status(1, '冻伤', 3); assert st((546, 5, -1, -1, -1, -1, -2, 0), pre=fr, who=1) == [-1, -1, -1, -1, -2, 0] and st((546, 5, -1, -1, -1, -1, -2, 0), who=1) == [0] * 6
    b = mk((577, 5, -2)); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[5] == -2
    assert st((590, -1, -1, -1, -1, -1, -1, 100), who=1) == [-2] * 6 and st((590, -1, -1, -1, -1, -1, -1, 50), who=1) == [-1] * 6
    b = mk((646, -2, 0, -2, 0, -2, 0)); b.set_hp(1, 900); b.step(0, N); assert b.stages(1) == [-2, 0, -2, 0, -2, 0]
    assert st((646, -2, 0, -2, 0, -2, 0), who=1) == [0] * 6
    assert st((655, 0, 1, 0, 0, 1, 0, 1, 0), pre=up) == [0, 0, 1, 0, 1, 0] and st((655, 1, 0, -1, 0, -1, 0, 0, 0), pre=dn, who=1) == [-1, 0, -1, 0, 0, 0]
    b = mk((678, 2, 2, 1)); b.step(0, N); [b.step(N, N) for _ in range(4)]; assert b.stages(0)[2] == 2
    b = mk((650, 2, 0, 0, 0, 0, 0), power=60, bench=1); b.set_hp(1, 1); b.step(0, N); assert b.stages(0)[0] == 2
    b = mk(421, power=60, bench=1); up(b); b.set_hp(1, 1); b.step(0, N); assert b.stages(0) == [1, 0, 2, 0, 0, 0]


# ───── 恢复 ─────
def hp0(*eff, start=300, pre=None, foe=N, **kw):
    b = mk(*eff, **kw); b.set_hp(0, start)
    if pre: pre(b)
    b.step(0, foe); return b.hp(0) - start


def test_heal():
    assert hp0(1, power=60) == D // 2 and hp0((6, 4), power=60) == -(D // 4) and hp0((194, 6, 5, 3), power=60) == D // 6
    assert hp0((194, 6, 5, 3), power=60, pre=lambda b: b.set_status(1, '冻伤', 3)) == D // 3
    b = mk((66, 3), power=60, bench=1); b.set_hp(0, 100); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == 433
    assert hp0((77, 5, 100)) == 100
    for e, k in (((89, 2, 3), 3), ((153, 2, 2), 2), ((452, 3), 1)):
        b = mk(e); b.set_hp(0, 300); b.step(0, N); b.step(HIT, N); assert b.hp(0) == 300 + D // k, e
    assert hp0((136, 4), foe=N, must=False, acc=0) == 250 and hp0((136, 4)) == 0
    b = mk((177, 3, 3)); b.set_hp(0, 300); b.step(0, N); custom_skill(1, '物理', 60, must=False, acc=0); b.step(NOP, HIT); custom_skill(1, '物理', 60); assert b.hp(0) == 633
    assert hp0((187, 5, 3), foe=NOP) == 333 and hp0((187, 5, 3), foe=HIT) < 0
    b = mk(404); b.set_hp(0, 1); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == b.hp(1) == 1000
    assert hp0((406, 5, 100, 150), foe=HIT) == 150 - D and hp0((406, 5, 100, 150), foe=NOP) == 0
    assert hp0((438, 100, 10)) == 100 and hp0((458, 100), power=60) == D and hp0((458, 100), power=60, first=False, foe=NOP) == 0
    assert hp0((466, 200)) == 200 and hp0((519, 5, 100), pre=lambda b: b.set_stages(0, [1, -1, 0, 0, 2, 0])) == 300
    assert hp0((565, 4)) == 250 and hp0((565, 4), first=False, foe=NOP) == 0
    b = mk((598, 100, 1)); [b.step(HIT, N) for _ in range(3)]; p = b.pp(0)[1]; b.step(0, N); assert b.pp(0)[1] == p + 1
    b = mk(561); b.set_hp(0, 10); b.step(0, HIT); assert b.hp(0) == 1000
    b = mk(561, first=False); b.set_hp(0, 100); b.step(0, NOP); b.set_hp(0, 10); b.step(NOP, HIT); assert b.hp(0) == 0
    b = mk((702, 2)); b.set_hp(0, 10); b.step(0, N); b.step(HIT, N); assert b.hp(0) == 10; b.op('turns_fx', 0, 58, 1); b.step(HIT, N); assert b.hp(0) == 1000


def test_hp_change():
    b = mk(7); b.set_hp(0, 50); b.step(0, N); assert b.hp(1) == 50
    b = mk(7); b.set_hp(1, 50); b.step(0, N); assert b.hp(1) == 50
    b = mk((38, 25)); b.step(0, N); assert b.hp(1) == 975 and b.get('hpmax', 1) == 975
    b = mk((59, 1, 2), bench=1); b.step(0, N); assert b.hp(0) == 0; b.step(6, N); assert b.stages(0) == [0, 1, 1, 0, 0, 0]
    b = mk(529, fs=(2000, 300, 200, 300, 200, 50)); b.set_hp(0, 250); b.step(0, N); assert (b.hp(0), b.hp(1)) == (1000, 500)


# ───── 附加伤害 ─────
def add(*eff, **kw): return dmg(*eff, power=0, **kw)


def test_extra_damage():
    b = mk((76, 100, 2, 100)); b.step(0, N); assert b.hp(1) == 900; b.step(NOP, N); assert b.hp(1) == 800; b.step(NOP, N); assert b.hp(1) == 800
    assert add((93, 100, 200)) == 200 and add((93, 10, 200)) == 0
    assert {add(111, det=False, seed=s) for s in range(300)} <= set(range(100, 201)) and add(111) == 200
    b = mk(112, bench=1); b.step(0, N); assert b.hp(1) == 700 and b.hp(0) == 0
    b = mk(112, bench=1); b.set_hp(1, 100); b.step(0, N); assert b.hp(1) == 1
    r = [(lambda b: (b.step(0, N), (b.hp(0), b.hp(1)))[1])(mk((120, 4), det=False, seed=s)) for s in range(200)]; assert set(r) == {(750, 1000), (1000, 750)} and .4 < r.count((750, 1000)) / 200 < .6
    assert add((133, 100), pre=lambda b: b.set_status(1, '烧伤', 3)) == 100 + 125 and add((133, 100)) == 0   # 烧伤本身 1/8
    assert all(200 <= add((140, 5, 2), det=False, seed=s) <= 500 for s in range(60))
    assert add((167, 300), pre=lambda b: b.set_stages(1, [-1, 0, 0, 0, 0, 0])) == 300 and add((167, 300)) == 0
    assert add((192, 10), pre=lambda b: b.set_hp(1, 500)) == 50 and add((402, 100), first=False, foe=NOP) == 100 and add((402, 100)) == 0
    assert add(423) == 200 and add((459, 40)) == 80 and add((436, 40), pre=lambda b: b.set_hp(0, 500)) == 200
    b = mk((462, 2, 100)); b.step(0, HIT); assert b.hp(1) == 900; b.step(NOP, NOP); assert b.hp(1) == 900
    b = mk((502, 3, 4)); b.step(0, N); b.step(HIT, N); assert b.hp(1) == 1000 - 250 - D
    assert add((581, 600)) == 600 and add((605, 1, 0, 50), pre=lambda b: b.set_hp(0, 600)) == 200 and add((605, 1, 0, 50)) == 0
    b = mk((580, 3, 50)); b.step(0, HIT); assert b.hp(1) == 1000 - D // 2
    b = mk((658, 100)); b.step(0, HIT); assert b.hp(1) == 1000 - D; b.step(NOP, HIT); assert b.hp(1) == 1000 - D


# ───── 造成的伤害 ─────
def test_damage_out():
    b = mk(8, power=160); b.set_hp(1, 20); b.step(0, N); assert b.hp(1) == 1
    assert dmg((34, 2), power=1, first=False, foe=HIT) == 2 * D
    b = mk((53, 2, 2)); b.step(0, N); h = b.hp(1); b.step(HIT, N); assert abs(h - b.hp(1) - 2 * D) <= 1; h = b.hp(1); b.step(HIT, N); assert h - b.hp(1) == D
    assert abs(dmg(64, pre=lambda b: b.set_status(0, '中毒', 5)) - 2 * D) <= 1 and abs(dmg(64, pre=lambda b: b.set_status(0, '烧伤', 5)) - 2 * D) <= 6
    assert dmg((135, 150)) == 150 and dmg((193, 5)) == D and dmg(500) == D
    assert 2 * D <= dmg((193, 5), pre=lambda b: b.set_status(1, '冻伤', 3)) - 125 <= 2 * D + 1
    assert abs(dmg((500, 50), pre=lambda b: b.set_status(1, '害怕', 3)) - 2 * D) <= 1


# ───── 受到的伤害 ─────
def taken(*eff, foe=HIT, pre=None, **kw):
    b = mk(*eff, **kw); b.step(0, N)
    if pre: pre(b)
    h = b.hp(0); b.step(NOP, foe); return h - b.hp(0)


def test_damage_in():
    assert taken((44, 3), foe=SPC) == D // 2 and taken((44, 3)) == D and taken((127, 100, 3)) == D // 2 and taken((41, 5, 5)) == D
    custom_skill(1, '物理', 60, type=3)
    b = mk((49, 50)); b.step(0, HIT); assert b.hp(0) == 1000 - (D - 50); b.step(NOP, HIT); assert b.hp(0) == 1000 - (D - 50) - D
    b = mk((49, 100)); b.step(0, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) == 1000 - (2 * D - 100)
    b = mk((128, 1)); b.set_hp(0, 500); b.step(0, HIT); assert b.hp(0) == 500 + D
    b = mk((170, 8)); b.set_hp(0, 500); b.step(0, HIT); assert b.hp(0) == 625; b.step(NOP, HIT); assert b.hp(0) == 625 - D
    assert taken((463, 3, 50)) == D - 50 and taken((463, 3, 250)) == 0 and taken((508, 50)) == D - 50
    b = mk((506, 1)); b.set_hp(0, 10); b.step(0, HIT); assert b.hp(0) == 1; b.step(NOP, HIT); assert b.hp(0) == 0
    assert taken((525, 2, 100)) == 0 and taken((525, 2, 50)) == D
    b = mk((524, 3, 3), bench=1); b.set_hp(0, 1); b.step(0, HIT); assert b.hp(0) == 0 and b.status(1, '疲惫') == 3


def test_fire_only():                                               # 41：只减火系
    if '火' not in TY: return
    fire = next(i for i, t in enumerate(TYPES) if t and t[1] == '火'); r = []
    for ty in (0, fire):
        b = mk((41, 5, 5)); custom_skill(1, '物理', 60, type=ty); b.step(0, HIT); r.append(1000 - b.hp(0))
    custom_skill(1, '物理', 60); assert r == [D, D // 2]


def test_seal_and_miss():
    b = mk((52, 2)); b.step(0, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) == 1000; b.step(NOP, HIT); assert b.hp(0) < 1000
    b = mk((52, 2), first=False); b.step(0, HIT); h = b.hp(0); b.step(NOP, HIT); assert b.hp(0) < h                 # 对手先手时不封
    custom = lambda must: (custom_skill(1, '物理', 60, must=must), custom_skill(2, '特殊', 60, must=must), custom_skill(3, '属性', 0, effects=[(3,)], must=must))
    for e, dodged in (((78, 3), {1}), ((106, 3), {2}), ((86, 3), {3}), ((432, 3), {1, 2}), ((654, 3, 100, 0), {1}), ((654, 3, 100, 1), {2}), ((654, 3, 100, 2), {1, 2})):
        b = mk(e); custom(False); b.step(0, N); m = {a for a in (1, 2, 3) if '被闪避' in (lambda s: (b.step(NOP if a != 3 else N, a), b.load(s))[0])(b.save())}; assert m == dodged, (e, m)
        custom(True); b.step(N, 1); assert '被闪避' not in b.log                                                      # 必中技能照样命中
    b = mk((613, 5, 3)); fire = next(i for i, t in enumerate(TYPES) if t and t[1] == '火'); custom_skill(1, '物理', 60, type=fire); b.step(0, HIT); assert b.hp(0) == 1000; b.step(NOP, SPC); assert b.hp(0) < 1000; custom_skill(1, '物理', 60)
    if '草' in TY:
        big = (2000, 300, 200, 300, 200, 50); assert dmg((1999, 3, 1), fp=TY['草'], fs=big, power=0) == 0
        grass = next(k for k, t in enumerate(TYPES) if t and t[1] == '草')
        def blocked(ty): b = mk((1999, 3, 1)); b.set('type', ty, 1); b.step(0, N); b.step(HIT, N); return '技能无效' in b.log
        assert blocked(grass) and not blocked(0)


def test_pp_and_next_pet():
    b = mk((412, 2), power=60); p = b.pp(0)[0]; b.step(0, N); assert b.pp(0)[0] == p - 1; b.set_hp(0, 100); b.step(0, N); assert b.pp(0)[0] == p - 1
    b = mk((656, 100, 3)); b.step(0, N); assert b.pp(1)[:4].count(0) == 3
    b = mk(435, bench=1, first=False); b.step(0, N); assert b.hp(0) == 0; b.step(6, N); b.set('st', 1, 0, -1, 4); b.step(NOP, NOP); assert b.get('first') == 1; b.step(HIT, NOP); assert b.get('first') == 0; b.step(HIT, NOP); assert b.get('first') == 1


def test_swap_type():                                               # 55：只换伤害计算里的系别；不到期、断不掉，自己换人不影响，对手下场才结束（cv10186324、cv40566800）
    if not {'火', '草'} <= set(TY): return
    b = mk(mp=TY['草'], fp=TY['火']); T = b.get('type', 0), b.get('type', 1)
    a = custom_skill(4, '属性', 0, effects=[(55, 2)]); fire = custom_skill(5, '物理', 60, type=T[1]); clear = custom_skill(6, '属性', 0, effects=[(180,)]); nop = custom_skill(3, '属性', 0)
    b = Battle([spec(0, skills=[a, nop], stats=FAST)] * 2, [spec(0, skills=[fire, clear, nop], stats=SLOW)] * 2)
    for s in (0, 1): [b.set('type', T[s], s, i) for i in (0, 1)]
    def hurt(act0=1):
        i = b.get('act', 0) if act0 < 6 else act0 - 5; b.set_hp(0, 1000, i); b.step(act0, 0); return 1000 - b.hp(0)
    n = hurt(); b.step(0, 2); m = hurt(); assert m < n * .4 and (b.get('type', 0), b.get('type', 1)) == T, (n, m)      # 火打草 2 倍、有本系 → 火打火 0.5 倍、没有本系
    b.step(1, 1); assert hurt() == m and hurt(6) == m and hurt() == m                          # 断回合无效、过了两回合还在、自己换人也还在
    b.step(1, 6); assert hurt() == n                                                           # 对手换下就结束
