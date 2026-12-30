"""泄漏对照：局面里只改对手的隐藏项（面板、绝对体力、没亮过的技能与 PP、没登场的精灵、背包里没出战的精灵王数量），我方网络输入必须逐位相同。
对手一方轮换覆盖 1.2.0 以后补齐专属效果的精灵。用法：python -m training.tests.test_leak [队伍库.pt] [种子]（提供队伍库时让我方从库里抽）。"""

import copy
import ctypes as C
import json
import sys
from pathlib import Path

import numpy as np
import torch

from training.data import C as CFG, se
from training.memory import Memory

L = se._lib
HERE = Path(__file__).resolve().parent
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 7
rng = np.random.default_rng(seed)
NEW = [int(x) for x in se.pet_table()[181:, 0] if not se.PETS[int(x)].get("tail")]  # 精灵表按版本追加，前 181 行是 1.1.0 的
upgraded = set(json.loads((HERE.parent / "data/tier.json").read_text())["新增"])
assert set(NEW) == upgraded | {3809, 4459, 4756}
NEW = sorted(set(NEW))

# 不给模型看的魂印计数：下标要指到真正的隐藏量（绝对体力及由它推出的数），引擎改计数顺序时这里会报错
_hide = json.loads((HERE.parent / "data/hidden_counters.json").read_text())
for _sm, _name in ((875, "临时体力上限"), (1873, "本回合开始时体力"), (1645, "当回合附加威力")):
    assert [se.counter_names(_sm)[k] for k in _hide[str(_sm)]] == [_name], _sm

opp, on = se.random_teams(2048, pets=NEW, mode="狂野", weighted=False, seed=seed, awakened=0.5)
# 每只新精灵轮流当对手首发
for i in range(len(opp)):
    k = NEW[i % len(NEW)]
    j = np.flatnonzero(opp[i, : on[i], 0] == k)
    j = j[0] if len(j) else None
    if j is None:
        t, tn = se.team([k] + [int(x) for x in opp[i, 1 : on[i], 0]])
        opp[i, 0] = t[0]
    else:
        opp[i, [0, j]] = opp[i, [j, 0]]
if len(sys.argv) > 1:
    from training.squads import Squads

    lib = Squads.from_state(torch.load(sys.argv[1], map_location="cpu", weights_only=True))
    games = [lib.draw(rng)["sides"][0]["team"] for _ in range(len(opp))]
    me, mn = np.stack(games), np.full(len(opp), 6)
else:
    me, mn = se.random_teams(2048, pets=NEW, mode="狂野", weighted=False, seed=seed + 1, awakened=0.5)

N = 162
env, twin = se.BatchEnv(N, 1, **{k: v for k, v in CFG["env"].items() if k != "threads"}), None
twin = se.BatchEnv(N, 1, **{k: v for k, v in CFG["env"].items() if k != "threads"})


def view(e, m):
    """当前局面下网络实际拿到的输入。记忆用副本，不污染原记忆。"""
    return copy.deepcopy(m).observe(e.obs)[0]


def compare(x, y, rows, what):
    for k in x:
        d = x[k][::2] != y[k][::2]  # 左方视角
        if k == "g":
            d[:, 26:28] = False  # 护盾、护罩画面上有精确数值，部分魂印按全队配置算
        d = d[rows]
        assert not d.any(), (what, k, np.unique(np.argwhere(d)[:, 1:], axis=0).tolist()[:20], [int(rows[i]) for i in np.flatnonzero(d.reshape(len(rows), -1).any(1))[:5]])


# ── 开局：换掉对手没亮相精灵的面板、配招、宝石、刻印，和精灵王计数 ──
spare = se.random_teams(256, pets=NEW, mode="狂野", weighted=False, seed=seed + 9)[0]
cover0, cover1 = set(), set()
for base in range(0, len(NEW) * 3, N):
    mem, mem2 = Memory(N), Memory(N)
    for i in range(N):
        k = (base + i) % len(opp)
        a, b = (me[k], int(mn[k])), (opp[k], int(on[k]))
        t = opp[k].copy()
        for j in range(1, b[1]):  # 没登场的：整只换掉（名单本身也是隐藏的）
            t[j] = spare[rng.integers(len(spare)), rng.integers(6)]
        t[1 : b[1], 6:12] += 7
        t[0, 34] = opp[k, 0, 34]
        t[0, 35] = (int(t[0, 35]) % 6) + 1  # 精灵王计数
        env.begin(i, a, b, host=i % 2, seed=base + i)
        twin.begin(i, a, (t, b[1]), host=i % 2, seed=base + i)
        for m in (mem, mem2):
            m.begin(i, np.zeros((2, 9), np.int16), np.zeros((2, 6), np.int64))
    x, y = view(env, mem), view(twin, mem2)
    rows = np.arange(N)
    # 开局就按全队配置算公开量（护盾、体力百分比等）的魂印除外
    pub = (env.obs["pet"][:, 0, 1, 0, 5] == twin.obs["pet"][:, 0, 1, 0, 5]) & (env.obs["g"][:, 0] == twin.obs["g"][:, 0]).all(-1)
    pub &= (env.obs["fx_id"][:, 0, 1] == twin.obs["fx_id"][:, 0, 1]).all(-1)  # 换了场下精灵，开局挂的公开印记可能不同
    compare(x, y, rows[pub], f"开局 {base}")
    cover0 |= {int(opp[(base + i) % len(opp), 0, 0]) for i in rows[pub]}
    assert pub.mean() > 0.4, pub.mean()
    checked0 = globals().get('checked0', 0) + int(pub.sum())


