"""整场比赛环境：仓库选 12 只 → 选套装 → BP 禁用 → 选首发 → 选出阵 → 局内对战。每局各自推进，互不等待。
分工建议和训练接法见 engine/docs/训练分工.md。"""
import numpy as np
from ._lib import SPEC_N, lib
from .batch import A_PASS, N_ACT, BatchEnv
from .data import PETS, by_name, implemented, king
from .moves import default_moves, move_name, to_move
from .gear import META_SUITS, TIERS, default_build, loadout, random_build, suit_id
from .rules import POOLS

STAGES = ('选背包', '选套装', '禁用', '首发', '出阵', '对战')
SQUAD, SUIT, BAN, LEAD, PICK, BATTLE = range(6)


class Box:
    """仓库：K 个候选，每个候选是一只精灵加一套完整培养（同一只可以有几份不同培养，竞技背包里只能带其中一份）。
    Box()                              全部已收录精灵，每只一份默认培养
    Box(['帝皇铠甲', 5000, …])          只有这些精灵
    Box(variants=4, tiers=(.5,.3,.2))   每只另加 3 份随机培养和配招（档位概率：标准、高配、顶配；moves 为换招概率，wild 为其中完全乱配的比例）
    Box([(4930, {'marks': […], 'iv': {'速度': 0}}), …])   直接给培养，写法同 my_builds.json
    awakened=True 时有觉醒形态的精灵另加一份觉醒候选。
    属性：pet [K] 精灵 id；group [K] 第几只不同的精灵；pool [K] 属于第几个限制池（没有为 len(cap)-1）；builds、adv；spec(k, 套装序号) 取 36 个数。"""
    def __init__(self, pets=None, variants=1, tiers=(1, 0, 0), vary=.7, moves=.5, wild=0., awakened=False, suits=META_SUITS, res=(35, 35, 35, 0, 0, 5), seed=0):
        r = np.random.default_rng((seed, 11)); by = by_name(); self.suits, self.res = list(suits), res; self.pet_builds = []; done = set(implemented(awakened=True)) if awakened else ()
        for x in (implemented() if pets is None else pets):
            x, b = x if isinstance(x, tuple) else (x, None); i = by.get(x) if isinstance(x, str) else int(x); assert i in PETS and i, f'没有收录 {x}'
            if b is not None: self.pet_builds.append((i, 0, default_build(i) | b)); continue
            for adv in (0, 1) if i in done else (0,):
                self.pet_builds.append((i, adv, default_build(i, adv, TIERS[int(np.argmax(tiers))])))
                self.pet_builds += [(i, adv, random_build(i, r, adv, tiers, vary, moves, wild)) for _ in range(variants - 1)]
        self.pet = np.array([x[0] for x in self.pet_builds]); self.adv = np.array([x[1] for x in self.pet_builds]); self.builds = [x[2] for x in self.pet_builds]; self.K = len(self.pet)
        self.king = np.array([king(i) for i in self.pet]); self.ids, self.group = np.unique(self.pet, return_inverse=True); cap = [q for q, _ in POOLS.values()] + [99]; self.cap = np.array(cap); self.pool = np.full(self.K, len(cap) - 1)
        for k, (_, s) in enumerate(POOLS.values()): self.pool[np.isin(self.pet, list(s))] = k
        self.usage = np.array([max(PETS[int(i)]['usage'], .05) for i in self.pet]) / np.bincount(self.group)[self.group]                       # 榜单热度，同一只的几份平分
        self._spec = np.full((len(self.suits), self.K, SPEC_N), -1, np.int32)
        n = sum(min(q, len(set(self.group[self.pool == k]))) for k, q in enumerate(cap)); self.max_squad = min(12, n)               # 按竞技规则最多能带几只
    def name(self, k): b = self.builds[k]; return f"{PETS[int(self.pet[k])]['name']}{'·觉醒' if self.adv[k] else ''}（{b['tier'] if 'tier' in b else '手动'}{b.get('style', '')}）"
    def moves(self, k):
        """第 k 个候选的五个技能名。"""
        i, a, b = int(self.pet[k]), int(self.adv[k]), self.builds[k]; return [move_name(to_move(i, x, a)) for x in (b.get('skills_adv') if a else None) or b.get('skills') or default_moves(i, a)]
    def specs(self, k, suit=0):
        """候选下标数组 k 在第 suit 套装备下的 spec，形状 k.shape+(36,)。面板含套装加成，所以同一候选换套装要重算（算过的会记住）。"""
        k, suit = np.broadcast_arrays(np.asarray(k), np.asarray(suit)); q = np.unique(np.stack([suit.ravel(), k.ravel()], 1), axis=0)
        for s, i in q[self._spec[q[:, 0], q[:, 1], 0] < 0]: t = self.suits[s]; self._spec[s, i] = loadout(int(self.pet[i]), self.builds[i], suit=t[0], title=t[1], visor=t[2], res=self.res, adv=int(self.adv[i]))
        return self._spec[suit, k]
    def check(self, squad, wild=False, min_size=6):
        """背包（候选下标列表）合不合竞技规则，合规返回 ''。"""
        q = np.asarray([i for i in squad if i >= 0], int)
        if not min_size <= len(q) <= 12: return f'背包须为 {min_size}～12 只'
        if wild: return ''
        if len(set(self.group[q])) < len(q): return '竞技不可重复携带同一只精灵'
        n = np.bincount(self.pool[q], minlength=len(self.cap)); return next((f'限制池超出：最多 {c} 只，带了 {m} 只' for c, m in zip(self.cap, n) if m > c), '')


