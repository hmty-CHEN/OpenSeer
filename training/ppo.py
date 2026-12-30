"""PPO：三分类价值、双方视角共用网络，学习率按 KL 自动调，上限随步数缓降。改动依据见 docs/ml-design/v5/训练改进.md。"""

import copy

import numpy as np
import torch
from torch.nn import functional as F

from . import dist
from .data import C, P, require
from .net import GROWN, Net
from .throttle import pace


def network(dev):
    return Net(**C["net"]).to(dev)


def tensors(o, dev, rows=None):
    return {k: torch.from_numpy(a if rows is None else a[rows]).to(dev, non_blocking=True) for k, a in o.items()}


def forward(net, x, aux=False):
    with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x["mask"].is_cuda):
        logits, *rest = net(x, True) if aux else net(x)
    return logits.float().log_softmax(-1), *rest


def select(x, i):
    return {k: v[i] for k, v in x.items()}


def plan(steps):
    """随步数走的日程：熵权重、防零项权重、学习率上限、滑动平均系数。
    late 段从 from 起用 over 步匀速走到新值。短平均入池，长平均只用于评测和实战。"""
    hi, lo = P["entropy"]
    ew = hi + (lo - hi) * min(1.0, steps / P["entropy_steps"])
    top = max(P["lr_late"], P["lr_max"] * min(1.0, (P["lr_hold"] / max(1, steps)) ** 0.5))
    q = P["late"]
    t = min(1.0, max(0.0, (steps - q["from"]) / q["over"]))
    mix = lambda a, b: a * (1 - t) + b * t
    now = P.get("now", {})
    return dict(entropy=now.get("entropy", mix(ew, q["entropy"])), floor=now.get("floor", mix(P["floor"], q["floor"])),
                top=now.get("lr_max", mix(top, q["lr_max"])), average=q["average"] if steps >= q["from"] else P["average"])


def expected(p):
    return p[..., 0] - p[..., 2]


def wdl_targets(reward, keep, probs, lam):
    """零和终局奖励，折扣 1。probs [T+1,B,3] 含段尾估值。"""
    z = torch.stack((reward.clamp_min(0), 1 - reward.abs(), (-reward).clamp_min(0)), -1)
    y, nxt = torch.empty_like(z), probs[-1]
    for i in reversed(range(len(keep))):
        nxt = torch.where(keep[i, :, None], (1 - lam) * probs[i + 1] + lam * nxt, z[i])
        y[i] = nxt
    return y


