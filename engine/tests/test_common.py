"""fx_common.cpp 的公共效果：用自定义技能逐个触发，断言来自官方描述。对手为占位精灵（体力 541）。"""
from seer_env import *
N = 11; H = 541; CTRL = ST['疲惫']
def duel(*eff, cat='属性', power=0, foe=None, **k):
    """我方技能 0 = 带指定效果的自定义技能，1 = 空属性技能，2 = 空攻击技能（80 物理），3 = 先制 5 的空攻击；对手 0-4 为占位技能或 foe 的同款。"""
    s = [custom_skill(0, cat, power, eff, **{x: k.pop(x) for x in ('prio', 'must', 'acc') if x in k}), custom_skill(1), custom_skill(2, '物理', 80), custom_skill(3, '物理', 80, prio=5)]
    f = spec(0, skills=[custom_skill(4 + i, *x) for i, x in enumerate(foe)]) if foe else 0
    return Battle([spec(0, skills=s), 0], [f, 0], **k)
FA = [('属性',), ('物理', 80), ('特殊', 80), ('属性', 0, [(43, 2)])]      # 对手：0 空属性 1 物攻 2 特攻 3 回血 1/2
def dmg(b, side, f): h = b.hp(side); f(); return h - b.hp(side)

# —— 先制 ——
def test_priority_next_turns():
    b = duel((843, 2, 3), foe=FA); b.step(0, 0); seq = []
    for _ in range(3): b.step(1, 0); seq.append(b.get('prio', 0))
    assert seq == [3, 3, 0]
def test_499_only_when_second():
    b = duel((499, 2), foe=FA); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 0
    b = duel((499, 2), foe=FA, host=1); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 2
def test_619_foe_priority():
    b = duel((619, 2, 2), foe=FA); b.step(0, 0); b.step(1, 0); assert b.get('prio', 1) == -2
def test_conditional_priority():
    b = duel((881,), foe=FA); b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(0, 0); assert b.get('prio', 0) == 3
    b = duel((1002, 1), foe=FA); b.set_status(1, '中毒', 3); b.step(0, 0); assert b.get('prio', 0) == 1
    b = duel((1484,), foe=FA); b.set_hp(0, 100); b.step(0, 0); assert b.get('prio', 0) == 1
def test_1218_not_kill():
    b = duel((1218, 2, 2), cat='物理', power=10, foe=FA); b.step(0, 0); b.step(1, 0); assert b.get('prio', 0) == 2
    b = duel((1218, 2, 2), cat='物理', power=10, foe=FA); b.set_hp(1, 1); b.step(0, 0); b.step(11, 6); b.step(1, 0); assert b.get('prio', 0) == 0
# —— 免疫 ——
def test_47_48():
    b = duel((47, 3), (48, 3)); b.step(0, N); b.op('drop', 0, 0, 1); b.op('inflict', 0, CTRL, 2); assert b.stages(0) == [0] * 6 and b.status(0, '疲惫') == 0 and b.fx_turns(0, 47) == 2
def test_1440_counts():
    b = duel((1440, 2)); b.step(0, N)
    for want in (0, 0, 2): b.op('inflict', 0, CTRL, 2); assert b.status(0, '疲惫') == want
def test_2059_drain_on_immune():
    b = duel((2059, 2, 200)); b.set_hp(0, 100); b.step(0, N); b.op('inflict', 0, CTRL, 2); assert b.hp(0) == 300 and b.hp(1) == H - 200
def test_821_undispellable():
    b = duel((821, 2), (57, 4, 3)); b.step(0, 4); assert b.fx(0, 57)
def test_1683_1684():
    b = duel((1683, 3)); b.step(0, N); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(N, 0); assert b.stages(0)[0] == 2
    b = duel((1684, 3), foe=[('属性', 0, [(3,)]), ('属性', 0, [(733, 6)])]); b.step(0, N); b.set_stages(1, [-2, 0, 0, 0, 0, 0]); b.step(N, 0); b.step(N, 1); assert b.stages(1)[0] == -2 and b.status(0, '害怕') == 0
def test_1475_pink_cut():
    b = duel((1475, 3, 30)); b.step(0, N); b.op('fix', 0, 100); b.op('pct', 0, 100); b.op('true', 0, 100); assert b.hp(0) == H - 70 - 70 - 100
