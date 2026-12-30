"""批量自博弈。每局从队伍库抽双方背包，选人网络禁 3 选 6 后开打；对手按联赛比例抽，用它自己那个版本的选人。"""

import copy
import ctypes

import numpy as np
import torch

from .data import C, INDEX, POTS, decide, require, se
from .draft import index
from .draft import play as choose
from .inference import Inference
from .memory import Memory
from .net import kit_bits
from .squads import KINDS


KEYS = ("x", "action", "logp", "value", "reward", "keep", "learn", "guess", "member", "kit", "swap", "truth")


def pack_drafts(state):
    """只改传输副本。把每侧的若干小张量按列合并，避免逐个 pickle。"""
    samples = []

    def index_of(d):
        if d is None:
            return None
        samples.append(d)
        return len(samples) - 1

    matches = [dict(m, draft=[index_of(d) for d in m["draft"]]) for m in state["matches"]]
    columns = {k: torch.stack([d[k] for d in samples]) for k in samples[0]} if samples else {}
    return dict(state, matches=matches, draft_columns=columns)


def unpack_drafts(state):
    """主进程在落盘前还原原有的逐局记录。"""
    columns = state.pop("draft_columns")
    for m in state["matches"]:
        m["draft"] = [None if i is None else {k: v[i] for k, v in columns.items()} for i in m["draft"]]


class Half:
    """一半对局：自己的引擎批，记忆是总表的一段视图，编码结果直接写进可异步上传的固定内存。"""

    def __init__(self, mem, lo, n, pin):
        self.lo, self.n = lo, n
        self.env = se.BatchEnv(n, threads=6 if n >= 128 else 1, **C["env"], **POTS)
        self.mem = mem.part(lo, lo + n)
        shape = self.mem.observe(self.env.obs)[0]
        self.pinned = {k: torch.empty(v.shape, dtype=torch.from_numpy(v).dtype, pin_memory=pin) for k, v in shape.items()}
        self.out = {k: t.numpy() for k, t in self.pinned.items()}
        self.act = torch.empty(2 * n, dtype=torch.int64, pin_memory=pin)  # 回传到普通内存会隐式等显卡，必须固定

    def observe(self):
        return self.mem.observe(self.env.obs, self.out)

    def update(self, frame, a):
        self.mem.update(frame, self.mem.frame(self.env.obs), a)


class Desk:
    """流水线里只管学习的进程用它代替 Arena：不打对局，只记账。"""

    def __init__(self, squads, league, drafter):
        self.squads, self.league, self.drafter = squads, league, drafter
        self.n = self.games = self.invalid = self.refills = 0
        self.share, self.log, self.matches, self.pairs = C["draft"]["share"][0], [], [], {}

    def book(self, logs):
        Arena.book(self, logs)


