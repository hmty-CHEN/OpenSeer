"""药剂、撤退、套装、称号、宝石、特质、单项异常抗性。占位精灵体力 541，双方无本系、克制 1。"""
import numpy as np
from seer_env import *
N, H = 11, 541
FIX, HEAL, ATTR, ATK, ATK2, BIG = range(6)                       # 自定义技能号
def duel(me={}, foe={}, sk=None, host=0, **k):
    """双方技能相同：0 空属性、1 物攻 80、2 特攻 80、3 物攻 300、4 必中物攻 80。me/foe 传给首发的 spec()，后面各带两只占位。"""
    s = [custom_skill(0), custom_skill(1, '物理', 80, sk or ()), custom_skill(2, '特殊', 80), custom_skill(3, '物理', 300), custom_skill(4, '物理', 80, must=False)]
    return Battle([spec(0, skills=s, **me), spec(0, skills=s), 0], [spec(0, skills=s, **foe), spec(0, skills=s), 0], host=host, **k)
def lost(b, side, f): h = b.hp(side); f(); return h - b.hp(side)
def plain():
    b = duel(); return lost(b, 1, lambda: b.step(1, N))
def fresh_off(b): b.step(N, N); return b                          # 过掉登场首回合
def rate(f, n=1500): return sum(bool(f(i)) for i in range(n)) / n
def near(x, p, n=1500): assert abs(x - p) < 4.5 * (p * (1 - p) / n) ** .5 + 1e-9, (x, p)

# —— 药剂与撤退 ——
def test_potion_cure_and_heal():
    b = duel(); b.set_hp(0, 100); b.op('inflict', 0, ST['中毒'], 3); b.set_status(0, '麻痹', 2); b.step(12, 0)
    assert b.hp(0) == 270 and b.status(0, '麻痹') == 0 and b.status(0, '中毒') == 0 and b.items(0) == [4, 5, 5]
    b = duel(); b.set_hp(0, 100); b.step(13, 0); assert b.hp(0) == 430 and b.items(0) == [5, 4, 5]
def test_potion_pp_and_drop():
    b = duel(); b.set_stages(0, [-2, 3, 0, 0, -1, 0]); [b.set('pp', 1, 0, -1, k) for k in range(4)]; m = [b.get('ppmax', 0, -1, k) for k in range(5)]; b.step(14, 0)
    assert b.stages(0) == [0, 3, 0, 0, 0, 0] and b.pp(0)[:4] == [min(6, x) for x in m[:4]]
def test_potion_gives_up_turn_and_runs_out():
    b = duel(); b.step(13, 1); assert b.get('acted', 0) == 0 and b.get('acted', 1) == 1
    b = duel(items=1); b.step(12, 13); assert b.legal(0) == [0, 1, 2, 3, 4, 6, 7, 11, 13, 14]; b = duel(items=0); assert not {12, 13, 14} & set(b.legal(0))
def test_potion_after_switch_before_appear():                      # 顺序：切换 → 药剂 → 登场
    b = duel(); b.set_hp(0, 50); b.step(13, 6); assert b.log.index('出战') < b.log.index('急救包')
def test_potion_beats_self_heal_block_but_not_general_reduction():  # 679 只封对手行动流程内的恢复；761 类减疗对药剂有效
    b = duel(sk=[(679, 3)]); b.step(1, N); b.set_hp(1, 10); b.step(N, 13); assert b.hp(1) == 340
def test_potion_backfire():                                        # 69：下 n 回合对手的体力药剂变成扣除等量体力；只清状态的药剂不受影响
    b = duel(sk=[(69, 1)]); b.step(1, N); b.set_hp(1, 400); b.step(N, 13); assert b.hp(1) == 70; b.set_hp(1, 100); b.step(N, 13); assert b.hp(1) == 430
