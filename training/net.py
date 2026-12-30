"""战斗网络。29 个输入单元：全局 1、己方 6、对手候选 9、在场招式 5、最近公开事件 8。

对手 9 只候选共用一个打分器、没有位置编码；亮相过的再叠上实际状态和整局记忆。
己方每只与对手每只候选之间另有一条克制关系，作为注意力偏置。
主干中段先估一遍对手看不到的东西（没亮出的配招、剩余 PP、最大体力、攻防速），连同“有多不确定”再送回去给后半段用。
辅助头：预测对手这一步的动作类别、要换就换上哪一只、哪些候选真的在出战名单里。
"""

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import clues
from .data import L, require, se
from .memory import EV, K, M, MS

T = 1 + 6 + 9 + 5 + K
SORT = json.loads((Path(__file__).parent / "data/fx_sort.json").read_text())  # 效果编号: [[第几个参数是种类, 0 异常编号 / 1 幕的颜色 / 2 系别 / 3 二选一之类的小编号 / 4 位掩码], ...]，最多两个
KINDS = 5  # 对手动作类别：攻击、属性、换人、用药、其他
EXTRA = ("swap",)  # 只在训练时用的预测头，推理文件不导出这部分
GROWN = {"cand_in.weight": 2, "belief.clue.0.weight": 4, "belief.slot.weight": 1}  # 2026-12-30 起在末尾加了几列的输入层，旧权重补 0 后输出不变
LATER = ("kit", "swap", "belief")  # 后来加的模块，旧文件里没有，补上不改变输出的初值
TRAITS = 24  # 养成特性的种类数，留了余量
MIDDLE = 3  # 第几层之后估计对手的隐藏量


def items(most=14):
    """每个魂印拆出的条目 [NSM+1, most, 4+8]：时机、条件一、条件二、动作（都加 1，0 为空），后面是各参数。没看懂的条目不放。"""
    if not hasattr(se, "soulmark_items"):
        return None
    out = np.zeros((L.N_SOULMARK + 1, most, 12), np.int32)
    for k, rows in se.soulmark_items().items():
        rows = [r for r in rows if r[5] != 127][:most]
        for j, (t, c1, p1, c2, p2, act, a, b, dur, pct, ref, step, cap, lim) in enumerate(rows):
            out[k + 1, j] = t + 1, c1 + 1, c2 + 1, act + 1, p1, p2, *(max(-500, min(500, x)) for x in (a, b)), dur * 10, pct, min(cap, 500), lim * 10
    return out


ITEMS = items()


def souls(net):
    if ITEMS is None:
        return net.sm.weight
    c = net.clauses
    x = net.clause(torch.cat([net.when(c[..., 0]), net.cond(c[..., 1]), net.cond(c[..., 2]), net.what(c[..., 3]), net.amounts], -1))
    return net.sm.weight + (x * (c[..., 3:] > 0)).sum(1)


def kit_pool():
    """每只精灵学得会的技能 [精灵数+1, W]（词表下标，0 为空位），以及它们是不是推荐配招。都是公开图鉴。"""
    at = {int(k): i + 1 for i, k in enumerate(se.skill_table()[:, 0])}
    rows, usual = [[]], [[]]
    for r in se.pet_table():
        four, five = se.learnable(int(r[0]), 1) if r[0] in se.PETS and r[0] else ([], [])
        ks = [k for k in dict.fromkeys(four + five) if k in at]
        best = {*se.default_moves(int(r[0]), 0), *se.default_moves(int(r[0]), 1)} if ks else ()
        rows.append([at[k] for k in ks])
        usual.append([k in best for k in ks])
    w = max(map(len, rows))
    pad = lambda x: np.array([[*r, *[0] * (w - len(r))] for r in x], np.int64)
    require(w < 63, "可学技能太多，一个整数装不下")
    return pad(rows), pad(usual)


POOL, USUAL = kit_pool()


