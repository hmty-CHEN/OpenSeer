"""组队规则与 BP。竞技：不可重复，限制池最多 2、准限制池最多 3、禁止池不可用；狂野：可重复、不受三个池限制。名单来自 data/meta/pvp_pools.json。"""
import json
import numpy as np
from ._lib import ROOT, SPEC_N, lib
from .data import PETS, TRAITS, implemented, pet_table
from .moves import random_moves

_f = ROOT.parent / 'data' / 'meta' / 'pvp_pools.json'
POOLS = {p['type']: (p['quantity'], {x['id'] for x in p['pets']}) for p in json.loads(_f.read_text())['competitive']} if _f.exists() else {}


def check_team(ids, mode='竞技'):
    """不合规时返回原因字符串，合规返回 ''。占位精灵（id 0 或未收录）不受重复限制。"""
    known = [i for i in ids if i in PETS and i]
    if not 1 <= len(ids) <= 12: return '名单须为 1-12 只'
    if mode in ('狂野', 'wild'): return ''
    if len(set(known)) < len(known): return '竞技模式不可重复携带'
    for q, s in POOLS.values():
        k = sum(i in s for i in known)
        if k > q: return f'池内精灵超过上限 {q} 只：{[PETS[i]["name"] for i in known if i in s]}'
    return ''


def random_lists(n, size=6, mode='竞技', pets=None, weighted=True, seed=0, placeholder=0.0):
    """随机名单 [n,size] 精灵 id。pets 缺省为已完整实现的精灵；weighted 按榜单热度抽；placeholder 为每个位置换成占位精灵的概率。"""
    r = np.random.default_rng(seed); pets = np.array(pets if pets is not None else implemented()); assert len(pets), '没有可用精灵'
    w = np.array([max(PETS[int(i)]['usage'], .05) for i in pets]) if weighted else np.ones(len(pets)); wild = mode in ('狂野', 'wild'); out = np.zeros((n, size), np.int64)
    lw = np.log(w); pools = [] if wild else [(q, np.isin(pets, list(s))) for q, s in POOLS.values()]
    for t in range(n):
        if wild: out[t] = r.choice(pets, size, p=w / w.sum())
        else:
            left = [q for q, _ in pools]; k = 0                                      # Gumbel 排序 = 按权重不放回抽样
            for j in np.argsort(-(lw + r.gumbel(size=len(pets)))):
                hit = [a for a, (_, m) in enumerate(pools) if m[j]]
                if any(left[a] <= 0 for a in hit): continue
                for a in hit: left[a] -= 1
                out[t, k] = pets[j]; k += 1
                if k == size: break
    if placeholder > 0: out[r.random(out.shape) < placeholder] = 0
    return out


PVP_TRAITS = ('瞬杀', '坚硬', '强袭', '精神', '会心', '虚无', '顽强', '回神', '精准', '回避')     # 常见可选特性；没有找到真实分布统计


def random_teams(n, mode='竞技', pets=None, weighted=True, seed=0, placeholder=0.0, res=(0, 35, 35, 30, 0, 0), bonus=None, jitter=0.0, awakened=0.0, traits=(), extras=0.0, stones=0.0, wild=0.0):
    """随机 6 只队伍库，可直接传给 BatchEnv(teams=...)。res 为统一抗性：暴击、固定、百分比、控制、弱化、全异常。
    bonus：给每只默认面板统一加的六项（体力 攻 防 特攻 特防 速，用来模拟刻印等）；jitter：面板随机浮动比例，如 0.05 为 ±5%；awakened：觉醒形态（魂印和默认配招）已完整实现的精灵使用觉醒形态的概率；traits：特性名列表，每只随机取一个（5 星），如 PVP_TRAITS；空则无特性；extras：换招概率（备选第五技能，特训、进阶、契约、微光秘境和高等级可学技能，见 moves.random_moves）；stones：带一颗技能石的概率；wild：前四位从全部可学技能里乱配的概率。"""
    ids = random_lists(n, 6, mode, pets, weighted, seed, placeholder); s = np.zeros((n, 6, SPEC_N), np.int32); s[..., 0] = ids; s[..., 12:18] = res; r = np.random.default_rng((seed, 1)); pt = pet_table(); row = pt[np.vectorize(lambda i: lib.seer_pet_index(int(i)))(ids)]
    av = np.zeros(ids.shape, bool)
    if awakened > 0: av = (r.random(ids.shape) < awakened) & np.isin(ids, implemented(awakened=True)); s[..., 20] = av
    if bonus is not None or jitter > 0: s[..., 6:12] = np.rint((np.where(av[..., None], row[..., 16:22], row[..., 2:8]) + (0 if bonus is None else np.asarray(bonus))) * (1 + jitter * r.uniform(-1, 1, ids.shape + (6,))))
    if extras > 0 or stones > 0 or wild > 0:
        for i in np.unique(ids):
            if int(i) not in PETS or not i: continue
            for t, k in np.argwhere(ids == i): s[t, k, 1:6] = random_moves(int(i), r, int(s[t, k, 20]), swap=extras, fifth=extras, stones=stones, wild=wild)
    if len(traits): s[..., 18] = r.choice([TRAITS[t] for t in traits], ids.shape); s[..., 19] = 5
    return s, np.full(n, 6, np.int32)


