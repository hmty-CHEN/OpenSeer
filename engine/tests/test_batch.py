"""批量环境、BP、组队规则、确定性与随机对局压力测试。"""
import numpy as np
from seer_env import *
ALL = [i for i in PETS]                                    # 未实现的效果会被跳过，但不得崩溃

def rollout(env, steps, seed=0):
    r = np.random.default_rng(seed); env.reset(seed); h = 0; fin = 0
    for _ in range(steps):
        o, rew, done, info = env.step(env.random_actions(r)); assert env.illegal == 0; c = env.check(); assert c[0] == 0, c
        assert (o['mask'].sum(-1) > 0).all(); fin += int(done.sum()); d = done.astype(bool); assert (info[d, 0] >= 0).all() and (rew[:, 0] == -rew[:, 1]).all()
        for k in ('pet', 'g', 'fx', 'sk'): assert np.isfinite(o[k]).all()
        p = o['pet'][..., 5]; assert p.min() >= 0 and p.max() <= 1; h = hash((h, rew.tobytes(), o['mask'].tobytes(), o['pet'].tobytes()))
    return h, fin
def test_fuzz_and_determinism():
    t = random_teams(256, pets=ALL[1:], weighted=False, seed=1); a = rollout(BatchEnv(64, 1, teams=t), 400, 7); b = rollout(BatchEnv(64, 8, teams=t), 400, 7); assert a == b and a[1] > 100   # 与线程数无关
def test_awakened_fuzz():
    s, n = random_teams(128, pets=[3432, 4186, 3516, 3711, 5000, 4766, 3788], mode='狂野', weighted=False, seed=3); s[..., 20] = 1; rollout(BatchEnv(64, 4, teams=(s, n)), 300, 2)
def test_wild_fuzz():
    ids = random_lists(200, mode='狂野', pets=ALL[1:30], seed=2); assert any(len(set(x)) < 6 for x in ids.tolist()); rollout(BatchEnv(64, 4, mode='狂野', teams=random_teams(200, '狂野', ALL[1:30], seed=2)), 300)
def test_side_symmetry():
    e = BatchEnv(4096, 8, teams=random_teams(512, pets=ALL[1:], weighted=False, seed=3), obs=False); r = np.random.default_rng(0); e.reset(5); w = [0, 0, 0]
    for _ in range(150):
        _, _, d, i = e.step(e.random_actions(r)); w = [w[k] + int((i[d > 0, 0] == k).sum()) for k in range(3)]
    n = w[0] + w[1]; assert abs(w[0] - w[1]) < 4 * n ** .5, w
def test_hidden_info():
    e = BatchEnv(1, 1, teams=random_teams(4, pets=ALL[1:9], seed=0)); o = e.reset(0); assert (o['pet_id'][0, 0, 1, 1:, 0] == -1).all() and o['pet_id'][0, 0, 1, 0, 0] > 0 and (o['sk_id'][0, 0, 1] == -1).all() and (o['sk_id'][0, 0, 0] >= 0).all()
    e = BatchEnv(1, 1, info='full', teams=random_teams(4, pets=ALL[1:9], seed=0)); o = e.reset(0); assert (o['pet_id'][0, 0, 1, :, 0] > 0).all() and (o['pet_id'][0, 0, 1] == o['pet_id'][0, 1, 0]).all()
def test_save_load_branch():
    e = BatchEnv(8, 1, teams=random_teams(16, pets=ALL[1:], seed=4)); r = np.random.default_rng(1); e.reset(3)
    for _ in range(5): e.step(e.random_actions(r))
    s = e.save(0)
    for i in range(1, 8): e.load(i, s)
    assert (e.obs['pet'] == e.obs['pet'][:1]).all(); a = np.repeat(e.random_actions(r)[:1], 8, 0); e.step(a); assert (e.obs['pet'] == e.obs['pet'][:1]).all()
