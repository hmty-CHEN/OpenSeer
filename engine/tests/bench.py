#!/usr/bin/env python3
"""速度测试：纯引擎随机走子，以及带完整观测写出的 step()。用法：bench.py [环境数=1024]"""
import pathlib, sys, time; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'python'))
import numpy as np
from seer_env import *
n = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; T = random_teams(2048, pets=implemented(0) or [i for i in PETS][1:], seed=0)
for th in (1, 8, 16):
    e = BatchEnv(n, th, teams=T); e.reset(1); e.bench(50); k = 400 if th == 1 else 3000; t = time.perf_counter(); c = e.bench(k); d = time.perf_counter() - t; r = np.random.default_rng(0); m = 100 if th == 1 else 400
    acts = np.zeros((n, 2), np.int32); s = 0.
    for _ in range(m): acts = e.random_actions(r); t = time.perf_counter(); e.step(acts); s += time.perf_counter() - t
    print(f'线程 {th:2d}：纯引擎 {c / d / 1e6:6.2f} 百万决策/秒；带观测 step() {n * m / s / 1e6:6.2f} 百万决策/秒')