def kit_bits(pets, skills):
    """带了技能池里的哪几个，按位记。pets [n]、skills [n,5] 都是词表下标。技能石不在池里，不记。"""
    return (POOL[pets][:, :, None] == skills[:, None, :]).any(-1) @ (1 << np.arange(POOL.shape[1], dtype=np.int64))


class Kit(nn.Module):
    """配招预测：候选单元和它学得会的每个技能配对打分。起点是“推荐配招多半带着，其余多半没带”。"""

    def __init__(self, d, w=32):
        super().__init__()
        self.query, self.key = nn.Linear(d, w), nn.Linear(32, w)
        self.prior = nn.Parameter(torch.tensor([-3.0, 4.5]))
        nn.init.zeros_(self.key.weight)
        nn.init.zeros_(self.key.bias)
        self.register_buffer("pool", torch.as_tensor(POOL), persistent=False)
        self.register_buffer("usual", torch.as_tensor(USUAL).float(), persistent=False)

    def forward(self, foe, cand, shown, table):
        """返回各技能的打分和“还没亮出来、值得猜”的标记 [B,9,W]。cand 候选编号，shown [B,9,5] 已亮出的技能。"""
        k = self.pool[cand]
        x = (F.embedding(k, self.key(table)) * self.query(foe)[:, :, None]).sum(-1).float() * 32**-0.5
        rest = (k > 0) & ~(k[..., None] == shown[:, :, None]).any(-1) & ((shown > 0).sum(-1, keepdim=True) < 5)
        return x + self.prior[0] + self.prior[1] * self.usual[cand], rest


    @torch.no_grad()
    def likely(self, foe, cand, shown, table):
        """送回主干用的摘要 [B,9,33]：没亮出的技能按带的概率加权求和，和大约还有几个没亮。与 forward 同一套打分，技能向量只取一次。"""
        k = self.pool[cand]
        x = F.embedding(k, table.to(foe.dtype))
        q = self.query(foe)
        score = (x @ (q @ self.key.weight.to(q.dtype))[..., None])[..., 0].float() + (q * self.key.bias).sum(-1, keepdim=True).float()
        score = score * 32**-0.5 + self.prior[0] + self.prior[1] * self.usual[cand]
        rest = (k > 0) & ~(k[..., None] == shown[:, :, None]).any(-1) & ((shown > 0).sum(-1, keepdim=True) < 5)
        odds = (score.sigmoid() * rest).to(x.dtype)
        return torch.cat([(odds[..., None, :] @ x)[..., 0, :], odds.sum(-1, keepdim=True)], -1)


def zero(m):
    nn.init.zeros_(m.weight)
    nn.init.zeros_(m.bias)
    return m