def test_rules():
    lim = [p for p in POOLS[1][1] if p in PETS][:3]; assert check_team(lim) and not check_team(lim[:2]) and check_team([4186]) and not check_team([4186, 4186], '狂野') and check_team([3056, 3056]) and not check_team([0, 0, 0])
    for x in random_lists(300, 12, pets=ALL[1:], seed=1).tolist(): assert not check_team(x)
def test_draft_to_battle():
    N = 32; ids = random_lists(N * 2, 12, pets=ALL[1:], seed=2).reshape(N, 2, 12); s = np.zeros((N, 2, 12, SPEC_N), np.int32); s[..., 0] = ids; d = DraftBatch(s); r = np.random.default_rng(0)
    while not d.over: m = d.mask(); d.step((r.random(m.shape) * m).argmax(-1))
    sp, n = d.result(); assert d.banned.sum() == N * 6 and n.min() >= 1 and n.max() <= 6
    for i in range(N):
        for k in (0, 1): got = sp[i, k, :n[i, k], 0].tolist(); assert set(got) <= set(ids[i, k].tolist()) and not set(got) & set(ids[i, k][d.banned[i, k]].tolist())
    e = BatchEnv(N, 1); e.begin_all(sp, n, np.zeros(N, int)); assert (e.obs['g'][:, 0, 7] == (n[:, 0] / 6).astype(np.float32)).all(); e.step(e.random_actions(r)); assert e.illegal == 0
def test_shaping_sums_to_potential():
    e = BatchEnv(16, 1, teams=random_teams(16, pets=ALL[1:], seed=4), w_hp=1, w_ko=1, w_win=0, auto_reset=False); r = np.random.default_rng(1); e.reset(3); t = np.zeros(16)
    for _ in range(120): t += e.step(e.random_actions(r))[1][:, 0] * 1
    assert np.isfinite(t).all() and (np.abs(t) <= 2.001).all()
def test_half_matches_full():
    t = random_teams(64, pets=ALL[1:], seed=9); a, b = BatchEnv(40, 1, teams=t), BatchEnv(40, 3, teams=t, half=True); r = np.random.default_rng(1); a.reset(3); b.reset(3)
    for _ in range(60):
        x = a.random_actions(r); a.step(x); b.step(x)
        for k in a.obs: assert np.allclose(a.obs[k], b.obs[k].astype(a.obs[k].dtype), atol=2e-3, rtol=2e-3), k
def test_greedy_beats_random():
    t = random_teams(256, pets=ALL[1:25], seed=5); w, turns, draw = play(Greedy(64, 2, 0, 4), random_bot, 64, t, 1, 4); assert w > .8, (w, turns, draw)
def test_team_options():
    s, _ = random_teams(50, pets=ALL[1:20], seed=1, bonus=(100, 50, 0, 50, 0, 60), jitter=.05, awakened=1.0); b = pet_table(); i = {int(r[0]): r for r in b}
    ok = set(implemented(awakened=True))
    for t in s.reshape(-1, SPEC_N): r = i[int(t[0])]; av = int(t[0]) in ok; x = (r[16:22] if av else r[2:8]) + [100, 50, 0, 50, 0, 60]; assert (abs(t[6:12] - x) <= .05 * x + 1).all() and t[20] == av
    assert Battle([spec(5000, bonus=(100, 0, 0, 0, 0, 0))], [0]).hp(0) == i[5000][2] + 100


def test_reseed_and_bench():                                           # 换随机种子后结果改变、同种子可复现；测速函数返回总步数且状态自检正常
    T = random_teams(16, seed=3); out = []
    for s in (1, 2, 1):
        e = BatchEnv(1, teams=T); e.reset(5); e.reseed(0, s); r = np.random.default_rng(0)
        for _ in range(12): e.step(e.random_actions(r))
        out.append(bytes(e.save(0)))
    assert out[0] == out[2] and out[0] != out[1]
    e = BatchEnv(8, teams=T); e.reset(0); assert e.bench(50) == 400 and e.check() == (0, 0)
