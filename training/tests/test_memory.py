"""输入编码的边界测试：不泄露、记得住、遮得对。在随机对局里逐步核对引擎真值。"""

import sys

import numpy as np

from training.data import C, INDEX, decide, se
from training.memory import COVER, NIGHTMARE, Memory
from training.squads import Squads, holdout  # noqa: F401
import torch
from training.data import BASE

n, rng = 128, np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
lib = Squads.from_state(torch.load(sys.argv[1] if len(sys.argv) > 1 else BASE / "training/data/squads-v6.pt", map_location="cpu", weights_only=True))
env, mem = se.BatchEnv(n, **C["env"]), Memory(n)
twin, mem2 = se.BatchEnv(n, **C["env"]), Memory(n)  # 同一对局，只把右方没亮相精灵的培养换掉
games = [lib.draw(rng) for _ in range(n)]
for i, g in enumerate(games):
    a, b = g["sides"]
    c = [[INDEX[int(k)] for k in s["cand"]] for s in (a, b)]
    for e, m in ((env, mem), (twin, mem2)):
        t = b["team"].copy()
        if e is twin:
            t[1:, 6:12] += 7
            t[1:, 1:6] = t[1:, 1:6]
        e.begin(i, (a["team"], 6), (t, 6), host=i % 2, seed=i)
        m.begin(i, c, [a["slot"], b["slot"]])

