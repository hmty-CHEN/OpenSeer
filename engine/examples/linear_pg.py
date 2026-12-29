#!/usr/bin/env python3
"""最小训练示例：只用 numpy 的线性策略 + REINFORCE，对手为随机策略。用来确认观测、掩码、奖励可学，也演示接入方式；不是推荐的训练方法。
用法：.venv/bin/python examples/linear_pg.py [--iters 300]"""
import argparse, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'python'))
import numpy as np
from seer_env import *

FS, FP = 5 + 10 + 2, 12 + 4          # 技能动作特征：位置独热、10 项技能观测、威力×克制、威力×克制×PP；切换动作特征：精灵前 12 项、最佳克制、当前体力、当前中异常、偏置


def features(o):
    """→ (N, 11, FS+FP)：每个动作一行，0-4 技能、5-10 切换。只用自己视角（第 0 方）的观测。"""
    n = len(o['g']); me = o['pet'][:, 0, 0]; sk = o['sk'][:, 0, 0]; act = me[:, :, 2].argmax(1); ix = np.arange(n); x = np.zeros((n, 11, FS + FP), np.float32)
    s = sk[ix, act]; x[:, np.arange(5), np.arange(5)] = 1; x[:, :5, 5:15] = s; x[:, :5, 15] = s[..., 7] * s[..., 8] * 4; x[:, :5, 16] = x[:, :5, 15] * s[..., 1]
    x[:, 5:, FS:FS + 12] = me[..., :12]; x[:, 5:, FS + 12] = (sk[..., 7] * sk[..., 8]).max(-1) * 4; x[:, 5:, FS + 13] = me[ix, act, 5][:, None]; x[:, 5:, FS + 14] = me[ix, act, 23][:, None]; x[:, 5:, FS + 15] = 1
    return x


def policy(w, o, rng, greedy=False):
    x = features(o); m = o['mask'][:, 0, :11] > 0; z = np.where(m, x @ w, -1e9); none = ~m.any(1); p = np.exp(z - z.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
    a = z.argmax(1) if greedy else (p.cumsum(1) > rng.random((len(p), 1))).argmax(1); g = x[np.arange(len(a)), a] - (p[..., None] * x).sum(1); g[none] = 0
    return np.where(none, A_PASS, a).astype(np.int32), g


def evaluate(w, teams, games=1024):
    class E:                                                    # 适配 play() 的策略签名 (env, side, rng)
        def __call__(self, env, side, rng): return policy(w, env.obs, rng, True)[0]
    return play(E(), random_bot, games, teams=teams, seed=123)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--iters', type=int, default=300); ap.add_argument('--envs', type=int, default=512); ap.add_argument('--threads', type=int, default=4); a = ap.parse_args()
    teams = random_teams(2048, seed=0); test = random_teams(512, seed=99); rng = np.random.default_rng(0); T = 32; w = np.zeros(FS + FP, np.float32)
    env = BatchEnv(a.envs, a.threads, teams=teams, w_hp=1.0, w_ko=.5, w_win=1.0); o = env.reset(0); print('训练前 对随机：胜率 %.3f 平均回合 %.1f 平局率 %.3f' % evaluate(w, test)); t0 = time.time(); v = np.zeros_like(w)
    for it in range(1, a.iters + 1):
        G, R, D = [], [], []
        for _ in range(T):
            x, g = policy(w, o, rng); y = random_bot(env, 1, rng); o, r, d, _ = env.step(np.stack([x, y], 1)); G.append(g); R.append(r[:, 0].copy()); D.append(d.copy())
        ret = np.zeros_like(R); acc = 0
        for t in range(T - 1, -1, -1): acc = R[t] + .95 * acc * (1 - D[t]); ret[t] = acc
        adv = (ret - ret.mean()) / (ret.std() + 1e-6); g = (np.array(G) * adv[..., None]).mean((0, 1)); v = .9 * v + .1 * g * g; w += .05 * g / (np.sqrt(v) + 1e-3)
        if it % max(1, a.iters // 5) == 0: print('第 %d 轮（%.0f 秒）：胜率 %.3f 平均回合 %.1f 平局率 %.3f' % ((it, time.time() - t0) + evaluate(w, test)))