class Arena:
    def __init__(self, squads, league, n, seed, drafter):
        self.squads, self.league, self.n, self.drafter = squads, league, n, drafter
        self.queue, self.need, self.share = [], n, C["draft"]["share"][0]
        self.inference = Inference()
        self.refills = 0
        self.mem = Memory(n)
        self.halves = [Half(self.mem, lo, n // 2, league.dev == "cuda") for lo in (0, n // 2)]
        self.rng = np.random.default_rng(seed)
        self.learner = np.ones((n, 2), bool)
        self.member = np.zeros((n, 2, 9), bool)
        self.kit = np.full((n, 2, 9), -1, np.int64)  # 对方各候选真实带的技能，只作训练标签
        self.matches = [None] * n
        self.number = self.games = self.invalid = 0
        self.log = []  # 本批打完的对局：对手、得分、双方，等各卡收齐后一起记账
        self.pairs = {}
        for i in range(n):
            self.begin(i)

    def schedule(self, k, rng, league):
        """纯 CPU 抽签与配装。禁止在这里读正在更新的网络。"""
        rows = [self.squads.pair(rng) for _ in range(k)]
        plan = [(league.choose(rng), int(rng.integers(2))) for _ in range(k)]
        ours = rng.random((k, 2)) < self.share
        specs, rare = self.squads.with_rare(rows, rng, C["rare"])
        odd, force = self.squads.with_combo(rows, specs, rng)
        return rows, plan, ours, specs, rare | odd, force

    def initial_size(self):
        return self.need + (C["performance"]["reserve"] if self.n >= 128 else 32)

    def prefetch(self):
        # 不推进主随机数，不改当前对手名单。未使用的预取可安全丢弃，不进入检查点。
        rng, league = copy.deepcopy(self.rng), copy.copy(self.league)
        league.data = self.league.data.copy()
        league.rotate(rng)
        prepared = self.schedule(self.initial_size(), rng, league)
        return rng.bit_generator.state, league.data.get("turn"), prepared

    def fill(self, k, prepared=None):
        """选人始终使用本轮开始时的网络。"""
        rng, old = self.rng, self.league.data.get("drafts", {})
        self.drafter.forget(old)
        rows, plan, ours, specs, rare, force = prepared if prepared is not None else self.schedule(k, rng, self.league)
        net = lambda j, s, opp, seat: (self.drafter.net if ours[j, s] else None) if opp == "self" or s == seat else self.drafter.version(opp, old.get(opp))
        who = [[None if 2 * j + s in force else net(j, s, *plan[j]) for s in (0, 1)] for j in range(k)]  # 指定了出战的不过选人网络
        sides, data = choose(self.squads, rows, who, rng, specs, force=force)
        teams = np.stack([s["team"] for pair in sides for s in pair]).reshape(-1, 6, specs.shape[-1])
        bits = kit_bits(index("pet", teams[..., 0]).ravel(), index("skill", teams[..., 1:6]).reshape(-1, 5)).reshape(k, 2, 6)
        for (opp, seat), w, side, d, odd, kit in zip(plan, who, sides, data, rare.tolist(), bits, strict=True):
            # 打脚本的局几乎必胜，学不到选人；对方历史版本选的也不学
            learn = [x if n is self.drafter.net and opp not in ("type", "power") else None for x, n in zip(d, w)]
            self.queue.append(dict(opp=opp, seat=seat, sides=side, by=[int(n is not None) for n in w], draft=learn, rare=odd, kit=kit))

    def begin(self, i):
        if not self.queue:
            self.refills += 1
            self.fill(64)
        g = self.queue.pop()
        seat, opp, host, seed = g["seat"], g["opp"], int(self.rng.integers(2)), int(self.rng.integers(2**62))
        self.number += 1
        self.learner[i] = True
        if opp != "self":
            self.learner[i, 1 - seat] = False
        a, b = g["sides"]
        h = self.halves[i >= self.n // 2]
        h.env.begin(i - h.lo, (a["team"], 6), (b["team"], 6), host=host, seed=seed)
        cand = [[INDEX[int(k)] for k in s["cand"]] for s in (a, b)]
        self.mem.begin(i, cand, [a["slot"], b["slot"]])
        self.member[i] = False
        self.member[i, 0, b["slot"]] = self.member[i, 1, a["slot"]] = True  # 视角 v 看到的是对方名单
        self.kit[i] = -1
        for v, s in ((0, b), (1, a)):
            self.kit[i, v, s["slot"]] = g["kit"][1 - v]
        sides = [
            dict(uid=int(s["uid"]), row=int(s["row"]), kind=KINDS[s["kind"]], pets=[int(k) for k in s["team"][:, 0]],
                 cand=[int(k) for k in s["cand"]], banned=[int(k) for k in s["banned"]], by=by)
            for s, by in zip((a, b), g["by"])
        ]
        self.matches[i] = dict(number=self.number, seed=seed, host=host, seat=seat, opp=opp, sides=sides, actions=[], masks=[], versions=[], draft=g["draft"], rare=g["rare"])

    def state(self):
        t = lambda d: {k: torch.from_numpy(np.array(v)) for k, v in d.items()}
        return dict(
            rng=self.rng.bit_generator.state, number=self.number, games=self.games, pairs=self.pairs, matches=self.matches, need=self.need,
            mem=t(self.mem.state()), side=t(dict(learner=self.learner, member=self.member, kit=self.kit)),
            battles=[h.env.save(i).raw for h in self.halves for i in range(h.n)],
        )

    def load(self, s):
        self.rng.bit_generator.state = s["rng"]
        self.number, self.games, self.pairs, self.matches = s["number"], s["games"], s["pairs"], s["matches"]
        self.need = s.get("need", self.n)
        self.mem.load({k: v.numpy() for k, v in s["mem"].items()})
        self.learner, self.member = (s["side"][k].numpy().copy() for k in ("learner", "member"))
        self.kit = s["side"]["kit"].numpy().copy() if "kit" in s["side"] else np.full((self.n, 2, 9), -1, np.int64)
        for i, b in enumerate(s["battles"]):
            h = self.halves[i >= self.n // 2]
            h.env.load(i - h.lo, ctypes.create_string_buffer(b, len(b)))
        require(all(h.env.check() == (0, 0) for h in self.halves), "对局恢复失败")

    def guess(self, x, a):
        """对手这一步的动作类别，只在双方都能自由选择时作标签。"""
        w = len(a)
        c = np.full(w, 4)
        c[(a >= 5) & (a <= 10)], c[a >= 12] = 2, 3
        r = np.flatnonzero(a < 5)
        c[r] = x["sk"][r, 0, x["pet"][r, 0, :, 2].argmax(1), a[r], 6] > 0
        ok = (x["mask"].sum(1) > 1) & (x["g"][:, 1] > 0)
        foe = np.arange(w) ^ 1
        return np.where(ok & ok[foe], c[foe], -100).astype(np.int8)

    def swap(self, x, a, slot):
        """对手这一步换上的是第几只候选，只在双方都能自由选择时作标签。slot [n,2,6] 是双方出战精灵在候选里的位置。"""
        w = len(a)
        free, foe = x["mask"].sum(1) > 1, np.arange(w) ^ 1
        b = a[foe]
        ok = free & free[foe] & (b >= 5) & (b <= 10)
        return np.where(ok, slot[:, ::-1].reshape(w, 6)[np.arange(w), (b - 5).clip(0, 5)], -100).astype(np.int8)

    @staticmethod
    def truth(obs):
        """对方各只的真实最大体力/1000、面板/500、剩余 PP/10、特性种类 [w,6,12]。只作训练标签，不进输入。"""
        p, k = obs["pet"][:, ::-1, 0], obs["sk"][:, ::-1, 0, ..., 2]
        kind = obs["pet_id"][:, ::-1, 0, :, 3:4] // 16
        return np.concatenate((p[..., 7:8], p[..., 18:23], k, kind.astype(p.dtype)), -1).reshape(-1, 6, 12)

    def collect(self, learner, steps, version, prefetched=None):
        """两半对局交替：一半在显卡上推理时，另一半在处理器上走引擎和编码。"""
        self.queue, self.opened, self.refills = [], [], 0
        if prefetched is None:
            self.league.rotate(self.rng)
            prepared = None
        else:
            state, turn, prepared = prefetched
            self.rng.bit_generator.state = state
            if turn is not None:
                self.league.data["turn"] = turn
        self.fill(self.initial_size(), prepared)
        recs, results = [{k: [] for k in KEYS} for _ in self.halves], []
        live = [self.play(h, r, results, learner, steps, version) for h, r in zip(self.halves, recs)]
        with torch.no_grad():
            while live:
                live = [g for g in live if next(g, None)]
        for h in self.halves:
            require(h.env.check() == (0, 0), "战斗内部状态异常")
        rec = {k: [(torch.cat if torch.is_tensor(p[0]) else np.concatenate)(p) for p in zip(*(r[k] for r in recs))] for k in KEYS if k != "x"}
        parts = [r.pop("x") for r in recs]
        rec["x"] = []
        for t in range(steps):  # 边拼边放：两份原始样本和拼好的一起留着，显存峰值会多出一整批
            pair = [p[t] for p in parts]
            rec["x"].append({k: torch.cat([p.pop(k) for p in pair]) for k in list(pair[0])})
        self.need = len(results)
        self.settle(rec["value"], results)
        last = [{k: v.copy() for k, v in h.observe()[0].items()} for h in self.halves]
        return rec, {k: np.concatenate([p[k] for p in last]) for k in last[0]}, results

    def settle(self, value, results):
        """给选人网络记账：开局时的胜率估计（双方各看一眼，取平均）和终局胜负。"""
        if self.opened:
            t, i = (torch.tensor(k, device=value[0].device) for k in zip(*((t, i) for _, t, i in self.opened)))
            p = torch.stack(value)[t[:, None], 2 * i[:, None] + torch.arange(2, device=t.device)].float().softmax(-1)
            p = p[..., 0] + p[..., 1] / 2
            for (m, _, _), v in zip(self.opened, ((p[:, 0] + 1 - p[:, 1]) / 2).tolist()):
                m["open"] = v
        for m in results:
            s0 = {0: 1.0, 1: 0.0, 2: 0.5}[m["winner"]]
            for s, d in enumerate(m.pop("draft", None) or ()):
                if d is not None:
                    self.drafter.add(d, abs(s - s0), abs(s - m["open"]))
            m.pop("open", None)

    def play(self, h, rec, results, learner, steps, version):
        lo, n = h.lo, h.n
        w, matches = 2 * n, self.matches
        for t in range(steps):
            self.opened += [(m, t, lo + i) for i, m in enumerate(matches[lo : lo + n]) if not m["actions"]]
            o, f = h.observe()
            mask, lv = o["mask"], self.learner[lo : lo + n].ravel().copy()
            require(mask.any(1).all(), "空合法动作集")
            groups = {}
            for ix in np.flatnonzero(~lv).tolist():
                groups.setdefault(matches[lo + ix // 2]["opp"], []).append(ix)
            scripts = {k: groups.pop(k) for k in ("type", "power") if k in groups}
            x = {k: t.to(learner.dev, non_blocking=True, copy=True) for k, t in h.pinned.items()}
            lp, v, act = self.inference.apply(x, learner, self.league, groups)
            h.act.copy_(act, non_blocking=True)
            ready = torch.cuda.Event() if learner.dev == "cuda" else None
            if ready:
                ready.record()
            chosen = {k: decide(k, mask[j], o["sk"][j, 0], o["pet"][j, 0], self.rng) for k, j in scripts.items()}
            member = self.member[lo : lo + n].reshape(w, 9).copy()
            kit = self.kit[lo : lo + n].reshape(w, 9).copy()
            yield True
            if ready:
                ready.synchronize()
            a = h.act.numpy().copy()
            for k, j in scripts.items():
                a[j] = chosen[k]
            require(mask[np.arange(w), a].all(), "提交了非法动作")
            code = (a[::2] + 32 * a[1::2]).tolist()  # 每方占 5 位
            bits = mask @ (1 << np.arange(mask.shape[1], dtype=np.int64))
            legal = (bits[::2] | bits[1::2] << 32).tolist()  # 每方占 32 位
            for m, c, k in zip(matches[lo : lo + n], code, legal):
                m["actions"].append(c)
                m["masks"].append(k)
                if not m["versions"] or m["versions"][-1][1] != version:
                    m["versions"].append([len(m["actions"]) - 1, version])
            guess, swap, truth = self.guess(o, a), self.swap(o, a, h.mem.slot), self.truth(h.env.obs)
            _, rew, dn, info = h.env.step(a.reshape(n, 2))
            end = dn.astype(bool)
            self.invalid += h.env.illegal
            require(self.invalid == 0 and (rew[:, 0] == -rew[:, 1]).all() and (rew[~end] == 0).all(), "回报或动作错误")
            row = dict(x=x, action=a, logp=lp, value=v, reward=rew.copy().ravel(), keep=(~end).repeat(2), learn=lv, guess=guess, member=member, kit=kit, swap=swap, truth=truth)
            for k, val in row.items():
                rec[k].append(val)
            h.update(f, a.reshape(n, 2))
            for i in np.flatnonzero(end).tolist():
                self.finish(lo + i, int(info[i, 0]), int(info[i, 1]), results)

    def book(self, logs):
        """按卡号顺序记对手战绩和队伍评分，各卡结果相同。"""
        for opp, score, sides, s0 in (x for log in logs for x in log):
            self.league.record(opp, score)
            if sides:
                self.squads.record(sides, s0)

    def finish(self, i, winner, turn, results):
        m = self.matches[i]
        s0 = 0.5 if winner == 2 else float(winner == 0)
        rated = m["opp"] == "self" and not m.get("rare")
        self.log.append((m["opp"], s0 if m["seat"] == 0 else 1 - s0, [{k: s[k] for k in ("uid", "row", "pets")} for s in m["sides"]] if rated else None, s0))
        p = self.pairs.setdefault("-".join(sorted((s["kind"] for s in m["sides"]), key=KINDS.index)), [0, 0])
        p[0] += 1
        p[1] += winner == 2
        self.games += 1
        m.update(winner=winner, turn=turn)
        results.append(m)
        self.begin(i)