# ── 对局中途：直接改引擎状态里对手的隐藏项 ──
def offsets():
    b = se.Battle([5000, 3432], [5000, 3432])

    def at(f, side, slot, k):
        o = b.get(f, side, slot, k)
        b.set(f, 0x0A0B, side, slot, k)  # 两个值都要是合法技能下标，写越界会让引擎读表越界
        x = np.frombuffer(b.save().raw, np.uint8)
        b.set(f, 0x0506, side, slot, k)
        y = np.frombuffer(b.save().raw, np.uint8)
        b.set(f, o, side, slot, k)
        return int(np.flatnonzero(x != y)[0])

    r = {f: at(f, 1, 0, 0) for f in ("hp", "hpmax", "st", "pp", "sk")}
    return r, at("hp", 1, 1, 0) - r["hp"]


OFF, DP = offsets()


def i16(buf, f, p, k=0):
    return C.c_int16.from_buffer(buf, OFF[f] + p * DP + 2 * k)


def i8(buf, f, p, k=0):
    return C.c_int8.from_buffer(buf, OFF[f] + p * DP + k)


mem, fake = Memory(N), Memory(N)  # fake：推算依据里把对手自己的面板换成假的，左方看到的推算必须一样
for i in range(N):
    env.begin(i, (me[i], int(mn[i])), (opp[i], int(on[i])), host=i % 2, seed=1000 + i)
    for m in (mem, fake):
        m.begin(i, np.zeros((2, 9), np.int16), np.zeros((2, 6), np.int64))
done = np.zeros(N, bool)
checked = 0
for t in range(60):
    x, f = mem.observe(env.obs)
    raw_known = env.obs["pet"][:, 0, 1, :, 1] > 0
    raw_skid = env.obs["sk_id"][:, 0, 1]
    raw_pet = env.obs["pet"][:, 0, 1]
    if t % 3 == 0:
        rows = []
        for i in np.flatnonzero(~done):
            buf = bytearray(env.save(int(i)).raw)
            for p in range(int(on[i])):
                hp, mx = i16(buf, "hp", p), i16(buf, "hpmax", p)
                if not raw_known[i, p]:  # 没登场：体力、面板、技能、PP 随便改
                    mx.value, hp.value = mx.value + 123, hp.value + 123
                    for k in range(5):
                        i16(buf, "st", p, k).value += 37
                        i8(buf, "pp", p, k).value = max(0, i8(buf, "pp", p, k).value - 1)
                    continue
                if 0 < mx.value < 8000:  # 亮过相的：绝对体力翻倍，百分比不变
                    mx.value, hp.value = mx.value * 2, hp.value * 2
                for k in range(5):
                    i16(buf, "st", p, k).value += 37
                    if raw_skid[i, p, k] < 0:  # 没亮过的技能：PP 减一
                        i8(buf, "pp", p, k).value = max(0, i8(buf, "pp", p, k).value - 1)
            twin.load(int(i), bytes(buf))
            rows.append(i)
        if rows:
            rows = np.array(rows)
            # mem 在 observe 里已经记下这一步，两边从同一份记忆副本出发
            a, b = view(env, mem), view(twin, mem)
            compare(a, b, rows, f"第 {t} 步")
            checked += len(rows)
            act_ = env.obs["pet"][rows, 0, 1, :, 2].argmax(-1)
            cover1 |= {int(opp[i, j, 0]) for i, j in zip(rows, act_)}  # 出战顺序即队内下标
    act = env.random_actions(rng)
    before = mem.frame(env.obs)
    env.step(act)
    done |= env.done.astype(bool)
    g = mem.frame(env.obs)
    mem.update(f, g, act)
    lie = [{**q, "clue": {**q["clue"], "base": q["clue"]["base"] * np.array([1, 1.7], np.float32)[None, :, None, None]}} for q in (f, g)]
    fake.update(*lie, act)
    for k in ("spent", "vague", "body", "power", "pace", "odd"):
        assert np.array_equal(getattr(mem, k)[:, 1], getattr(fake, k)[:, 1]), f"推算用到了对手自己的面板：{k}"
    if done.all():
        break
assert set(NEW) <= cover1, sorted(set(NEW) - cover1)
print(f"开局对照里当过对手首发的新精灵 {len(cover0 & set(NEW))}/{len(NEW)}，中途在场 {len(cover1 & set(NEW))}/{len(NEW)}")
print(f"泄漏对照通过：开局 {checked0} 局，中途 {checked} 个局面")
