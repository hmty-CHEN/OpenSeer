"""选人网络：选出来的名单合规、看不到不该看的、旧规则与网络可以混打、小题目学得会、存取后一致。
用法：python -m training.tests.test_draft [检查点.pt] [cpu|cuda]"""

import copy
import io
import sys
import time

import numpy as np
import torch

from training import draft as D
from training.data import BASE, C, se
from training.net import Net
from training.squads import KING, PIDX, Squads

ckpt, dev = (sys.argv[1:] + ["", "cpu"][len(sys.argv) - 1 :])
torch.set_num_threads(4)
torch.manual_seed(2)
base = Net(**C["net"])
if ckpt:
    s = torch.load(ckpt, map_location="cpu", weights_only=True)
    base.load_state_dict(s["agent"]["avg"])
    lib = Squads.from_state(s["squads"])
else:
    lib = Squads.from_state(torch.load(BASE / "training/data/squads-v6.pt", map_location="cpu", weights_only=True))
me = D.Drafter(dev, base)
me.adopt(base)
rng = np.random.default_rng(3)

# ── 名单合规：网络对网络、网络对旧规则、旧规则对旧规则 ──
K = 600
rows = np.array([lib.pair(rng) for _ in range(K)])
mix = [(me.net, me.net), (me.net, None), (None, me.avg), (None, None)]
who = [mix[k % 4] for k in range(K)]
sides, data = D.play(lib, rows, who, rng)
count = np.zeros(12)
for k in range(K):
    for s in (0, 1):
        x, d, full = sides[k][s], data[k][s], lib.specs[rows[k][s]]
        ids = full[:, 0].tolist()
        team = x["team"][:, 0].tolist()
        assert len(set(team)) == 6 and len(x["banned"]) == 3 and len(x["cand"]) == 9
        assert set(team) <= set(x["cand"].tolist()) and not set(team) & set(x["banned"]) and set(x["cand"].tolist()) | set(x["banned"]) == set(ids)
        assert x["cand"][x["slot"]].tolist() == team
        left = [i for i in range(12) if ids[i] not in team]
        assert x["team"][0, 35] == 1 + KING[PIDX[[ids[i] for i in left]]].sum()
        own = {int(v[0]): v for v in full}
        assert all((a[:35] == own[int(a[0])][:35]).all() for a in x["team"])
        assert (d is None) == (who[k][s] is None)
        if d is not None:
            act = d["act"].tolist()
            foe = lib.specs[rows[k][1 - s]][:, 0]
            assert {int(foe[a]) for a in act[:3]} == set(sides[k][1 - s]["banned"]) and [ids[a] for a in act[3:]] == team  # 选的先后就是出战位置
            assert sorted(np.flatnonzero(d["lost"].numpy()).tolist()) == sorted(ids.index(b) for b in x["banned"])
            count += np.bincount(act[:3], minlength=12)
print("名单合规", K, "局；没学过时禁用应当均匀", (count / count.sum()).round(3).tolist())
assert np.ptp(count / count.sum()) < 0.05

# ── 与引擎的整场流程逐步对照：每一步的合法选择完全相同 ──
box = se.Box(variants=1, seed=5)
env = se.MatchEnv(48, box, min_size=12)
env.reset(6)
while (env.stage < se.BAN).any():
    m = env.mask.copy()
    m[:, :, env.STOP] &= ~m[:, :, : env.STOP].any(-1)
    env.step(np.where(m, rng.random(m.shape), -1).argmax(2))
specs = np.stack([[box.specs(env.squad[i, s], env.suit[i, s]) for s in (0, 1)] for i in range(48)]).reshape(96, 12, 36)
own = D.pack(specs)
foe = own[np.arange(96) ^ 1, :, 0]
act, lost = torch.zeros(96, 9, dtype=torch.long), torch.zeros(96, 12, dtype=torch.bool)
with torch.no_grad():
    enc = [x.cpu() for x in me.net.encode(torch.from_numpy(own).to(dev), torch.from_numpy(foe).to(dev))]
    cpu = copy.deepcopy(me.net).cpu()
    for t in range(9):
        lp = cpu.decide(enc, act, lost, torch.full((96,), t))[0]
        free = env.mask.reshape(96, -1)
        assert ((lp > -1e8).numpy() == free[:, :12]).all(), t
        a = np.where(free[:, :12], rng.random((96, 12)), -1).argmax(1)
        act[:, t] = torch.from_numpy(a)
        env.step(a.reshape(48, 2))
        if t == 2:
            lost = torch.from_numpy(env.banned.reshape(96, 12).copy())
assert env.illegal == 0
print("合法选择与引擎整场流程一致")

