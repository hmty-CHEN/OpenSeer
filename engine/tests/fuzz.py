#!/usr/bin/env python3
"""压力测试：随机对局，每步做状态自检，出错时重放该步并打印过程。用法：fuzz.py [--pets id,id…] [--steps 400] [--seed 0] [--awakened] [--extras 0.7] [--mode 狂野|竞技]"""
import argparse, pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'python'))
import numpy as np
from seer_env import *
WHY = {1: '触发深度或清理标记未归零', 2: '超过回合上限', 3: '在场下标或效果槽越界', 4: '护盾/护罩为负', 5: '效果没有处理函数且不是 TF_MARK 标记', 6: '效果回合或次数为 0 却没移除', 7: '已下场精灵的效果没清除（缺 TF_KEEP）', 8: '体力为负或超过上限', 9: '体力与阵亡标志不一致', 10: 'PP 越界', 11: '能力等级越界', 12: '异常回合与掩码不一致', 13: '场下精灵带异常', 14: '阵亡精灵仍在场却进入操作阶段', 15: '已结束但没有胜者'}
a = argparse.ArgumentParser(); a.add_argument('--pets'); a.add_argument('--steps', type=int, default=400); a.add_argument('--seed', type=int, default=0); a.add_argument('--awakened', action='store_true'); a.add_argument('--extras', type=float, default=0.); a.add_argument('--gear', action='store_true', help='随机套装、称号、宝石、特质、单项抗性、药剂和撤退'); a.add_argument('--mode', default='狂野'); a.add_argument('--envs', type=int, default=128); a = a.parse_args()
pets = [int(x) for x in a.pets.split(',')] if a.pets else [i for i in PETS][1:]; N = a.envs
s, n = random_teams(512, mode=a.mode, pets=pets, weighted=False, seed=a.seed, placeholder=.1, awakened=.5 if a.awakened else 0., traits=PVP_TRAITS, extras=a.extras); r = np.random.default_rng(a.seed)
if a.gear:
    su = [0] + [i for i in range(1, 512) if lib_equip(i)]; ti = [0] + [i for i in range(512, N_EQUIP) if lib_equip(i)]; s[..., 21] = r.choice(su, (len(s), 1)); s[..., 22] = r.choice(ti, (len(s), 1)); s[..., 23:27] = r.choice([0] + list(GEMS.values()), s.shape[:2] + (4,))
    s[..., 28:34] = np.where(r.random(s.shape[:2] + (1,)) < .5, 0, r.permuted(np.broadcast_to(np.arange(24), s.shape[:2] + (24,)), axis=-1)[..., :6] | r.integers(0, 60, s.shape[:2] + (6,)) << 8); s[..., 34] = r.choice([0] + list(TZ.values()), s.shape[:2])
e = BatchEnv(N, 2, teams=(s, n), items=5 if a.gear else 0, pots=2, retreat=a.gear); e.reset(a.seed); fin = 0
for t in range(a.steps):
    prev = [e.save(i) for i in range(N)]; x = e.random_actions(r).copy(); e.step(x); fin += int(e.done.sum()); c, i = e.check()
    if c:
        print(f'第 {t} 步，环境 {i}：{WHY[c]}（编号 {c}），动作 {x[i].tolist()}'); b = Battle([0], [0], det=False); b.load(prev[i]); b.step(*map(int, x[i])); print(b.log)
        for q in (0, 1): print(f'[{q}]', [(b.get('id', q, k), b.get('hp', q, k), b.get('hpmax', q, k)) for k in range(6)], '效果', e.obs['fx_id'][i, q, 0][e.obs['fx_id'][i, q, 0] > 0].tolist())
        sys.exit(1)
print(f'通过：{a.steps} 步 × {N} 局，完成 {fin} 局')
