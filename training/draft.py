"""选人网络：看双方 12 只背包，依次决定禁 3 只、首发、2～6 号位。和对战网络分开训练，词表从对战网络抄来当初值。

先后有意义：选的顺序就是出战位置，首发是 1 号位。薇尔诗看相邻、隔位、首末位，帝皇之戎看自己是不是首发。

规则：双方各自暗选，3 个禁用都定了才一起公开；首发和出阵也看不到对方选了谁。对手只看得到带了哪些精灵，看不到配装。
选人和出招一样按概率抽，不取最大：这一步本质是猜拳，固定选法会被针对。
学习信号：这一局的胜负，与对战网络在开局时（双方合起来）的胜率估计按比例混合，后者噪声小得多。
"""

import copy

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import dist
from .data import C, require, se
from .net import ITEMS, Block, mlp, souls
from .throttle import pace

D = C["draft"]
BANS, STEPS = 3, 9  # 第 0～2 步禁用，第 3 步首发，第 4～8 步依次是 2～6 号位
VOCAB = ("pet", "ty", "sm", "gear", "skill", "effect", "compose", "dex_in", *(("when", "cond", "what", "clause") if ITEMS is not None else ()))  # 从对战网络抄的部分，学得慢一些
TABLES = ("static", "stype", "panel", "dex", "moves5", "chart", "parts", "args", *(("clauses", "amounts") if ITEMS is not None else ()))  # 引擎静态表，不进检查点
_skill = se.skill_table()[:, 0].astype(np.int64)
_pet = se.pet_table()[:, 0].astype(np.int64)
_ORDER = {k: (np.sort(t), np.argsort(t)) for k, t in (("skill", _skill), ("pet", _pet))}


def index(kind, ids):
    """游戏编号 → 词表下标（0 是未知，所以加 1）。"""
    key, at = _ORDER[kind]
    i = np.searchsorted(key, ids).clip(0, len(key) - 1)
    require((key[i] == ids).all(), f"{kind} 编号不在引擎表里")
    return at[i] + 1


def pack(specs):
    """背包配装 [...,12,36] → 自己一方的输入 [...,12,15]：精灵、5 技能、六维、形态与魂印标记、套装、称号。"""
    return np.concatenate(
        [index("pet", specs[..., :1]), index("skill", specs[..., 1:6]), specs[..., 6:12], specs[..., 20:21], specs[..., 21:23] + 1], -1
    ).astype(np.int32)


