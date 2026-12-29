#!/usr/bin/env python3
"""局外学习示例：固定一个对战策略，只学“从仓库选 12 只、禁用、首发、出阵”。每一步对候选打分（每个候选一个参数）+ REINFORCE，信号只有整场胜负。
用来确认四段流程连得通、学得动，也演示接法；实际训练把 battle 换成训练好的对战网络，把打分表换成小网络。
用法：.venv/bin/python examples/two_level.py [--minutes 2] [--threads 4]"""
import argparse, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'python'))
import numpy as np
from seer_env import *


def battle(env, side, rng):
    """对战策略占位：合法动作随机。换成网络时用 env.obs（只看 [:, side]）。"""
    m = env.mask[:, side]; return (rng.random(m.shape, np.float32) * m).argmax(-1)


class Outer:
    """四张打分表：选背包、禁用（按对手精灵）、首发、出阵。套装固定用最常见的第 0 套。"""
    def __init__(self, box): self.box = box; self.G = len(box.ids); self.w = np.zeros((4, max(box.K, self.G))); self.col = np.searchsorted(box.ids, np.arange(box.ids.max() + 1))
    def table(self, m, o, i, k):
        """第 k 阶段里这些局每个动作对应打分表的哪一格，-1 表示没有（结束等）。"""
        c = np.full((len(i), m.A), -1)
        if k == SQUAD: c[:, :self.box.K] = np.arange(self.box.K)
        elif k == BAN: f = o['foe_pet'][i, 0]; c[:, :12] = np.where(f >= 0, self.col[np.maximum(f, 0)], -1)
        else: c[:, :12] = m.squad[i, 0]
        return c
    def act(self, m, o, rng, grad=None):
        a = np.full(m.n, m.STOP)
        for k, row in ((SQUAD, 0), (SUIT, -1), (BAN, 1), (LEAD, 2), (PICK, 3)):
            if not len(i := np.flatnonzero(m.stage == k)): continue
            if row < 0: a[i] = 0; continue
            c = self.table(m, o, i, k); ok = m.mask[i, 0].copy(); more = ok[:, :-1].any(1); ok[more, -1] = False                    # 能选就继续选，不提前结束
            z = np.where(ok, np.where(c >= 0, self.w[row][c], 0), -1e9); p = np.exp(z - z.max(1, keepdims=True)); p /= p.sum(1, keepdims=True); a[i] = x = (p.cumsum(1) > rng.random((len(i), 1))).argmax(1)
            if grad is not None: g = -p; g[np.arange(len(i)), x] += 1; r, j = np.nonzero((c >= 0) & ok); np.add.at(grad, (i[r], row, c[r, j]), g[r, j])
        return a


def play_games(m, me, rng, seconds=None, games=None, lr=0.):
    """第 0 方用 me，第 1 方按榜单热度随机选。lr>0 时边打边学。返回第 0 方胜率。"""
    o = m.reset(int(rng.integers(1 << 30))); grad = np.zeros((m.n,) + me.w.shape); base, n, won, t0 = .5, 0, 0., time.time()
    while (time.time() - t0 < seconds) if seconds else n < games:
        a = m.random_actions(rng); f = m.stage == BATTLE; x = me.act(m, o, rng, grad if lr else None); a[~f, 0] = x[~f]
        if f.any(): a[f, 0] = battle(m.env, 0, rng)[f]; a[f, 1] = battle(m.env, 1, rng)[f]
        o, _, d, info = m.step(a)
        if d.any():
            r = (info[d, 0] == 0) + (info[d, 0] == 2) / 2; n += len(r); won += r.sum()
            if lr: me.w += lr * ((r - base)[:, None, None] * grad[d]).sum(0); base += .02 * (r.mean() - base); grad[d] = 0
    return won / n, n


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=2); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--envs', type=int, default=512); a = ap.parse_args()
    box = Box(); m = MatchEnv(a.envs, box, threads=a.threads); me = Outer(box); rng = np.random.default_rng(0); print('仓库 %d 只；学习前胜率 %.3f（%d 局）' % ((box.K,) + play_games(m, me, rng, games=4000)))
    for k in range(4): w, n = play_games(m, me, rng, seconds=a.minutes * 15, lr=.05); print('  第 %d 段：边学边打胜率 %.3f（%d 局）' % (k + 1, w, n), flush=True)
    print('学习后胜率 %.3f（%d 局）' % play_games(m, me, rng, games=4000)); assert m.illegal == 0
    for t, row, names in (('最常带', 0, box.pet), ('最想禁', 1, box.ids), ('最常首发', 2, box.pet)): print(t, '、'.join(PETS[int(names[i])]['name'] for i in np.argsort(-me.w[row][:len(names)])[:8]))