def test_cover_lost_timing():                                      # 1388：护罩被打掉的当下就生效，对手随后的攻击无效
    s = custom_skill(6, '属性', 0, [(1388, 300, 1)]); f = [custom_skill(7, '物理', 80, [(29, 400)])]; b = Battle([spec(0, skills=[s]), 0], [spec(0, skills=f), 0]); b.step(0, N); assert b.get('cover', 0) == 300
    b.step(N, 0); assert b.get('cover', 0) == 0 and b.fx(0, 1388) == 0; h = b.hp(0); b.step(N, 0); assert b.hp(0) == h; b.step(N, 0); assert b.hp(0) < h
def test_retreat():
    b = duel()
    for _ in range(10): assert 15 not in b.legal(0); b.step(N, N)
    assert b.turn == 11 and 15 in b.legal(0); b.step(15, 1); assert b.over and b.winner == 1
    e = BatchEnv(2, 1, retreat=3, items=0); e.reset(0)
    for _ in range(3): assert e.mask[:, :, 12:].sum() == 0; e.step(np.zeros((2, 2), int))
    assert e.mask[:, :, 15].all(); _, r, d, i = e.step(np.array([[15, 0], [0, 15]])); assert d.all() and i[:, 0].tolist() == [1, 0] and r[:, 0].tolist() == [-1, 1]

# —— 单项抗性 ——
def test_status_resistance():
    b = duel(foe=dict(status_res={'麻痹': 100}, res=(0, 0, 0, 0, 0, 0))); b.op('inflict', 1, ST['麻痹'], 2); assert b.status(1, '麻痹') == 0; b.op('inflict', 1, ST['害怕'], 2); assert b.status(1, '害怕') == 2
    b = duel(foe=dict(status_res={'害怕': 0}, res=(0, 0, 0, 100, 0, 0))); b.op('inflict', 1, ST['害怕'], 2); assert b.status(1, '害怕') == 2       # 单列出来的不看整组抗性