class Draft(nn.Module):
    def __init__(self, base):
        super().__init__()
        d, layers, heads = D["d"], D["layers"], D["heads"]
        for k in VOCAB:
            setattr(self, k, copy.deepcopy(getattr(base, k)))
        for k in TABLES:
            self.register_buffer(k, getattr(base, k).clone(), persistent=False)
        self.move_in = mlp(32 + 11 + 16, 96)
        self.own_in, self.foe_in = nn.Linear(3 * 96 + 7, d), nn.Linear(96, d)
        self.gear_in, self.step = nn.Linear(16, d), nn.Embedding(STEPS, d)
        self.mark = nn.Parameter(torch.zeros(2, d))  # 我方被禁、对方被我禁
        self.seat = nn.Parameter(torch.randn(6, d) * 0.02)  # 已经排在几号位
        self.pair = nn.Sequential(nn.Linear(3, 32), nn.SiLU(), nn.Linear(32, 2 * heads))
        self.blocks = nn.ModuleList(Block(d, heads) for _ in range(layers))
        self.norm = nn.LayerNorm(d)
        self.ban, self.lead, self.pick = (nn.Linear(d, 1) for _ in range(3))
        self.value = nn.Sequential(nn.Linear(d, 64), nn.SiLU(), nn.Linear(64, 1))
        self.requires_grad_(True)
        with torch.no_grad():
            for h in (self.ban, self.lead, self.pick, self.value[-1], self.pair[-1]):
                h.weight.zero_()
                h.bias.zero_()

    def encode(self, own, foe):
        """整个选人过程不变的部分。own [S,12,15]，foe [S,12]（词表下标）。"""
        own, foe = own.long(), foe.long()
        x = self.compose(torch.cat([self.effect(self.parts), self.args], -1)) * (self.parts > 0)[..., None]
        table = self.skill.weight + x.sum(1)
        skill = lambda i: F.embedding(i, table, padding_idx=0)
        marks = souls(self)
        sm = lambda i: F.embedding(i, marks, padding_idx=0)

        def dex(i):
            e = self.dex[i]
            return self.dex_in(torch.cat([self.pet(i), self.ty(e[..., 0]), sm(e[..., 1]), sm(e[..., 2]), self.panel[i], skill(self.moves5[i]).mean(-2)], -1))

        pet, sk = own[..., 0], own[..., 1:6]
        m = self.move_in(torch.cat([skill(sk), self.static[sk], self.ty(self.stype[sk])], -1))
        stat = torch.cat([own[..., 6:12] / 500, own[..., 12:13]], -1)
        me = self.own_in(torch.cat([dex(pet), m.mean(-2), m.amax(-2), stat], -1))
        you = self.foe_in(dex(foe))
        head = self.gear_in(self.gear(own[:, 0, 13:15]).flatten(1))

        # 克制：我的招打它、它的本系打我、它的推荐配招打我
        mine, his = self.dex[pet][..., 0], self.dex[foe][..., 0]
        power = lambda i: self.static[i][..., 10:11]
        hit = (self.chart[self.stype[sk][..., None], his[:, None, None]] * power(sk)).amax(2)
        stab = self.chart[his[:, None], mine[..., None]]
        k = self.moves5[foe]
        back = (self.chart[self.stype[k][..., None], mine[:, None, None]] * power(k)).amax(2).transpose(1, 2)
        u, w = self.pair(torch.stack([hit, stab, back], -1)).permute(0, 3, 1, 2).chunk(2, 1)
        bias = u.new_zeros(len(own), u.size(1), 25, 25)
        bias[:, :, 1:13, 13:] = u
        bias[:, :, 13:, 1:13] = w.transpose(2, 3)
        return me, you, head, bias

    def decide(self, enc, act, lost, t):
        """第 t 步的选择。act [B,9] 只用前 t 个；lost [B,12] 是我方被禁的，禁用阶段还不知道。返回 12 个候选的对数概率和胜率估计。"""
        me, you, head, bias = enc
        done = torch.arange(STEPS, device=t.device) < t[:, None]
        banned = torch.zeros(len(t), 12, device=t.device).scatter_add_(1, act[:, :BANS].long(), done[:, :BANS].float())
        seat = torch.zeros(len(t), 12, 6, device=t.device).scatter_(1, act[:, None, BANS:].long(), done[:, None, BANS:].float())
        gone = lost.float() * (t >= BANS)[:, None]
        me = me + gone[..., None] * self.mark[0] + seat @ self.seat
        z = torch.cat([(head + self.step(t))[:, None], me, you + banned[..., None] * self.mark[1]], 1)
        with torch.autocast("cuda", torch.bfloat16, enabled=z.is_cuda):  # 只有主干用半精度，打分保持全精度
            for layer in self.blocks:
                z = layer(z, bias)
        z = self.norm(z.float())
        mine = torch.where((t == BANS)[:, None, None], self.lead(z[:, 1:13]), self.pick(z[:, 1:13]))[..., 0]
        early = (t < BANS)[:, None]
        logit = torch.where(early, self.ban(z[:, 13:])[..., 0], mine).float()
        free = torch.where(early, banned == 0, gone + seat.sum(-1) == 0)
        return logit.masked_fill(~free, -1e9).log_softmax(-1), self.value(z[:, 0]).float()[..., 0]

    @torch.no_grad()
    def roll(self, own, foe, act, lost, steps, noise, focused=False):
        """按概率依次选，就地写进 act，返回各步的对数概率 [S,9]。noise [S,9,12] 是 Gumbel 噪声。"""
        return self.roll_encoded(self.encode(own, foe), act, lost, steps, noise, focused)

    @torch.no_grad()
    def roll_encoded(self, enc, act, lost, steps, noise, focused):
        out = torch.zeros(len(act), STEPS, device=act.device)
        for t in steps:
            lp = self.decide(enc, act, lost, torch.full((len(act),), t, device=act.device))[0]
            if focused:
                lp = continuation_logits(lp)
            a = (lp + noise[:, t]).argmax(1, keepdim=True)
            act[:, t : t + 1] = a
            out[:, t : t + 1] = lp.gather(1, a)
        return out


