"""普通药剂（1.3.0）：两个新动作，以及“普通药剂不吃亏时不给选巅峰药剂”。"""
from seer_env import *
N, XIU, LEI, LONG, HP, PP = 11, 12, 13, 14, 16, 17


def test_plain_potions_work():
    b = Battle([3432], [0], pots=1); m = b.get('hpmax', 0); b.set_hp(0, 100); b.step(HP, N); assert b.hp(0) == 350 and b.get('item', 0, -1, 4) == 98 and b.items(0) == [5, 5, 5]
    b.set_hp(0, m); [b.set('pp', 0, 0, -1, k) for k in range(5)]; b.step(PP, N); assert min(b.pp(0)) == min(b.get('ppmax', 0, -1, k) for k in range(5)) or min(b.pp(0)) == 20
    assert b.get('pot_seen', 0) == 250 and b.get('pot_n', 0) == 1


def test_top_potion_only_when_it_gives_more():
    b = Battle([3432], [0], pots=1); m = b.get('hpmax', 0); L = lambda: {a for a in b.legal(0) if a >= 12 and a != 15}
    b.step(N, N); assert L() == {HP, PP}                                                                         # 满体力、没异常、没能力下降：三种都是浪费
    b.set_hp(0, m - 200); b.step(N, N); b.set_hp(0, m - 200); b.set('pp', 0, 0, -1, 0); b.step(N, N); assert LONG not in L()        # 只缺 PP：普通活力药剂回得更多
    b.set_hp(0, 60); b.step(N, N); assert LEI in L() and XIU not in L()                                          # 缺得多：雷诺比普通的多回 80；修没有异常可解
    b.set_hp(0, m); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, N); assert LONG in L()                      # 有能力下降
    b.set_stages(0, [0] * 6); b.set_status(0, '中毒', 3); b.step(N, N); assert XIU in L()                       # 有异常


def test_top_potion_when_no_plain_left():
    b = Battle([3432], [0], pots=1); b.set('item', 0, 0, -1, 4); b.set('item', 0, 0, -1, 5); b.set_hp(0, 100); b.set('pp', 0, 0, -1, 0); b.step(N, N)
    assert {XIU, LEI, LONG} <= set(b.legal(0)) and not {HP, PP} & set(b.legal(0))


def test_replay_may_still_waste():
    b = Battle([3432], [0], pots=1); b.step(N, N); assert LONG not in b.legal(0); b.step(LONG, N); assert b.items(0) == [5, 5, 4]


def test_off_by_default():                                             # 没说有普通药剂时和以前一样：只有三种巅峰药剂，随时能喝
    b = Battle([3432], [0]); b.step(N, N); assert {XIU, LEI, LONG} <= set(b.legal(0)) and not {HP, PP} & set(b.legal(0))


def test_random_stock_is_mostly_250():
    e = BatchEnv(2000, 2, items=5, pots=2); e.reset(3); g = e.obs['g'][:, :, 56:60]; hp = (g[..., 1] * 300).round().astype(int); has = g[..., 0] > 0
    assert 0.85 < has.mean() < 0.95 and (hp[has] == 250).mean() > 0.85 and (hp[has] == 300).mean() < 0.05 and set(hp[has].tolist()) <= {150, 200, 250, 300}