def test_570_699():
    b = duel((570, 1), foe=FA); b.step(0, 1); assert b.hp(0) == H; b.step(N, 1); assert b.hp(0) < H
    b = duel((570, 1), foe=[('物理', 80, [(699,)])]); b.step(0, 0); assert b.hp(0) < H
    b = duel((570, 1), foe=FA); b.step(0, 0); assert b.fx_cnt(0, 570) == 1       # 属性技能不消耗
# —— 封技能 ——
def test_478_attr_invalid():
    b = duel((478, 2), foe=FA); b.set_hp(1, 100); b.step(0, 3); b.step(N, 3); assert b.hp(1) == 100; b.step(N, 3); assert b.hp(1) == 100 + H // 2
def test_478_second_mover_extends():
    b = duel((478, 2), foe=FA, host=1); b.step(0, 0); assert b.fx_turns(0, 478) == 2      # 后出手 +1，当回合扣 1
def test_936():
    b = duel((936, 100, 7, 2), foe=FA); b.step(0, 1); assert b.status(1, '疲惫') > 0 and b.hp(0) == H and not b.fx(0, 478)
    b = duel((936, 100, 7, 2), foe=FA); b.op('count_fx', 1, 1440, 1); b.step(0, 0); assert b.status(1, '疲惫') == 0 and b.fx(0, 478)
def test_1128_after_kill():
    b = duel((1128, 1), cat='物理', power=100, foe=FA); b.set_hp(1, 1); b.step(0, N); b.step(N, 6); b.step(N, 0); assert b.hp(0) == H; b.step(N, 0); assert b.hp(0) < H     # 换上的占位精灵第 1 次攻击无效
def test_1165_fx_off():
    b = duel((1165, 3, 2), foe=FA); b.step(0, 1); b.set_hp(1, 100); b.step(N, 3); b.step(N, 3); assert b.hp(1) == 100; b.step(N, 3); assert b.hp(1) > 100
def test_1165_once_and_after_death():
    b = duel((1165, 3, 2), foe=FA); b.step(0, 0); b.step(N, 1); assert not b.fx(0, 1165) and b.fx_turns(0, 4001) == 2; b.step(N, 1); b.step(N, 1); assert not b.fx(0, 4001)
    b = duel((1165, 3, 2), foe=FA); b.step(0, 0); b.set_hp(0, 1); b.step(N, 1); assert b.hp(0) == 0 and b.fx_turns(0, 4001) == 2
def test_second_mover_not_extended():                       # 图标 154、243 后出手不加 1 回合；419、712 照加
    for e, n in (((663, 3, 100, 7), 2), ((861, 3, 2), 2), ((1269, 3, 3), 3), ((1165, 3, 2), 3)):
        for host in (0, 1): b = duel(e, foe=FA, host=host); b.step(0, 0); assert b.fx_turns(0, e[0]) == (n if host else 2), (e, host)
def test_1218_pending_dispelled():
    for e, left in (((1218, 2, 2), 0), ((984, 1), 1)):
        b = duel(e, cat='物理', power=40, foe=[('属性', 0, [(180,)])]); b.step(0, 0); assert b.fx(0, 4003) == left, e
        b = duel(e, cat='物理', power=40, foe=FA); b.step(0, 0); assert b.fx(0, 4003), e
def test_buff_icon_rw():                                    # training/judge.py 的 badges 用
    b = duel(foe=FA); b.set('buff', 3, 0, -1, 57); b.set('buff', 2, 0, 0, 57); assert b.fx_turns(0, 57) == 3 and b.get('buff', 0, 0, 57) == 2
    b.set('buff', 1, 0, -1, 57); assert b.fx_turns(0, 57) == 1; b.set('buff', 0, 0, -1, 57); assert not b.fx(0, 57)
    b.set('buff', 2, 1, -1, 11165); b.set('buff', 2, 1, 0, 11165); b.step(1, 0); assert b.fx_turns(1, 1165) == 1
    b.set('buff', 1, 0, -1, 21343); assert b.fx_cnt(0, 1343) == 1