class MatchEnv:
    """m = MatchEnv(256, Box()); o = m.reset(0); o, rew, done, info = m.step(actions)      # actions [N,2]
    每局处在自己的阶段（m.stage [N]，见 STAGES），双方每步各给一个动作，不合法的换成第一个合法动作并计入 m.illegal。各阶段的动作：
      选背包  0～K-1 候选下标，STOP=结束（满 min_size 只才能选）；双方各选各的，互相看不到
      选套装  0～len(box.suits)-1
      禁用    0～11 对手背包的第几只，双方同时，共 3 次
      首发    0～11 自己背包的第几只
      出阵    0～11 自己背包的第几只，STOP=不再选；最多 5 次
      对战    同 BatchEnv（0～15）
    已经没得选的一方只有 STOP 合法。mask [N,2,A]，A=max(仓库大小,16)+1，STOP=A-1。
    观测 o：'stage' [N]、't' [N]（该阶段第几步）、'squad' [N,2,12]（自己背包的候选下标，-1 空）、'suit' [N,2]、'foe_pet' [N,2,12]（对手背包的精灵 id，禁用阶段起才给，否则 -1）、'banned' [N,2,2,12]（自己、对手被禁）、'order' [N,2,12]（自己的出场次序，-1 未选）、'mask'；'battle' 是 BatchEnv 的观测，只有处在对战阶段的那些局有意义。
    奖励只在对战阶段给（参数同 BatchEnv）；一局打完 done=1，info 为 BatchEnv 的 8 项，随即开始下一场。
    box2：对手的仓库不同时给。squads=(背包下标 [T,12]、套装 [T]) 时跳过前两个阶段，双方各随机抽一套（背包平时是固定的，只练 BP 和对战时用）；squads2 给第 1 方。"""
    def __init__(self, n, box, box2=None, squads=None, squads2=None, mode='竞技', min_size=6, bans=3, threads=None, **kw):
        self.n = n; self.box = (box, box2 or box); self.wild = mode in ('狂野', 'wild'); self.min_size, self.bans = min_size, bans; self.squads = (squads, squads2 if squads2 is not None else squads)
        self.A = max(self.box[0].K, self.box[1].K, N_ACT) + 1; self.STOP = self.A - 1; self.env = BatchEnv(n, threads, mode=mode, auto_reset=False, **kw)
        z = lambda s, v=0, t=np.int64: np.full((n,) + s, v, t); self.stage, self.t = z(()), z(()); self.squad = z((2, 12), -1); self.cnt = z((2,)); self.shut = z((2,), 0, bool); self.suit = z((2,)); self.banned = z((2, 12), 0, bool); self.order = z((2, 12), 99); self.npick = z((2,))
        self.used = [np.zeros((n, len(b.ids)), bool) for b in self.box]; self.left = [np.zeros((n, len(b.cap)), np.int64) for b in self.box]; self.mask = z((2, self.A), 0, bool); self.illegal = 0; self.rew = np.zeros((n, 2), np.float32); self.done = np.zeros(n, bool); self.info = np.zeros((n, 8), np.int32)
        for b, q in zip(self.box, self.squads):
            assert self.wild or b.max_squad >= min_size, f'仓库按竞技规则最多只能带 {b.max_squad} 只，不够 {min_size} 只'
            if q is not None: bad = [w for x in np.asarray(q[0]) if (w := b.check(x, self.wild, min_size))]; assert not bad, bad[0]
    # ── 流程 ──
    def reset(self, seed=0): self.rng = np.random.default_rng(seed); self.env.reset(seed); self._fresh(np.arange(self.n)); self.done[:] = False; self.rew[:] = 0; return self._obs()
    def _fresh(self, i):
        self.stage[i] = SQUAD; self.t[i] = 0; self.squad[i] = -1; self.cnt[i] = 0; self.shut[i] = False; self.suit[i] = 0; self.banned[i] = False; self.order[i] = 99; self.npick[i] = 0
        for s in (0, 1):
            self.used[s][i] = False; self.left[s][i] = 99 if self.wild else self.box[s].cap
            if (q := self.squads[s]) is not None: k = self.rng.integers(len(q[0]), size=len(i)); self.squad[i, s] = np.asarray(q[0])[k]; self.suit[i, s] = np.asarray(q[1])[k]; self.shut[i, s] = True
        if self.squads[0] is not None and self.squads[1] is not None: self.stage[i] = BAN
    def step(self, a):
        a = np.array(a, np.int64); assert a.shape == (self.n, 2); a[(a < 0) | (a >= self.A)] = 0; i, s = np.indices(a.shape); bad = ~self.mask[i, s, a]; self.illegal += int(bad.sum()); a = np.where(bad, self.mask.argmax(-1), a)
        st = self.stage.copy(); f = st == BATTLE; self.rew[:] = 0; self.done[:] = False
        if f.any(): self.env.step(np.where(f[:, None], a, A_PASS)); self.rew[f] = self.env.rew[f]; self.done[f] = self.env.done[f] > 0; self.info[f] = self.env.info[f]
        for k, g in ((SQUAD, self._squad), (SUIT, self._suit), (BAN, self._ban), (LEAD, self._pick), (PICK, self._pick)):
            if len(ix := np.flatnonzero(st == k)): g(ix, a[ix], k)
        if self.done.any(): self._fresh(np.flatnonzero(self.done))
        return self._obs(), self.rew, self.done, self.info
    def _next(self, i, k): self.stage[i] = k; self.t[i] = 0
    def _squad(self, i, a, _):
        for s in (0, 1):
            go = (a[:, s] != self.STOP) & ~self.shut[i, s]; self.shut[i[~go], s] = True; j, k = i[go], a[go, s]; b = self.box[s]
            self.squad[j, s, self.cnt[j, s]] = k; self.cnt[j, s] += 1; self.used[s][j, b.group[k]] = True; self.left[s][j, b.pool[k]] -= 1
        self.t[i] += 1; self._next(i[(self.shut[i] | (self.cnt[i] >= 12)).all(1)], SUIT)
    def _suit(self, i, a, _):
        for s in (0, 1):
            if self.squads[s] is None: self.suit[i, s] = a[:, s]
        self._next(i, BAN)
    def _ban(self, i, a, _):
        for s in (0, 1): go = a[:, s] != self.STOP; self.banned[i[go], 1 - s, a[go, s]] = True
        self.t[i] += 1; self._next(i[self.t[i] >= self.bans], LEAD)
    def _pick(self, i, a, k):
        for s in (0, 1): go = a[:, s] != self.STOP; j = i[go]; self.order[j, s, a[go, s]] = self.npick[j, s]; self.npick[j, s] += 1; self.shut[i, s] = ~go
        if k == LEAD: self._next(i, PICK); self.shut[i] = False; return
        self.t[i] += 1; e = i[(self.t[i] >= 5) | ~(self._free(i) & ~self.shut[i][..., None]).any((1, 2))]
        if len(e): self._start(e)
    def _start(self, i):
        sp, n = self.lineups(i); h = self.rng.integers(2, size=len(i)); sd = self.rng.integers(1, 1 << 62, size=len(i)); e = self.env
        for j, x in enumerate(i): lib.seer_begin(e._h, int(x), sp[j, 0].ctypes.data, int(n[j, 0]), sp[j, 1].ctypes.data, int(n[j, 1]), int(h[j]), int(sd[j]))
        self._next(i, BATTLE)
    def lineups(self, i):
        """这些局双方的出战阵容 (specs [m,2,6,36], n [m,2])，第一只为首发。"""
        ix = np.argsort(self.order[i], -1, kind='stable')[..., :6]; q = np.take_along_axis(self.squad[i], ix, 2); n = self.npick[i].astype(np.int32); sp = np.zeros((len(i), 2, 6, SPEC_N), np.int32); on = np.arange(6) < n[..., None]
        for s in (0, 1): w, k = np.nonzero(on[:, s]); sp[w, s, k] = self.box[s].specs(q[w, s, k], self.suit[i[w], s]); sq = self.squad[i, s]; sp[:, s, 0, 35] = 1 + (self.box[s].king[sq] & (sq >= 0) & (self.order[i, s] == 99)).sum(1)      # 背包里没出战的精灵王数量+1（天冕奉世用）
        return sp, n
    # ── 观测 ──
    def _free(self, i): return (self.squad[i] >= 0) & ~self.banned[i] & (self.order[i] == 99)
    def _obs(self):
        m = self.mask; m[:] = False; st = self.stage; S = self.STOP
        if len(i := np.flatnonzero(st == SQUAD)):
            for s, b in enumerate(self.box):
                ok = self.left[s][i][:, b.pool] > 0
                if not self.wild: ok &= ~self.used[s][i][:, b.group]
                ok &= ~(self.shut[i, s] | (self.cnt[i, s] >= 12))[:, None]; m[i, s, :b.K] = ok; m[i, s, S] = (self.cnt[i, s] >= self.min_size) | ~ok.any(1)
        if len(i := np.flatnonzero(st == SUIT)):
            for s, b in enumerate(self.box): fix = self.squads[s] is not None; m[i, s, :len(b.suits)] = not fix; m[i, s, S] = fix
        if len(i := np.flatnonzero((st == BAN) | (st == LEAD) | (st == PICK))):
            f = self._free(i); q = st[i]; f = np.where((q == BAN)[:, None, None], f[:, ::-1], f & ~(self.shut[i][..., None] & (q == PICK)[:, None, None])); m[i, :, :12] = f; m[i, :, S] = ~f.any(-1) | (q == PICK)[:, None]
        if len(i := np.flatnonzero(st == BATTLE)): m[i, :, :N_ACT] = self.env.mask[i] > 0
        sh = lambda x: np.stack([x, x[:, ::-1]], 2); foe = np.stack([np.where(self.squad[:, 1 - s] >= 0, self.box[1 - s].pet[self.squad[:, 1 - s]], -1) for s in (0, 1)], 1); foe[st < BAN] = -1
        return {'stage': st, 't': self.t, 'squad': self.squad, 'suit': self.suit, 'foe_pet': foe, 'banned': sh(self.banned), 'order': np.where(self.order == 99, -1, self.order), 'mask': m, 'battle': self.env.obs}
    def random_actions(self, rng, popular=True):
        """合法动作里随机。popular：选背包按榜单热度抽、出阵不提前结束、背包尽量带满，套装按常用程度抽；否则完全均匀。"""
        out = np.zeros((self.n, 2), np.int64); st = self.stage
        for k in np.unique(st):
            i = np.flatnonzero(st == k)
            if k == BATTLE: m = self.env.mask[i]; out[i] = (rng.random(m.shape, np.float32) * m).argmax(-1); continue
            w = self.mask[i].astype(np.float32)
            if popular and k in (SQUAD, SUIT):
                for s, b in enumerate(self.box): v = b.usage if k == SQUAD else np.array([x[3] for x in b.suits]); w[:, s, :len(v)] *= v
            if popular and k in (SQUAD, PICK): w[..., self.STOP] *= 1e-9
            out[i] = np.where(w > 0, -np.log(rng.random(w.shape, np.float32) + 1e-20) / np.maximum(w, 1e-30), np.inf).argmin(-1)      # 按权重抽一个
        return out


