"""整场流程：仓库选 12 只 → 套装 → 禁用 → 首发 → 出阵 → 对战。规则依据 docs/赛制与养成/01（竞技：带 6～12、不可重复、限制池最多 2、准限制池最多 3、禁止池不可带；各禁 3；先选首发再选至多 5）。"""
import numpy as np
from seer_env import *
from seer_env.data import PETS
BOX = Box(variants=2, tiers=(1, 1, 1), awakened=True)


def fails(f, *a, **k):
    try: f(*a, **k)
    except AssertionError as e: return str(e) or '断言'
    assert 0, '应当报错'


def run(m, steps, r, act=None, each=None):
    o = m.reset(1); games = 0
    for _ in range(steps):
        a = (act or m.random_actions)(r); o, rew, d, info = m.step(a); games += int(d.sum())
        if each: each(m, o, rew, d, info)
    return games


def test_box():
    assert BOX.K > len(implemented()) and BOX.max_squad == 12 and 4186 not in BOX.ids[np.isin(BOX.ids, [0])]
    b = Box(['帝皇铠甲', 5000, 4995, 4921, 4661, 4712, (4930, {'marks': ['圣战之渊α'] * 2 + ['V8-05'], 'iv': {'速度': 0}})]); assert b.K == 7 and b.max_squad == 6 and b.specs(6)[11] < b.specs(0)[11] and b.builds[6]['iv'] == {'速度': 0}
    assert '不够 6 只' in fails(MatchEnv, 1, Box(['帝皇铠甲', 5000, 3311, 4995, 4921, 4661]), threads=1)     # 前三只都在限制池，只能带 2 只
    assert '没有收录' in fails(Box, ['不存在的精灵'])
    x = BOX.specs(np.arange(4), np.array([0, 1, 2, 3])); assert x.shape == (4, SPEC_N) and (x[:, 0] == BOX.pet[:4]).all() and len(set(x[:, 21].tolist())) == 4


def test_every_squad_and_lineup_is_legal():
    def each(m, o, rew, d, info):
        i = np.flatnonzero(m.stage == BAN)
        for k in i[:4]:
            for s in (0, 1): q = m.squad[k, s]; assert not BOX.check(q) and not check_team(BOX.pet[q[q >= 0]].tolist()), q
        i = np.flatnonzero(m.stage == BATTLE)[:4]; assert (m.banned[i].sum(-1) == 3).all() and not (m.banned[i] & (m.order[i] < 99)).any() and (m.npick[i] <= 6).all() and (m.npick[i] >= 1).all() and (o['foe_pet'][m.stage < BAN] == -1).all()
        assert not rew[m.stage < BATTLE][~d[m.stage < BATTLE]].any()
    for pop in (True, False):
        m = MatchEnv(96, BOX, threads=2); n = run(m, 260, np.random.default_rng(0), lambda r: m.random_actions(r, pop), each); assert n > 100 and m.illegal == 0 and m.env.illegal == 0 and m.env.check() == (0, 0)


def test_illegal_choices_are_blocked():
    m = MatchEnv(1, BOX, threads=1); o = m.reset(0); S = m.STOP; lim = [int(np.flatnonzero(BOX.pet == p)[0]) for p in BOX.ids if BOX.pool[np.flatnonzero(BOX.pet == p)[0]] == 0]; ban = np.flatnonzero(BOX.cap[BOX.pool] == 0)
    assert not o['mask'][0, 0, S] and (not len(ban) or not o['mask'][0, 0, ban].any())                                         # 不满 6 只不能结束；禁止池不可选
    twin = np.flatnonzero(BOX.pet == BOX.pet[lim[0]]); m.step([[lim[0], lim[0]]]); assert not m.mask[0, 0, twin].any()               # 同一只的其他培养也不能再带
    m.step([[lim[1], lim[1]]]); assert not m.mask[0, 0, :BOX.K][BOX.pool == 0].any() and m.mask[0, 0, :BOX.K][BOX.pool == 3].any() and m.illegal == 0      # 限制池满 2
    m.step([[lim[2], lim[2]]]); assert m.illegal == 2 and not BOX.check(m.squad[0, 0], min_size=1)                              # 硬选第 3 只：计为非法，换成合法的


def test_ban_lead_pick_flow():
    sq = lambda ps: np.array([[int(np.flatnonzero(BOX.pet == p)[0]) for p in ps] + [-1] * (12 - len(ps))]); a, b = [5000, 4930, 4995, 4921, 4661, 4712], [4861, 4872, 4866, 4911, 4933, 4942, 4946]
    m = MatchEnv(1, BOX, squads=(sq(a), [0]), squads2=(sq(b), [3]), threads=1); o = m.reset(3); S = m.STOP; assert m.stage[0] == BAN and o['foe_pet'][0, 0, :7].tolist() == b and o['foe_pet'][0, 1, :7].tolist() == a + [-1]
    assert o['mask'][0, 0, :12].sum() == 7 and o['mask'][0, 1, :12].sum() == 6                                                  # 禁的是对手的
    for x in ((0, 1), (1, 2), (2, 3)): o = m.step([x])[0]
    assert m.stage[0] == LEAD and o['banned'][0, 0, 0, :6].tolist() == [False, True, True, True, False, False] and (o['banned'][0, 0] == o['banned'][0, 1, ::-1]).all()
    o = m.step([(4, 6)])[0]; assert m.stage[0] == PICK and o['mask'][0, 0].nonzero()[0].tolist() == [0, 5, S]
    m.step([(0, 3)]); o = m.step([(S, 4)])[0]; assert m.stage[0] == PICK and o['mask'][0, 0].nonzero()[0].tolist() == [S]            # 一方停了，等另一方选完
    o = m.step([(S, 5)])[0]; assert m.stage[0] == BATTLE; sp, n = m.lineups(np.array([0])); assert n.tolist() == [[2, 4]] and sp[0, 0, :2, 0].tolist() == [4661, 5000] and sp[0, 1, :4, 0].tolist() == [4946, 4911, 4933, 4942]
    p = o['battle']['pet_id'][0, 0]; ix = {int(lib_index(k)): k for k in (4661, 5000)}; assert [ix[v] for v in p[0, :2, 0].tolist()] == [4661, 5000] and o['battle']['suit_id'][0, 0, 0, 0] == sp[0, 0, 0, 21] != sp[0, 1, 0, 21]