def test_1077_1188_1322():
    b = duel((1077, 3, 6, 2), foe=FA); b.step(0, 1); assert b.status(1, '害怕') > 0 and not b.fx(0, 4001)
    b = duel((1077, 3, 6, 2), foe=FA); b.op('count_fx', 1, 1440, 1); b.step(0, 1); assert b.fx(0, 4001)
    b = duel((1188, 3, 7, 3), foe=FA); b.op('count_fx', 1, 1440, 1); b.step(0, 1); assert b.hp(1) == H - H // 3
    b = duel((1322, 3, 100, 8, 1), foe=FA); b.op('count_fx', 1, 1440, 1); b.step(0, 1); assert b.stages(1) == [-1] * 6
def test_1235_dodge():
    f = [('物理', 80, (), 0, 100, False)]; b = duel((1235, 3, 100, 2), foe=f); b.step(0, 0); assert b.hp(0) == H
    b = duel((1235, 3, 50, 2)); b.step(0, N); b.step(N, 0); assert b.hp(0) < H and sum(x == 0 for x in b.pp(1)) == 2        # det 模式 50% 视为未触发
def test_2351():
    b = duel((2351, 1, 2), foe=FA); b.step(0, 0); assert b.stages(1) == [-1] * 6
    b = duel((2351, 1, 2), foe=[('属性', 0, [(47, 5)])]); b.step(N, 0); assert 6 in b.legal(1); b.step(0, 0); assert 6 not in b.legal(1); b.step(N, 0); b.step(N, 0); assert 6 in b.legal(1)
# —— 断回合 ——
def test_dispel_family():
    foe = [('属性', 0, [(57, 4, 3)])]; hit = lambda e: (lambda b: (b.step(N, 0), b.step(0, N), b)[2])(duel(e, cat='物理', power=40, foe=foe)); miss = lambda e: (lambda b: (b.step(0, N), b)[1])(duel(e, cat='物理', power=40, foe=foe))
    for e in ((180,), (797, 3), (889, 7), (928, 1), (781, 2), (942, 3), (1114, 2), (1297, 7, 3), (1959, 100, 31), (1808, 100)): assert not hit(e).fx(1, 57), e
    assert hit((797, 3)).fx(0, 679) and not miss((797, 3)).fx(0, 679); assert hit((889, 7)).status(1, '疲惫') and not miss((889, 7)).status(1, '疲惫'); assert hit((928, 1)).fx_cnt(0, 928) == 1
    assert hit((781, 2)).fx(0, 478) and hit((1114, 1)).pp(1)[0] == 0 and hit((1297, 7, 3)).status(1, '疲惫') and hit((1959, 100, 31)).status(1, '臣服')
    base = H - hit((180,)).hp(1); assert H - hit((942, 3)).hp(1) == base + H // 3; assert H - miss((1959, 100, 31)).hp(1) == base and abs((H - hit((1959, 0, 31)).hp(1)) - 2 * base) <= 1 and abs((H - hit((1808, 100)).hp(1)) - 2 * base) <= 1 and H - miss((1297, 7, 3)).hp(1) == base and H - miss((1808, 100)).hp(1) == base
def test_945_1962():
    b = duel((945,), foe=[('属性', 0, [(57, 4, 3)])]); b.step(N, 0); b.set_hp(0, 10); b.step(0, N); assert b.hp(0) == H
    b = duel((1962,), foe=[('属性', 0, [(57, 4, 3)])]); b.step(0, 0); assert not b.fx(1, 57)                 # 击败系时点，晚于对手后出手
def test_679_self_heal():
    b = duel((679, 3), foe=FA); b.set_hp(1, 100); b.step(0, 3); assert b.hp(1) == 100
# —— 能力等级 ——
def up(e, st=(2, 0, 1, 0, 0, 0), **k): b = duel(e, **k); b.set_stages(1, st); b.step(0, N); return b
def test_strip_family():
    for e in ((33,), (636, 0, 7), (1217, 1), (985, 2), (1044, 2), (1207, 1, 3), (1061,), (1164,), (1347, 8)): assert not any(x > 0 for x in up(e).stages(1)), e
    assert up((636, 0, 7)).status(1, '疲惫') and up((1217, 1)).fx_cnt(1, 4010) == 1 and up((985, 2)).stages(0)[:3] == [2, 0, 1] and up((985, 2)).fx_turns(0, 478) == 2
    assert up((1207, 1, 3)).stages(0)[:3] == [4, 0, 2] and up((1061,)).stages(1)[:3] == [-2, 0, -1] and up((1061,)).stages(0)[:3] == [2, 0, 1] and up((1347, 8)).status(1, '睡眠') and up((1347, 8)).stages(1)[0] == -2