class Belief(nn.Module):
    """对手隐藏量的估计：依据怎么进来、怎么估、估完怎么送回去。凡是并进主干的那一层都从零起步，接上时不改变原来的输出。"""

    def __init__(self, d):
        super().__init__()
        self.clue = nn.Sequential(nn.Linear(23, 64), nn.SiLU(), zero(nn.Linear(64, d)))  # clues.py 的依据（前 18 格）+ 双方速度之比 + PP 同步和总缺口 4 格
        self.slot = zero(nn.Linear(6, 96))  # 每个技能：剩余 PP 估算 3 项、估计伤害、伤害占当前体力几成、按 PP 缺口附加的固定伤害
        self.race = zero(nn.Linear(1, d))  # 己方每只对对手在场那只的速度之比
        self.seat = zero(nn.Linear(6, d))  # 对手这只在背包第几位（圆点位置，公开）。薇尔诗、帝皇之戎这类看相邻位置
        self.norm = nn.LayerNorm(d)
        self.body = zero(nn.Linear(d, 12))  # 最大体力、攻防特攻特防速：相对常见培养的偏差，和各自的预计误差
        self.left, self.move = zero(nn.Linear(d, 2)), zero(nn.Linear(96, 2))  # 剩余 PP 的修正和预计误差
        self.trait, self.member = zero(nn.Linear(d, TRAITS)), zero(nn.Linear(d, 1))  # 特性是哪一种、这只候选在不在出战名单
        self.pp = nn.Sequential(nn.Linear(32 + 3, 64), nn.SiLU())
        self.back = nn.Sequential(nn.Linear(12 + 7 + 64 + TRAITS, 128), nn.SiLU(), zero(nn.Linear(128, d)))
        self.kit = zero(nn.Linear(32 + 2, d))
        part = [0, *(i for i in range(len(se.TYPES)))]
        self.register_buffer("stab", torch.as_tensor(clues.STAB)[part][:, part], persistent=False)
        self.register_buffer("usual", torch.as_tensor(clues.PRIOR), persistent=False)
        self.register_buffer("lack", F.pad(torch.as_tensor(clues.LACK), (0, 0, 1, 0)), persistent=False)
        self.register_buffer("full", F.pad(torch.as_tensor(clues.FULL), (1, 0)), persistent=False)

    def debt(self, p, sk, si, clue):
        """按 PP 缺口附加固定伤害的招（残戮砍杀等）这一下大约附加多少/1000 [B,2,6,5]：自己缺的是真值，对手缺的用推算。"""
        own = ((self.full[si[:, 0]] - sk[:, 0, ..., 2] * 10).clamp(min=0) * sk[:, 0, ..., 0]).sum(-1)
        gap, on = torch.stack([own, clue[..., 20] * 100], 1), p[..., 2]
        face = (gap * on).sum(2)[:, :, None, None].flip(1)
        hard = (p[..., 57] * on).sum(2)[:, :, None, None].flip(1)  # 对面在场那只的固伤抗性
        k = self.lack[si]
        x = k[..., 0] * (gap[..., None] + 1) + k[..., 1] * face
        return (x * (1 - hard) / 1000).clamp(max=4)

    def damage(self, p, ids, sk, st, panel, clue):
        """按公开信息估双方在场对打的伤害 [B,2,6,5,2]：点数/1000、占对面当前体力几成；以及速度之比（己方对其在场、对方对我在场）。

        自己的面板用真值，对手的用“常见培养 + 战斗里推出来的偏差”。固定伤害、额外倍率不算，网络自己会补。"""
        stage = lambda x: torch.where(x >= 0, (2 + x) / 2, 2 / (2 - x.clamp(max=0)))
        n = clue[..., 6:10] * 5
        off = F.pad(clue[..., 2:6] * n / (n + 1), (1, 1))  # 次数少的往常见值收
        off[..., 0] = clue[..., 0] * clue[..., 1] / (clue[..., 1] + 0.3)
        lo, hi, a, b = clue[..., 10:14].unbind(-1)
        off[..., 5] = torch.where(a > 0, lo.clamp(min=0), 0) + torch.where(b > 0, hi.clamp(max=0), 0)
        guess = panel[..., :6] * 500 * (self.usual + off).exp()  # [B,6,6]
        full = torch.cat([p[:, 0, :, 7:8] * 1000, p[:, 0, :, 18:23] * 500], -1)
        stat = torch.stack([full, guess], 1)
        level = stage((p[..., 12:17] * 6).round())
        real = stat[..., 1:] * level  # 场下的等级是 0
        on = p[..., 2:3]
        face = (real * on).sum(2, keepdim=True).flip(1)  # 对面在场那只
        hp = ((stat[..., 0] * p[..., 5]) * on[..., 0]).sum(2)[:, :, None, None].flip(1)
        phys = sk[..., 4]
        atk = torch.where(phys > 0, real[..., 0:1], real[..., 2:3])
        dfn = torch.where(phys > 0, face[..., 1:2], face[..., 3:4])
        x = (0.84 * sk[..., 7] * 200 * atk / dfn.clamp(min=1) + 2) * self.stab[st, ids[..., 1:2]] * sk[..., 8] * 4 * 0.925
        x = x * (sk[..., 7] > 0) * (hp > 0)
        race = (real[..., 4:5].clamp(min=1) / face[..., 4:5].clamp(min=1)).log().clamp(-1.5, 1.5) * (face[..., 4:5] > 0)
        return torch.stack([(x / 1000).clamp(max=4), (x / hp.clamp(min=1)).clamp(max=2)], -1), race

    def tell(self, p, panel, body, pp, sk, vec, trait):
        """估完的数整理成网络好读的样子 [B,6,d]：偏差和误差、绝对的最大体力/当前体力/面板、还剩哪些技能能用。"""
        real = panel[..., :6] * (self.usual + body[..., :6].clamp(-1, 1)).exp()
        now = real[..., :1] * p[:, 1, :, 5:6]
        x = self.pp(torch.cat([vec, pp], -1)) * sk[:, 1, ..., :1]
        return self.back(torch.cat([body, real, now, x.sum(2), trait.softmax(-1)], -1))


