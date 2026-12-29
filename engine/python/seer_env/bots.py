"""基准对手。policy(env, side, rng) -> [N] 动作。"""
import numpy as np
from .batch import N_ACT, BatchEnv


def random_bot(env, side, rng):
    m = env.mask[:, side]; return (rng.random(m.shape, np.float32) * m).argmax(-1).astype(np.int32)


class Greedy:
    """一步搜索：每个合法动作对随机的对手动作各推演 rollouts 次，再随机走 depth 步，取体力与存活数势函数最好的。会用到对手的隐藏信息，只作强度参照。"""
    def __init__(self, n_envs, rollouts=4, depth=1, threads=None):
        self.n, self.r, self.d = n_envs, rollouts, depth; self.sim = BatchEnv(n_envs * N_ACT * rollouts, threads, w_hp=1.0, w_ko=1.0, w_win=3.0, auto_reset=False, obs=False)
        self.src = np.repeat(np.arange(n_envs), N_ACT * rollouts); self.dst = np.arange(len(self.src)); self.act = np.tile(np.repeat(np.arange(N_ACT), rollouts), n_envs).astype(np.int32)
    def __call__(self, env, side, rng):
        s = self.sim; s.copy_from(env, self.src, self.dst, seed=int(rng.integers(1, 1 << 62))); a = s.random_actions(rng); ok = env.mask[self.src, side, self.act] > 0; a[ok, side] = self.act[ok]; v = np.zeros(len(a))
        for k in range(1 + self.d): s.step(a if k == 0 else s.random_actions(rng)); v += s.rew[:, side]
        v = v.reshape(self.n, N_ACT, self.r).mean(-1); v[env.mask[:, side] == 0] = -1e9; return v.argmax(-1).astype(np.int32)


def play(p0, p1, n_games=512, teams=None, seed=0, threads=None, **kw):
    """两个策略对打，返回 (p0 胜率（平局算半胜）, 平均回合数, 平局率)。双方随机抽同一队伍库，房主随机。"""
    env = BatchEnv(n_games, threads, teams=teams, auto_reset=False, **kw); env.reset(seed); rng = np.random.default_rng(seed)
    while not env.done.all(): env.step(np.stack([p0(env, 0, rng), p1(env, 1, rng)], 1))
    w = env.info[:, 0]; return float((w == 0).mean() + (w == 2).mean() / 2), float(env.info[:, 1].mean()), float((w == 2).mean())
