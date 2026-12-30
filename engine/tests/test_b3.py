"""第3批 B 的场景测试。断言依据官方技能/魂印描述。多数用自定义技能单独挂一个效果（参数取官方值），对手是占位精灵。"""
from seer_env import *
from seer_env import custom_skill
from seer_env._lib import lib
from seer_env.data import pet_table

N = 11
ME = (1000, 300, 200, 300, 200, 200)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
FAST = (1000, 300, 200, 300, 200, 400)
PARA, POISON, BURN, FEAR, TIRED, SLEEP, STONE, CONFUSE, WEAK, FREEZE = 0, 1, 2, 6, 7, 8, 9, 10, 11, 15
SUBMIT, SILENCE, BIND, RESIST = 31, 30, 28, 21
ATK, DEF, SPA, SPD, SPEED, ACC = range(6)


def S(k, effects=(), cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    """自定义技能描述；注册放到 ids() 里，避免同一局里编号互相覆盖（k 只用于阅读）。"""
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def ids(*lists):
    seen, out = {}, []
    for lst in lists:
        row = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    assert len(seen) < 8
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            row.append(x)
        out.append(row)
    return out


def base(power, a=300, d=200):
    return int(42 * power * a / d / 50 + 2)


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1, res=(), tsk=(), ftrait=0):
    sk, fsk, tsk = ids(sk, fsk, tsk)
    a = [spec(me, skills=sk or None, stats=stats)] + [spec(p, stats=ME, skills=tsk or None) for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats, res=res)] + [spec(p, stats=FOE, skills=fsk or None, trait=ftrait) for p in fteam]
    g = Battle(a, b, det=det, seed=seed)
    if foe in SPAR: g.set('sm', 0, 1)
    return g


def nop(k=7):
    return S(k)


def E(*effects, **kw):                    # 只带这些效果的属性技能
    return S(0, effects, **kw)


def hit(power=100, **kw):
    return S(6, cat='物理', power=power, **kw)


def lost(b, side):
    return b.get('hpmax', side) - b.hp(side)


def find_pet(pred):                        # 按属性找一只精灵当陪练；它的魂印由 mk() 关掉，避免干扰
    SPAR.add(p := next(p for p in PETS if p and pred(ptype(p)))); return p


SPAR = set()


def ptype(pid):
    return int(pet_table()[lib.seer_pet_index(pid)][1])


def mul(a, d):
    return lib.seer_type_mul(a, d)


def pet_with_sm(*sms):
    return [int(r[0]) for r in pet_table() if r[0] and int(r[13]) in sms]


def stage_sum(b, side):
    return sum(b.stages(side))


# ═════════ 杰特洛的技能 ═════════
def test_1398():
    b = mk(0, [E((1398, 100, CONFUSE, 100, PARA))], fsk=[nop()]); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1) == [0] * 6 and b.status(1, '混乱') > 0 and b.status(1, '麻痹') == 0
    b = mk(0, [E((1398, 100, CONFUSE, 100, PARA))], fsk=[nop()]); b.step(0, 0)      # 没有强化 → 什么都不给
    assert b.status(1, '混乱') == 0 and b.status(1, '麻痹') == 0
    b = mk(0, [E((1398, 0, CONFUSE, 100, PARA))], fsk=[nop()]); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.step(0, 0)      # 消掉了但没掷中 → 走“未触发”
    assert b.status(1, '混乱') == 0 and b.status(1, '麻痹') > 0
    b = mk(0, [E((1398, 100, CONFUSE, 50, PARA))], fsk=[nop()]); b.step(0, 0)       # 官方参数，确定模式下 50% 不触发
    assert b.status(1, '麻痹') == 0


def test_1747():
    b = mk(0, [E((1747, 1)), nop()], fsk=[E((48, 5)), nop()]); b.step(1, 0); b.step(0, 1)
    assert not b.fx(1, 48) and b.fx_cnt(0, 1440) == 1
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') > 0
    b = mk(0, [E((1747, 1))], fsk=[nop()]); b.step(0, 0); assert not b.fx(0, 1440)      # 没消除成功