def continuation_logits(lp, value=None):
    """收窄动作采样分布。截断到最高概率的 1/3，再平方抽样。战斗胜率 ≥90% 时取首选。"""
    keep = lp >= lp.amax(1, keepdim=True) - 1.0986122886681098
    if value is not None:
        top = torch.arange(lp.shape[1], device=lp.device) == lp.argmax(1, keepdim=True)
        keep = torch.where(value.float().softmax(1)[:, :1] >= .9, top, keep)
    return (2 * lp).masked_fill(~keep, -1e9)


@torch.no_grad()
def play(lib, rows, who, rng, specs=None, focused=False, force=None):
    """走完 K 局的禁用和出战顺序。rows [K,2] 是双方在队伍库里的行；who[k][s] 是那一方用的选人网络，None 为旧规则。specs [2K,12,36] 给出时代替队伍库里的配装（临时换进少见精灵）。
    返回 (每局双方的名单, 每局双方的学习样本，旧规则选的为 None)。"""
    me = np.asarray(rows).reshape(-1)
    n = len(me)
    you = np.arange(n) ^ 1  # 第 2k、2k+1 行是同一局的双方
    nets = [x for pair in who for x in pair]
    act, logp, lost = np.zeros((n, STEPS), np.int64), np.zeros((n, STEPS), np.float32), np.zeros((n, 12), bool)
    specs = lib.specs[me] if specs is None else specs
    own = pack(specs)
    foe = own[you, :, 0]
    noise = rng.gumbel(size=(n, STEPS, 12)).astype(np.float32)
    groups = {}
    for i, x in enumerate(nets):
        groups.setdefault(id(x), (x, []))[1].append(i)
    groups = [(x, np.array(i)) for x, i in groups.values()]

    # 背包在禁用和出战两个阶段完全相同，复用同一次编码、同一组噪声。
    encoded = {}
    def phase(steps):
        for net, i in groups:
            if net is None:
                continue
            put = lambda a: torch.from_numpy(a[i]).to(net.mark.device)
            if steps[0] == 0:
                encoded[id(net)] = net.encode(put(own), put(foe)), put(act), put(noise)
            enc, a, g = encoded[id(net)]
            lp = net.roll_encoded(enc, a, put(lost), steps, g, focused).cpu().numpy()
            act[i], logp[i, steps[0] : steps[-1] + 1] = a.cpu().numpy(), lp[:, steps[0] : steps[-1] + 1]

    phase(range(BANS))
    for i in range(n):
        if nets[i] is None:
            act[i, :BANS] = lib.ban(me[you[i]], rng)
    lost[you[:, None], act[:, :BANS]] = True
    phase(range(BANS, STEPS))
    keep = [np.flatnonzero(~x) for x in lost]
    for i in range(n):
        if nets[i] is None:
            act[i, BANS:] = lib.pick(me[i], keep[i], rng)
            at = (force or {}).get(i)
            if at and not lost[i, at].any():
                act[i, BANS:] = [*at, *(k for k in act[i, BANS:] if k not in at)][: STEPS - BANS]
    sides = [lib.side(me[i], keep[i], np.flatnonzero(lost[i]), act[i, BANS:], rng, specs[i]) for i in range(n)]
    t = torch.from_numpy
    row = lambda i: None if nets[i] is None else dict(own=t(own[i].copy()), foe=t(foe[i].copy()), lost=t(lost[i].copy()), act=t(act[i].astype(np.int8)), logp=t(logp[i].copy()))
    data = [row(i) for i in range(n)]
    return list(zip(sides[::2], sides[1::2])), list(zip(data[::2], data[1::2]))