def test_1044_double_next():
    b = up((1044, 1), foe=FA); b.set_stages(0, [0] * 6); x = dmg(b, 1, lambda: b.step(2, N)); y = dmg(b, 1, lambda: b.step(2, N)); assert abs(x - 2 * y) <= 1
def test_1164_1061_blocked():
    b = duel((1164,), foe=[('属性', 0, [(47, 5), (57, 5, 3)])]); b.step(N, 0); b.set_stages(1, [1] * 6); b.step(0, N); assert b.stages(1) == [0] * 6 and not b.fx(1, 57)
def dn(e, st=(-2, 0, -1, 0, 0, 0), **k): b = duel(e, **k); b.set_stages(0, st); b.step(0, N); return b
def test_clean_family():
    for e in ((3,), (636, 1, 7), (710, 3), (1115, 1), (1700, 1), (1524,)): assert dn(e).stages(0) == [0] * 6, e
    for e in ((733, 6), (907, 2), (1056, 2), (1208, 1), (1221, 1), (1232,)): assert dn(e).stages(0)[:3] == [2, 0, 1], e
    assert dn((710, 3)).fx(0, 47) and dn((1115, 1)).fx_cnt(1, 4010) == 1 and dn((1700, 1)).fx_cnt(0, 1440) == 1 and dn((733, 6)).status(1, '害怕') and dn((907, 2)).pp(1).count(0) == 2 and dn((1056, 2)).fx(0, 478) and dn((1208, 1)).fx_cnt(1, 4010) == 1 and dn((1221, 1)).fx_cnt(0, 1440) == 1 and dn((1232,)).stages(1)[:3] == [-2, 0, -1] and dn((1524,)).stages(1)[:3] == [-2, 0, -1]
    assert not duel((733, 6)).step(0, N) is None and not dn((733, 6), (0,) * 6).status(1, '害怕')
# —— 强化 ——
def test_boosts():
    def st(e, hp0=H, hp1=H, f=None): b = duel(e); b.set_hp(0, hp0); b.set_hp(1, hp1); f and f(b); b.step(0, N); return b.stages(0)
    assert st((585, 1, 0, 1, 0, 2, 1)) == [1, 0, 1, 0, 2, 1] and st((885, 1)) == [1] * 6 and st((885, 1), hp1=100) == [2] * 6 and st((946, 1), hp0=100) == [2] * 6 and st((893, 1)) == [2] * 6 and st((893, 1), hp0=100) == [1] * 6
    assert st((962, 1)) == [2] * 6 and st((962, 1), f=lambda b: b.set_stages(0, [1, 0, 0, 0, 0, 0])) == [2, 1, 1, 1, 1, 1] and st((993, 1, 0), f=lambda b: b.set_status(1, '麻痹', 3)) == [2] * 6 and st((1001, 1)) == [1] * 6 and st((1014, 1, 2)) == [2] * 6 and st((1014, 1, 2), hp0=100) == [1] * 6 and st((1669, 1, 50)) == [2] * 6
def test_433_849():
    b = duel((433, 2, 1, 0, 0, 0, 1, 0)); b.step(0, N); b.step(1, N); b.step(1, N); assert b.stages(0) == [2, 0, 0, 0, 2, 0]
    b = duel((849, 3, 3)); b.step(0, N); assert sum(b.stages(0)) == 3 and sum(b.stages(1)) == -3
# —— 恢复与附加伤害 ——
def test_heals_and_pink():
    def go(e, hp0=H, hp1=H, f=None): b = duel(e); b.set_hp(0, hp0); b.set_hp(1, hp1); f and f(b); b.step(0, N); return b.hp(0), H - b.hp(1)
    q = lambda n: H // n
    assert go((43, 2), 100) == (100 + q(2), 0) and go((1005, 2), 100) == (100 + q(2), q(2)) and go((1239, 2, 2), 100) == (100 + q(2), q(2)) and go((1239, 2, 2), 400) == (H, 0)
    v = H * 40 // 100; assert go((852, 40, 2), 400) == (H, v) and go((852, 40, 2), 100) == (min(H, 100 + 2 * v), 2 * v); assert go((894, 200), 300) == (H, 400) and go((894, 200)) == (H, 200) and go((1241, 200, 2), 100) == (500, 400) and go((28, 3)) == (H, q(3)) and go((29, 77)) == (H, 77)
    assert go((1047, 100, 6, 3), 100, f=lambda b: b.op('count_fx', 1, 1440, 1)) == (100 + q(3), q(3))