def test_99():
    b = mk(0, [E((99, 100))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '混乱') > 0


def test_1140():
    b = mk(0, [E((1140, 3, PARA)), nop()], fsk=[hit(100), nop()]); b.step(0, 1); assert b.status(1, '麻痹') == 0
    b.step(1, 0); assert b.status(1, '麻痹') > 0


def test_1717():
    b = mk(0, [E((1717, 3, 2, 300)), nop()], fsk=[nop(), hit(500, prio=0)])
    b.step(0, 0)                                  # 对手使用属性技能
    want = base(500) - 300
    for expect in (want, want, base(500)):        # 使用后的下 2 回合
        b.set_hp(0, 1000); b.step(1, 1); assert lost(b, 0) == expect, (lost(b, 0), expect)


def test_1284():
    b = mk(0, [E((1284, 2)), nop()], fsk=[E((48, 5)), nop()]); b.step(0, 0); assert not b.fx(1, 48)   # 先出手：当回合属性技能无效
    b.step(1, 0); assert not b.fx(1, 48)
    b.step(1, 0); assert b.fx(1, 48)
    b = mk(0, [E((1284, 2)), nop()], fsk=[E((48, 5)), nop()], fstats=FAST); b.step(0, 1); b.step(1, 0); assert b.fx(1, 48)


def test_1083():
    b = mk(0, [E((1083,)), nop()], fsk=[E((48, 5)), nop()], fstats=FAST); b.step(0, 0); assert not b.fx(1, 48)
    b = mk(0, [E((1083,)), nop()], fsk=[E((48, 5)), nop()]); b.step(1, 0); b.step(0, 1); assert b.fx(1, 48)   # 先出手不消除


def test_1794():
    b = mk(0, [S(0, [(1794, 2, 1, 50)], cat='特殊', power=100), nop()], fsk=[E((570, 1)), hit(100)], fstats=FAST)
    b.set_hp(0, 100); b.step(0, 0)                 # 对手先给自己挂免疫 → 本次技能无效
    assert b.hp(0) == 100 + 500
    b.set_hp(0, 1000); b.step(N, 1); assert lost(b, 0) == base(100) - base(100) // 2
    b.set_hp(0, 1000); b.step(N, 1); assert lost(b, 0) == base(100)


def test_1243_1439_1772():
    sk = [S(0, [(1243,), (1439, 50), (1772, 50)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0 and lost(b, 1) == base(100)
    b = mk(0, sk, fsk=[nop()]); b.set_stages(1, [-2, 0, 0, 0, -1, 0]); b.step(0, 0)
    assert b.get('prio', 0) == 1
    assert lost(b, 1) == base(100) * 150 // 100 + 3 * 50


# ═════════ 杰特洛魂印 1905 ═════════
def test_1905_drop_all_three():
    b = mk(4358, [nop()], fsk=[nop()], fstats=(3000, 400, 300, 400, 300, 100)); b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and b.get('prio', 0) == 0


def test_1905_three_failed():
    b = mk(4358, [nop()], fsk=[E((48, 5)), nop()]); b.step(0, 0)
    b.set_hp(0, 100); b.set_hp(1, 50); pp = b.pp(1); b.set('pp', 3, 0, -1, 0)
    b.step(0, 1)                                  # 3 项都未满足：回复 3×20%、先制+3、消回合、吸 PP
    assert b.hp(0) == 100 + 600 and b.get('prio', 0) == 3 and not b.fx(1, 48)
    assert b.pp(1)[0] == pp[0] - 1 and b.pp(0)[0] == 3 - 1 + 1   # 用掉 1 点，吸回 1 点


def test_1905_one_failed():
    b = mk(4358, [nop()], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100)); b.set_hp(0, 100); b.step(0, 0)
    assert b.stages(1) == [0, 0, 0, 0, -1, -1]    # 只有体力+速度一项成立
    assert b.get('prio', 0) == 2 and b.hp(0) == 100 + 400


def test_1905_type_multipliers():
    mine = ptype(4358)
    weak = find_pet(lambda t: mul(mine, t) > 1 and mul(t, mine) <= 1)
    m = min(2, mul(mine, ptype(weak)))
    b = mk(4358, [nop()], foe=weak, fsk=[hit(400)]); b.step(0, 0); assert b.get('atk_taken', 0) == int(base(400) / m)
    strong = find_pet(lambda t: mul(t, mine) > 1 and mul(mine, t) <= 1)
    n = min(2, mul(ptype(strong), mine))
    b = mk(4358, [hit(100)], foe=strong, fsk=[nop()]); b.step(0, 0)
    eff = mul(0, ptype(strong))
    assert abs(lost(b, 1) - base(100) * eff * n) <= 2, (lost(b, 1), eff, n)


# ═════════ 星光·鲁斯王 ═════════
def test_1897_cap():
    b = mk(0, [E((1897, 2, 200, 2, 50)), nop()], fsk=[hit(500)]); b.set_stages(1, [0, 1, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1) == [0] * 6 and lost(b, 0) == 200
    b.set_hp(0, 1000); b.step(1, 0); assert lost(b, 0) == 200
    b.set_hp(0, 1000); b.step(1, 0); assert lost(b, 0) == base(500)


def test_1897_healcut():
    b = mk(0, [E((1897, 2, 200, 2, 50)), nop()], fsk=[E((43, 1))]); b.set_hp(1, 100); b.step(0, 0)
    assert b.hp(1) == 100 + 500 and not b.fx(1, 4702)


def test_1166():
    b = mk(0, [E((1166, 2, 2)), nop()], fsk=[nop()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [0] * 6
    b.step(1, 0); assert b.get('prio', 0) == 2
    b.step(1, 0); assert b.get('prio', 0) == 2
    b.step(1, 0); assert b.get('prio', 0) == 0


def test_937():
    b = mk(0, [E((937, 100, FREEZE, 2, 2)), nop()], fsk=[nop()]); b.step(0, 0); assert b.status(1, '冰封') > 0 and not b.fx(0, 4004)
    b = mk(0, [E((937, 50, FREEZE, 2, 2)), nop()], fsk=[nop()]); b.step(0, 0); assert b.status(1, '冰封') == 0
    b.step(1, 0); assert b.get('prio', 1) == -2
    b.step(1, 0); assert b.get('prio', 1) == -2
    b.step(1, 0); assert b.get('prio', 1) == 0


def test_1172():
    sk = [S(0, [(1172, 1, 5, 10, 20, 1, 0, 0, 0, 1, 1)], cat='物理', power=30)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0)
    assert lost(b, 1) == base(30) * 10 and b.stages(0) == [0] * 6             # 确定模式取 10 次，20% 不触发
    b = mk(0, [S(0, [(1172, 1, 5, 10, 100, 1, 0, 0, 0, 1, 1)], cat='物理', power=30)], fsk=[nop()]); b.step(0, 0)
    assert b.stages(0) == [6, 0, 0, 0, 6, 6]
    hits = set()
    for seed in range(1, 30):
        b = mk(0, sk, fsk=[nop()], det=False, seed=seed); b.step(0, 0)
        assert b.stages(0)[0] == b.stages(0)[4] == b.stages(0)[5]
        hits.add(b.stages(0)[0])
    assert len(hits) > 1


def test_950():
    b = mk(0, [E((950, 2)), nop()], fsk=[E((48, 5)), hit(100, must=False)], fstats=FAST)
    b.step(1, 0); b.step(0, 1); assert not b.fx(1, 48)
    b.set_hp(0, 1000); b.step(1, 1); assert b.hp(0) == 1000
    b.step(1, 1); assert b.hp(0) == 1000
    b.step(1, 1); assert b.hp(0) < 1000
    b = mk(0, [E((950, 2)), nop()], fsk=[hit(100, must=False), nop()]); b.step(0, 0); assert b.hp(0) < 1000   # 未消除成功


def test_2179():
    sk = [S(0, [(2179, 75)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(100)
    b = mk(0, sk, fsk=[nop()]); b.op('turns_fx', 1, 4705, 3); b.step(0, 0); assert lost(b, 1) == base(100) * 175 // 100
    b = mk(0, sk, fsk=[nop()]); b.op('turns_fx', 1, 4705, 3); b.set_hp(0, 500); b.step(0, 0); assert lost(b, 1) == base(100) * 250 // 100


def test_1206():
    sk = [S(0, [(1206, 20, 10, 40)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()], fstats=(5000, 300, 200, 300, 200, 100)); got = []
    for _ in range(4):
        h = b.hp(1); b.step(0, 0); got.append(h - b.hp(1) - base(100))
    assert got == [200, 300, 400, 400]


# ═════════ 星光·鲁斯王魂印 1848 ═════════
def neutral_foe(pid):
    mine = ptype(pid)
    return find_pet(lambda t: mul(mine, t) == 1 and mul(t, mine) <= 1 and mul(1, t) >= 0)


def test_1848_crit_and_mark():
    b = mk(4648, [hit(100), nop()], fsk=[E((48, 5)), nop()]); b.step(0, 1)
    d = base(100) * 2                                                  # 必定致命
    assert lost(b, 1) == d and b.fx(1, 4706) and not b.fx(1, 48)
    b.step(1, 0); assert not b.fx(1, 48)                               # 星海之浸：属性技能无效
    h = b.hp(1); b.step(0, 1); assert h - b.hp(1) == d + d // 2        # 受击额外 50% 百分比伤害


def test_1848_grass():
    grass = find_pet(lambda t: t == next(i for i in range(200) if lib.seer_type_id(i) == 1))
    b = mk(4648, [hit(100)], foe=grass, fsk=[nop()]); b.step(0, 0); h = b.hp(1); b.step(0, 0)                  # 被浸的一方是草系、打它的是水系：只有 50% 百分比
    a = b.get('atk_taken', 1); assert not b.get('true_taken', 1) and h - b.hp(1) == a + a // 2 and b.fx(1, 4706)
    b = mk(grass, [hit(100)], fsk=[nop()]); b.op('count_fx', 1, 4706, -1); h = b.hp(1); b.step(0, 0); a = b.get('atk_taken', 1)
    assert b.get('true_taken', 1) == a and h - b.hp(1) == 2 * a + a // 2 and not b.fx(1, 4706)                  # 打过来的是草系队友：50% 百分比 + 100% 真实，然后消失


def test_1848_appear_when_nemesis():
    fire = find_pet(lambda t: mul(ptype(4648), t) > 1)
    b = mk(4648, [nop()], foe=fire, fsk=[nop()]); b.step(0, 0); assert b.fx(1, 4706) and b.fx_turns(1, 4706) == 2
    b = mk(4648, [nop()], fsk=[nop()]); b.step(0, 0); assert not b.fx(1, 4706)


def test_1848_revive_once():
    b = mk(4648, [nop()], fsk=[hit(500), E((48, 5))]); b.step(0, 1); assert b.fx(1, 48)
    b.set_hp(0, 50); b.set_stages(1, [0, 2, 0, 0, 0, 0]); b.set('pp', 0, 0, -1, 1); b.step(0, 0)
    assert b.hp(0) == 1000 and not b.fx(1, 48) and b.stages(1) == [0] * 6
    assert b.get('shield', 0) == 1000 and b.get('cover', 0) == 1000 and b.pp(0)[1] == b.get('ppmax', 0, -1, 1)
    b.set('shield', 0, 0); b.set_hp(0, 50); b.step(0, 0); assert b.hp(0) == 0


# ═════════ 库贝萨 ═════════
def test_1180():
    b = mk(0, [E((1180, 2)), hit(100)], fsk=[nop()]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0
    b.set_stages(0, [0] * 6)
    for want in (2, 2, 1):
        h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == base(100) * want


def test_479():
    b = mk(0, [E((479, 350, 500, 350, 1))], fsk=[nop()]); b.step(0, 0); assert b.hp(0) == 650 and lost(b, 1) == 500
    b = mk(0, [E((479, 350, 500, 350, 1))], fsk=[nop()]); b.set_hp(0, 300); b.step(0, 0); assert b.hp(0) == 1 and lost(b, 1) == 500


def test_1394():
    b = mk(0, [E((1394, 3, 2)), nop()], fsk=[nop(), hit(1)]); b.step(0, 1)
    assert sum(b.get('status', 1, -1, k) > 0 for k in range(45)) == 0        # 攻击技能不触发
    b.step(1, 0); assert sum(b.get('status', 1, -1, k) > 0 for k in range(45)) == 2


def test_1400():
    b = mk(0, [E((1400, 3, 100, TIRED)), nop()], fsk=[E((180,)), nop()], fstats=FAST); b.step(0, 1)
    assert b.status(1, '疲惫') == 0
    b.step(1, 0); assert b.status(1, '疲惫') > 0 and not b.fx(0, 4707)       # 回合类效果被消除 → 100% 疲惫
    b = mk(0, [E((1400, 3, 100, TIRED)), nop()], fsk=[E((180,)), nop()]); b.step(0, 1); b.step(1, 1); b.step(1, 1); b.step(1, 1)
    b.step(1, 0); assert b.status(1, '疲惫') == 0                             # 过期后不触发


def test_1412():
    b = mk(0, [S(0, [(1412,)], cat='物理', power=100)], fsk=[nop()], fstats=FAST); b.step(0, 0); assert b.get('must', 0) == 0
    b = mk(0, [S(0, [(1412,)], cat='物理', power=100)], fsk=[nop()], fstats=FAST); b.set_hp(0, 299); b.step(0, 0)
    assert b.get('must', 0) == 11 and b.get('first') == 0


def test_1393():
    b = mk(0, [E((1393, 3, 1, 1, 3)), nop()], fsk=[nop()]); b.step(0, 0)
    assert b.stages(1) == [0, -1, 0, 0, -1, 0] and lost(b, 1) == 0
    b = mk(0, [E((1393, 3, 1, 1, 3)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert b.stages(1) == [0] * 6 and lost(b, 1) == 333
    b.step(1, 1); assert lost(b, 1) == 666


# ═════════ 库贝萨魂印 1016 ═════════
def test_1016_survive_with_status():
    b = mk(3741, [nop()], fsk=[hit(5000)]); b.set_status(0, '中毒', 3); b.step(0, 0)
    assert b.hp(0) >= 1 and b.status(0, '中毒') == 0
    b = mk(3741, [nop()], fsk=[hit(5000)]); b.step(0, 0); assert b.hp(0) == 0


def test_1016_higher_hp():
    b = mk(3741, [hit(100)], fsk=[nop()]); b.set_hp(1, 900); b.step(0, 0)
    d = base(100) * 150 // 100
    extra = (1000 - (900 - d)) * 40 // 100                              # 已损失体力 20%～40%（确定模式取上限）
    assert b.hp(1) == 900 - d - extra


def test_1016_lower_hp():
    b = mk(3741, [nop()], fsk=[hit(100)]); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 500 - (base(100) - base(100) // 2) + 400


# ═════════ 赵云 ═════════
def test_1441():
    b = mk(0, [E((1441, 2))], fsk=[nop(), hit(1)]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); pp = b.pp(1); b.step(0, 0)
    assert b.stages(0) == [0] * 6 and sum(x == 0 for x in b.pp(1)[:2]) == 2
    b = mk(0, [E((1441, 2))], fsk=[nop(), hit(1)]); b.step(0, 0); assert b.pp(1)[1] > 0


def test_1123():
    b = mk(0, [E((1123, 1, 2)), nop()], fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 1
    b.step(1, 0); assert b.get('prio', 0) == 2
    b.step(1, 0); assert b.get('prio', 0) == 0


def test_1858():
    b = mk(0, [E((1858, 50))], fsk=[nop()]); b.set_stages(0, [1, 1, -1, 0, 0, 0]); b.set_status(0, '中毒', 3); b.step(0, 0)
    assert b.get('pink_taken', 1) == 4 * 50
    b = mk(4421, [E((1858, 50))], fsk=[E((47, 5))], fstats=FAST); b.set('v', 7, 0, -1, 0); b.set_stages(1, [0] * 6); b.step(0, 0)
    assert b.get('pink_taken', 1) >= 7 * 50


def test_1821():
    b = mk(0, [E((1821, 2)), nop()], fsk=[nop()]); b.set('pp', 0, 0, -1, 1); b.step(0, 0); assert b.pp(0)[1] == 2


def test_784_709_934():
    b = mk(0, [S(0, [(784,), (709,), (934, 2, 2)], cat='物理', power=100), nop()], fsk=[nop()], fteam=[0])
    b.set_hp(1, 1); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.set_stages(0, [0, 1, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [4, 2, 0, 0, 0, 0]                                 # 先转移再翻倍
    b.step(N, 5 + 1)                                                        # 对手换上下一只
    b.step(1, 0); assert b.get('prio', 1) == -2
    b.step(1, 0); assert b.get('prio', 1) == -2
    b.step(1, 0); assert b.get('prio', 1) == 0


def test_1859():
    b = mk(0, [E((1859, 250))], fsk=[E((48, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert b.get('true_taken', 1) == 250 and not b.fx(1, 48)
    b = mk(0, [E((1859, 250))], fsk=[nop()]); b.step(0, 0); assert b.hp(1) == 1000
    b = mk(4421, [E((1859, 250))], fsk=[E((47, 5))], fstats=FAST); b.set('v', 7, 0, -1, 0); b.step(0, 0)   # 龙胆 7 层无视前提
    assert b.get('true_taken', 1) >= 250


def test_1867():
    b = mk(0, [S(0, [(1867, 4)], cat='物理', power=100), nop()], fsk=[hit(100)]); b.step(0, 0)
    assert lost(b, 1) == 250 + base(100) and b.hp(0) == 1000
    b.step(1, 0); assert lost(b, 0) == base(100)                              # 只限当回合
    b = mk(0, [S(0, [(1867, 4)], cat='物理', power=100)], fsk=[hit(100)], fstats=FAST); b.step(0, 0)
    assert lost(b, 1) == base(100) and lost(b, 0) == base(100)


def test_1736():
    b = mk(0, [E((1736, 3))], fsk=[nop()], fstats=FAST); pp = b.pp(1)[0]; b.step(0, 0); assert b.pp(1)[0] == pp - 4
    b = mk(0, [E((1736, 3))], fsk=[nop()]); pp = b.pp(1)[0]; b.step(0, 0); assert b.pp(1)[0] == pp - 1


# ═════════ 赵云魂印 1638 ═════════
def test_1638_appear():
    b = mk(4421, [nop()], fsk=[E((99, 100))], fstats=FAST); b.step(0, 0); assert b.status(0, '混乱') == 0   # 首回合免异常
    b = mk(4421, [nop()], fsk=[S(5, [(43, 1)], cat='物理', power=10)]); b.set_hp(1, 500); b.step(0, 0)
    assert b.hp(1) == 500                                                      # 对手攻击技能的附加效果失效
    b.step(0, 0); assert b.hp(1) == 1000


def test_1638_prio():
    b = mk(4421, [nop()], fsk=[E((47, 5))]); b.step(0, 0); assert b.get('prio', 0) == 0
    b = mk(4421, [nop()], fsk=[E((47, 5))]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.get('prio', 0) == 2


def test_1638_hit_steal_and_dragon():
    b = mk(4421, [nop()], fsk=[nop()]); b.step(0, 0)
    assert stage_sum(b, 1) == -3 and stage_sum(b, 0) == 3 and b.get('v', 0, -1, 0) == 1
    assert b.fx(0, 4729)                                                    # 龙胆：2 回合免异常
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0


def test_1638_fail_double():
    b = mk(4421, [nop()], fsk=[E((47, 5), prio=5), nop()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 1 and stage_sum(b, 1) == 0                        # 战斗阶段结束：获得下降 2 倍的提升
    assert b.get('true_taken', 1) == 30


def test_1638_down_six_next_turn():
    b = mk(4421, [nop()], fsk=[nop()]); b.set_stages(0, [-3] * 6); b.step(0, 0)
    assert b.get('true_taken', 1) == 6 * 30 and stage_sum(b, 1) == -3
    b.step(0, 0); assert stage_sum(b, 1) == -9


def test_1638_status_drain():
    b = mk(4421, [nop()], fsk=[nop()]); b.step(N, 0); b.set_status(0, '中毒', 5); b.step(0, 0)
    assert b.get('pink_taken', 1) == 250


def test_1638_seven_layers_and_decay():
    b = mk(4421, [hit(1), nop()], fsk=[nop()], team=[0]); b.set('v', 7, 0, -1, 0); b.step(N, 0)
    b.set('pp', 0, 0, -1, 0); assert 0 in b.legal(0)
    pp = b.pp(0)[1]; b.step(1, 0); assert b.pp(0)[1] == pp
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0
    v = b.get('v', 0, 0, 0); b.step(5 + 1, 0); b.step(N, 0); assert b.get('v', 0, 0, 0) == v - 2


# ═════════ 闪光皮神 ═════════
def test_624():
    b = mk(0, [E((624, 2, 200)), nop()], fsk=[hit(500)]); b.set_stages(1, [0, 1, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 0) == base(500) - 200
    b.set_hp(0, 1000); b.step(1, 0); assert lost(b, 0) == base(500) - 200
    b.set_hp(0, 1000); b.step(1, 0); assert lost(b, 0) == base(500)


def test_933():
    b = mk(0, [E((933, 1)), hit(100)], fsk=[nop()]); b.step(0, 0)
    h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == base(100) * 2
    h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == base(100)


def test_1719():
    for crit, want in ((0, 150), (16, 200)):
        b = mk(0, [S(0, [(1719, 2, 50, 50)], cat='物理', power=100, crit=crit), hit(100)], fsk=[nop()], fteam=[0, 0])
        b.set_hp(1, 1); b.step(0, 0); b.step(N, 5 + 1)
        for k in (want, want, 100):
            h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == base(100) * k // 100, (crit, k, h - b.hp(1))


def test_1279():
    b = mk(0, [E((1279, 1)), nop()], fsk=[E((48, 5))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 2 and not b.fx(1, 48)
    b.step(1, 0); assert b.fx(1, 48)


def test_820():
    b = mk(0, [E((820, 1, 2)), nop()], fsk=[nop()]); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 2
    b.step(1, 0); assert b.get('prio', 0) == 0


def test_553():
    b = mk(0, [S(0, [(553, 100, SLEEP)], cat='物理', power=10, crit=16)], fsk=[nop()]); b.step(0, 0); assert b.status(1, '睡眠') > 0
    b = mk(0, [S(0, [(553, 100, SLEEP)], cat='物理', power=10)], fsk=[nop()]); b.step(0, 0); assert b.status(1, '睡眠') == 0


# ═════════ 皮神魂印 1930 ═════════
def test_1930_team_bonus():
    for team, pct in (((0, 0), 10), ((12, 0), 17), ((10, 11), 21), ((), 0)):
        b = mk(4732, [hit(100)], fsk=[hit(100)], team=list(team)); b.set_hp(0, 500); b.step(0, 0)
        d = base(100) + base(100) * pct // 100
        got = base(100) - base(100) * pct // 100
        assert lost(b, 1) == d, (team, lost(b, 1), d)
        assert b.hp(0) == 500 + d * pct // 100 - got + 350, (team, b.hp(0))   # 7 片神羽回合结束回 350


def test_1930_feather_heal_self():
    b = mk(4732, [nop()], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0); assert b.hp(0) == 500 + 7 * 50


def test_1930_feather_to_teammate():
    b = mk(4732, [nop()], fsk=[nop()], team=[0, 0]); b.step(5 + 1, 0); b.set_hp(0, 100); b.step(N, 0)
    assert b.hp(0) == b.hp(0, 0) == 1000 and b.get('v', 0, 0, 0) == 1
    b.set_hp(0, 600); b.step(N, 0); assert b.hp(0) == 600                       # 不低于 1/2 不触发


def test_1930_no_feather_sleep():
    b = mk(4732, [hit(10)], fsk=[nop()]); b.set('v', 7, 0, -1, 0); b.step(0, 0); assert b.status(1, '睡眠') > 0
    b = mk(4732, [hit(10)], fsk=[nop()]); b.step(0, 0); assert b.status(1, '睡眠') == 0


# ═════════ 索杰德尔 ═════════
def test_2106():
    b = mk(4599, [E((2106, 1)), nop()], fsk=[E((47, 5))], fstats=(3000, 300, 200, 300, 200, 100)); b.set_hp(0, 300); b.step(0, 0)
    assert b.get('v', 0, -1, 0) == 1 and b.hp(0) == 1000 and b.get('pink_taken', 1) == 700      # 2026-12-28：按实际恢复量


def test_1779():
    b = mk(0, [E((1779, 2, 3)), nop()], fsk=[nop()], fteam=[0, 0]); b.set_hp(0, 100); b.step(0, 0)
    b.step(N, 5 + 1); assert lost(b, 1) == 333 and b.hp(0) == 100 + 333
    b.step(N, 5 + 2); assert lost(b, 1) == 333 and b.hp(0) == 100 + 666
    b.step(N, 5 + 0); assert b.hp(0) == 100 + 666                               # 只有 2 次


def test_2107():
    b = mk(4599, [E((2107, 200)), nop()], fsk=[nop()], fteam=[0]); b.set('dead', 1, 1, 1); b.set('hp', 0, 1, 1); b.step(0, 0)
    assert b.get('v', 0, -1, 0) == -1 and b.get('gone', 1, 1) == 1 and b.hp(1) == 1000
    b = mk(4599, [E((2107, 200)), nop()], fsk=[nop()]); b.step(0, 0)
    mult = mul(next(i for i in range(200) if lib.seer_type_id(i) == 224), 0)
    assert lost(b, 1) == int(200 * mult)


def test_1952_2079_1926():
    sk = [S(0, [(1952, 100, SILENCE)], cat='特殊', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.set_stages(1, [0, 0, 0, 3, 0, 0]); b.step(0, 0)
    assert b.get('atk_taken', 1) == base(100) and b.status(1, '沉默') > 0 and b.stages(1)[3] == 3   # 无视不等于消除
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.status(1, '沉默') == 0
    sk = [S(0, [(2079,)], cat='特殊', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.op('shield', 1, 500); b.step(0, 0)
    assert b.get('prio', 0) == 1 and lost(b, 1) == base(100) and b.get('shield', 1) == 500
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0


def test_2006():
    b = mk(0, [S(0, [(2006,)], cat='特殊', power=100), nop()], fsk=[E((570, 1)), hit(100)], fstats=FAST); b.step(0, 0)
    b.step(N, 1); assert b.hp(0) == 1000 and b.stages(1) == [1] * 6
    b.step(N, 1); assert b.hp(0) < 1000


def test_2108():
    sk = [S(0, [(2108, 40, 1)], cat='特殊', power=200), S(1, [], cat='特殊', power=200)]
    b = mk(4599, sk, fsk=[E((47, 5))], fstats=(3000, 300, 200, 300, 200, 100))
    b.set('v', 1, 0, -1, 0); b.step(0, 0)                                     # 命起 3 魂落 1 → 交换为 1 / 3
    assert b.get('v', 0, -1, 0) == -1 and b.fx(0, 4716)
    h = b.hp(1); b.step(1, 0)
    assert b.get('prio', 0) == 3 and h - b.hp(1) == base(240)                  # 命起 1 → 威力+40；魂落 3 → 先制+3
    h = b.hp(1); b.step(1, 0); assert h - b.hp(1) == base(200)


# ═════════ 索杰德尔魂印 1805 ═════════
def test_1805_foe_low_power():
    b = mk(4599, [nop()], fsk=[hit(80)]); b.step(0, 0)
    assert b.status(1, '睡眠') > 0 and b.get('v', 0, -1, 0) == -1 and b.hp(0) < 1000
    b = mk(4599, [nop()], fsk=[hit(80)], res=()); b.op('turns_fx', 1, 48, 3); b.step(0, 0)
    assert b.status(1, '睡眠') == 0 and b.hp(0) == 1000                         # 睡眠未触发 → 免疫此次攻击
    b = mk(4599, [nop()], fsk=[hit(81)]); b.step(0, 0); assert b.status(1, '睡眠') == 0 and b.get('v', 0, -1, 0) == 0


def test_1805_own_low_power():
    b = mk(4599, [hit(80), nop()], fsk=[nop()]); b.step(0, 0)
    assert b.status(1, '睡眠') > 0 and b.get('v', 0, -1, 0) == 1
    b = mk(4599, [hit(80), nop()], fsk=[E((48, 5))], fstats=(3000, 300, 200, 300, 200, 400)); b.step(0, 0)
    assert b.get('pink_taken', 1) == 1000 and b.get('v', 0, -1, 0) == 1
    b = mk(4599, [hit(81), nop()], fsk=[nop()]); b.step(0, 0); assert b.status(1, '睡眠') == 0


def test_1805_not_kill():
    b = mk(4599, [nop(), hit(100)], fsk=[nop()]); b.set_hp(0, 100); b.set('pp', 2, 0, -1, 1); b.step(N, 0)
    assert b.hp(0) == 350 and b.pp(0)[1] == 3
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') > 0
    b = mk(4599, [nop(), hit(100)], fsk=[nop()]); b.set('v', 1, 0, -1, 0); b.set_hp(0, 100); b.set('pp', 2, 0, -1, 1); b.step(N, 0)
    assert b.hp(0) == 350 and b.pp(0)[1] == 2                                   # 命起多：只回体力
    b = mk(4599, [nop(), hit(100)], fsk=[nop()]); b.set('v', -1, 0, -1, 0); b.set_hp(0, 100); b.set('pp', 2, 0, -1, 1); b.step(N, 0)
    assert b.hp(0) == 100 and b.pp(0)[1] == 3


def test_1805_enter_immunity():
    b = mk(0, [nop()], fsk=[nop()], team=[4599]); b.set_status(0, '烧伤', 3); b.step(5 + 1, 0)
    b.op('inflict', 0, BURN, 2); assert b.status(0, '烧伤') == 0
    b.op('inflict', 0, POISON, 2); assert b.status(0, '中毒') > 0
    b = mk(0, [nop()], fsk=[nop()], team=[4599])
    for n_ in ('烧伤', '害怕', '疲惫', '睡眠'):
        b.set_status(0, n_, 3)
    b.step(5 + 1, 0); b.op('inflict', 0, POISON, 2); assert b.status(0, '中毒') == 0


def test_1805_kill_transfer():
    b = mk(4599, [hit(100)], fsk=[nop()], fteam=[0]); b.set_hp(1, 1); b.set_status(1, '中毒', 3); b.set_stages(1, [-2, 0, 0, 0, -1, 0]); b.step(0, 0)
    b.step(N, 5 + 1)
    assert b.status(1, '中毒') == 3 and b.stages(1) == [-2, 0, 0, 0, -1, 0]


# ═════════ 环·源 ═════════
def test_1122():
    b = mk(0, [E((1122, 1, PARA))], fsk=[nop()]); b.step(0, 0); assert b.stages(1) == [-1] * 6 and b.status(1, '麻痹') == 0
    b = mk(0, [E((1122, 1, PARA))], fsk=[E((47, 5))], fstats=FAST); b.step(0, 0); assert b.status(1, '麻痹') > 0


def test_164_716():
    b = mk(0, [E((164, 4, 100, BURN), (716, 3, 1)), nop()], fsk=[hit(10), nop()]); b.step(0, 1)
    assert b.status(1, '烧伤') == 0 and all(x > 0 for x in b.pp(1)[:2])
    b.step(1, 0); assert b.status(1, '烧伤') > 0 and sum(x == 0 for x in b.pp(1)[:2]) == 1


def test_494():
    b = mk(0, [S(0, [(494,)], cat='物理', power=100)], fsk=[nop()]); b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.step(0, 0)
    assert lost(b, 1) == base(100) and b.stages(1)[1] == 4


def test_1295():
    b = mk(0, [E((1295, 2))], fsk=[nop()]); b.step(0, 0); assert b.fx(0, 191)
    b = mk(0, [E((1295, 2))], fsk=[nop()], fstats=FAST); b.step(0, 0); assert not b.fx(0, 191)


def test_1718():
    sk = [S(0, [(1718, 100, 50)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(100)
    b = mk(0, sk, fsk=[nop()], fstats=FAST); b.step(0, 0); assert lost(b, 1) == base(100) * 2
    b = mk(0, sk, fsk=[nop()], fstats=FAST); b.set_hp(0, 500); b.step(0, 0); assert lost(b, 1) == base(100) * 3


# ═════════ 环·源魂印 2139 ═════════
def test_2139_stats_and_must_hit():
    b = mk(4258, [S(0, [], cat='物理', power=100, must=False)], fsk=[nop()])
    assert [b.get('st', 0, -1, k) for k in range(5)] == [340, 240, 340, 240, 240]
    b.set_stages(0, [0, 0, 0, 0, 0, -6]); b.step(0, 0); assert b.hp(1) < 1000


def test_2139_collapse_low():
    b = mk(4258, [hit(100), nop()], fsk=[E((48, 5)), hit(10)]); b.set_hp(0, 500); b.step(0, 0)
    d = base(100, 340); t = d * 40 // 100
    assert b.hp(1) == 1000 - d - t and b.hp(0) == 500 + 2 * t and not b.fx(1, 48)   # ≤300：属性技能无效
    b.step(N, 0); assert not b.fx(1, 48)
    b.step(N, 0); assert b.fx(1, 48)


def test_2139_collapse_high():
    b = mk(4258, [hit(400), nop()], fsk=[nop(), hit(100)], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, 1)
    assert b.hp(0) == 1000                                                      # >300：攻击技能无效
    b.step(1, 1); assert b.hp(0) == 1000                                        # 自己换用属性技能又挂上封属，两种无效并存


def test_2139_barrier():
    b = mk(4258, [nop(), hit(1)], fsk=[hit(100), nop()]); b.set('pp', 0, 0, -1, 0); b.set('pp', 0, 0, -1, 1); b.step(N, 0)
    assert b.pp(0)[1] == b.get('ppmax', 0, -1, 1) * 40 // 100
    b = mk(4258, [nop()], fsk=[hit(500), nop()]); b.step(0, 0)
    assert lost(b, 0) > 300
    b.step(0, 1); assert b.get('prio', 1) == -1
    b.step(0, 1); assert b.get('prio', 1) == 0


def test_2139_array():
    b = mk(4258, [nop()], fsk=[nop()]); b.set('v', 2, 0, -1, 0)
    n = []
    for _ in range(6):
        b.step(N, 0); n.append(b.get('v', 0, -1, 0))
    assert n == [3, 3, 4, 4, 4, 5]                           # 无效回合数 1、2、3…
    assert b.get('st', 0, -1, 0) == 340
    b = mk(4258, [nop()], fsk=[nop()]); b.set('v', 2, 0, -1, 0); b.step(0, 0); assert b.get('v', 0, -1, 0) == 2


def test_2139_ghost():
    b = mk(4258, [nop()], fsk=[hit(5000)], team=[0], fteam=[0]); b.set('max_turn', 1); b.step(0, 0)
    assert b.winner == 1                                        # 1.2.4：执行者不算进回合上限的人头（rpid 312112092033）
    b = mk(0, [nop()], fsk=[hit(5000)], team=[0], fteam=[0]); b.set('max_turn', 1); b.step(0, 0)
    assert b.winner == 1


# ═════════ 乌拉诺斯 ═════════
def test_834():
    b = mk(0, [E((834, 3, 2)), nop()], fsk=[E((33,)), E((48, 5)), nop()]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    b.step(1, 1); assert not b.fx(1, 48)
    b.step(1, 1); assert not b.fx(1, 48)
    b.step(1, 1); assert b.fx(1, 48)


def test_1607():
    b = mk(0, [E((1607, 3))], fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == 333
    b = mk(0, [S(0, [(1607, 3)], cat='物理', power=100)], fsk=[nop()], fteam=[0]); b.set_hp(1, 1); b.step(0, 0); b.step(N, 5 + 1)
    assert b.hp(1) == 1000


def test_67():
    b = mk(0, [S(0, [(67, 3)], cat='物理', power=100)], fsk=[nop()], fteam=[0]); b.set_hp(1, 1); b.step(0, 0); b.step(N, 5 + 1)
    assert b.get('hpmax', 1) == 667 and b.hp(1) == 667
    b = mk(0, [S(0, [(67, 3)], cat='物理', power=100)], fsk=[nop()], fteam=[0]); b.step(0, 0); assert not b.fx(1, 4726)


def test_1399():
    b = mk(0, [E((1399, PARA, 1))], fsk=[E((48, 1)), nop()], fstats=FAST); b.step(0, 1); assert not b.fx(0, 1440)
    b = mk(0, [E((1399, PARA, 1)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.op('count_fx', 1, 1440, 1); b.step(0, 0); assert b.fx_cnt(0, 1440) == 1
    b = mk(0, [E((1399, PARA, 1)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert b.status(1, '麻痹') > 0 and not b.fx(0, 1440)


def test_869():
    b = mk(0, [E((869, 40, 10, 100))], fsk=[nop()]); got = []
    for _ in range(3):
        h = b.hp(1); b.step(0, 0); got.append(h - b.hp(1))
    assert got == [80, 100, 120]


# ═════════ 乌拉诺斯魂印 1357 ═════════
def test_1357_para():
    b = mk(4126, [hit(100)], fsk=[nop()]); b.set_status(1, '麻痹', 5); b.step(0, 0)
    assert b.get('atk_taken', 1) > 0 and b.get('pink_taken', 1) == 333
    b = mk(4126, [hit(100), nop()], fsk=[nop()]); b.step(0, 0); assert b.get('pink_taken', 1) == 0
    b.step(1, 0); assert b.get('prio', 0) == 1                                  # 战斗阶段结束时对手未麻痹
    b = mk(4126, [hit(100)], fsk=[nop()]); b.set_status(1, '麻痹', 5); b.step(0, 0); b.step(0, 0); assert b.get('prio', 0) == 0


def test_1357_active_switch():
    b = mk(4126, [nop()], fsk=[nop()], team=[0], tsk=[hit(100), nop()]); b.step(5 + 1, 0)
    assert b.fx(0, 4724) and not b.fx(0, 4725)
    blood = ME[5] * 70 // 100
    h = b.hp(1); b.step(0, 0); assert b.get('prio', 0) == 2 and h - b.hp(1) == base(100) + blood
    b.set_hp(0, 100); pp = b.pp(1); b.step(1, 0); assert b.hp(0) == 100 + blood and b.pp(1)[0] == 0
    b.step(5 + 0, N); assert b.fx(0, 4725) and not b.fx(0, 4724)                 # 主动换上场：神王血盾


def test_1357_contract_first_turn():
    b = mk(4126, [nop()], fsk=[E((99, 100))], team=[0]); b.step(5 + 1, 0); assert b.status(0, '混乱') == 0   # 血契：首回合免异常
    b.step(N, 0); assert b.status(0, '混乱') > 0


def test_1357_shield():
    b = mk(0, [nop()], fsk=[hit(400)], team=[4126]); b.step(5 + 1, 0)            # 换上当回合就是首回合
    assert lost(b, 0) == base(400) - base(400) * 50 // 100
    b.set_hp(0, 1000); b.step(N, 0); assert lost(b, 0) == base(400)


def test_1357_death_switch():
    b = mk(4126, [nop()], fsk=[hit(5000), nop()], team=[0]); b.step(0, 0); b.step(5 + 1, N)
    assert b.fx(0, 4724) and b.fx(0, 4725)


# ═════════ 琉梦 ═════════
def test_2200():
    b = mk(0, [E((2200, SILENCE, SLEEP))], fsk=[nop()]); b.step(0, 0)
    assert b.status(0, '沉默') > 0 and b.status(1, '沉默') > 0 and b.status(1, '睡眠') == 0
    b = mk(0, [E((2200, SILENCE, SLEEP))], fsk=[nop()]); b.op('turns_fx', 1, 1440, 3); b.op('count_fx', 1, 1440, 1); b.step(0, N)
    assert b.status(1, '沉默') == 0 and b.status(1, '睡眠') > 0


def test_1687():
    b = mk(0, [E((1687, 3))], fsk=[nop()]); b.step(0, 0); b.op('inflict', 0, FEAR, 2)
    assert b.status(0, '害怕') == 0 and b.status(1, '害怕') > 0
    b.op('inflict', 0, POISON, 2); assert b.status(0, '中毒') > 0              # 只管控制类


def test_2173_2158():
    b = mk(0, [E((2173, 1)), E((2158, STONE))], fsk=[nop(), hit(1)]); b.set_status(1, '中毒', 3); b.set_status(1, '烧伤', 3); b.step(0, 0)
    assert b.status(1, '中毒') == 0 and b.status(0, '中毒') > 0 and b.status(0, '烧伤') > 0 and sum(x == 0 for x in b.pp(1)[:2]) == 2
    b = mk(0, [E((2158, STONE))], fsk=[nop()]); b.set_status(0, '中毒', 3); b.step(0, 0)
    assert b.status(0, '中毒') == 0 and b.status(1, '石化') > 0
    b = mk(0, [E((2158, STONE))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '石化') == 0


def test_1414():
    b = mk(0, [E((1414, SILENCE)), nop()], fsk=[E((48, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert not b.fx(1, 48) and b.status(0, '沉默') > 0 and b.status(1, '沉默') > 0
    b = mk(0, [E((1414, SILENCE))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '沉默') == 0


def test_1785():
    b = mk(0, [E((1785, 4, 3, 100)), nop()], fsk=[nop()], team=[0]); b.set_hp(0, 500, 1); b.step(0, 0)
    assert lost(b, 1) == 333 and b.hp(0, 1) == 600                              # 满体力：场下回 100
    b.set_hp(0, 500); b.step(1, 0); assert lost(b, 1) == 666 and b.hp(0, 1) == 600 and b.hp(0) == 833


def test_2304():
    kill = pet_with_sm(1973, 1975, 951, 961)[0]
    b = mk(4761, [S(0, [(2304,)], cat='特殊', power=85), nop()], fsk=[E((570, 1)), nop()], fteam=[kill], fstats=FAST)
    b.step(1, 0); b.step(0, 1)                                                  # 危机感 2 → 附加 2 种控制类异常
    assert len(b.statuses(1)) == 2 and all(ST_CLASS[n] == '控制' for n in b.statuses(1)) and not b.fx(0, 478)
    b = mk(4761, [S(0, [(2304,)], cat='特殊', power=85)], fsk=[E((570, 1)), nop()], fstats=FAST)
    b.op('count_fx', 1, 1440, 9); b.step(0, 0)                                  # 全部未触发 → 封属 1 回合并重开登场效果
    assert b.get('w', 0, -1, 0) == 2 and b.fx(0, 478)                    # 后出手：下回合生效


def test_2305():
    b = mk(4761, [E((2305,)), nop()], fsk=[nop()], team=[0]); b.step(0, 0)
    assert b.hp(0, 0) == 0 and b.fx(0, 4727 + 1) and b.fx(0, 4727)
    b = mk(4761, [E((2305,)), nop()], fsk=[E((2305,)), nop()], foe=4761, fteam=[0]); b.step(0, 0)
    assert b.hp(0) == 0 and b.hp(1) == 1000                                     # 双方只生效 1 次


def test_1756():
    b = mk(0, [E((1756, 100, SLEEP, 1)), nop()], fsk=[E((48, 1)), nop()], fstats=FAST); b.step(0, 1)
    assert not b.fx(1, 4011)                                                    # 没有回合类效果 → 什么都不给
    b = mk(0, [E((1756, 100, SLEEP, 1)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.op('count_fx', 1, 1440, 1); b.step(0, 0)
    assert not b.status(1, '睡眠') and b.fx(1, 4011)                            # 消掉了但睡眠被免疫 → 下 1 次属性技能无效
    b = mk(0, [E((1756, 100, SLEEP, 1)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.op('turns_fx', 1, 821, 5); b.step(0, 0)
    assert b.fx(1, 47) and b.fx(1, 4011)                                        # 回合类无法被消除 → 同样封属性
    b = mk(0, [E((1756, 100, SLEEP, 1)), nop()], fsk=[E((47, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert b.status(1, '睡眠') > 0 and not b.fx(1, 4011)


# ═════════ 琉梦魂印 1972 ═════════
def test_1972_appear():
    b = mk(4761, [nop()], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100 + 333
    b = mk(4761, [nop()], fsk=[E((99, 100))], fstats=FAST); b.set_hp(0, 100); b.step(0, 0)
    assert b.hp(0) == 100 and b.status(0, '混乱') == 0 and b.status(1, '混乱') > 0
    b.step(0, 0); assert b.status(0, '混乱') > 0                                # 只有登场 1 回合


def test_1972_round_start():
    mine = ptype(4761)
    nem = find_pet(lambda t: mul(t, mine) > 1 and mul(mine, t) <= 1)
    b = mk(4761, [nop()], foe=nem, fsk=[hit(400)]); b.step(0, 0)
    d = b.get('atk_taken', 0)
    b2 = mk(0, [nop()], foe=nem, fsk=[hit(400)]); b2.step(0, 0)
    assert abs(d - b2.get('atk_taken', 0) * mul(0, mine) / mul(0, ptype(0)) * 0.5) <= 3
    prey = find_pet(lambda t: mul(mine, t) > 1 and mul(t, mine) <= 1)
    b = mk(4761, [nop()], foe=prey, fsk=[nop()]); b.set('pp', 1, 0, -1, 0); b.step(0, 0)
    assert b.get('prio', 0) == 1 and b.pp(0)[0] == 1                              # +1 后用掉 1


def test_1972_flower_hope():
    b = mk(4761, [nop()], fsk=[nop()], fteam=[0] * 5, ftrait=7)                  # 5 只带瞬杀特性 → 危机感 6：每回合 +12
    for _ in range(8):
        b.step(0, 0)
    assert b.get('fx_a', 0, 0, 4728) == 97 and b.get('fx_a', 0, 2, 4728) == 0
    b.step(0, 0); assert b.get('fx_a', 0, 2, 4728) == 1
    b.op('pct', 0, 200); assert b.get('pink_taken', 0) == 150
    b.op('turns_fx', 1, 47, 5); b.op('inflict', 0, FEAR, 2); assert not b.fx(1, 47)   # 首次进异常消对手回合类


def to_hope(b):
    for _ in range(9):
        b.step(N, N)
    assert b.get('fx_a', 0, 2, 4728) == 1


def test_1972_hope_attack_cut():
    plain = mk(4761, [nop()], fsk=[hit(100)]); plain.step(N, 0); d = plain.get('atk_taken', 0)
    b = mk(4761, [nop()], fsk=[hit(100)], fteam=[0] * 5, ftrait=7); to_hope(b); b.step(N, 0)
    assert abs(b.get('atk_taken', 0) - d * 0.75) <= 1              # 希望：受到的攻击伤害额外减少 25%


def test_1972_hope_immune_to_kill():
    sk = ids([nop()], [hit(1), nop()])
    for seed in range(1, 600):
        foes = [spec(0, skills=sk[1], stats=FOE, trait=7, trait_lv=5)] + [spec(0, stats=FOE, trait=7)] * 5
        b = Battle([spec(4761, skills=sk[0], stats=ME)], foes, det=False, seed=seed)
        to_hope(b)
        b.step(N, 0)
        if '特性·瞬杀' in b.log:
            break
    assert '特性·瞬杀' in b.log and b.hp(0) > 900             # 只受到威力 1 的攻击伤害


def test_1972_curse():
    b = mk(4761, [hit(100), nop()], fsk=[hit(100)]); b.set('v', 10, 0, -1, 6); b.step(0, 0)
    b0 = mk(4761, [hit(100), nop()], fsk=[hit(100)]); b0.step(0, 0)
    assert abs(b.get('atk_taken', 1) - b0.get('atk_taken', 1) * 1.5) <= 2
    assert abs(b.get('atk_taken', 0) - b0.get('atk_taken', 0) * 0.5) <= 2
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0


def test_flower_destroyed_by_kill_then_curse():
    """花所在方精灵被秒杀效果击败：花被摧毁、对手 PP 归零；之后琉梦第五给自己 10 层魔王咒怨。"""
    sk = ids([E((2305,)), nop()], [hit(1), nop()])
    for seed in range(1, 3000):
        b = Battle([spec(0, stats=ME), spec(4761, skills=sk[0], stats=ME)], [spec(0, skills=sk[1], stats=FOE, trait=7, trait_lv=5)], det=False, seed=seed)
        b.step(N, 0)
        if b.hp(0) == 0:
            break
    assert b.hp(0) == 0 and b.get('fx_a', 0, 2, 4728) == 2 and b.pp(1)[:2] == [0, 0]
    b.step(5 + 1, N)
    b.step(0, N)
    assert b.get('v', 0, -1, 6) == 10 and b.hp(0) > 0


# ═════════ 修普诺斯 ═════════
def test_1116():
    b = mk(0, [E((1116, 2))], fsk=[nop()]); b.step(0, 0); assert sum(b.get('status', 1, -1, k) > 0 for k in range(45)) == 2
    b = mk(0, [E((1116, 2))], fsk=[E((47, 5))], fstats=FAST); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert not b.fx(1, 47) and not b.fx(1, 48)


def test_516():
    b = mk(0, [E((516, 1, 1, 1, 1, 1, 1, 2))], fsk=[nop()]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = mk(0, [E((516, 1, 1, 1, 1, 1, 1, 2))], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0); assert b.stages(0) == [2] * 6


def test_1137():
    b = mk(0, [E((1137, 2, 3))], fsk=[nop()]); b.step(0, 0); assert b.hp(1) == 1000
    b = mk(0, [E((1137, 2, 3))], fsk=[nop()]); b.set_hp(0, 400); b.step(0, 0); assert lost(b, 1) == 333 and b.hp(0) == 733


def test_1146():
    b = mk(0, [E((1146, 1, 60))], fsk=[nop()]); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.set_stages(1, [0, 0, 2, 0, 0, -1]); b.step(0, 0)
    assert lost(b, 1) == 180


def test_989():
    sk = [S(0, [(989, 300, 300)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(100) + 300
    b = mk(0, sk, fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0); assert lost(b, 1) == base(100) + 600
    b = mk(0, [S(0, [(989, 300, 300)], cat='物理', power=400)], fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(400)


# ═════════ 修普诺斯魂印 1736 ═════════
def test_1736_low():
    b = mk(3491, [nop()], fsk=[hit(500)]); b.set_hp(0, 300); b.step(0, 0)
    assert b.hp(0) == 600 and lost(b, 1) == 300


def test_1736_high():
    b = mk(3491, [nop()], fsk=[hit(500)]); b.step(0, 0)
    d = b.get('atk_taken', 0)
    assert d < 300 and b.status(1, '睡眠') == 0                                  # 减少前 ≥300
    b = mk(3491, [nop()], fsk=[hit(100)]); b.step(0, 0); assert b.status(1, '睡眠') > 0
    raw = mk(0, [nop()], foe=0, fsk=[hit(500)]); raw.step(0, 0)
    assert abs(d - raw.get('atk_taken', 0) * mul(0, ptype(3491)) / mul(0, ptype(0)) * 0.25) <= 2


# ═════════ 不灭战魂·盖亚 ═════════
def test_1179():
    b = mk(0, [S(0, [(1179, 1, 100)], cat='物理', power=100), hit(100)], fsk=[E((48, 5)), nop()], fstats=FAST); b.step(0, 0)
    assert lost(b, 1) == base(100) and not b.fx(1, 48)
    h = b.hp(1); b.step(1, 1); assert h - b.hp(1) == base(100) * 2
    h = b.hp(1); b.step(1, 1); assert h - b.hp(1) == base(100)


def test_1265():
    b = mk(0, [E((1265, 1, 50)), nop()], fsk=[hit(100)]); b.step(0, 0); assert lost(b, 0) == base(100) - base(100) // 2
    b.set_hp(0, 1000); b.step(1, 0); assert lost(b, 0) == base(100)


def test_1147():
    b = mk(0, [E((1147,))], fsk=[nop()]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(1) == [0] * 6


def test_2575():
    b = mk(4947, [E((2575, 2, 2)), nop()], fsk=[hit(100), nop()]); b.set('v', 1, 0, -1, 0); b.step(0, 1)
    assert b.status(1, '衰弱') > 0 and not b.fx(1, 4719)
    b = mk(0, [E((2575, 2, 2)), nop()], fsk=[hit(100)]); b.step(0, 0); assert b.hp(0) < 1000 and not b.fx(1, 4719)                  # 没有武道：整条不生效
    b = mk(4947, [E((2575, 2, 2)), nop()], fsk=[hit(100)]); b.set('v', 1, 0, -1, 0); b.op('count_fx', 1, 1440, 3); b.step(0, 0); assert b.fx(1, 4719) and '[0] 受到攻击' not in b.log.split('== 第')[-1]      # 有武道、衰弱被免疫
    b.step(1, 0); assert '[0] 受到攻击' not in b.log.split('== 第')[-1]
    b.step(1, 0); assert '[0] 受到攻击' in b.log.split('== 第')[-1]


def test_1043():
    b = mk(0, [E((1043, 2)), nop()], fsk=[hit(100)]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_hp(0, 500); b.step(0, 0)
    assert b.stages(0)[0] == 1 and b.hp(0) == 500 + base(100)
    b.step(1, 0); assert b.hp(0) == 500 + 2 * base(100)
    b.step(1, 0); assert b.hp(0) == 500 + base(100)


def test_864():
    b = mk(0, [E((864, 1, 2)), nop()], fsk=[hit(100)]); b.step(0, 0); assert b.hp(1) == 1000
    b.step(1, 0); assert lost(b, 1) == base(100) // 2
    b.step(1, 0); assert lost(b, 1) == base(100) // 2


def test_1776():
    sk = [E((1776, 2)), nop()]
    b = mk(0, sk, fsk=[S(2, [(43, 1)], cat='物理', power=100)]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.set_hp(1, 500); b.step(0, 0)
    assert b.stages(0)[0] == 2 and b.hp(0) == 1000 and b.hp(1) == 500
    b.step(1, 0); assert b.hp(0) == 1000 and b.hp(1) == 500
    b.step(1, 0); assert b.hp(0) < 1000
    b = mk(0, sk, fsk=[hit(100)]); b.step(0, 0); assert b.hp(0) < 1000


# ═════════ 盖亚魂印 2147 ═════════
def test_2147_ignore_up_and_prio():
    b = mk(4947, [hit(100), nop()], fsk=[nop()]); b.step(0, 0); plain = lost(b, 1)
    b = mk(4947, [hit(100), nop()], fsk=[nop()]); b.set_stages(1, [0, 6, 0, 0, 0, 0]); b.step(0, 0); assert lost(b, 1) == plain
    b.step(0, 0); assert b.get('prio', 0) == 0                                   # 对手处于强化
    b = mk(4947, [hit(100)], fsk=[nop()]); b.step(0, 0); b.step(0, 0); assert b.get('prio', 0) == 2


def test_2147_round_start():
    b = mk(4947, [nop()], fsk=[hit(200)]); b.step(0, 0); d = b.get('atk_taken', 0); assert b.hp(0) == min(1000, 1000 - d + 300)
    b = mk(4947, [nop()], fsk=[hit(200)]); b.set_status(0, '中毒', 9); b.step(0, 0)
    assert abs(b.get('atk_taken', 0) - d // 2) <= 1


def test_2147_record():
    b = mk(4947, [hit(400), hit(100)], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, 0); rec = b.get('atk_dealt', 0)
    assert rec >= 200
    b.step(0, 0); assert b.get('pink_taken', 1) == rec // 2
    b = mk(4947, [hit(10), nop()], fsk=[nop()]); b.step(0, 0); first = b.get('atk_dealt', 0); assert 0 < first < 200
    b.step(0, 0); assert abs(b.get('atk_dealt', 0) - first * 2) <= 1 and b.get('pink_taken', 1) == first // 2


def test_2147_record_gone_after_leave():
    # 胜之道换下就没了（2026-12-28 实战 、）
    b = mk(4947, [nop()], foe=4766, fsk=[hit(100), nop()], team=(0,)); b.step(N, N); b.set('v', 1, 0, -1, 0); b.step(6, N)
    assert b.get('v', 0, 0, 0) == 0


def test_2147_block_and_buwu():
    b = mk(4947, [nop()], foe=4766, fsk=[hit(100), nop()]); b.step(0, 0)
    assert b.hp(0) == 1000 and b.get('v', 0, -1, 0) == 0                        # 胜之道挡一次后关闭
    b = mk(4947, [nop()], fsk=[hit(100)]); b.step(0, 0); assert b.get('atk_taken', 0) > 0


def test_2147_buwu_from_resist():
    for seed in range(1, 200):
        b = mk(0, [nop()], fsk=[nop()], team=[4947], res=(0, 0, 0, 10, 10, 0), det=False, seed=seed)
        b.op('inflict', 1, FEAR, 2)
        if b.get('status', 1, -1, RESIST) > 0:
            break
    assert b.get('status', 1, -1, RESIST) > 0 and b.fx(1, 4718) and b.get('fx_a', 1, 0, 4718) == 1
    for k in range(400):                                                        # 再触发一次抗性：叠到 2 层
        if b.get('fx_a', 1, 0, 4718) == 2: break
        b.set_status(1, next(n for n, i in ST.items() if i == RESIST), 0); b.op('inflict', 1, FEAR, 2)
    assert b.get('fx_a', 1, 0, 4718) == 2; b.set_status(1, '害怕', 0)
    b.op('turns_fx', 1, 47, 5); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)   # 当回合结束后：消回合、消强、害怕
    assert not b.fx(1, 47) and b.stages(1)[0] == 0 and b.status(1, '害怕') > 0


# ═════════ 星礼 ═════════
def test_1317():
    b = mk(0, [E((1317, 2))], fsk=[nop()], fstats=FAST); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 600
    b = mk(0, [E((1317, 2))], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0); assert b.hp(0) == 100


def test_1487_2100():
    sk = [S(0, [(1487,), (2100,)], cat='物理', power=100)]
    b = mk(0, sk, fsk=[nop()]); b.step(0, 0); assert b.get('prio', 0) == 0 and lost(b, 1) == base(100)
    b = mk(0, sk, fsk=[nop()]); b.op('shield', 0, 100); b.step(0, 0); assert b.get('prio', 0) == 1 and lost(b, 1) == base(100) * 2


def test_1092():
    b = mk(0, [E((1092, BIND, 2))], fsk=[nop()], fstats=FAST); b.step(0, 0); assert b.status(1, '束缚') > 0 and b.hp(1) == 1000
    b = mk(0, [E((1092, BIND, 2))], fsk=[E((48, 5))], fstats=FAST); b.set_hp(0, 800); b.step(0, 0); assert lost(b, 1) == 400
    b = mk(0, [E((1092, BIND, 2))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '束缚') == 0 and b.hp(1) == 1000                # 先出手：整条不执行


def test_1327():
    b = mk(0, [S(0, [(1327, 200, 3)], cat='物理', power=100)], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0)
    assert lost(b, 1) == base(100) + 333 and b.hp(0) == 433 and b.get('shield', 0) == 333
    b = mk(0, [S(0, [(1327, 200, 3)], cat='物理', power=200)], fsk=[nop()]); b.step(0, 0)
    assert lost(b, 1) == base(200) and b.get('shield', 0) == 0


# ═════════ 星礼魂印 2033 ═════════
def test_2033_dmg_and_heal():
    b = mk(4840, [hit(100), nop()], fsk=[hit(100), nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.stages(0) == [1] * 6                                                # 回合开始全属性+1
    raw = mk(0, [hit(100), nop()], fsk=[hit(100), nop()]); raw.set_stages(0, [1] * 6); raw.step(0, 0)
    k = mul(0, ptype(4840)) / mul(0, ptype(0))
    assert abs(b.get('atk_taken', 1) - raw.get('atk_taken', 1) * 1.15) <= 2
    assert abs(b.get('atk_taken', 0) - raw.get('atk_taken', 0) * k * 0.85) <= 2
    assert b.hp(0) == 500 - b.get('atk_taken', 0) + 150


def test_2033_low_pp_double():
    b = mk(4840, [nop()], fsk=[nop()]); b.set('pp', 1, 1, -1, 0); b.set_hp(0, 100); b.step(N, N)
    assert b.hp(0) == 400
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0


def test_2033_pp_back():
    b = mk(4840, [nop()], fsk=[nop()]); b.set('pp', 2, 0, -1, 0); b.step(0, 0); assert b.pp(0)[0] == 2     # 用 1 回 1


def test_2033_all_up():
    b = mk(4840, [hit(10), nop()], fsk=[E((33,)), E((48, 5))], fstats=FAST); b.set_stages(0, [1] * 6); b.step(1, 1)
    assert b.fx(1, 48)
    b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [3, 1, 1, 1, 1, 1] and b.stages(1)[0] == 0 and not b.fx(1, 48)


def test_1327_shield_when_percent_reflected():                              # 实战 ：吸取的百分比伤害被反弹，血照回、盾照给
    b = mk(0, [S(0, [(1327, 200, 3)], cat='物理', power=100)], fsk=[S(2, [(1818, 5)])]); b.set_hp(0, 500); b.step(N, 0); h = b.hp(1); b.step(0, N)
    assert b.hp(1) == h - base(100) and b.get('shield', 0) == 333, b.log