# ── 看不到：对手的配装、禁用公开前自己被禁了谁、对手的首发和出阵（根本不在输入里）；背包里的摆放顺序也不影响 ──
x = dict(own=torch.from_numpy(own), foe=torch.from_numpy(foe), act=act, lost=lost)
for p in (cpu.ban, cpu.lead, cpu.pick, cpu.value[-1], cpu.pair[-1]):
    torch.nn.init.normal_(p.weight, std=0.3)  # 初值全零时什么都看不出来
torch.nn.init.normal_(cpu.mark)


def out(x, t):
    with torch.no_grad():
        return cpu.decide(cpu.encode(x["own"], x["foe"]), x["act"], x["lost"], torch.full((96,), t))


for t in range(9):
    a = out(x, t)
    b = out({**x, "lost": ~x["lost"]}, t)
    same = all(torch.equal(i, j) for i, j in zip(a, b))
    assert same == (t < 3), t
    later = x["act"].clone()
    later[:, t:] = 11
    assert all(torch.equal(i, j) for i, j in zip(a, out({**x, "act": later}, t)))  # 还没做的选择不能影响现在
    p, q = torch.randperm(12), torch.randperm(12)
    moved = dict(own=x["own"][:, p], foe=x["foe"][:, q], lost=x["lost"][:, p], act=torch.cat([q.argsort()[x["act"][:, :3]], p.argsort()[x["act"][:, 3:]]], 1))
    c = out(moved, t)
    assert torch.allclose(a[0][:, q if t < 3 else p].clamp_min(-50), c[0].clamp_min(-50), atol=2e-3) and torch.allclose(a[1], c[1], atol=2e-3), t
    if t > 5:  # 已选的几只换个位置，局面就不同了
        swap = x["act"].clone()
        swap[:, [4, 5]] = swap[:, [5, 4]]
        assert not torch.allclose(a[0].clamp_min(-50), out({**x, "act": swap}, t)[0].clamp_min(-50), atol=1e-4)
print("信息边界通过；背包摆放顺序无关，出战顺序有关")

# ── 小题目：出战六只的六维总和越高越好，最快的一只还要放在 3 或 4 号位。看选谁和怎么排学不学得会 ──
C["draft"].update(least=256)
if dev == "cpu":  # 处理器上只考流程和学习能力，网络缩小
    C["draft"].update(d=64, layers=1, heads=4, lr=3e-3, lr_max=3e-3, batch=64, epochs=3, kl_target=0.04, kl_rollback=0.5)
me = D.Drafter(dev, base)
me.adopt(base)
size = 1000 if dev == "cuda" else 240


def trial(net, n):
    rows = np.array([lib.pair(rng) for _ in range(n)])
    q, d = D.play(lib, rows, [(net, net)] * n, rng)
    seat = np.array([[x["team"][:, 11].argmax() in (2, 3) for x in g] for g in q], float)
    six = np.array([[x["team"][:, 6:12].sum() for x in g] for g in q], float)
    whole = lib.specs[rows][..., 6:12].sum((2, 3)) / 2
    return d, seat, (six / whole - 1) * 100  # 比随便选高几个百分点


sit, lift = (x.mean() for x in trial(me.net, 600)[1:])
t0 = time.time()
for it in range(25):
    d, seat, six = trial(me.net, size)
    good = seat * 0.7 + (six > 1) * 0.3
    for k in range(size):
        for s in (0, 1):
            me.add(d[k][s], good[k, s], good[k, s])
    if it == 12:
        buf = io.BytesIO()
        torch.save(me.state(), buf)
    m = me.update(it)
    assert m["sides"] == 2 * size and not m["rollback"], m
sat, lifted = (x.mean() for x in trial(me.net, 600)[1:])
print(f"小题目：最快的排在 3、4 号位 {sit:.3f} → {sat:.3f}，六维比随机选高 {lift:.2f}% → {lifted:.2f}%，25 批 {time.time() - t0:.0f} 秒", {k: round(v, 4) if isinstance(v, float) else v for k, v in m.items()})
assert sat > sit + 0.1 and (dev == "cpu" or lifted > lift + 0.3)  # 处理器版网络缩得太小，25 批学不到六维这一项

# ── 存取 ──
buf.seek(0)
two = [D.Drafter(dev, base) for _ in range(2)]
raw = torch.load(buf, map_location="cpu", weights_only=True)
assert len(raw["bag"]) == 2 * size
r = []
for x in two:
    x.load(copy.deepcopy(raw))
    torch.manual_seed(8)
    r.append(x.update(99))
gap = max(float((a - b).abs().max()) for a, b in zip(two[0].net.parameters(), two[1].net.parameters()))
assert gap <= (0 if dev == "cpu" else 1e-4) and abs(r[0]["kl"] - r[1]["kl"]) <= (0 if dev == "cpu" else 1e-4), gap  # 显卡运算不保证逐位可重复
print("选人测试通过，参数", sum(p.numel() for p in me.net.parameters()))