def mlp(a, b):
    return nn.Sequential(nn.Linear(a, b), nn.SiLU())


class Block(nn.Module):
    def __init__(self, d, heads):
        super().__init__()
        self.heads = heads
        self.n1, self.n2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.out = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.ff = nn.Sequential(nn.Linear(d, 3 * d), nn.GELU(), nn.Linear(3 * d, d))

    def forward(self, x, bias):
        b, t, d = x.shape
        q, k, v = self.qkv(self.n1(x)).view(b, t, 3, self.heads, -1).permute(2, 0, 3, 1, 4)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=bias.to(q.dtype))
        x = x + self.out(y.transpose(1, 2).reshape(b, t, d))
        return x + self.ff(self.n2(x))


class Net(nn.Module):
    def __init__(self, d=384, layers=6, heads=6):
        super().__init__()
        self.cfg = dict(d=d, layers=layers, heads=heads)
        emb = lambda n, w: nn.Embedding(n + 1, w, padding_idx=0)  # 编号 -1 → 0（未知）
        self.pet, self.ty = emb(L.N_PET, 32), emb(L.N_TYPE, 16)
        self.sm, self.tr, self.tz = emb(L.N_SOULMARK, 24), emb(368, 8), emb(32, 8)
        self.res, self.gear = emb(L.N_STATUS + 1, 8), emb(L.N_EQUIP, 8)
        self.skill, self.gem, self.effect = emb(L.N_SKILL, 32), emb(128, 8), emb(L.N_EFFECT, 24)
        # 有些持续效果的某个参数是“种类”（令对手进入哪种异常、涂蝶的幕是什么颜色），不能只当数字大小看：再加一个分类向量
        self.sort = emb(L.N_STATUS + L.N_TYPE + 24, 24)
        first = (0, L.N_STATUS, L.N_STATUS + 8, L.N_STATUS + L.N_TYPE + 8, L.N_STATUS + L.N_TYPE + 16)
        self.bits = first[4]
        at = torch.full((L.N_EFFECT + 2, 2, 2), -1)
        for k, v in SORT.items():
            for q, (j, kind) in enumerate(v):
                at[int(k) + 1, q] = torch.tensor([j, first[kind]])
        self.register_buffer("sort_at", at, persistent=False)
        self.beyond = nn.Linear(7, 24, bias=False)  # 参数超过 500 的部分（累计伤害之类）；原来的输入仍截在 ±500，不改旧网络的读数

        def fill(s, prefix, *_):  # 这两层之前的快照照样能用
            for k in ("sort", "beyond"):
                s.setdefault(f"{prefix}{k}.weight", torch.zeros_like(getattr(self, k).weight, device="cpu"))
            for h in LATER:
                for k, v in getattr(self, h).state_dict().items():
                    s.setdefault(f"{prefix}{h}.{k}", v)

        self._register_load_state_dict_pre_hook(fill)

        # 公开图鉴：技能静态量；精灵种族面板、推荐配招、魂印
        t = torch.as_tensor(se.skill_table(), dtype=torch.float32)
        scale = torch.tensor([20, 100, 1, 5, 16, 5, 9])
        cat = F.one_hot(t[:, 1].long().clamp(0, 2), 3)
        self.register_buffer("static", F.pad(torch.cat([t[:, 4:11] / scale, cat, t[:, 3:4] / 200], 1), (0, 0, 1, 0)))
        self.register_buffer("stype", F.pad(t[:, 2].long() + 1, (1, 0)))
        p = torch.as_tensor(se.pet_table()).long()
        self.register_buffer("panel", F.pad(torch.cat([p[:, 2:8], p[:, 16:22]], 1) / 500.0, (0, 0, 1, 0)))
        self.register_buffer("dex", F.pad(torch.stack([p[:, 1], p[:, 13], p[:, 14]], 1) + 1, (0, 0, 1, 0)))
        self.register_buffer("moves5", F.pad(p[:, 8:13] + 1, (0, 0, 1, 0)))
        self.register_buffer("chart", F.pad(torch.as_tensor(se.type_chart()), (1, 0, 1, 0), value=1.0) / 4)

        self.skill_in = mlp(L.OSK + 32 + 8 + 11 + 16 + 1 + MS, 96)
        self.fx_in = mlp(24 + 16, 48)
        self.soul_mod = nn.Linear(24, L.OCN)
        self.dex_in = mlp(32 + 16 + 24 + 24 + 12 + 32, 96)
        body = L.OP + 32 + 16 + 24 + L.OCN + 2 * 96 + 48 + M
        self.own_in = nn.Linear(body + 96 + 8 + 8 + 8 + 6, d)
        self.foe_in = nn.Linear(body, d)
        self.cand_in = nn.Linear(96 + 3 + 2, d)
        self.global_in = nn.Linear(L.OG + L.N_ACT + 32, d)
        self.move_in = nn.Linear(96 + 1, d)
        self.event_in = nn.Linear(2 * (32 + 32 + 32 + EV) + 1 + K, d)
        self.foe_res = nn.Linear(8, d)  # 对手各项抗性抗的是哪种异常
        self.skill_res = nn.Sequential(nn.Linear(96, 96), nn.SiLU(), nn.Linear(96, d))  # 逐个技能再过一层，不被均值和最大值抹平
        self.kind = nn.Parameter(torch.randn(5, d) * 0.02)
        self.pair = nn.Sequential(nn.Linear(4, 32), nn.SiLU(), nn.Linear(32, 2 * heads))

        self.blocks = nn.ModuleList(Block(d, heads) for _ in range(layers))
        self.norm = nn.LayerNorm(d)
        self.query = nn.Linear(3 * d, d)
        self.moves, self.move_ctx = nn.Linear(96, d), nn.Linear(d, d)
        self.switch, self.special = nn.Linear(d, d), nn.Linear(d, L.N_ACT - 11)  # 不出手、修、雷诺、龙、撤退、普通体力、普通活力
        self.value = nn.Sequential(nn.Linear(d, 128), nn.SiLU(), nn.Linear(128, 3))
        self.guess, self.member = nn.Linear(d, KINDS), nn.Linear(d, 1)
        self.scale = d**-0.5
        self.register_buffer("eye6", torch.eye(6))
        self.register_buffer("eyek", torch.eye(K))
        self.register_buffer("fifth", torch.tensor([0.0, 0, 0, 0, 1]))
        # 技能由哪些效果拼成：效果向量 + 参数 → 加到技能向量上。没见过的技能也能靠熟悉的效果认个大概
        e = torch.as_tensor(se.skill_effects())
        self.register_buffer("parts", F.pad(e[..., 0].long() + 1, (0, 0, 1, 0)))
        self.register_buffer("args", F.pad((e[..., 1:].float() / 100).clamp(-5, 5), (0, 0, 0, 0, 1, 0)))
        self.compose = nn.Sequential(nn.Linear(24 + 4, 48), nn.SiLU(), nn.Linear(48, 32))
        # 魂印同样拆成“什么时机、什么条件、做什么、多少”，加到魂印向量上。没见过的精灵也认得出弹伤、免异常、吸血这些
        if ITEMS is not None:
            self.register_buffer("clauses", torch.as_tensor(ITEMS[..., :4]).long())
            self.register_buffer("amounts", torch.as_tensor(ITEMS[..., 4:]).float() / 100)
            self.when, self.what = emb(32, 8), emb(128, 16)
            self.cond = emb(80, 8)
            self.clause = nn.Sequential(nn.Linear(8 + 2 * 8 + 16 + 8, 48), nn.SiLU(), nn.Linear(48, 24))
            with torch.no_grad():
                self.clause[-1].weight.zero_()
                self.clause[-1].bias.zero_()
        self.kit = Kit(d)  # 新的头只能往最后加：旧检查点的优化器状态按参数顺序对应
        self.swap = nn.Linear(d, 1)
        self.belief = Belief(d)
        with torch.no_grad():
            for h in (self.moves, self.move_ctx, self.switch, self.special):
                h.weight.mul_(0.1)
                h.bias.zero_()
            self.sort.weight.zero_()
            self.beyond.weight.zero_()
            for h in (self.value[-1], self.pair[-1], self.guess, self.member, self.swap, self.compose[-1], self.foe_res, self.skill_res[-1]):
                h.weight.zero_()
                h.bias.zero_()

    def effects(self, o, p):
        """在场/整队效果归到在场精灵，场下的按绑定槽归属。双方各自处理。"""
        f = o["fx"].float()
        i = o["fx_id"].long() + 1
        j, base = self.sort_at[i].unbind(-1)
        v = (f[..., 8:15].gather(-1, j.clamp(min=0)) * 100).round().long()  # 不知道时是 -1 → 0 号“未知”
        mask = base == self.bits
        kind = self.sort(torch.where((j >= 0) & (v >= 0) & ~mask, (v + base + 1).clamp(0, self.sort.num_embeddings - 1), 0)).sum(-2)
        on = (v[..., :1] >> torch.arange(8, device=v.device) & 1) * mask[..., :1]  # 位掩码（全队哪几只、哪几类）逐位相加
        kind = kind + on.to(kind.dtype) @ self.sort.weight[self.bits + 1 : self.bits + 9].to(kind.dtype)
        a = f[..., 8:15]
        kind = kind + self.beyond((a - a.clamp(-5, 5)).clamp(-45, 45) / 10)
        x = self.fx_in(torch.cat([f[..., :16].clamp(-5, 5), self.effect(i) + kind], -1)) * f[..., :1]
        ix = (f[..., 16] * 6).round().long()
        bind = self.eye6[(ix - 1).clamp(0, 5)]
        bind = torch.where((ix == 0)[..., None], p[:, :, None, :, 2], bind)
        return bind.transpose(2, 3) @ x

    def _load_from_state_dict(self, state, prefix, *rest):
        for name, more in GROWN.items():
            key = prefix + name
            value = state.get(key)
            rows, columns = self.get_parameter(name).shape
            if value is not None and value.shape == (rows, columns - more):
                state[key] = F.pad(value, (0, more))
        super()._load_from_state_dict(state, prefix, *rest)

    def skills(self):
        """全部技能的向量表 [N+1,32]。"""
        x = self.compose(torch.cat([self.effect(self.parts), self.args], -1)) * (self.parts > 0)[..., None]
        return self.skill.weight + x.sum(1)

    def souls(self):
        """全部魂印的向量表 [NSM+1,24]。"""
        return souls(self)

    def forward(self, o, aux=False):
        table, marks = self.skills(), self.souls()
        sm = lambda i: F.embedding(i, marks, padding_idx=0)
        skill = lambda i: F.embedding(i, table, padding_idx=0)
        p, ids = o["pet"].float(), o["pet_id"].long() + 1
        b = p.size(0)
        sk, si = o["sk"].float(), o["sk_id"].long() + 1
        own = p[..., 4:5]
        s = self.skill_in(
            torch.cat(
                [sk, skill(si), self.gem(o["gem_id"].long() + 1), self.static[si], self.ty(self.stype[si]),
                 (own * self.fifth)[..., None], o["msk"].float()], -1,
            )
        ) * sk[..., :1]
        with torch.autocast(p.device.type, enabled=False):
            clue = o["clue"].float()
            clue = F.pad(clue, (0, 22 - clue.size(-1)))  # 旧局面没有末 4 格
            hit, race = self.belief.damage(p, ids, sk, self.stype[si], self.panel[ids[:, 1, :, 0]], clue)
            hit = torch.cat([hit, self.belief.debt(p, sk, si, clue)[..., None]], -1)
        pp = o["pp"].float()
        s = s + self.belief.slot(torch.cat([F.pad(pp[:, None], (0, 0, 0, 0, 0, 0, 1, 0)), hit], -1)) * sk[..., :1]
        soul = sm(ids[..., 2])
        body = torch.cat(
            [p, self.pet(ids[..., 0]), self.ty(ids[..., 1]), soul,
             o["sm_cnt"].float() * (1 + self.soul_mod(soul).tanh()),
             s.mean(-2), s.amax(-2), self.effects(o, p), o["mem"].float()], -1,
        )

        def dex(i):
            e = self.dex[i]
            return self.dex_in(torch.cat([self.pet(i), self.ty(e[..., 0]), sm(e[..., 1]), sm(e[..., 2]),
                                          self.panel[i], skill(self.moves5[i]).mean(-2)], -1))

        rs, rs_foe = (self.res(ids[..., 5:11]) * p[..., 63:69, None]).sum(-2).unbind(1)
        each = (self.skill_res(s) * sk[..., :1]).sum(-2)
        mine = self.own_in(torch.cat([body[:, 0], dex(ids[:, 0, :, 0]), self.tr(ids[:, 0, :, 3]), self.tz(ids[:, 0, :, 4]),
                                      rs, self.eye6.expand(b, 6, 6)], -1)) + each[:, 0] + self.belief.race(race[:, 0])

        # 对手：9 只候选的图鉴信息 + 已亮相那几只的实际状态
        known = p[:, 1, :, 1:2]
        cmap = o["cmap"].long()
        at = cmap.clamp_min(0)[..., None]
        ci = o["cand"].long() + 1
        flag = torch.zeros(b, 9, 3, device=p.device).scatter_add_(
            1, at.expand(-1, -1, 3), torch.cat([known, p[:, 1, :, 2:4] * known], -1))
        aid = o["aid"].float() if "aid" in o else flag.new_zeros(b, 9, 2)  # 开局就公开在队里的；旧局面没有这一项
        foe = self.cand_in(torch.cat([dex(ci), flag, aid], -1))
        live = (self.foe_in(body[:, 1]) + self.foe_res(rs_foe) + each[:, 1] + self.belief.clue(torch.cat([clue[..., :18], race[:, 1], clue[..., 18:]], -1)) + self.belief.seat(self.eye6)) * known
        foe = foe.scatter_add(1, at.expand(-1, -1, foe.size(-1)), live.to(foe.dtype))

        m = o["mask"].float()
        g = self.global_in(torch.cat([o["g"].float(), m, self.gear(o["suit_id"].long() + 1).flatten(1)], -1))
        act = p[..., 2:3]
        skills = (s[:, 0] * act[:, 0, :, None]).sum(1)
        mv = self.move_in(torch.cat([skills, m[:, :5, None]], -1))
        e, ei = o["ev"].float(), o["ev_id"].long() + 1
        ev = self.event_in(torch.cat([self.pet(ei[..., 0]).flatten(2), skill(ei[..., 1]).flatten(2), self.pet(ei[..., 2]).flatten(2),
                                      e[..., :EV].flatten(2), e[:, :, 0, EV:], self.eyek.expand(b, K, K)], -1))
        k = self.kind
        z = torch.cat([g[:, None] + k[0], mine + k[1], foe + k[2], mv + k[3], ev + k[4]], 1)

        # 克制关系：己方各技能打候选、候选本系打己方、对手已露技能打己方
        st = self.stype[si]
        power = sk[..., 7] * sk[..., 0]
        ct, ot = self.dex[ci][..., 0], ids[:, 0, :, 1]
        hit = (self.chart[st[:, 0]][..., None, :].expand(-1, -1, -1, 9, -1).gather(-1, ct[:, None, None, :, None].expand(-1, 6, 5, -1, 1))[..., 0]
               * power[:, 0, ..., None]).amax(2)
        stab = self.chart[ct[:, None], ot[..., None]]
        back = (self.chart[st[:, 1]][..., None, :].expand(-1, -1, -1, 6, -1).gather(-1, ot[:, None, None, :, None].expand(-1, 6, 5, -1, 1))[..., 0]
                * power[:, 1, ..., None]).amax(2)
        seen = torch.zeros(b, 9, 6, device=p.device).scatter_add_(1, at.expand(-1, -1, 6), back * known)
        rel = self.pair(torch.stack([hit, stab, seen.transpose(1, 2), flag[..., 0][:, None].expand(-1, 6, -1)], -1))
        u, w = rel.permute(0, 3, 1, 2).float().chunk(2, 1)
        bias = u.new_zeros(b, u.size(1), T, T)
        bias[:, :, 1:7, 7:16] = u
        bias[:, :, 7:16, 1:7] = w.transpose(2, 3)

        shown = torch.zeros(b, 9, 5, dtype=torch.long, device=p.device).scatter_add_(1, at.expand(-1, -1, 5), si[:, 1] * known.long())
        for layer in self.blocks[:MIDDLE]:
            z = layer(z, bias)
        y = self.belief.norm(z[:, 7:16])
        hold = y.gather(1, at.expand(-1, -1, y.size(-1)))  # 亮相过的那几只，按出战位置排
        guessed = self.belief.body(hold).float()
        trait, there = self.belief.trait(hold).float(), self.belief.member(y).float()
        fix = (self.belief.left(hold)[:, :, None] + self.belief.move(s[:, 1])).float()
        fix = torch.stack([pp[..., 1] + fix[..., 0], pp[..., 2] + fix[..., 1]], -1)  # 剩余点数/10、预计误差/10
        with torch.no_grad():
            likely = torch.cat([self.kit.likely(y, ci, shown, table), torch.maximum(there.sigmoid(), torch.maximum(flag[..., :1], aid[..., :1]))], -1)
        send = self.belief.tell(p, self.panel[ids[:, 1, :, 0]], guessed.detach(), torch.cat([fix.detach(), pp[..., :1]], -1), sk, skill(si[:, 1]), trait.detach()) * known
        z = torch.cat([z[:, :7], (z[:, 7:16] + self.belief.kit(likely)).scatter_add(1, at.expand(-1, -1, z.size(-1)), send.to(z.dtype)), z[:, 16:]], 1)
        for layer in self.blocks[MIDDLE:]:
            z = layer(z, bias)
        z = self.norm(z)
        mine, foe = z[:, 1:7], z[:, 7:16]
        q = self.query(torch.cat([z[:, 0], (mine * act[:, 0]).sum(1), (foe * flag[..., 1:2]).sum(1)], 1))
        choice = torch.cat([self.moves(skills) + self.move_ctx(z[:, 16:21]), self.switch(mine)], 1)
        logits = torch.cat([(q[:, None] * choice).sum(-1) * self.scale, self.special(q)], 1)
        out = logits.float().masked_fill(~o["mask"].bool(), -1e9), self.value(q).float()
        if aux:
            n = -(-b // 4)  # 同一局的标签都一样，每批只拿四分之一样本猜配招就够，省显存
            return (*out, self.guess(q).float(), self.member(foe).float()[..., 0], flag[..., 0], self.swap(foe).float()[..., 0],
                    *self.kit(y[:n], ci[:n], shown[:n], table), guessed, fix, trait, there[..., 0])
        return out