# —— 套装 ——
def test_chenxi():
    p = plain(); b = duel(dict(suit=447)); d = lost(b, 1, lambda: b.step(1, N)); assert d == p * 120 // 100 + 200
    b = duel(dict(suit=447)); b.set_hp(0, 200); assert lost(b, 1, lambda: b.step(1, N)) == p * 110 // 100 + 100
    b = duel(dict(suit=447)); b.set_hp(0, 500); b.step(N, 1); assert b.hp(0) == min(H, 500 - (p - p * 10 // 100) + 100)
    b = duel(dict(suit=447)); b.set_hp(0, 250); b.step(N, 1); assert b.hp(0) == 250 - (p - p * 20 // 100) + 200
    b = duel(dict(suit=447)); s = b.get('st', 0, -1, 4); b.set('st', s + 9, 1, -1, 4); b.step(1, 1); assert b.get('first') == 0; b = duel(dict(suit=447)); b.set('st', s + 9, 1, -1, 4); b.op('inflict', 0, ST['中毒'], 3); b.step(1, 1); assert b.get('first') == 1
def test_yingyi():
    p = plain(); b = duel(dict(suit=462)); assert lost(b, 1, lambda: b.step(1, 1)) == p * 140 // 100
    lose = H - b.hp(0); c = lose * 10 // H * 50; assert b.get('cover', 0) == min(300, c) and b.get('eq', 0, -1, 0) == min(40, c // 50 * 10)
    b.set_hp(1, H); assert lost(b, 1, lambda: b.step(1, N)) == p * (140 + b.get('eq', 0, -1, 0)) // 100
    b = duel(dict(suit=462)); b.op('cover', 0, 300); b.step(N, N); assert b.get('eq', 0, -1, 0) == 40                    # 其他来源的护罩也计入
    b = fresh_off(duel(dict(suit=462))); b.set_hp(0, 541 - 250); b.step(N, N); b.op('fix', 0, 100); assert b.hp(0) == 291 - 80   # 损失 46% → 5+15%
def test_tianguang():
    p = plain(); b = duel(dict(suit=446)); assert lost(b, 1, lambda: b.step(1, N)) == p * 2
    b = fresh_off(duel(dict(suit=446))); b.set_hp(1, 341); d = lost(b, 1, lambda: b.step(1, N)); assert d == p + (200 + p) * 25 // 100
    b = duel(dict(suit=446), sk=()); b.set_hp(1, 200); b.step(1, 1); assert '致命一击' in b.log
def test_shikong():
    p = plain(); b = duel(dict(suit=391)); b.step(N, 1); t = (H) // 5; assert b.hp(0) == min(H, H - p + t) and b.hp(1) == H - t
    b = duel(dict(suit=391)); b.step(N, N); b.op('inflict', 0, ST['中毒'], 3); assert [b.get('eq', 0, -1, k) for k in range(4)] == [1, 15, 1, 1]; b.op('fix', 0, 100); assert b.hp(0) == H - 70; b.op('fix', 0, 100); assert b.hp(0) == H - 170
    b.op('cure', 0); b.set_hp(0, H); b.set_hp(1, 5); assert lost(b, 0, lambda: b.step(N, 1)) == p - p * 30 // 100 - 1
    def one(i): b = duel(dict(suit=391), det=False, seed=i); b.step(N, N); b.op('inflict', 0, ST['中毒'], 3); return not b.status(0, '中毒')
    near(rate(one), .10)
def test_duye():
    b = duel(dict(suit=404)); s = [b.get('st', 1, k, 1) for k in range(3)]; v = b.get('st', 1, -1, 4); b.step(N, N); assert [b.get('st', 1, k, 1) for k in range(3)] == [x * 85 // 100 for x in s] and b.get('st', 1, -1, 4) == v * 90 // 100
    a, d = b.get('st', 0, -1, 0), b.get('st', 1, -1, 1); assert lost(b, 1, lambda: b.step(1, N)) == int(42 * 80 * a / d / 50 + 2) * 130 // 100                     # 确定模式下 30% 视为未触发 → 增伤
    b.set_hp(1, 10); b.op('heal', 1, 100); assert b.hp(1) == 80; b.set_hp(1, 10); b.step(N, 13); assert b.hp(1) == 340          # 体力药剂除外
    b.step(N, 6); b.set_hp(1, 10); b.op('heal', 1, 100); assert b.hp(1) == 80
def test_huangyu():
    b = duel(dict(suit=429)); p = plain(); assert p < 300; b.step(N, 1); assert b.hp(1) == H - 300 and b.hp(0) == H - p + min(H // 4, p)
    b = duel(dict(suit=429), dict(stats=(5000, 200, 200, 200, 200, 200))); b.set('hpmax', 5000, 0); b.set_hp(0, 5000); b.set('st', 900, 1, -1, 0); d = lost(b, 0, lambda: b.step(N, 3)); assert b.get('eq', 0, -1, 4) == 1; b.step(6, N)
    assert b.get('eq', 0, -1, 4) == 1; q = lost(b, 1, lambda: b.step(1, N)); assert b.get('eq', 0, -1, 4) == 0; b2 = duel({}, dict(stats=(5000, 200, 200, 200, 200, 200))); q0 = lost(b2, 1, lambda: b2.step(1, N)); assert q == q0 * 140 // 100 + H * 15 // 100
def test_shengtian():
    p = plain(); b = duel(dict(suit=435)); b.step(0, N); assert b.get('eq', 0, -1, 0) == 2; b.step(0, 0); assert b.get('eq', 0, -1, 0) == 3
    b.set_hp(0, 100); d = lost(b, 1, lambda: b.step(1, N)); assert d == p * 112 // 100 + H * 6 // 100 and b.hp(0) == 100 + H * 6 // 100 and b.get('eq', 0, -1, 0) == 5
    b.op('fix', 0, 50); assert b.hp(0) == 100 + H * 6 // 100 - 45; b.step(6, N); assert b.get('eq', 0, -1, 0) == 0
    b.set('dead', 1, 0, 0); b.set('hp', 0, 0, 0); b.step(7, N); assert b.get('eq', 0, -1, 0) == 2
def test_yufeng():
    p = plain(); b = duel(dict(suit=427)); assert lost(b, 0, lambda: b.step(N, 4)) == 0 and '闪避' in b.log; b = duel(dict(suit=427)); assert lost(b, 0, lambda: b.step(N, 1)) == p - p * 20 // 100
    b.set_hp(0, 80); b.step(N, N); assert lost(b, 0, lambda: b.step(N, 4)) == 0; b.set_hp(0, H); b.step(N, N); assert lost(b, 0, lambda: b.step(N, 4)) > 0
    b.op('inflict', 1, ST['失神'], 3); assert lost(b, 1, lambda: b.step(0, N)) == H // 8
def test_fushizhe():
    b = duel(dict(suit=387)); b.step(N, 1); b.step(N, N); assert '麻痹' in b.log and b.status(1, '麻痹') == 0                # 当回合控 1 回合
    b = duel(dict(suit=387), dict(status_res={'麻痹': 100})); b.step(N, 1); assert lost(b, 1, lambda: b.step(N, N)) == H // 6
    b = duel(dict(suit=387)); a, d = b.get('st', 0, -1, 0), b.get('st', 1, -1, 1); assert lost(b, 1, lambda: b.step(1, N)) == int(42 * 80 * a / (d * 85 // 100) / 50 + 2)
def test_shengmang():
    f = dict(suit=476, status_res={'麻痹': 55, '睡眠': 40, '中毒': 40}, res=(0, 0, 0, 0, 0, 5)); b = duel(f); assert [b.get('rs_v', 0, -1, k) for k in range(3)] == [100, 0, 0] and b.get('r_all', 0) == 0
    b.set_hp(0, 100); b.op('inflict', 0, ST['麻痹'], 3); assert b.hp(0) == 100 + H * 30 // 100; b.set_hp(0, 100); b.op('inflict', 0, ST['麻痹'], 3); assert b.hp(0) == 100 + H * 25 // 100
    b.op('inflict', 0, ST['睡眠'], 3); assert b.status(0, '睡眠') == 2
    b = duel(dict(suit=476, status_res={'麻痹': 55, '睡眠': 55})); assert [b.get('rs_v', 0, -1, k) for k in range(2)] == [0, 0]                          # 并列最高 → 全部归 0
def test_simple_suits():
    p = plain(); f = lambda s, me=1, hp=None: (lambda b: (hp and b.set_hp(1, hp), lost(b, 1, lambda: b.step(1, N)))[1])(duel(dict(suit=s)))
    assert f(425) == p + 120 and f(458) == p * 115 // 100 and f(377) == p * 140 // 100 and f(401) == p * 170 // 100 and f(442) == p * 120 // 100 and f(477, hp=200) == min(200, p * 2 * 125 // 100)
    b = duel(dict(suit=428)); assert lost(b, 0, lambda: b.step(N, 1)) == p - p * 15 // 100; b.set_hp(0, 200); assert lost(b, 0, lambda: b.step(N, 1)) == p
    b = duel(dict(suit=437)); b.set_hp(0, 400); b.op('heal', 0, 100); assert b.hp(0) == 515; b.set_hp(0, 100); b.step(13, N); assert b.hp(0) == 100 + 330 * 115 // 100
def test_titles():
    p = plain(); b = duel(dict(title=TITLE0 + 312)); assert lost(b, 1, lambda: b.step(1, N)) == p + 66
    b = duel(dict(title=TITLE0 + 307)); b.step(N, 1); assert b.stages(0) == [0, 0, 0, 0, 1, 0]
    near(rate(lambda i: '致命一击' in (lambda b: b.step(1, N))(duel(dict(title=TITLE0 + 327), det=False, seed=i))), .16)

# —— 宝石 ——
def gem(g, foe={}, **k): return duel(dict(gems=[g, g, g, g]), foe, **k)
def test_gem_power_true_fix():
    b = gem('威力'); a, d = b.get('st', 0, -1, 0), b.get('st', 1, -1, 1); assert lost(b, 1, lambda: b.step(1, N)) == int(42 * 110 * a / d / 50 + 2)
    b.set_status(0, '烧伤', 3); b.set_hp(1, H); assert lost(b, 1, lambda: b.step(1, N)) == int(42 * 70 * a / d / 50 + 2)                                  # 烧伤只减技能原威力
    p = plain(); b = gem('真伤'); assert lost(b, 1, lambda: b.step(1, N)) == p + 50; b = gem('固伤', dict(res=(0, 50, 0, 0, 0, 0))); assert lost(b, 1, lambda: b.step(1, N)) == p + 15
def test_gem_conditional_damage():
    p = plain(); b = gem('强能'); b.set_stages(0, [0, 1, 0, 0, 0, 0]); assert lost(b, 1, lambda: b.step(1, N)) == p * 125 // 100
    b = gem('竭力'); m = b.get('ppmax', 0, -1, 1); b.set('pp', m // 5, 0, -1, 1); k = (m - m // 5) * 5 // m; assert lost(b, 1, lambda: b.step(1, N)) == p * (100 + 8 * k) // 100
    b = duel(dict(gems=[0, '爆伤'], suit=446)); assert lost(b, 1, lambda: b.step(1, N)) == p * 2 * 125 // 100
    b = gem('失力'); b.set_stages(1, [0, -4, 0, 0, 0, 0]); s = duel(); s.set_stages(1, [0, -4, 0, 0, 0, 0]); x = lost(s, 0, lambda: s.step(N, 1)); b.set('st', 900, 0, -1, 4); assert lost(b, 0, lambda: b.step(1, 1)) == x - x * 16 // 100
def test_gem_priority():
    b = gem('疾风'); b.set_hp(0, 149); b.step(1, 1); assert b.get('prio', 0) == 1; b = gem('疾风'); b.set_hp(0, 150); b.step(1, 1); assert b.get('prio', 0) == 0; b = gem('迅雷'); b.set_hp(1, 100); b.step(1, 1); assert b.get('prio', 0) == 1
def test_gem_status_and_dot():
    def one(i): b = gem('烧伤', det=False, seed=i); b.step(0, N); y = '烧伤' in b.log and '真实伤害' in b.log; assert y == (b.hp(1) == H - H // 8); return y
    near(rate(one), .30); near(rate(lambda i: '进入冰封' in gem('冰封', det=False, seed=i).step(0, N)), .20); near(rate(lambda i: '进入疲惫 2' in gem('疲惫', det=False, seed=i).step(0, N)), .20)
def test_gem_pp():
    b = gem('活力保留'); b.step(N, N); b.op('pp_zero', 0, 1); assert b.pp(0)[1] == 2; b.step(N, N); b.op('pp_zero', 0, 1); assert b.pp(0)[1] == 0
    near(rate(lambda i: (lambda b: (b.step(1, N), b.pp(0)[1] == b.get('ppmax', 0, -1, 1))[1])(gem('活力维持', det=False, seed=i))), .25)
def test_gem_shield_echo():
    b = gem('护盾回溯'); b.op('shield', 0, 200); b.op('clear_shield', 0); b.step(0, N); assert b.get('shield', 0) == 50; b = gem('护罩回溯'); b.op('cover', 0, 900); b.op('fix', 0, 900); b.step(0, N); assert b.get('cover', 0) == 120
def test_gem_control_boost():                                      # 秘咒：下次概率高于 50% 的附加 +25%，并忽略不高于 25% 的抗性
    b = duel(dict(gems=[0, '秘咒']), dict(status_res={'麻痹': 25}), sk=[(936, 80, 0, 1)]); b.step(1, N); assert b.status(1, '麻痹') > 0 and not b.fx(0, 5301)
def test_gem_drain_on_zero():
    b = gem('追命'); b.op('count_fx', 1, 570, 1); b.set_hp(0, 100); b.step(1, N); assert b.hp(1) in (H, H - H * 20 // 100)
def test_gem_not_applied_when_sealed():
    b = gem('真伤'); b.op('count_fx', 0, 4012, 1); assert lost(b, 1, lambda: b.step(1, N)) == 0

# —— 特质 ——
def test_tezhi():
    p = plain(); hi = lambda b: lost(b, 1, lambda: b.step(1, N))
    near(rate(lambda i: '特质·重伤' in duel(dict(tz='重伤'), det=False, seed=i).step(1, N), 4000), .03, 4000); near(rate(lambda i: '特质·抵挡' in duel({}, dict(tz='抵挡'), det=False, seed=i).step(1, N), 4000), .03, 4000); near(rate(lambda i: '特质·偷袭' in duel(dict(tz='偷袭'), det=False, seed=i).step(1, 1), 4000), .03, 4000)

# —— 面板与默认配置 ——
def test_panel_matches_published_values():
    ev, m = {'攻击': 254, '体力': 252, '防御': 4}, [(135, 0, 0, 0, 0, 0)] * 3
    assert panel(4921, '勇敢', ev, m, '晨曦', '神话', '漫游者-AH')[0] == 1249 and panel(4921, '勇敢', ev, m, '圣芒', '神话', '漫游者-AH')[0] == 1289                    # cv53727096
    assert panel(0, '保守', {'特攻': 254, '体力': 252, '速度': 4}, ['圣战之鸿α', '圣战之鸿α', '幻灵·净水'], '晨曦', '神话', '漫游者-AH', race_=(172, 70, 112, 143, 112, 136))[0] == 1121     # 帝录天锋，cv51065745
def test_loadouts_are_valid():
    for p in PETS: v = loadout(p); assert v[21] == 447 and v[22] == TITLES['神话'] and (v[6:12] > 80).all(), p
    s, n = random_teams(64, seed=1); g, n = geared_teams(s, n, seed=1); assert (g[..., 0] == s[..., 0]).all() and (g[:, 1:, 21] == g[:, :1, 21]).all() and len(set(g[:, 0, 21].tolist())) > 2
    e = BatchEnv(32, 1, teams=(g, n)); e.reset(1); r = np.random.default_rng(1)
    for _ in range(100): e.step(e.random_actions(r))
    assert e.illegal == 0 and e.check() == (0, 0)
# —— 培养：天赋、刻印规则、三档配置、手动配置 ——
def test_talent_is_adjustable():                                   # 天赋默认全 31；体力 1 点天赋 = 1 点体力，其余乘性格
    ev = {'攻击': 254, '体力': 252, '速度': 4}; f = lambda **k: np.array(panel(4930, '固执', ev, (), **k)); d = f(); assert (f(iv=31) == d).all() and (f(iv={}) == d).all()
    x = f(iv={'速度': 0, '体力': 21}); assert d[0] - x[0] == 10 and 30 <= d[5] - x[5] <= 32 and (x[1:5] == d[1:5]).all()
    a = f(iv={'攻击': 1}); assert 32 <= d[1] - a[1] <= 34 and (f(iv=[31, 1, 31, 31, 31, 31]) == a).all()                       # 固执：攻击 ×1.1
    for bad in (32, -1, {'攻': 31}, [31] * 5):
        try: f(iv=bad)
        except (AssertionError, KeyError): continue
        assert 0, bad
    assert (loadout(4930, {'iv': {'速度': 0}})[6:12] <= loadout(4930)[6:12]).all() and loadout(4930, {'iv': {'速度': 0}})[11] < loadout(4930)[11]
def test_mark_rules():                                             # 3 个槽，同系列最多 2 个，专属最多 1 个且要对得上精灵
    own = next(n for n, m in MARKS.items() if 4930 in m['pets']); a = '圣战之渊α'
    assert not check_marks([a, a, own], 4930) and not check_marks([a, a, 'V8-05']) and not check_marks([])
    assert check_marks([a] * 3) and check_marks([a, a, '圣战之鸿α']) and check_marks([own, own], 4930) and check_marks([own], 5000) and check_marks([a, a, 'V8-05', 'V8-06']) and check_marks(['没有这个'])
def test_tiers_and_styles():
    tot = lambda ms: sum(sum(MARKS[m]['stat']) for m in ms)
    for p in (5000, 4930, 4995, 4661, 4921, 3311):
        t = [default_build(p, tier=k) for k in TIERS]; assert all(not check_marks(b['marks'], p) for b in t); assert tot(t[0]['marks']) <= tot(t[2]['marks']) and tot(t[1]['marks']) <= tot(t[2]['marks']), p
        for s in STYLES: b = default_build(p, style=s, tier='顶配'); assert not check_marks(b['marks'], p) and sum(dict(b['ev']).values()) <= 510
    v = lambda s, t='顶配': loadout(4930, tier=t, style=s)[6:12]; assert v('攻速')[5] > v('攻体')[5] + 60 and v('攻体')[0] > v('攻速')[0] + 60 and v('双防')[2] > v('攻体')[2] and v('爆攻')[1] >= v('攻体')[1]
    assert sum(MARKS[m]['stat'][5] for m in best_marks(5000, '速', '顶配', False)) == 135 and sum(MARKS[m]['stat'][0] for m in best_marks(5000, '体', '顶配', False)) == 405     # 资料里的“顶配 135 速”“405 体”
def test_default_builds_are_legal():
    for p in PETS: assert not check_marks(default_build(p)['marks'], p), p
    for pet, style in [(4933, '攻速'), (4995, '双防')]:
        assert default_build(pet, style=style)['style'] == style
def test_user_builds_override(tmp='build/_my_builds_test.json'):
    import json, pathlib
    from seer_env import gear as G
    old, G.USER_BUILDS = G.USER_BUILDS, pathlib.Path(tmp); G.USER_BUILDS.write_text(json.dumps({'_说明': 'x', '帝皇铠甲': {'nature': '慎重', 'iv': {'速度': 0}}, '5000': {'trait': '瞬杀'}})); user_builds.cache_clear()
    try:
        b = default_build(4930); assert b['nature'] == '慎重' and b['iv'] == {'速度': 0} and b['source'] == 'my_builds.json' and default_build(4930, tier='顶配', style='攻速')['nature'] == '慎重' and default_build(5000)['trait'] == '瞬杀'
        assert default_build(4930, user=False)['nature'] == '固执'; r = np.random.default_rng(0); assert all(random_build(4930, r)['nature'] == '慎重' for _ in range(20))
        for bad in ({'帝皇铠甲': {'性格': 1}}, {'不存在': {}}):
            G.USER_BUILDS.write_text(json.dumps(bad)); user_builds.cache_clear()
            try: user_builds()
            except AssertionError: continue
            assert 0, bad
    finally: G.USER_BUILDS.unlink(); G.USER_BUILDS = old; user_builds.cache_clear()
def test_stats_rewritten_after_marks():                            # 魂印在开战时拿“刻印之后”的面板再算（官方描述）
    for tier in TIERS:
        k = dict(tier=tier); p = loadout(4661, **k)[6:12]; assert battle_panel(4661, **k) == [int(p.sum()) // 2] * 6                                                 # 无为觉者：全部变为总和的一半
        p = loadout(4921, **k)[6:12]; d = int(p[0]) * 20 // 100; assert battle_panel(4921, **k) == [int(p[0]) - d] + [int(x) + d for x in p[1:]]                     # 天堂极龙兽：20% 体力上限换成其他能力值
        p = loadout(4995, **k)[6:12]; got = battle_panel(4995, **k); d = int(p[2] + p[4]) * 15 // 100; assert got[5] == p[5] and all(abs(a - int(x) - d) <= 1 for a, x in zip(got[:5], p[:5]))      # 玄武：双防 15% 加到速度以外
    a, b = ({'marks': m} for m in (['帝皇·无极', '帝皇·无极', '赤洲龙子·螭吻'], ['圣战之渊α', '圣战之渊α', 'V8-05'])); assert battle_panel(4661, build=a)[0] - battle_panel(4661, build=b)[0] >= (930 - 725) // 2      # 刻印总和每多 2 点，六项各多 1 点（套装百分比只会更多）
    assert battle_panel(4930) == loadout(4930)[6:12].tolist()                                                                                                       # 普通精灵不变
def test_geared_teams_keep_moves_and_mix_tiers():
    s, n = random_teams(256, seed=3, extras=1.); g, _ = geared_teams(s, n, seed=3, tiers=(1, 1, 1), vary=.5); assert (g[..., 1:6][s[..., 1:6].any(-1)] == s[..., 1:6][s[..., 1:6].any(-1)]).all()          # 换上的备选技能保留
    one = g[g[..., 0] == 5000][:, 6:12]; assert len(np.unique(one, axis=0)) > 10; a, b = geared_teams(s, n, seed=3), geared_teams(s, n, seed=3); assert (a[0] == b[0]).all()
    e = BatchEnv(32, 1, teams=(g, n)); e.reset(1); r = np.random.default_rng(1); [e.step(e.random_actions(r)) for _ in range(150)]; assert e.illegal == 0 and e.check() == (0, 0)
def test_own_build_is_observed_foe_is_not():
    sp = loadout(4930, {'status_res': {'睡眠': 55, '害怕': 18}, 'tz': '抵挡', 'trait_lv': 4}, res=(35, 30, 20, 10, 5, 0)); e = BatchEnv(1); e.begin(0, [sp], [sp]); from seer_env.data import ST
    for info, stats, see in (('seen', False, 0), ('seen', True, 0), ('full', False, 1)):
        e = BatchEnv(1, info=info, foe_stats=stats); t = (np.concatenate([sp[None], np.zeros((5, len(sp)), np.int32)]), 1); e.begin(0, t, t); p, i = e.obs['pet'][0, 0], e.obs['pet_id'][0, 0]
        for q in (0, 1):
            if q == 0 or see:
                assert np.allclose(p[q, 0, 56:69], [.35, .3, .2, .1, .05, 0, .8, .55, .18, 0, 0, 0, 0]) and i[q, 0, 4:].tolist() == [6, ST['睡眠'] + 1, ST['害怕'] + 1, 0, 0, 0, 0, 0]
            else: assert not p[1, 0, 56:].any() and (i[1, 0, 3:] == -1).all()
            assert np.allclose(p[q, 0, 18:23], sp[7:12] / 500) if q == 0 or see or stats else not p[1, 0, 18:23].any()
        assert abs(p[1, 0, 7] - sp[6] / 1000) < .03
def test_luanwu_is_blank():                                        # 乱舞：多人模式残余，按白板
    assert TRAITS['乱舞'] == 0 and lost(b := duel(dict(trait='乱舞', trait_lv=5)), 1, lambda: b.step(1, N)) == plain()

# —— 接口 ——
def test_gear_obs_and_fuzz():
    s, n = random_teams(256, pets=[i for i in PETS][1:], weighted=False, seed=5, traits=PVP_TRAITS); r = np.random.default_rng(0); su = np.array([0] + [i for i in range(1, 512) if lib_equip(i)])
    s[..., 21] = r.choice(su, (len(s), 1)); s[..., 22] = r.choice([0, 664, 756, 816, 819, 823, 824, 839, 512 + 303], (len(s), 1)); g = [0] + list(GEMS.values()); s[..., 23:27] = r.choice(g, s.shape[:2] + (4,)); s[..., 28:31] = np.array([0, 6, 8]) | r.integers(0, 60, s.shape[:2] + (3,)) << 8; s[..., 34] = r.choice([0] + list(TZ.values()), s.shape[:2])
    e = BatchEnv(64, 2, teams=(s, n), retreat=True); o = e.reset(3); assert (o['suit_id'][:, 0, 0] == o['suit_id'][:, 1, 1]).all() and (o['gem_id'][:, :, 0] >= 0).all() and (o['gem_id'][:, :, 1] == -1).all(); fin = 0
    for _ in range(400): o, _, d, i = e.step(e.random_actions(r)); fin += int(d.sum()); assert e.illegal == 0 and e.check() == (0, 0), e.check(); assert np.isfinite(o['g']).all()
    assert fin > 50