done = np.zeros(n, bool)
uses = np.zeros((n, 2, 6, 5))
stats = dict(blind=0, miss=0, cover=0, bench=0, events=0, idle=0, dead=0, revived=0)
last_seen, gap = {}, []
raw_pp = lambda e: e.obs["sk"][:, ::-1, 0, ..., 2].reshape(2 * n, 6, 5).astype(np.float32) * 10
for t in range(160):
    x, f = mem.observe(env.obs)
    raw = {k: v.reshape(2 * n, *v.shape[2:]).copy() for k, v in env.obs.items()}
    enter = {}
    for v in np.flatnonzero(mem.late):  # 盲出：对手一侧应与阵亡那一刻的真值一致，换上的那只先记下登场时的体力
        j = int(raw["pet"][v, 1, :, 2].argmax())
        enter[v, j] = np.round(raw["pet"][v, 1, j, 5], 3)
        mine = raw["pet"][v, 0].copy()
        for k in raw:
            if k != "mask":
                raw[k][v] = prev[k][v]
        if prev["pet"][v, 0, prev["pet"][v, 0, :, 2].argmax(), 3] > 0:
            raw["pet"][v, 0] = mine
        stats["blind"] += 1
    prev = raw
    assert all(np.isfinite(v).all() for v in x.values() if v.dtype.kind == "f")
    foe, rf = x["pet"][:, 1], raw["pet"][:, 1]
    unseen = rf[..., 1] == 0
    # 没亮相的：状态、技能、效果、记忆、名单位置全空
    for k in ("pet", "sk", "sm_cnt", "mem", "msk"):
        assert (x[k][:, 1][unseen] == 0).all(), k
    assert (x["sk_id"][:, 1][unseen] == -1).all() and (x["pet_id"][:, 1][unseen] == -1).all() and (x["cmap"][unseen] == -1).all()
    assert (x["pp"][unseen] == 0).all() and (x["clue"][unseen] == 0).all() and (x["pp"][x["sk"][:, 1, ..., 0] == 0] == 0).all()
    go = np.repeat(~done, 2)[:, None, None] & (x["sk"][:, 1, ..., 0] > 0)
    gap.append(np.abs(x["pp"][..., 1].astype(np.float32) * 10 - raw_pp(env))[go])
    # 隐藏字段
    assert (foe[..., 6:8] == 0).all() and (foe[..., 18:23] == 0).all() and (x["gem_id"][:, 1] == -1).all() and (x["sk"][:, 1, ..., 1:4] == 0).all()
    assert (x["pet_id"][:, 1, :, 3:5] == -1).all() and (foe[..., 62] == 0).all()
    shown = x["ev_id"][:, :, 1, 1]
    code = se.skill_table()[np.maximum(shown, 0), 0]
    assert ((code >= -20000) | ((-20000 - code) % 8 == 0)).all(), "事件泄露了完美技能石"
    k = x["sk_id"][:, 1]
    code = se.skill_table()[np.maximum(k, 0), 0]
    assert ((code >= -20000) | ((-20000 - code) % 8 == 0)).all(), "技能栏泄露了完美技能石"
    live = np.repeat(~done, 2)
    for v in np.flatnonzero(live):
        i, s = divmod(int(v), 2)
        on = int(rf[v, :, 2].argmax())
        # 候选位置对得上官方编号
        for j in np.flatnonzero(~unseen[v]):
            assert x["cand"][v][x["cmap"][v, j]] == raw["pet_id"][v, 1, j, 0]
        covered = raw["pet"][v, 0, f["act"][i, s], NIGHTMARE] > 0
        now = rf[v, on, COVER]
        if covered:
            stats["cover"] += 1
            own = x["pet"][v, 0, f["act"][i, s]]
            assert (own[COVER] == 0).all() and own[71] == 1 and own[NIGHTMARE] > 0
        else:
            assert np.array_equal(foe[v, on, COVER], now)
        assert abs(float(foe[v, on, 5]) - float(rf[v, on, 5])) < 2e-3
        # 场下的停在离场前最后所见
        for j in np.flatnonzero(~unseen[v]):
            if rf[v, j, 3] > 0 and j != on:
                last_seen[v, j] = np.float32(0)  # 阵亡的离场体力作废
                stats["dead"] += 1
            if j != on and rf[v, j, 3] == 0:
                stats["bench"] += 1
                if (v, j) not in last_seen:  # 两次决策之间登场又离场：没拍到过，按离场后的真值补
                    last_seen[v, j] = np.round(rf[v, j, 5], 3)
                    stats["miss"] += 1
                if rf[v, j, 11] > 0 and last_seen[v, j] == 0:  # 场下复活：按满体力算
                    last_seen[v, j] = np.float32(1)
                    stats["revived"] += 1
                assert np.array_equal(foe[v, j, 5], last_seen[v, j])
        last_seen[v, on] = foe[v, on, 5].copy()
    last_seen.update(enter)
    assert np.allclose(x["msk"][:, 0, ..., 0].reshape(n, 2, 6, 5), uses / 5, atol=1e-2)
    a = decide("type", x["mask"], x["sk"][:, 0], x["pet"][:, 0], rng) if t % 3 else np.where(x["mask"], rng.random(x["mask"].shape), -1).argmax(1)
    before = mem.frame(env.obs)
    env.step(a.reshape(n, 2))
    after = mem.frame(env.obs)
    g = after["g"]
    ac = a.reshape(n, 2)
    ex = before["act_phase"][:, None] & (ac < 5) & (g[..., 9:11].max(-1) > 0)
    i, s = np.nonzero(ex)
    np.add.at(uses, (i, s, before["act"][i, s], ac[i, s]), 1)
    stats["events"] += int(ex[~done].sum())
    stats["idle"] += int((before["act_phase"][:, None] & (ac < 5) & ~ex)[~done].sum())
    done |= env.done.astype(bool)
    mem.update(f, after, ac)
    if done.all():
        break
assert done.all()
# 换掉没亮相精灵的面板，左方开局看到的输入必须逐位相同
p, q = mem2, Memory(n)
for i, g in enumerate(games):
    a, b = g["sides"]
    q.begin(i, [[INDEX[int(k)] for k in s["cand"]] for s in (a, b)], [a["slot"], b["slot"]])
    env.begin(i, (a["team"], 6), (b["team"], 6), host=i % 2, seed=i)
x, y = q.observe(env.obs)[0], p.observe(twin.obs)[0]
for k in x:
    d = x[k][::2] != y[k][::2]
    if k == "g":
        d[:, 26:28] = False  # 护盾、护罩在画面上有精确数值，部分魂印按全队配置算，允许不同
    assert not d.any(), (k, np.unique(np.argwhere(d)[:, 1:], axis=0).tolist()[:20], int(d.reshape(n, -1).any(1).sum()))
gap = np.concatenate(gap)
assert (gap <= 1.5).mean() > 0.8, gap.mean()
print("编码测试通过", stats, "剩余 PP 估算平均差", round(float(gap.mean()), 2), "差不到 1.5 的占", round(float((gap <= 1.5).mean()), 3), "事件样例", mem.ei[0, -1].tolist())