class Drafter:
    """选人网络的学习器：小批量 PPO，每批对战数据到手就学一次。"""

    def __init__(self, dev, base):
        self.dev, self.bag, self.began, self.updates, self.old = dev, [], None, 0, {}
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(5)
            self.net = Draft(base).to(dev)
        self.avg = copy.deepcopy(self.net).requires_grad_(False)
        slow = [p for n, p in self.net.named_parameters() if n.split(".")[0] in VOCAB]
        fast = [p for n, p in self.net.named_parameters() if n.split(".")[0] not in VOCAB]
        self.opt = torch.optim.AdamW([dict(params=fast, scale=1.0), dict(params=slow, scale=D["vocab"])], lr=D["lr"], eps=1e-5, weight_decay=0.01)
        self.lr = D["lr"]

    @property
    def lr(self):
        return self.opt.param_groups[0]["lr"]

    @lr.setter
    def lr(self, v):
        for g in self.opt.param_groups:
            g["lr"] = float(np.clip(v, D["lr_min"], D["lr_max"])) * g["scale"]

    def adopt(self, base):
        """第一次开始学选人：词表抄对战网络当前的。"""
        for net in (self.net, self.avg):
            for k in VOCAB:
                getattr(net, k).load_state_dict(getattr(base, k).state_dict())

    def state(self):
        return dict(model=self.net.state_dict(), avg=self.avg.state_dict(), opt=self.opt.state_dict(), bag=self.bag, began=self.began, updates=self.updates)

    def load(self, s):
        self.net.load_state_dict(s["model"])
        self.avg.load_state_dict(s["avg"])
        if s["opt"]:  # 换引擎后词表变长，动量从零开始
            self.opt.load_state_dict(s["opt"])
        self.bag, self.began, self.updates = list(s["bag"]), s["began"], s["updates"]

    def version(self, name, state):
        """历史版本的选人网络；那时还没有就返回 None，按旧规则选。"""
        if state is None:
            return None
        if name not in self.old:
            self.old[name] = self.frozen(state)
        return self.old[name]

    def frozen(self, state):
        net = copy.deepcopy(self.avg)
        net.load_state_dict(state)
        return net

    def forget(self, live):
        self.old = {k: v for k, v in self.old.items() if k in live}

    def add(self, sample, score, guess):
        """一方打完一局。score 胜 1 平 ½ 负 0；guess 是对战网络在开局时的胜率估计。"""
        self.bag.append({**sample, "score": torch.tensor(D["open"] * guess + (1 - D["open"]) * score)})

    def loss(self, b, i, adv, y):
        n = len(i)
        enc = self.net.encode(b["own"][i], b["foe"][i])
        enc = [x.repeat_interleave(STEPS, 0) for x in enc]
        t = torch.arange(STEPS, device=self.dev).repeat(n)
        lp, v = self.net.decide(enc, b["act"][i].repeat_interleave(STEPS, 0), b["lost"][i].repeat_interleave(STEPS, 0), t)
        logp = lp.gather(1, b["act"][i].long().reshape(-1, 1)).view(n, STEPS)
        ent = -(lp.exp() * lp.clamp_min(-50)).sum(1).view(n, STEPS)
        ratio = (logp - b["logp"][i]).exp()
        gain = torch.minimum(ratio * adv[i], ratio.clamp(1 - D["clip"], 1 + D["clip"]) * adv[i]).mean()
        ce = F.binary_cross_entropy_with_logits(v.view(n, STEPS), y[i])
        return -gain + D["value"] * ce - D["entropy"] * ent.mean(), torch.stack([ce, ent[:, :3].mean(), ent[:, 3].mean(), ent[:, 4:].mean()]).detach()

    @torch.no_grad()
    def look(self, b):
        """当前网络对这批样本的 (对数概率, 胜率)。"""
        out = []
        for i in torch.arange(len(b["act"]), device=self.dev).split(1024):
            n = len(i)
            enc = [x.repeat_interleave(STEPS, 0) for x in self.net.encode(b["own"][i], b["foe"][i])]
            lp, v = self.net.decide(enc, b["act"][i].repeat_interleave(STEPS, 0), b["lost"][i].repeat_interleave(STEPS, 0), torch.arange(STEPS, device=self.dev).repeat(n))
            out.append((lp.gather(1, b["act"][i].long().reshape(-1, 1)).view(n, STEPS), v.sigmoid().view(n, STEPS)))
        return [torch.cat(x) for x in zip(*out)]

    def update(self, steps=0):
        give = self.give(steps)
        if give is None:
            return None
        parts = dist.hand(give)
        return dist.tell(self.learn(self.join(parts)) if parts else None)

    def join(self, parts):
        return {k: torch.cat([p[k] for p in parts]).to(self.dev) for k in parts[0]}

    def give(self, steps=0):
        """样本攒够就交出来，不够返回 None。各进程结论一致；只管学习的进程没有样本，返回空字典。"""
        if dist.reduce((len(self.bag) if dist.ACTS else 1e9,), "min")[0] * (len(dist.ACTORS) // dist.CARDS) < D["least"]:
            return None
        if self.began is None:
            self.began = steps
        self.updates += 1
        bag, self.bag = self.bag, []
        return {k: torch.stack([x[k] for x in bag]) for k in bag[0]} if bag else {}

    def learn(self, b):
        n = len(b["act"])
        v = self.look(b)[1]
        delta = torch.cat([v[:, 1:], b["score"][:, None].float()], 1) - v
        adv, run = torch.zeros_like(v), 0
        for t in reversed(range(STEPS)):  # 中间没有回报，折扣 1
            run = delta[:, t] + D["lam"] * run
            adv[:, t] = run
        y = (adv + v).clamp(0, 1)
        adv = (adv - adv.mean(0)) / (adv.std() + 1e-6)
        parts = max(1, round(dist.mean((n,))[0] / D["batch"]))
        saved = copy.deepcopy(dict(model=self.net.state_dict(), avg=self.avg.state_dict(), opt=self.opt.state_dict()))
        used, rows = self.lr, []
        for _ in range(D["epochs"]):
            for i in torch.randperm(n).to(self.dev).tensor_split(parts):
                loss, row = self.loss(b, i, adv, y)
                self.opt.zero_grad(set_to_none=True)
                loss.backward()
                pace()
                dist.average(self.net)
                torch.nn.utils.clip_grad_norm_(self.net.parameters(), 0.5, error_if_nonfinite=True)
                self.opt.step()
                torch._foreach_lerp_(list(self.avg.parameters()), [p.detach() for p in self.net.parameters()], 1 - D["average"])
                rows.append(row)
        d = self.look(b)[0] - b["logp"]
        kl = dist.mean((float((d.exp() - 1 - d).mean()),))[0]
        rollback = not kl < D["kl_rollback"]
        if rollback:
            self.net.load_state_dict(saved["model"])
            self.avg.load_state_dict(saved["avg"])
            self.opt.load_state_dict(saved["opt"])
            self.lr = used / 2
        elif kl > 1.5 * D["kl_target"]:
            self.lr = used / 1.2
        elif kl < D["kl_target"] / 1.5:
            self.lr = used * 1.05
        ce, ban, lead, pick, score, spread = dist.mean([*torch.stack(rows).mean(0).tolist(), float(b["score"].mean()), float(v[:, -1].std())])
        n = int(dist.reduce((n,), leads=True)[0])
        return dict(sides=n, kl=kl, lr=used, rollback=rollback, ce=ce, ban=ban, lead=lead, pick=pick, score=score, spread=spread)