class DraftBatch:
    """批量 BP：各禁对手 3 只（同时）→ 选首发 → 再选至多 5 只。每步双方各给一个动作：0-11=名单下标（禁用阶段指对手名单，其余指自己名单），12=结束选择。
    d = DraftBatch(specs[N,2,12,36], sizes[N,2]); while not d.over: d.step(actions[N,2]); specs, n = d.result(); env.begin_all(specs, n, hosts)
    双方禁用同时生效；对手的首发和选择在开战前不可见（obs 里不提供）。"""
    N_ACT = 13
    def __init__(self, specs, sizes=None, bans=3):
        self.specs = np.asarray(specs, np.int32); self.n, _, self.k = self.specs.shape[:3]; assert self.k <= 12
        self.sizes = np.full((self.n, 2), self.k) if sizes is None else np.asarray(sizes); self.have = np.arange(self.k)[None, None] < self.sizes[..., None]
        self.banned = np.zeros((self.n, 2, self.k), bool); self.order = np.full((self.n, 2, self.k), 99); self.count = np.zeros((self.n, 2), int); self.stop = np.zeros((self.n, 2), bool); self.t = 0; self.bans = bans
    @property
    def stage(self): return 'ban' if self.t < self.bans else 'lead' if self.t == self.bans else 'pick'
    @property
    def over(self): return self.t >= self.bans + 6
    def mask(self):
        """[N,2,13]"""
        free = self.have & ~self.banned & (self.order == 99); m = np.zeros((self.n, 2, 13), bool)
        if self.stage == 'ban': m[..., :self.k] = free[:, ::-1]
        else:
            m[..., :self.k] = free & ~self.stop[..., None]
            if self.stage == 'pick': m[..., 12] = True
        m[..., 12] |= ~m[..., :12].any(-1); return m
    def step(self, a):
        a = np.asarray(a); m = self.mask(); i, s = np.indices(a.shape); assert m[i, s, a].all(), 'BP 动作非法'
        real = a < 12; ii, ss, aa = i[real], s[real], a[real]
        if self.stage == 'ban': self.banned[ii, 1 - ss, aa] = True
        else: self.order[ii, ss, aa] = self.count[ii, ss]; self.count[ii, ss] += 1; self.stop |= ~real
        self.t += 1
    def obs(self):
        """ids [N,2,2,12]（自己、对手名单的精灵 id）、banned [N,2,2,12]、picked [N,2,12]（自己的出场次序，-1 未选）、stage、t。"""
        ids = np.where(self.have, self.specs[..., 0], -1); f = lambda x: np.stack([x, x[:, ::-1]], 2)
        return {'ids': f(ids), 'banned': f(self.banned), 'picked': np.where(self.order == 99, -1, self.order), 'mask': self.mask(), 'stage': self.stage, 't': self.t}
    def result(self):
        """(specs [N,2,6,36], n [N,2])，第一只为首发。"""
        ix = np.argsort(self.order, -1, kind='stable')[..., :6]; out = np.take_along_axis(self.specs, ix[..., None], 2)
        if out.shape[2] < 6: out = np.concatenate([out, np.zeros((self.n, 2, 6 - out.shape[2], SPEC_N), np.int32)], 2)
        return np.ascontiguousarray(out), self.count.astype(np.int32)
