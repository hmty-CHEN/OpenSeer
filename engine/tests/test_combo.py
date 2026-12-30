"""1.3.18：连击按变威力结算。依据见各条注释里的专栏和作者回答编号。"""
import numpy as np
from seer_env import *
from seer_env import custom_skill, skill_table
from seer_env import gear as G

A, D, HP = (3000, 300, 200, 300, 200, 300), (30000, 300, 200, 300, 200, 100), 30000
# (效果号, 参数…)、确定模式下的次数（取上限）
COMBO = [((31, 3, 5), 5), ((1141, 2, 4, 0, 0, 0, 0, 0), 4), ((1172, 1, 3, 6, 0, 0, 0, 0, 0, 0, 0), 6), ((1454, 2, 5, 0, 10), 5), ((1500, 3, 5, 8), 5),
         ((1546, 2, 6, 1), 6), ((1577, 1, 2, 4, 1, 9), 4), ((1666, 2, 5, 9), 5), ((1685, 2, 5, 9), 5), ((1795, 5, 1), 5), ((1108, 1, 1), 1), ((1930, 1, 1, 5), 1), ((2268, 90, 50, 10), 90)]


def fight(effects=(), prep=None, foe='瞬杀', power=20, **me):
    """叶绿是草系技能的单属性增伤特性，技能用草系。返回打完的局面。"""
    k = custom_skill(1, '物理', power, effects=effects, type=1)
    b = Battle([spec(skills=[k], stats=A, **{'trait': '瞬杀', 'trait_lv': 0, **me})], [spec(skills=[custom_skill(0)], stats=D, trait=foe, trait_lv=5 if foe != '瞬杀' else 0)])
    if prep: prep(b)
    b.step(0, 0)
    return b


def dmg(*a, **k):
    return fight(*a, **k).get('atk_dealt', 0)


def test_combo_ignores_power_gem_and_element_trait():
    """opus791433890174599175“n 次连击”属变威力；rpid 320776216897（2026-11-20）“31 变威力了”；cv43015197 0 连击照样算；rpid 291462598369（2026-02-27）不吃单属性增伤。"""
    one = dmg(); leaf = dict(trait='叶绿', trait_lv=5)
    assert one > 0 and dmg(gems=('威力',)) > one and dmg(**leaf) > one
    for eff, n in COMBO:
        assert dmg([eff]) == n * one, (eff, dmg([eff]), one)
        assert dmg([eff], gems=('威力',)) == n * one and dmg([eff], **leaf) == n * one, eff


def test_combo_not_halved_by_burn():
    """rpid 307271687873（2026-07-23）：烧伤影响的是技能面板威力，变威力会重算。"""
    burn = lambda b: b.set_status(0, '烧伤', 3)
    assert dmg(prep=burn) < dmg()
    for eff, _ in COMBO: assert dmg([eff], prep=burn) == dmg([eff]), eff


def test_combo_hard_and_strong_traits():
    """rpid 311952597313（2026-08-27）：连击“坚硬不吃，强袭吃”。"""
    c = [(31, 3, 3)]
    assert dmg(foe='坚硬') < dmg() and dmg(c, foe='坚硬') == dmg(c) and dmg(c, trait='强袭', trait_lv=5) > dmg(c)


def test_combo_settles_in_order():
    """途中的强化不影响这一次（rpid 291520523921，2026-02-27）；写在前面的效果先结算：先给自己加攻击，1108 就按加过以后的数。"""
    one = dmg(); b = fight([(1172, 1, 3, 3, 100, 1, 0, 0, 0, 0, 0)])
    assert b.get('atk_dealt', 0) == 3 * one and b.stages(0)[0] == 3
    assert dmg([(1108, 1, 1), (4, 3, 100, 1)]) == one and dmg([(4, 3, 100, 1), (1108, 1, 1)]) == 2 * one          # 效果 4：100% 特防 +1，不改这一下的攻防


def test_no_combo_when_hit_effects_fail():
    """命中效果失效时不连击，只打一下；没有变威力，威力宝石照常。"""
    off = lambda b: b.op('count_fx', 1, 4237, 1)
    assert dmg([(31, 3, 3)], prep=off) == dmg() and dmg([(31, 3, 3)], prep=off, gems=('威力',)) == dmg(gems=('威力',))


def test_gems_not_wasted_on_combo():
    r, ids = np.random.default_rng(1), {int(x) for x in skill_table()[:, 0]}
    for k in (33889, 37809, 37381, 38075): assert k in ids and G.is_varied(k)                                     # 涤罪、凝寒止喧、星光·浪打千击、龙寤揭天
    assert all(G.random_gems(3986, [33889], r)[33889] != '威力' for _ in range(200)) and 33889 not in G.default_gems(3986, [33889], True)
