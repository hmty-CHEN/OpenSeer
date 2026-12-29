"""对手阵亡补位时我方要盲出：换上不同的精灵，我方看到的输入必须一模一样；补位的一方、之后的回合照常看得到。"""

import numpy as np

from training.data import C, POTS, se
from training.memory import Memory

n, rng = 384, np.random.default_rng(6)
env, twin = (se.BatchEnv(n, threads=4, **C["env"], **POTS) for _ in range(2))
mem, mem2 = Memory(n), Memory(n)
teams, m = se.random_teams(2 * n, mode="狂野", weighted=False, seed=11)[:2]


def begin(i, k):
    env.begin(i, (teams[k[0]], int(m[k[0]])), (teams[k[1]], int(m[k[1]])), host=int(i) % 2, seed=int(rng.integers(1 << 40)))
    mem.begin(i, np.zeros((2, 9), np.int16), np.arange(6)[None].repeat(2, 0))


for i in range(n):
    begin(i, (2 * i, 2 * i + 1))
ix = np.arange(n)
one = both = shown = 0
for t in range(900):
    if t >= 120 and both:  # 双方同时阵亡很少见（每万次补位约 2 次），碰到为止
        break
    x, f = mem.observe(env.obs)
    x = {k: v.copy() for k, v in x.items()}
    again = mem.observe(env.obs)[0]  # 同一局面看两次结果要一样（段末估值会多看一次）
    assert all((x[k] == again[k]).all() for k in x), t
    mask = env.obs["mask"]
    a = (mask * rng.random(mask.shape)).argmax(-1)
    hit = a < 5
    down = env.obs["pet"][:, :, 0, :, 3][ix[:, None], np.arange(2), f["act"]] > 0
    swap = (~f["act_phase"])[:, None] & down
    b = a.copy()  # 分身：补位的一方换成另一只
    for i, s in np.argwhere(swap):
        rest = [k for k in np.flatnonzero(mask[i, s]) if k != a[i, s]]
        if rest:
            b[i, s] = rng.choice(rest)
    twin.copy_from(env, ix, ix)
    mem2.load(mem.state())
    done = env.step(a.astype(np.int32))[2].astype(bool)
    twin.step(b.astype(np.int32))
    mem.update(f, mem.frame(env.obs), a)
    mem2.update(f, mem2.frame(twin.obs), b)
    s2, t2 = mem.state(), mem2.state()
    y, z = mem.observe(env.obs)[0], mem2.observe(twin.obs)[0]
    for i, s in np.argwhere(swap[:, ::-1] & ~done[:, None]):
        r = 2 * i + s
        if swap[i, s]:  # 双方同时阵亡：只比较自己选得一样的
            assert y["pet"][r, 0, int(a[i, s]) - 5, 2] > 0, "自己刚换上的要看得到"
            both += 1
            if a[i, s] != b[i, s]:
                continue
            keys = [k for k in y if k not in ("mask", "pet", "sm_cnt", "sk", "pet_id", "mem", "fx", "fx_id")]
            assert all((y[k][r] == z[k][r]).all() for k in keys) and (y["pet"][r, 1] == z["pet"][r, 1]).all()
        else:
            bad = [k for k in y if k != "mask" and (y[k][r] != z[k][r]).any()]
            assert not bad, (t, i, s, bad)
            assert all((y[k][r] == x[k][r]).all() for k in y if k != "mask") and y["mask"][r].sum() > 1 or y["mask"][r].any()
            one += a[i, 1 - s] != b[i, 1 - s]
        on = y["pet"][r, 1, :, 2].argmax()
        assert y["pet"][r, 1, on, 3] > 0, "对手一侧应停在阵亡那一刻"
        me = 2 * i + 1 - s
        assert swap[i, s] or y["pet"][me, 1, y["pet"][me, 1, :, 2].argmax(), 3] == 0, "补位的一方看得到对面"
    # 盲出的下一回合恢复正常
    late = mem.late.copy()
    normal = ~late & ~done[:, None] & (env.obs["g"][:, :1, 1] > 0)
    act = env.obs["pet"][:, :, 0, :, 2].argmax(-1)
    for i, s in np.argwhere(normal)[:200]:
        assert y["pet"][2 * i + s, 1, :, 2].argmax() == act[i, 1 - s]
        shown += 1
    for i in np.flatnonzero(done):
        begin(i, rng.integers(0, 2 * n, 2))
assert one > 300 and both > 0, (one, both)
print(f"盲出：对手换谁都看不出来 {one} 次，双方同时阵亡 {both} 次，其余 {shown} 次照常可见")