def test_growth():
    b = duel((837, 100, 50, 180)); assert [dmg(b, 1, lambda: b.step(0, N)) for _ in range(3)] == [100, 150, 180]
    b = duel((906, 10, 5, 15)); assert [dmg(b, 1, lambda: b.step(0, N)) for _ in range(3)] == [54, 81, 81]
    b = duel((1163, 20, 10, 40)); v = b.get('st', 0, -1, 2) + b.get('st', 0, -1, 4); assert [dmg(b, 1, lambda: b.step(0, N)) for _ in range(2)] == [v * 20 // 100, v * 30 // 100]
    b = duel((2533, 100, 7, 2)); b.op('count_fx', 1, 1440, 1); b.set('pp', 1, 0, -1, 2); b.step(0, N); assert b.pp(0)[2] == 3
def test_each_turn_family():
    q = H // 3
    def run(e, hp=300, n=2, f=None): b = duel(e); b.set_hp(0, hp); f and f(b); r = [(b.hp(0), b.hp(1))]; [(b.step(0 if i == 0 else 1, N), r.append((b.hp(0), b.hp(1)))) for i in range(n)]; return [(y[0] - x[0], x[1] - y[1]) for x, y in zip(r, r[1:])]
    assert run((57, 3, 5), 100) == [(108, 0)] * 2 and run((532, 3, 5), 100) == [(108, 108)] * 2 and run((597, 3, 5), 100) == [(108, 108)] * 2
    assert run((1065, 3, 5, 2), 100) == [(216, 216), (108, 108)] and run((971, 3, 5, 2), 100) == [(216, 216), (108, 108)] and run((1303,), 100, 1) == [(2 * H // 3, 2 * H // 3)]
    assert run((1027, 3, 100), n=2) == [(0, 100)] * 2 and run((1154, 3, 50, 0), 300, 1) == [(0, 100)] and run((1531, 3, 50, 0)) == [(0, 50)] * 2 and run((1892, 3, 60, 2, 99), 400) == [(60, 60)] * 2
    imm = lambda b: b.op('turns_fx', 1, 4126, 9)          # 免疫固定、百分比（粉转真只看是否免疫，抗性 100% 不算，opus1270042050195095561）
    assert run((1531, 3, 50, 0), f=imm) == [(0, 50)] * 2 and run((1892, 3, 60, 2, 99), 400, 1, imm) == [(60, 99)]
def test_each_turn_expires():
    b = duel((597, 2, 5)); r = [dmg(b, 1, lambda: b.step(0 if i == 0 else 1, N)) for i in range(3)]; assert r == [108, 108, 0]
def test_927():
    b = duel((927, 3, 3, 2)); b.set_hp(0, 100); b.step(0, N); assert (b.hp(0), b.hp(1)) == (100 + H // 3, H - H // 3)
def test_1236_before_damage():
    b = duel((1236, 3, 3), foe=FA); b.step(0, 1); assert b.hp(1) == H - H // 3; b.step(N, 0); assert b.hp(1) == H - H // 3
def test_post_and_kill():
    b = duel((833, 3)); b.set_hp(0, 100); b.step(0, N); assert (b.hp(0), b.hp(1)) == (100 + H // 3, H - H // 3)
    b = duel((840, 3), cat='物理', power=100); b.set_hp(0, 100); b.set_hp(1, 1); b.step(0, N); b.step(N, 6); assert b.hp(1) == H - H // 3 and b.hp(0) == 100 + H // 3
    b = duel((1156,), cat='物理', power=100); b.set_hp(0, 100); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == H and b.pp(0)[0] == b.get('ppmax', 0)
    b = duel((1088, 50, 3), cat='物理', power=100); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + H // 3
def test_pp():
    b = duel((1285, 1)); p = b.pp(1); b.step(0, N); assert b.pp(1) == [x - 1 for x in p]
    b = duel((1222, 2)); b.step(0, N); assert b.pp(1).count(0) == 2
    b = duel((1222, 2), host=1); b.step(0, 1); assert b.pp(1).count(0) == 0
# —— 伤害修正 ——
def base(cat='物理', power=100): b = duel(cat=cat, power=power); return dmg(b, 1, lambda: b.step(0, N))
def test_power_and_up():
    B = base(); D = lambda e, f=None: (lambda b: (f and f(b), dmg(b, 1, lambda: b.step(0, N)))[1])(duel(e, cat='物理', power=100)); near = lambda x, y: abs(x - y) <= 2
    assert near(D((925, 100)), 2 * B) and D((925, 100), lambda b: b.set_hp(0, 100)) == B; assert near(D((842, 50), lambda b: b.set_stages(0, [0, 0, 0, 0, 1, 0])), 1.5 * B) and D((842, 50)) == B and near(D((1048, 50), lambda b: b.set_status(1, '失神', 3)), 1.5 * B) and near(D((795, 20, 100)), 1.2 * B)
    assert D((882, 20), lambda b: b.set_stages(0, [0, 0, 1, 0, 1, 0])) == base(power=140) and near(D((1808, 100)), B)
    assert D((1767,), lambda b: b.set_stages(1, [0, 2, 0, 0, 0, 0])) > B and D((921, 20, 2, 2)) == B and D((696, 100, 0, 100)) == base(power=100) * 2
def test_next_attack_mods():
    A = base(power=80); near = lambda x, y: abs(x - y) <= 2
    def nx(e, n=2, f=None): b = duel(e); b.step(0, N); f and f(b); return [dmg(b, 1, lambda: b.step(2, N)) for _ in range(n)]
    assert near(nx((693, 1, 150))[0], 2.5 * A) and nx((693, 1, 150))[1] == A and near(nx((776, 2))[0], 2 * A) and nx((58, 1)) == [2 * A, A] and nx((681, 1))[0] == 2 * A
    x = nx((1304, 1, 50)); assert near(x[0], 2 * A) and x[1] == A; x = nx((886, 50)); assert near(x[0], 2 * A) and x[1] == A
    assert nx((486, 1), 1, lambda b: b.set_stages(1, [0, 2, 0, 0, 0, 0]))[0] == A
def test_811_816():
    b = duel((811,), cat='物理', power=100, foe=FA); d = dmg(b, 1, lambda: b.step(0, N)); full = dmg(b, 0, lambda: b.step(N, 1)); assert full == max(0, base(power=80) - d)
    b = duel((816, 1), foe=FA); b.step(0, 1); assert b.hp(0) == H and b.hp(1) == H - base(power=80); b.step(N, 1); assert b.hp(0) < H
def test_760_no_weak():
    import numpy as np
    m = type_chart(); a, d = next((a, d) for a in range(1, len(m)) for d in range(1, len(m)) if 0 < m[a, d] < 1)
    def go(*e): s = custom_skill(0, '物理', 100, e, type=a); b = Battle([spec(0, skills=[s])], [0]); b.set('type', d, 1); return dmg(b, 1, lambda: b.step(0, N))
    assert go((760,)) > go() > 0
def test_1568_shield():
    b = duel((1568,), cat='物理', power=100); b.op('shield', 1, 500); b.step(0, N); assert b.hp(1) == H - base() and b.get('shield', 1) == 500
def test_1926_ignore_immunity():
    b = duel((1926, 2), foe=[('属性', 0, [(570, 5)])]); b.step(0, 0); b.step(2, N); b.step(2, N); h = b.hp(1); assert h < H; b.step(2, N); assert b.hp(1) == h
def test_1303_bench():
    b = duel((1303,)); b.set_hp(0, 100, 1); b.step(0, N); assert b.hp(0, 1) == 200
def test_1337():
    F = [('属性', 0, [(47, 5)])]; b = duel((1337, 100, 6, 6), foe=F); b.set_hp(1, 100); b.step(N, 0); b.step(0, N); assert b.status(1, '害怕') and b.fx(1, 47)
    b = duel((1337, 100, 6, 6), foe=F); b.set_hp(0, 100); b.step(N, 0); b.step(0, N); assert not b.status(1, '害怕') and not b.fx(1, 47)
def test_1680():
    b = duel((1680, 250)); b.step(0, N); assert b.hp(1) == H - 250; b.set_status(1, '中毒', 5); h = b.hp(1); b.step(0, N); assert h - b.hp(1) < 250