def lib_index(p):
    from seer_env._lib import lib
    return lib.seer_pet_index(p)


def test_reproducible_and_wild():
    def trace(**k):
        m = MatchEnv(64, BOX, threads=2, **k); r = np.random.default_rng(5); o = m.reset(9); h = []
        for _ in range(120): o, rew, d, info = m.step(m.random_actions(r)); h.append((m.stage.copy(), rew.copy(), info[d].copy()))
        return h, m
    (a, _), (b, _) = trace(), trace(); assert all((x[0] == y[0]).all() and (x[1] == y[1]).all() and (x[2] == y[2]).all() for x, y in zip(a, b))
    w = Box(['帝皇铠甲', 5000, 4995, 4921, 4661, 3311]); m = MatchEnv(64, w, mode='狂野', threads=2); r = np.random.default_rng(5); m.reset(0); dup = 0
    for _ in range(40): m.step(m.random_actions(r)); i = m.stage >= BAN; dup += sum(len(set(q[q >= 0].tolist())) < (q >= 0).sum() for q in m.squad[i][:, 0])
    assert dup and m.illegal == 0                                                                                              # 狂野可重复


def test_two_boxes_and_rewards():
    weak, strong = Box([(p, {'marks': [], 'ev': {}, 'iv': 0}) for p in BOX.ids[:30]]), Box([(int(p), {}) for p in BOX.ids[:30]], tiers=(0, 0, 1)); m = MatchEnv(256, strong, weak, threads=4, w_win=1.0); tot = [0, 0]; r = np.random.default_rng(0); m.reset(0)
    for _ in range(330):
        _, rew, d, info = m.step(m.random_actions(r)); tot[0] += int((info[d, 0] == 0).sum()); tot[1] += int((info[d, 0] == 1).sum()); assert (rew[d, 0] == np.select([info[d, 0] == 0, info[d, 0] == 1], [1, -1], 0)).all()
    assert tot[0] > 1.5 * tot[1] > 0, tot                                                                                      # 培养差距应当反映到胜率


def test_win_matrix_and_solve():
    s, n = random_teams(3, seed=2); g, n = geared_teams(s, n, seed=2); w = win_matrix((g, n), (g, n), random_bot, games=256, threads=4); assert w.shape == (3, 3) and (abs(w + w.T - 1) < .14).all() and (abs(w.diagonal() - .5) < .1).all()
    p, q, v = solve([[.5, 1, 0], [0, .5, 1], [1, 0, .5]]); assert np.allclose(p, 1 / 3, atol=.02) and np.allclose(q, 1 / 3, atol=.02) and abs(v - .5) < .01                 # 石头剪刀布
    p, q, v = solve([[.6, .7], [.4, .9]]); assert p[0] > .97 and q[0] > .97 and abs(v - .6) < .01                              # 有鞍点


def test_turn_cap_settlement():
    """官方 helpTips#143 写最高 50 回合，实战四局都在第 49 回合打完后结算（2026-12-28 录像，原因码 9）。到上限自动结束，存活多的胜，相同为平局（不看体力）。当前回合、剩余回合都在观测里。"""
    slow = spec(0, skills=[custom_skill(0, '属性', 0)] * 5, stats=(9000, 100, 200, 100, 200, 100)); one = np.zeros((6, SPEC_N), np.int32); one[:] = slow
    for na, nb, win in ((3, 3, 2), (3, 2, 0), (2, 5, 1)):
        for host in (0, 1):
            e = BatchEnv(1, 1, auto_reset=False, w_win=1.0); e.begin(0, (one, na), (one, nb), host=host, seed=4)
            for t in range(1, 50):
                g = e.obs['g'][0]; assert not e.done[0] and np.allclose(g[:, 0], t / 50) and np.allclose(g[:, 55], (49 - t) / 50), t
                e.step([[0, 0]])
            assert e.done[0] and e.info[0, 0] == win and e.info[0, 1] == 49 and e.rew[0].tolist() == {2: [0, 0], 0: [1, -1], 1: [-1, 1]}[win]
    b = Battle([slow, slow], [spec(0, stats=(9000, 300, 200, 300, 200, 300), skills=[custom_skill(0, '物理', 300)] * 5)]); b.set('turn', 49); b.set_hp(0, 1); b.set_hp(0, 1, 1); b.step(0, 0); assert b.get('winner') == 2      # 最后一回合刚好被击败一只：结算后 1 对 1，平局，且不再要求换人
    m = MatchEnv(64, Box(), threads=2); r = np.random.default_rng(1); m.reset(2); top = 0
    for _ in range(200): _, _, d, info = m.step(m.random_actions(r)); top = max(top, int(info[d, 1].max(initial=0))); assert (info[d, 1] <= 49).all()
    assert m.env.illegal == 0