class Learner:
    def __init__(self, dev, batch):
        self.dev, self.batch, self.top = dev, batch, P["lr_max"]
        self.micro = min(batch, 2048)  # 一批拆小算、梯度累加，显存减半，速度不变
        self.net = network(dev)
        self.avg = copy.deepcopy(self.net).requires_grad_(False)  # 短平均负责联赛与历代对比
        self.slow = copy.deepcopy(self.avg)
        self.probe = None
        self.fast = torch.compile(self.net, dynamic=False) if dev == "cuda" else self.net  # 只用于固定批大小的更新，推理走 CUDA 图
        self.whole = torch.compile(self.measure, dynamic=False) if dev == "cuda" else self.measure  # 网络和损失一起编译，比只编译网络快一成多
        self.opt = torch.optim.AdamW(
            self.net.parameters(), lr=P["lr"], eps=P["eps"], betas=tuple(P["betas"]),
            weight_decay=P["decay"], fused=dev == "cuda",
        )

    @property
    def lr(self):
        return self.opt.param_groups[0]["lr"]

    @lr.setter
    def lr(self, v):
        for g in self.opt.param_groups:
            g["lr"] = float(np.clip(v, P["lr_min"], self.top))

    def state(self):
        return dict(model=self.net.state_dict(), opt=self.opt.state_dict(), avg=self.avg.state_dict(), slow=self.slow.state_dict())

    def load(self, state):
        self.net.load_state_dict(state["model"])
        g, n = state["opt"]["param_groups"], len(self.opt.param_groups[0]["params"])
        if len(g[0]["params"]) < n:  # 后来加的层排在最后，动量从零开始
            state = {**state, "opt": dict(state=state["opt"]["state"], param_groups=[{**g[0], "params": list(range(n))}])}
        self.opt.load_state_dict(state["opt"])
        for name, more in GROWN.items():
            parameter = self.net.get_parameter(name)
            moments = self.opt.state.get(parameter, {})
            rows, columns = parameter.shape
            for key in ("exp_avg", "exp_avg_sq", "max_exp_avg_sq"):
                value = moments.get(key)
                if value is not None and value.shape == (rows, columns - more):
                    moments[key] = F.pad(value, (0, more))
        self.avg.load_state_dict(state.get("avg", state["model"]))
        self.slow.load_state_dict(state.get("slow", self.avg.state_dict()))

    @torch.no_grad()
    def probe_logp(self):
        if self.probe is not None:
            return forward(self.net, self.probe)[0]

    @torch.no_grad()
    def prepare(self, rec, last):
        dev = self.dev
        flat = lambda k: torch.as_tensor(np.stack(rec[k]), device=dev)
        r, keep = flat("reward"), flat("keep")
        v = forward(self.net, tensors(last, dev))[1]
        # 第 2i、2i+1 行是同一局的双方：把对方的估值换到自己这边（胜负对调）再平均，等于让优势和目标用上双方的信息。只进训练目标，不进策略输入
        raw = torch.stack([*rec["value"], v]).float()
        prob = ((raw + raw.unflatten(1, (-1, 2)).flip(2, 3).flatten(1, 2)) / 2).softmax(-1)
        y = wdl_targets(r, keep, prob, P["lam"])
        require(torch.equal(expected(y)[~keep], r[~keep]), "终局目标错误")
        i = flat("learn").flatten().nonzero().flatten()
        free = torch.cat([o["mask"] for o in rec["x"]])[i].sum(1) > 1
        adv = (expected(y) - expected(prob[:-1])).flatten()[i]
        require(free.any().item(), "本轮没有自由决策")
        adv = (adv - adv[free].mean()) / (adv[free].std(unbiased=False) + 1e-6)  # 在抽样之前归一，尺度不随抽样变
        rows, turns = len(i), int(free.sum())
        # 胜负已定的局面占三成多，优势信号不到 4%，只留一部分。只看学习方自己的估值来挑：掺进对方的估值会让价值目标有偏
        own = raw[:-1].softmax(-1)
        own = (own[..., 0] + own[..., 1] / 2).flatten()[i]
        edge = P["settled"]["edge"]
        pick = ((own > edge) & (own < 1 - edge)) | (torch.rand(rows, device=dev) < P["settled"]["keep"])
        if not (free & pick).any().item():
            pick = free.clone()  # 极小测试批可能被抽空
        logp = torch.cat(rec["logp"])[i]
        entropy_sum = (-(logp.exp()*logp).sum(1)*free).sum().item()
        i, free, adv = i[pick], free[pick], adv[pick]
        x = {k: torch.cat([o.pop(k) for o in rec["x"]])[i] for k in list(rec["x"][0])}  # 边拼边放掉原始样本
        old = logp[pick]
        a = flat("action").flatten().long()[i]
        return dict(x=x, old=old, a=a, y=y.flatten(0, 1)[i], free=free, adv=adv,
                    guess=flat("guess").flatten().long()[i], member=flat("member").flatten(0, 1)[i].float(), kit=flat("kit").flatten(0, 1)[i], swap=flat("swap").flatten().long()[i], truth=flat("truth").flatten(0, 1)[i], seats=r.numel(), rows=rows, turns=turns, entropy_sum=entropy_sum)

    @torch.no_grad()
    def drift(self, d):
        """更新前后策略的 KL，随机抽约四批样本估计。"""
        i = torch.randperm(len(d["a"]), device=self.dev)[:16384]
        now = torch.cat([forward(self.fast, select(d["x"], j), aux=True)[0] for j in self.batches(i, self.micro)])[: len(i)]
        old = d["old"][i]
        v = (old.exp() * (old - now)).sum(1)[d["free"][i]].mean().item()
        require(np.isfinite(v), "KL 非有限值")
        return max(0.0, v)

    def batches(self, order, size):
        """切成同样大小的批，最后一批用开头的样本补齐，免得反复编译。"""
        short = -len(order) % size
        return torch.cat([order, order.repeat(-(-short // len(order)))[:short]]).split(size)

    def loss(self, d, i, entropy_w, floor_w):
        """权重每批都变，要以张量传入：写成数字会被编译成常数，每批重编一次。"""
        b = {k: select(v, i) if k == "x" else v[i] for k, v in d.items() if k == "x" or torch.is_tensor(v)}
        w = [v if torch.is_tensor(v) else torch.tensor(float(v), device=self.dev) for v in (entropy_w, floor_w)]
        return self.whole(b, *w)

    def measure(self, d, entropy_w, floor_w):
        x = d["x"]
        lp, v, guess, member, seen, swap, kit, rest, body, left, trait, there = forward(self.net, x, aux=True)
        ratio = (lp - d["old"]).gather(1, d["a"][:, None]).squeeze(1).exp()
        clip = ratio.clamp(1 - P["clip"], 1 + P["clip"])
        w = d["free"].float()
        w = w / w.sum().clamp_min(1)
        gain = (w * torch.minimum(ratio * d["adv"], clip * d["adv"])).sum()
        entropy = (-(lp.exp() * lp).sum(1) * w).sum()
        ok = x["mask"].bool()
        legal = ok.sum(1).clamp_min(1)
        cold = ((-lp.masked_fill(~ok, 0).sum(1) / legal - legal.log()) * w).sum()  # KL(均匀‖策略)：让冷门合法动作别掉到永远试不到
        ce = F.cross_entropy(v.float(), d["y"])
        t = d["guess"]
        g = F.cross_entropy(guess, t, ignore_index=-100, reduction="sum") / (t != -100).sum().clamp_min(1)
        hidden = 1 - seen
        m = (F.binary_cross_entropy_with_logits(member, d["member"], reduction="none") * hidden).sum() / hidden.sum().clamp_min(1)
        t = d["swap"]
        known = (t != -100).sum().clamp_min(1)
        c = F.cross_entropy(swap, t, ignore_index=-100, reduction="sum") / known
        hit = (swap.argmax(1) == t).sum() / known
        bits = d["kit"][: len(kit), :, None]  # -1 是没出战的候选，不知道它的配招，不作标签
        rest = (rest & (bits >= 0)).float()
        has = (bits >> torch.arange(kit.size(-1), device=self.dev) & 1).float()
        s = (F.binary_cross_entropy_with_logits(kit, has, reduction="none") * rest).sum() / rest.sum().clamp_min(1)
        b, body_err, pp_err, trait_hit = self.belief(x, d["truth"].float(), body, left, trait)
        b = b + (F.binary_cross_entropy_with_logits(there, d["member"], reduction="none") * hidden).sum() / hidden.sum().clamp_min(1)
        total = -gain + P["belief"] * b + P["value"] * ce - entropy_w * entropy + P["guess"] * g + P["member"] * m + P["kit"] * s + P["swap"] * c + floor_w * cold
        return total, torch.stack([total, ce, entropy, ((ratio != clip) * w).sum(), g, m, cold, s, c, hit, body_err, pp_err, trait_hit]).detach()

    def belief(self, x, truth, body, left, trait):
        """对手最大体力、面板、剩余 PP 的估计：数值用绝对误差，另一半输出学“这次大概会差多少”。"""
        id_ = x["pet_id"][:, 1, :, 0].long() + 1
        known = (x["pet"][:, 1, :, 1] > 0) & (id_ > 0) & (truth[..., 0] > 0)
        unit = truth.new_tensor([2.0, 1, 1, 1, 1, 1])  # 体力以千计，图鉴面板以 500 计
        y = (truth[..., :6].clamp(min=1e-3) * unit / self.net.panel[id_][..., :6].clamp(min=1e-3)).log() - self.net.belief.usual
        known = (known & (y.abs().amax(-1) < 1.5))[..., None].float()
        gap = (body[..., :6] - y).abs()
        n = known.sum().clamp_min(1) * 6
        a = ((gap + (body[..., 6:] - gap.detach()).abs()) * known).sum() / n
        seen = (x["sk"][:, 1, ..., 0] > 0).float() * (x["pet"][:, 1, :, 3:4] == 0)
        off = (left[..., 0] - truth[..., 6:11]).abs()
        m = seen.sum().clamp_min(1)
        c = ((off + (left[..., 1] - off.detach()).abs()) * seen).sum() / m
        kind = truth[..., 11].long().clamp(0, trait.size(-1) - 1)
        t = (F.cross_entropy(trait.flatten(0, 1), kind.flatten(), reduction="none").view_as(kind)[..., None] * known).sum() / (n / 6)
        right = ((trait.argmax(-1) == kind)[..., None] * known).sum() / (n / 6)
        return a + c + 0.2 * t, (gap * known).sum() / n, (off * seen).sum() / m * 10, right

    def update(self, rec, last, steps=0):
        """各进程先算好自己的目标，再把样本交给同卡的学习进程；其余进程等它学完。"""
        d = self.prepare(rec, last)
        if dist.PER > 1:  # 一卡多进程显存紧，原始记录用完就放
            rec.clear()
        parts = dist.hand(d)
        if parts is None:
            return dist.tell()
        d = self.join(parts)
        del parts
        return dist.tell(self.learn(d, steps))

    def join(self, parts):
        """同卡各进程的样本合成一批，另存一份，合完就不再占用对方的显存。"""
        d = parts[0]
        if len(parts) == 1:
            return d
        return {k: {j: torch.cat([p["x"][j] for p in parts]) for j in d["x"]} if k == "x" else sum(p[k] for p in parts) if k in ("seats", "rows", "turns", "entropy_sum") else torch.cat([p[k] for p in parts]) for k in d}

    def learn(self, d, steps):
        saved = copy.deepcopy(self.state())
        now = plan(steps)
        fixed_before = self.probe_logp()
        n, nums, norms, kl = len(d["a"]), [], [], []
        total_n = dist.reduce((n,), leads=True)[0]  # batch 是每张卡的份量，各卡切成同样多批，步调才一致
        least = int(dist.reduce((-(-n // self.micro),), "min", leads=True)[0])
        self.top = now["top"]
        self.lr = self.lr  # 上限每批都在降，先截一次
        used = self.lr
        weights = [torch.tensor(now[q], device=self.dev, dtype=torch.float32) for q in ("entropy", "floor")]
        k = min(least, max(1, round(total_n / dist.CARDS / self.batch)))
        for _ in range(P["epochs"]):
            blocks = self.batches(torch.randperm(n, device=self.dev), self.micro)  # 只补齐到小份的倍数，再均分成 k 批，免得末批大半是重复样本
            for part in np.array_split(np.arange(len(blocks)), k):
                self.opt.zero_grad(set_to_none=True)
                parts = [blocks[j] for j in part]
                for j in parts:
                    total, row = self.loss(d, j, *weights)
                    (total / len(parts)).backward()
                    nums.append(row)
                    pace()
                dist.average(self.net)
                norms.append(torch.nn.utils.clip_grad_norm_(self.net.parameters(), P["grad_clip"], error_if_nonfinite=True))
                self.opt.step()
                src = [p.detach() for p in self.net.parameters()]
                torch._foreach_lerp_(list(self.avg.parameters()), src, 1 - P["average"])
                torch._foreach_lerp_(list(self.slow.parameters()), src, 1 - now["average"])
            kl.append(dist.mean((self.drift(d),))[0])
            if kl[-1] > P["kl_stop"]:
                break
        rollback = kl[-1] > P["kl_rollback"]
        if rollback:
            self.load(saved)
            self.lr = used / 2
        elif kl[-1] > 1.2 * P["kl_target"]:
            self.lr = used / 1.15
        elif kl[-1] < P["kl_target"] / 1.2:
            self.lr = used * 1.05
        m = dist.mean(torch.stack(nums).mean(0).tolist())
        n, rows, turns, seats = (int(v) for v in dist.reduce((n, d["rows"], d["turns"], d["seats"]), leads=True))
        learned_free, ent = dist.reduce((d["free"].sum().item(), d["entropy_sum"]), leads=True)
        fixed_kl = None
        if fixed_before is not None:
            diff = fixed_before - self.probe_logp()
            fixed_kl = dist.mean([(fixed_before.exp() * diff).sum(1).mean().item()])[0]
            require(np.isfinite(fixed_kl), "固定样本 KL 非有限值")
            fixed_kl = max(0., fixed_kl)
        require(np.isfinite(m).all() and np.isfinite(ent), "训练统计非有限值")
        return dict(
            valid=0 if rollback else turns, collected=turns, forced=rows - turns, frozen=seats - rows, learned=n,  # 步数仍按抽样前的有效决策数算，和以前可比
            entropy_all=ent/turns, learned_free=int(learned_free), fixed_kl=fixed_kl, short_average=P["average"],
            optimizer_steps=0 if rollback else len(norms), actual_batch=n/k,
            kl=kl[-1], kl_epochs=kl, kl_target=P["kl_target"], rollback=rollback, early=len(kl) < P["epochs"], lr=used, entropy_weight=now["entropy"], floor_weight=now["floor"], average=now["average"],
            loss=m[0], wdl_ce=m[1], entropy=m[2], clip_fraction=m[3], guess_ce=m[4], member_bce=m[5], cold=m[6], kit_bce=m[7], swap_ce=m[8], swap_hit=m[9], body_err=m[10], pp_err=m[11], trait_hit=m[12], grad=float(torch.stack(norms).max()),
        )