# ───────── 局外学习用：阵容对阵胜率、混合策略 ─────────
def win_matrix(A, B, policy, games=64, seed=0, threads=None, batch=4096, **kw):
    """阵容 A[i] 对 B[j] 的胜率矩阵 [len(A), len(B)]（平局算半胜）。A、B 为 (specs [M,6,36], n [M])；双方都用 policy(env, side, rng) 打，房主对半。
    给 BP、选首发、选出阵提供监督信号，或给培养候选做双 oracle 迭代。policy 换成 (p0, p1) 时双方策略不同。"""
    p0, p1 = policy if isinstance(policy, tuple) else (policy, policy); (sa, na), (sb, nb) = A, B; M, L = len(sa), len(sb); q = np.stack(np.meshgrid(np.arange(M), np.arange(L), np.arange(games), indexing='ij'), -1).reshape(-1, 3); w = np.zeros((M, L)); rng = np.random.default_rng(seed)
    for c in range(0, len(q), batch):
        x = q[c:c + batch]; env = BatchEnv(len(x), threads, auto_reset=False, **kw); env.begin_all(np.stack([sa[x[:, 0]], sb[x[:, 1]]], 1), np.stack([na[x[:, 0]], nb[x[:, 1]]], 1), x[:, 2] % 2, seed * 7919 + c + 1); done = np.zeros(len(x), bool)
        while not done.all(): env.step(np.stack([p0(env, 0, rng), p1(env, 1, rng)], 1)); done = env.done > 0
        r = env.info[:, 0]; np.add.at(w, (x[:, 0], x[:, 1]), (r == 0) + (r == 2) / 2)
    return w / games


def solve(M, iters=20000):
    """零和胜率矩阵的近似均衡（遗憾匹配+）：返回 (行方混合策略, 列方混合策略, 行方胜率)。用来从一堆阵容或培养候选里挑出不容易被针对的组合。"""
    M = np.asarray(M, float); r, c = np.zeros(M.shape[0]), np.zeros(M.shape[1]); P, Q = np.zeros_like(r), np.zeros_like(c); norm = lambda x: x / x.sum() if x.sum() > 0 else np.full(len(x), 1 / len(x))
    for t in range(1, iters + 1):
        p, q = norm(r), norm(c); u, v = M @ q, p @ M; r = np.maximum(0, r + u - p @ u); c = np.maximum(0, c + v @ q - v); P += t * p; Q += t * q
    p, q = P / P.sum(), Q / Q.sum(); return p, q, float(p @ M @ q)
