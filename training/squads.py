"""队伍库：决定每一局双方带什么 12 只背包、禁谁、选哪 6 只。三类背包 strong / normal / weird。"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
root = Path(os.environ.get("SEER_ROOT", BASE / "engine"))
sys.path.insert(0, str(root / "python"))
import seer_env as se
from seer_env import gear
from . import combos
from .baselines import decide

# 不读个人配置
gear.USER_BUILDS = root / "__squads_exclude_personal__.json"
assert not gear.USER_BUILDS.exists()
gear.user_builds.cache_clear()

KINDS = ("strong", "normal", "weird")
PAIRS = {(0, 0): .45, (0, 1): .12, (0, 2): .20, (1, 1): .05, (1, 2): .06, (2, 2): .12}
TAGS = ("cold", "uniform", "wild", "stones", "walls", "fast", "mono", "onecat", "awakened", "nopool", "slow_iv", "oddsuit", "oddres")
MAX_SHARE, MIN_SHARE = .35, .015          # 单只精灵在强背包里的出现率上下限
THREADS = int(os.environ.get("SQUAD_THREADS", 10))

NERA = 64
VERA = 4000                                          # 薇尔诗：站位决定能拿到哪些效果
IDS = np.array(sorted(se.implemented()), np.int32)
NP = len(IDS)
PIDX = np.full(int(IDS.max()) + 1, -1, np.int32)
PIDX[IDS] = np.arange(NP)
USAGE = np.array([se.PETS[int(i)]["usage"] for i in IDS], float)
_tier = json.loads((Path(__file__).parent / "data/tier.json").read_text())
FRESH = np.flatnonzero(np.isin(IDS, _tier["新增"]))   # 1.2.0 新增的精灵
_rank = {int(p): i for i, p in enumerate(_tier["顺序"])}
_known = np.array([[_rank[int(p)], u] for p, u in zip(IDS, USAGE) if u > 0 and int(p) in _rank])
for _i in np.flatnonzero(USAGE == 0):            # 没有使用率数据的，按榜单名次相近的估热度
    if int(IDS[_i]) in _rank:
        _near = np.argsort(np.abs(_known[:, 0] - _rank[int(IDS[_i])]), kind="stable")[:12]
        USAGE[_i] = np.exp(np.log(_known[_near, 1]).mean())
USAGE = np.maximum(USAGE, .05)
AWAKE = np.isin(IDS, se.implemented(awakened=True))
KING = np.array([se.king(int(i)) for i in IDS], bool)
RARE = np.array(se.tail_pets() if hasattr(se, "tail_pets") else [], np.int64)      # 没有手写魂印的精灵：魂印按原文条目近似，只临时换进对局
_race = np.array([sum(se.PETS[int(i)]["race"]) for i in RARE], float)
RARE_CUM = np.cumsum(np.exp(np.clip((_race - 720) / 25, -4, 1)))                  # 种族值高的多见
RARE_CUM = RARE_CUM / RARE_CUM[-1] if len(RARE) else RARE_CUM
CAP = np.array([0, 2, 3, 99])                  # 池子标签：0 禁止、1 限2、2 准限3、3 池外
POOL = np.full(NP, 3, np.int8)
for _q, _s in se.POOLS.values():
    POOL[np.isin(IDS, list(_s))] = {0: 0, 2: 1, 3: 2}[_q]
BANNED = np.flatnonzero(POOL == 0)              # 当期禁止池（精灵下标）
if len(BANNED):                                 # 热度是被禁压低的
    USAGE[BANNED] = np.maximum(USAGE[BANNED], np.median(USAGE[POOL == 1]))


def era_step(cur, rng, protect):
    """按换期规律推一期。protect（原禁止池）不再被禁、不掉到池外。"""
    hot = USAGE
    moved = np.zeros(NP, bool)
    new = cur.copy()

    def move(mask, n, to, up):
        c = np.flatnonzero(mask & ~moved)
        n = int(min(max(n, 0), len(c)))
        if n:
            w = hot[c] if up else 1 / hot[c]
            x = rng.choice(c, n, replace=False, p=w / w.sum())
            new[x], moved[x] = to, True

    n0, n1, n2 = (int((cur == i).sum()) for i in range(3))
    k, d, f = int(rng.integers(2, 5)), int(rng.integers(1, 4)), int(rng.integers(2, 5))
    if rng.random() < .4:                                            # 跨一级跳
        kind = int(rng.integers(4))
        src, dst = ((0, 2), (2, 0), (1, 3), (3, 1))[kind]
        move((cur == src) & ~(protect & (dst in (0, 3))), 1, dst, dst < src)
    move(cur == 0, n0, 1, False)
    move((cur == 1) & ~protect, k, 0, True)
    move(cur == 1, d, 2, False)
    u = 12 - n1 + k + d - n0 + int(rng.integers(-1, 2))
    move(cur == 2, u, 1, True)
    move((cur == 2) & ~protect, f, 3, False)
    move(cur == 3, 25 - n2 - d + u + f + int(rng.integers(-1, 2)), 2, True)
    return new


def make_eras():
    """第 0 个是当期，其余是假想的 1 期（约七成）或 2 期后。返回 (ERAS [64,NP], 单步 [(前,后)])。"""
    rng = np.random.default_rng(20261227)
    protect = POOL == 0
    eras, steps = [POOL], []
    while len(eras) < NERA:
        chain = [POOL]
        for _ in range(1 if rng.random() < .7 else 2):
            chain.append(era_step(chain[-1], rng, protect))
        last = chain[-1]
        if np.isin(last[protect], (0, 3)).any() or ((POOL == 3) & (last == 0)).any():
            continue
        eras.append(last)
        steps += list(zip(chain[:-1], chain[1:]))
    return np.stack(eras), steps


ERAS, ERA_STEPS = make_eras()
PTYPES = [se.PETS[int(i)]["type"].split("·") for i in IDS]
PHYS = np.array([gear.is_phys(int(i)) for i in IDS])


def _suitset():
    """前面是常规套装（按使用度抽），后面是固定生成的冷门搭配。"""
    r = np.random.default_rng(41)
    odd = [(0, 0, "")]
    suits, titles, visors = sorted(gear.SUIT_INFO), sorted(gear.TITLE_INFO), ["", *sorted(gear.VISORS)]
    for _ in range(47):
        odd.append((int(r.choice(suits)), int(r.choice(titles)), str(r.choice(visors))))
    return [s[:3] for s in gear.META_SUITS] + odd


SUITSET = _suitset()
NMETA = len(gear.META_SUITS)
_W = np.array([s[3] for s in gear.META_SUITS], float)
_W /= _W.sum()


# ───── 背包构造 ─────
def bucket(pets):
    """按 12 只名单哈希分桶：训练库只用 1-9 桶，评测只用 0 桶，两者不会重复。"""
    raw = np.sort(IDS[np.asarray(pets)]).astype("<i4").tobytes()
    return hashlib.sha256(b"squads-v4" + raw).digest()[0] % 10


def legal(pets, era=0):
    return len(set(pets)) == len(pets) and bool((np.bincount(ERAS[era][list(pets)], minlength=len(CAP)) <= CAP).all())


def fill(base, rng, weight, n=12, era=0):
    """在 base（精灵下标）后面按权重补到 n 只，保持合规；base 里不合规的跳过。"""
    out, left, pool = [], CAP.copy(), ERAS[era]

    def add(p):
        if p not in out and left[pool[p]] > 0:
            out.append(p)
            left[pool[p]] -= 1

    for p in base:
        if len(out) < n:
            add(int(p))
    if len(out) < n:
        key = np.log(np.maximum(weight, 1e-12)) + rng.gumbel(size=NP)
        key[weight <= 0] = -np.inf
        for p in np.argsort(-key):
            if not np.isfinite(key[p]) or len(out) == n:
                break
            add(int(p))
    for p in rng.permutation(NP):              # 权重名单不够时随便补
        if len(out) == n:
            break
        add(int(p))
    return out


def render(p, suit, rng, profile="normal"):
    """一只精灵的 spec。profile：strong / normal 或奇怪类型名。"""
    return render_pet(int(IDS[p]), AWAKE[p], suit, rng, profile)


def render_pet(pet, awake, suit, rng, profile="normal", kit=None, adv=None):
    if adv is None:
        adv = int(awake and rng.random() < {"awakened": 1., "strong": .93, "normal": .78}.get(profile, .5))
    tiers, vary, moves, fifth = ((.45, .4, .15), .3, .55, .7) if profile == "strong" else ((.5, .3, .2), .5, .6, .6)
    b = se.random_build(pet, rng, adv, tiers, vary, 0.)
    key = "skills_adv" if adv else "skills"
    wild = profile == "wild"
    swap = wild or rng.random() < moves                              # 前四格和第五分开抽：强力第五（多为特训第五）单独给概率
    b[key] = se.random_moves(pet, rng, adv, swap=.6 if swap else 0., fifth=fifth, stones=.1 if swap else 0., wild=.8 if wild else 0.)
    if kit:
        b[key] = [int(k) for k in kit]
    known = (se.default_build(pet, adv, user=False)["gems"] or {}) if rng.random() < .45 else None
    if "gems" in se.user_builds().get(pet, {}):                      # 手填的不动
        pass
    elif known is None or not {int(k) for k in known} <= {int(k) for k in b[key] if k}:                    # 宝石按最终配招来：四成半用攻略记录或默认（威力、主攻+1），其余按实际用量随机
        b["gems"] = se.random_gems(pet, b[key], rng, adv, .5 if wild else .1)
    else:
        b["gems"] = known or None
    res = (35, 35, 35, 0, 0, 5)                                      # 暴击、固定、百分比满级；全抗 5%
    style = None
    if profile == "walls":
        style = str(rng.choice(["物盾", "特盾", "双防"]))
    elif profile == "fast":
        style = str(rng.choice(["攻速", "速体"]))
    if style:
        s = se.default_build(pet, adv, b["tier"], style, user=False)
        b.update({k: s[k] for k in ("nature", "ev", "marks", "style")})
    if profile == "stones":
        b[key] = se.random_moves(pet, rng, adv, stones=1.)
        b["gems"] = None
    elif profile == "slow_iv":
        b["iv"] = {"速度": 0}
    elif profile == "oddres":
        b["trait"] = str(rng.choice(list(se.TRAITS)))
        pick = [str(n) for c in ("控制", "弱化") for n in rng.choice([k for k, v in se.ST_CLASS.items() if v == c], 3, replace=False)]
        b["status_res"] = dict(zip(pick, rng.permutation(list(se.random_res(rng).values())).tolist()))    # 异常种类和加点都乱配，仍守 3+3 和绿宝石总量
        res = [(35, 35, 35, 0, 0, 5), (5, 35, 35, 0, 0, 5), (35, 5, 35, 0, 0, 5), (35, 35, 5, 0, 0, 5), (20, 20, 20, 0, 0, 5), (0, 0, 0, 0, 0, 0)][rng.integers(6)]
    s = SUITSET[suit]
    return se.loadout(pet, build=b, suit=s[0], title=s[1], visor=s[2], res=res, adv=adv)


def regem(specs, rng):
    """换引擎后吃不到威力宝石的技能（连击、必定变威力，1.3.18 起）还镶着它的，按实际用量重抽一颗。原地改，返回改了几颗。"""
    power, n = se.GEMS["威力"], 0
    for x in specs.reshape(-1, specs.shape[-1]):
        for k in np.flatnonzero(x[23:28] == power):
            if x[1 + k] and se.is_varied(int(x[1 + k])):
                x[23 + k] = se.GEMS[se.random_gems(int(x[0]), [int(x[1 + k])], rng, int(x[20]))[int(x[1 + k])]]
                n += 1
    return n


def fill_res(specs):
    """旧配置只有 3 项单项抗性：补满 6 项并加上 5% 全抗，其余不动。固定评测对局换引擎时用。"""
    name = {v: k for k, v in se.ST.items()}
    out = np.array(specs)
    for x in out.reshape(-1, out.shape[-1]):
        if x[0] and (x[28:34] >> 8 > 0).sum() < 6:
            r = se.full_res({name[int(v) & 255]: int(v) >> 8 for v in x[28:34] if v})
            x[15:18] = 0, 0, 5
            x[28:34] = [se.ST[k] | v << 8 for k, v in r.items()]
    return out


def build(pets, suit, rng, profile):
    return np.stack([render(p, suit, rng, profile) for p in pets])


def meta_suit(rng):
    return int(rng.choice(NMETA, p=_W))


def unbanned(rng, era):
    """假想期里约六成背包带上刚解禁的原禁止池精灵。当期不消耗随机数。"""
    if not era or rng.random() >= .6:
        return []
    return [int(x) for x in rng.permutation(BANNED)[: 1 if rng.random() < .7 else 2]]


def normal_squad(rng, era=0, base=()):
    pets = fill([*unbanned(rng, era), *base], rng, USAGE, era=era)
    rng.shuffle(pets)
    return pets, meta_suit(rng), "normal"


def weird_squad(rng, tag, era=0, extra=()):
    name = TAGS[tag]
    w = np.ones(NP)
    base = []
    if name == "cold":
        w = (USAGE <= np.median(USAGE)).astype(float)
    elif name == "mono":
        types = sorted({t for x in PTYPES for t in x})
        t = types[rng.integers(len(types))]
        w = np.array([float(t in x) for x in PTYPES])
    elif name == "onecat":
        w = (PHYS == bool(rng.integers(2))).astype(float)
    elif name == "awakened":
        base = list(rng.permutation(np.flatnonzero(AWAKE)))[: int(rng.integers(8, 13))]
    elif name == "nopool":
        w = (ERAS[era] == 3).astype(float)
    elif name in ("wild", "stones", "walls", "fast", "slow_iv", "oddres"):
        w = np.sqrt(USAGE)
    base = [*extra, *base]
    if name != "nopool":
        base = unbanned(rng, era) + base
    pets = fill(base, rng, w, era=era)
    rng.shuffle(pets)
    suit = int(rng.integers(NMETA, len(SUITSET))) if name == "oddsuit" else meta_suit(rng)
    return pets, suit, name


def training_squad(make, rng):
    while True:
        pets, suit, profile = make(rng)
        if bucket(pets):
            return pets, suit, profile


# ───── 脚本对打 ─────
class Arena:
    def __init__(self, n=4096):
        self.env = se.BatchEnv(n, threads=THREADS, auto_reset=False)
        self.games = 0

    def play(self, a, b, seed):
        """a、b [M,6,36]，返回 a 方得分 [M]（胜 1 平 .5）。房主交替。"""
        e, n, out = self.env, self.env.n, np.empty(len(a))
        rng = np.random.default_rng((seed, 5))
        for c in range(0, len(a), n):
            m = min(n, len(a) - c)
            for i in range(n):
                j = c + i % m
                e.begin(i, (a[j], 6), (b[j], 6), host=j % 2, seed=seed * 100003 + j + 1)
            done = np.zeros(n, bool)
            act = np.zeros((n, 2), np.int32)
            while not done[:m].all():
                for s in (0, 1):
                    act[:, s] = decide("type", e.mask[:, s], e.obs["sk"][:, s, 0], e.obs["pet"][:, s, 0], rng)
                _, _, dn, info = e.step(act)
                assert not e.illegal
                done |= dn.astype(bool)
            r = e.info[:m, 0]
            out[c:c + m] = (r == 0) + .5 * (r == 2)
        self.games += len(a)
        return out


def fit_pets(arena, rng, games, future=False):
    """随机 6 只队伍对打，逻辑回归出每只精灵的加性强度。"""
    bank = []
    for _ in range(1500):
        suit = meta_suit(rng)
        era = int(rng.integers(1, NERA)) if future else 0
        bank.append(build(fill([], rng, np.ones(NP), 6, era), suit, rng, "strong"))
    bank = np.stack(bank)
    own = PIDX[bank[:, :, 0]]
    i = rng.integers(len(bank), size=(2, games))
    y = arena.play(bank[i[0]], bank[i[1]], int(rng.integers(1 << 30)))
    X = np.zeros((games, NP), np.float32)
    row = np.arange(games)[:, None]
    np.add.at(X, (row, own[i[0]]), 1)
    np.add.at(X, (row, own[i[1]]), -1)
    w = np.zeros(NP)
    for _ in range(6):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (y - p) - 3 * w
        H = (X * (p * (1 - p))[:, None].astype(np.float32)).T @ X + 3 * np.eye(NP)
        w += np.linalg.solve(H, g)
    return w - w.mean()


def core_pool():
    """旧资格赛合格队的六人组（精灵下标）。"""
    teams = json.loads(Path(__file__).with_name("data").joinpath("cores.json").read_text())
    indices = PIDX[np.asarray(teams)]
    if indices.shape != (342, 6) or (indices < 0).any():
        raise ValueError("队伍核心与当前引擎不匹配")
    return indices.tolist()


def strong_weight(rating):
    return np.sqrt(USAGE) * np.exp(rating * 2)


def strong_candidate(cores, rating, rng, era=0, base=()):
    """强六人核心 + 6 只替补（多数取自另一支强队）。"""
    w, u = strong_weight(rating), rng.random()
    if u < .55:
        core = cores[rng.integers(len(cores))]
    elif u < .7:
        core = fill(list(rng.permutation(np.flatnonzero(AWAKE)))[: rng.integers(1, 4)], rng, w, 6, era)
    else:
        core = fill([], rng, w, 6, era)
    other = list(cores[rng.integers(len(cores))]) if rng.random() < .7 else []
    rng.shuffle(other)
    return fill(unbanned(rng, era) + list(base) + list(core) + other, rng, w, era=era)


class Evaluator:
    """对固定参照队打分：一半用核心六人，一半从 12 只里随机选 6。同一下标的对手和选法固定。"""

    def __init__(self, arena, refs, games, seed):
        r = np.random.default_rng((seed, 9))
        self.arena, self.seed, self.games = arena, seed, games
        self.opp = refs[r.integers(len(refs), size=games)]
        self.sel = r.random((games, 12)).argsort(1)[:, :6]
        self.sel[: games // 2] = np.arange(6)

    def __call__(self, specs):
        a = specs[:, self.sel]                                            # [M,games,6,36]
        b = np.broadcast_to(self.opp, a.shape)
        y = self.arena.play(a.reshape(-1, 6, 36), b.reshape(-1, 6, 36), self.seed)
        return y.reshape(len(specs), self.games).mean(1)


def mutate(pets, specs, suit, rng, rating, count, lo, hi, out=(), core_first=True, era=0):
    """换 1~3 只或改培养。count 是当前强库各精灵出现的背包数；out 是被换掉的背包（离库）。返回 (pets, specs) 或 None。"""
    pets, specs = list(pets), specs.copy()
    change = set()
    if rng.random() < .2:
        change = set(int(i) for i in rng.choice(12, rng.integers(1, 4), replace=False))      # 只改培养/配招/觉醒
    else:
        for _ in range(rng.integers(1, 4)):
            w = strong_weight(rating) if rng.random() < .5 else 1. / (1 + count) ** 2
            w = w * (count < hi) * (ERAS[era] > 0)
            w[pets] = 0
            if not w.any():
                continue
            i = int(rng.integers(6, 12) if rng.random() < .6 or not core_first else rng.integers(6))
            new = int(rng.choice(NP, p=w / w.sum()))
            old, pets[i] = pets[i], new
            if not legal(pets, era):
                pets[i] = old
                continue
            change.add(i)
    # 上下限：离库背包里已在下限的精灵必须留在新背包里
    after = count.copy()
    after[list(out)] -= 1
    need = [p for p in out if after[p] < lo and p not in pets]
    for p in need:
        for i in rng.permutation(12):
            i = int(i)
            old = pets[i]
            if old in out and after[old] < lo:
                continue
            pets[i] = int(p)
            if legal(pets, era):
                change.add(i)
                break
            pets[i] = old
        else:
            return None
    after[pets] += 1
    if (after > hi).any() or (after[list(out)] < lo).any() or not legal(pets, era) or not bucket(pets) or not change:
        return None
    for i in change:
        specs[i] = render(pets[i], suit, rng, "strong")
    return pets, specs


def repair(pets, suits, specs, eras, count, lo, hi, rating, rng):
    """把 count 修到 [lo,hi]：只改 pets 里这些背包（原地），冷门精灵替掉热门精灵的位置。当期禁止的精灵只要求进得了的背包。"""
    can = (ERAS[eras] > 0).any(0)
    for _ in range(200000):
        over, under = np.flatnonzero(count > hi), np.flatnonzero((count < lo) & can)
        if not len(over) and not len(under):
            return
        new = int(under[rng.integers(len(under))]) if len(under) else None
        r = int(rng.integers(len(pets)))
        i = int(rng.integers(12))
        old = pets[r][i]
        if len(over):
            r = int(rng.choice([j for j in rng.integers(len(pets), size=64) if any(p in over for p in pets[j])] or [r]))
            hot = [j for j, p in enumerate(pets[r]) if p in over]
            if not hot:
                continue
            i = hot[rng.integers(len(hot))]
            old = pets[r][i]
        if new is None:
            w = strong_weight(rating) * (count < hi) * (ERAS[eras[r]] > 0)
            w[pets[r]] = 0
            new = int(rng.choice(NP, p=w / w.sum()))
        if count[old] <= lo or new in pets[r]:
            continue
        pets[r][i] = new
        if not legal(pets[r], eras[r]) or not bucket(pets[r]):
            pets[r][i] = old
            continue
        count[old] -= 1
        count[new] += 1
        specs[r, i] = render(new, suits[r], rng, "strong")
    raise AssertionError("强背包覆盖约束无法满足")


def make_strong(arena, cores, rating, k, rng, rounds, log=None):
    lo, hi = math.ceil(MIN_SHARE * k), int(MAX_SHARE * k)
    # 参照队：合格队渲染出来的六人组
    refs = np.stack([build(cores[i], meta_suit(rng), rng, "strong") for i in rng.permutation(len(cores))[:128]])
    ev = Evaluator(arena, refs, 24, int(rng.integers(1 << 30)))
    cand = []
    while len(cand) < 2 * k:
        p = strong_candidate(cores, rating, rng)
        if bucket(p):
            cand.append(p)
    suits = [meta_suit(rng) for _ in cand]
    specs = np.stack([build(p, s, rng, "strong") for p, s in zip(cand, suits)])
    score = ev(specs)
    # 按分数取，超过出现率上限的跳过
    count = np.zeros(NP, int)
    keep = []
    for i in np.argsort(-score):
        if len(keep) < k and (count[cand[i]] < hi).all():
            keep.append(i)
            count[cand[i]] += 1
    for i in np.argsort(-score):
        if len(keep) < k and i not in keep:
            keep.append(i)
    pets = [list(cand[i]) for i in keep]
    suits, specs = [suits[i] for i in keep], specs[keep]
    count = np.bincount(np.ravel(pets), minlength=NP)
    repair(pets, suits, specs, np.zeros(k, int), count, lo, hi, rating, rng)
    score = ev(specs)
    # 爬升：变异与父代在同一套对手上比较
    for it in range(rounds):
        if it == rounds // 2:                                            # 参照队换成当前最强的一批
            best = np.argsort(-score)[:192]
            ev = Evaluator(arena, specs[best, :6].copy(), 32, int(rng.integers(1 << 30)))
            score = ev(specs)
        children, cnt = [], count.copy()
        for r in range(len(pets)):
            c = mutate(pets[r], specs[r], suits[r], rng, rating, cnt, lo, hi, out=pets[r])
            children.append(c)
        kid = np.stack([specs[r] if c is None else c[1] for r, c in enumerate(children)])
        ks = ev(kid)
        accepted = 0
        for r in np.argsort(-(ks - score)):
            c = children[r]
            if c is None or ks[r] <= score[r]:
                continue
            after = count.copy()
            after[pets[r]] -= 1
            after[c[0]] += 1
            if (after[c[0]] > hi).any() or (after[pets[r]] < lo).any():
                continue
            count, pets[r], specs[r], score[r] = after, c[0], c[1], ks[r]
            accepted += 1
        if log:
            log(f"爬升 {it + 1}/{rounds}：接受 {accepted}，平均分 {score.mean():.3f}，累计对局 {arena.games}")
    return specs, np.array(suits), score


class Squads:
    ARRAYS = ("specs", "kind", "uid", "rating", "games", "suit", "tag", "pet_rating", "era")

    def __init__(self, data):
        data = {"era": np.zeros(len(data["specs"]), np.int8), **data}
        for k in self.ARRAYS:
            setattr(self, k, data[k])
        self.next_uid = int(data["next_uid"])
        self.pet_ids = IDS
        self._derive()

    def _derive(self):
        self.pidx = PIDX[self.specs[:, :, 0]]
        u = USAGE[self.pidx]
        self.logu = np.log(u)
        self.speed = self.specs[:, :, 11].astype(float)
        self.rows = [np.flatnonzero(self.kind == k) for k in range(3)]
        self._spread()

    def _spread(self):
        self.sigma = float(self.pet_rating.std()) + .05

    @classmethod
    def create(cls, seed, sizes=(1536, 1024, 1536), rounds=8, fit_games=200000, log=None):
        rng = np.random.default_rng((seed, 77))
        arena = Arena()
        rating = fit_pets(arena, rng, fit_games, future=True)
        if log:
            log(f"精灵强度拟合完成，标准差 {rating.std():.3f}")
        cores = core_pool()
        k = sum(sizes)
        data = dict(specs=np.zeros((k, 12, se.SPEC_N), np.int32), kind=np.repeat(np.arange(3), sizes).astype(np.int8),
                    uid=np.arange(k, dtype=np.int64), rating=np.full(k, 1500.), games=np.zeros(k, np.int64),
                    suit=np.zeros(k, np.int32), tag=np.full(k, -1, np.int8), pet_rating=rating, next_uid=k)
        ns, nn = sizes[0], sizes[1]
        data["specs"][:ns], data["suit"][:ns], _ = make_strong(arena, cores, rating, ns, rng, rounds, log)
        for r in range(ns, k):
            weird = r >= ns + nn
            tag = (r - ns - nn) % len(TAGS) if weird else -1
            pets, suit, profile = training_squad((lambda g, t=tag: weird_squad(g, t)) if weird else normal_squad, rng)
            data["specs"][r], data["suit"][r], data["tag"][r] = build(pets, suit, rng, profile), suit, tag
        self = cls(data)
        self._renew(rng, arena, .5)
        self.arena_games = arena.games
        return self

    # ───── 批量换阵容 ─────
    def _renew(self, rng, arena, share, fresh=False):
        """每类换掉 share 比例的行（场数少、评分低的优先）。
        fresh=False：换成假想期背包；fresh=True：各行保持当期或假想期，但每包带 2~5 只新精灵。"""
        chosen = []
        for rows in self.rows:
            order = lambda x: np.argsort(np.argsort(x, kind="stable"), kind="stable")
            rank = order(self.games[rows]) + order(self.rating[rows]) + rng.random(len(rows))
            chosen.append(rows[np.argsort(rank)][: int(len(rows) * share)])
        base = lambda: list(rng.permutation(FRESH)[: int(rng.integers(2, 6))]) if fresh else []
        when = lambda row: int(rng.integers(1, NERA)) if not fresh or self.era[row] else 0
        added = []
        for kind in (1, 2):
            for row in chosen[kind]:
                era, tag = when(row), int(self.tag[row])
                make = (lambda g: weird_squad(g, tag, era, base())) if kind == 2 else (lambda g: normal_squad(g, era, base()))
                pets, suit, profile = training_squad(make, rng)
                self._put(row, build(pets, suit, rng, profile), suit, tag, 1500, added, era)
        # 强背包：两倍候选过一遍脚本对打
        new, strong = chosen[0], self.rows[0]
        n = len(new)
        lo, hi = math.ceil(MIN_SHARE * len(strong)), int(MAX_SHARE * len(strong))
        kept = strong[~np.isin(strong, new)]
        cores = core_pool()
        cand, eras = [], []
        while len(cand) < 2 * n:
            era = when(new[len(cand) % n])
            p = strong_candidate(cores, self.pet_rating, rng, era, base())
            if bucket(p):
                cand.append(p)
                eras.append(era)
        suits = [meta_suit(rng) for _ in cand]
        specs = np.stack([build(p, x, rng, "strong") for p, x in zip(cand, suits)])
        refs = self.specs[kept[np.argsort(-self.rating[kept], kind="stable")][:192], :6].copy()
        score = Evaluator(arena, refs, 24, int(rng.integers(1 << 30)))(specs)
        count = np.bincount(PIDX[self.specs[kept, :, 0]].ravel(), minlength=NP)
        # 两组候选各自择优。混排会让假想期强队在每次升级时挤掉当期名额。
        keep, best = [], np.argsort(-score, kind="stable")
        future = sum(self.era[new] > 0) if fresh else n
        left = [n - future, future]
        for enforce_cap in (True, False):
            for i in best:
                group = int(eras[i] > 0)
                if not left[group] or (enforce_cap and (count[cand[i]] >= hi).any()):
                    continue
                if not enforce_cap and int(i) in keep:
                    continue
                keep.append(int(i))
                left[group] -= 1
                count[cand[i]] += 1
        assert not any(left)
        pets = [list(cand[i]) for i in keep]
        specs, suits, eras = specs[keep], [suits[i] for i in keep], np.array([eras[i] for i in keep])
        repair(pets, suits, specs, eras, count, lo, hi, self.pet_rating, rng)
        for row, x, suit, era in zip(new, specs, suits, eras):
            self._put(row, x, suit, -1, 1500, added, era)
        self._derive()

    @classmethod
    def refresh(cls, state):
        """在线换引擎。旧评分按编号保留，新精灵先给均分，分散放进三类训练背包。"""
        rng = np.random.default_rng(20261229)
        old = PIDX[np.asarray(state["pet_ids"])]
        if (old < 0).any():
            raise ValueError("新引擎缺少原有已实现精灵")
        rating = np.full(NP, float(state["pet_rating"].mean()))
        rating[old] = state["pet_rating"].numpy()
        data = {a: state[a].numpy().copy() for a in cls.ARRAYS}
        gems = regem(data["specs"], rng)
        self = cls(dict(data, pet_rating=rating, next_uid=state["next_uid"]))
        fresh = np.setdiff1d(np.arange(NP), old)
        # 每类最多更换两成，单次只新增一只时也给它一些出场机会。
        targets = {}
        for rows in self.rows:
            n = min(len(rows) // 5, len(fresh) * 24)
            for i, row in enumerate(rng.permutation(rows)[:n]):
                targets[row] = fresh[i % len(fresh)]
        for row, team in enumerate(self.pidx):
            era = int(self.era[row])
            if row not in targets and legal(team, era):
                continue
            first = [targets[row]] if row in targets else []
            if first and ERAS[era, first[0]] == 0:
                era = int(rng.choice(np.flatnonzero(ERAS[:, first[0]] > 0)))
            for _ in range(100):
                pets = fill([*first, *rng.permutation(team)], rng, USAGE, era=era)
                if len(pets) == 12 and legal(pets, era) and bucket(pets):
                    break
            else:
                raise RuntimeError("新阵容无法满足限制池及训练分桶")
            rng.shuffle(pets)
            tag, suit = int(self.tag[row]), int(self.suit[row])
            profile = TAGS[tag] if tag >= 0 else KINDS[self.kind[row]]
            self._put(row, build(pets, suit, rng, profile), suit, tag, 1500, [], era)
        self._derive()
        print(f"新增 {len(fresh)} 只精灵，重配 {self.next_uid - state['next_uid']} 个背包，换掉白镶的威力宝石 {gems} 颗", flush=True)
        return self

    @classmethod
    def carry(cls, state, **kw):
        """换引擎：能上场的精灵没变就原样带过去（评分、场次都留着），变了才重配。"""
        if state["pet_ids"] == [int(x) for x in IDS]:
            return cls.from_state({**state, "schema": str(se.schema()["sign"]), "version": se.__version__})
        return cls.upgrade(state, **kw)

    @classmethod
    def upgrade(cls, state, seed=20261229, games=120000, log=print):
        """旧引擎的队伍库换到当前引擎：按精灵编号对齐，评分照搬；全部背包按现在的培养概率重配；四成半背包换成带新精灵的阵容。
        新精灵的初始强度由脚本对打拟合，再按老精灵的对应关系换算到自博弈评分的尺度上。"""
        rng, arena = np.random.default_rng((seed, 79)), Arena()
        old = PIDX[np.array(state["pet_ids"])]
        assert (old >= 0).all(), "当前引擎缺少旧队伍库里的精灵"
        script, rating = fit_pets(arena, rng, games, future=True), np.zeros(NP)
        w = state["pet_rating"].numpy()
        k, c = np.polyfit(script[old], w, 1)
        rating[:] = c + max(k, 0.) * script
        rating[old] = w
        log(f"强度换算：斜率 {k:.3f}，相关 {np.corrcoef(script[old], w)[0, 1]:.3f}")
        data = {a: state[a].numpy().copy() for a in cls.ARRAYS}
        data.update(pet_rating=rating - rating.mean(), next_uid=state["next_uid"])
        self = cls(data)
        moved = patched = 0
        for row in range(len(self.specs)):
            profile = TAGS[self.tag[row]] if self.tag[row] >= 0 else KINDS[min(self.kind[row], 1)]
            pets = [int(x) for x in self.pidx[row]]
            if not legal(pets, self.era[row]):                           # 假想期名单随精灵总数重排了，期号要重新对：先找装得下的期，没有就换掉超额的几只
                fit = [e for e in range(1, NERA) if legal(pets, e)] if self.era[row] else []
                self.era[row] = int(rng.choice(fit)) if fit else self.era[row]
                moved += bool(fit)
                if not fit:
                    patched += 1
                    while True:
                        new = fill([pets[i] for i in rng.permutation(12)], rng, USAGE, era=int(self.era[row]))
                        if bucket(new):
                            break
                    pets = new
            self.specs[row] = build(np.array(pets), int(self.suit[row]), rng, profile)
        log(f"期号重新对应 {moved} 包，换掉超额精灵 {patched} 包")
        self.uid = np.arange(len(self.uid), dtype=np.int64) + self.next_uid
        self.next_uid += len(self.uid)
        self.games[:] = 0
        self._derive()
        self._renew(rng, arena, .45, fresh=True)
        self.arena_games = arena.games
        return self

    # ───── 排局 ─────
    def _worth(self, row, rng):
        """旧规则眼里 row 这套背包各只的威胁，越靠后越该禁。"""
        mine = self.pidx[row]
        r = rng.random()
        if r < .6:
            key = self.pet_rating[mine] + rng.gumbel(size=12) * (.5 * self.sigma)
        elif r < .8:
            key = self.logu[row] + rng.gumbel(size=12)
        else:
            key = rng.random(12)
        return key.argsort()

    def ban(self, row, rng):
        """旧规则：禁 row 的哪 3 只。"""
        return self._worth(row, rng)[9:]

    def pick(self, row, keep, rng):
        """旧规则：row 从剩下的 9 只 keep 里选 6 只，第一只首发。"""
        mine = self.pidx[row]
        if rng.random() < .7:
            v = self.pet_rating[mine[keep]] + rng.gumbel(size=9) * (.6 * self.sigma) + (keep < 6) * self.sigma
        else:
            v = rng.random(9)
        chosen = keep[v.argsort()[3:]]
        rng.shuffle(chosen)
        if rng.random() < .35:                                            # 偏向速度快的首发
            s = self.speed[row, chosen] ** 4
            i = int(np.searchsorted(s.cumsum(), rng.random() * s.sum()))
            chosen[[0, i]] = chosen[[i, 0]]
        v = np.flatnonzero(self.specs[row, chosen, 0] == VERA)            # 薇尔诗放 3、4 号位才能同时看相邻和隔位（cv50104526）
        if len(v) and v[0] not in (2, 3) and rng.random() < .8:
            i = 2 + int(rng.integers(2))
            chosen[[v[0], i]] = chosen[[i, v[0]]]
        return chosen

    def side(self, row, keep, banned, chosen, rng, specs=None):
        """一方的出战名单。chosen 的先后就是出战位置，第一只首发。"""
        specs = self.specs[row] if specs is None else specs
        cand = keep.copy()
        rng.shuffle(cand)
        pos = np.empty(12, np.int64)
        pos[cand] = np.arange(9)
        ids = specs[:, 0]
        king = np.array([se.king(int(i)) for i in ids])
        team = specs[chosen].copy()
        team[0, 35] = 1 + int(king.sum() - king[chosen].sum())  # 背包里没出战的精灵王数，引擎约定 +1
        return dict(row=int(row), uid=int(self.uid[row]), kind=int(self.kind[row]), team=team,
                    cand=ids[cand], slot=pos[chosen], banned=[int(x) for x in ids[banned]])

    def _side(self, row, opp, rng):
        """禁用和出阵都按旧规则。"""
        order = self._worth(row, rng)
        return self.side(row, order[:9], order[9:], self.pick(row, order[:9], rng), rng)

    def with_rare(self, rows, rng, share):
        """给一部分局临时换进没有手写魂印的精灵：真实对局里常碰到，不能没见过。返回 (双方配装 [2K,12,36], 换过的局 [K])。
        只影响这一局，不进队伍库，也不计入背包和精灵评分。"""
        rows = np.asarray(rows)
        specs, hit = self.specs[rows.reshape(-1)].copy(), (rng.random(len(rows)) < share) & (len(RARE) > 0)
        for k in np.flatnonzero(hit):
            only = rng.random() < .5                                      # 一半的局只有一方带
            for s in ([int(rng.integers(2))] if only else (0, 1)):
                n = 1 + int(rng.choice(4, p=(.4, .3, .2, .1)))
                pets = np.unique(RARE[np.searchsorted(RARE_CUM, rng.random(n), "right").clip(0, len(RARE) - 1)])
                profile = "strong" if rng.random() < .5 else "normal"
                for at, pet in zip(rng.choice(12, len(pets), replace=False), pets):
                    specs[2 * k + s, at] = render_pet(int(pet), False, int(self.suit[rows[k, s]]), rng, profile)
        return specs, hit

    def with_combo(self, rows, specs, rng):
        """给一部分背包临时换进一整套人类常用的配合（combos.py）。直接改 specs [2K,12,36]，返回 (换过的局 [K], {第几方: 必须上场的背包位置，先后即出战先后})。
        同 with_rare：只影响这一局，不进队伍库，不计评分。"""
        me, hit, force = np.asarray(rows).reshape(-1), np.zeros(len(rows), bool), {}
        for i in np.flatnonzero(rng.random(len(me)) < combos.SHARE):
            c = combos.draw(rng)
            ids, want, pool = specs[i, :, 0], [p["id"] for p in c["pets"]], ERAS[self.era[me[i]]]
            if not all(k < len(PIDX) and PIDX[k] >= 0 for k in want):
                continue
            for _ in range(20):                                           # 换掉哪几只：换完仍要守限制池名额
                free = [int(k) for k in rng.permutation(12) if ids[k] not in want]
                at = [int(np.flatnonzero(ids == k)[0]) if k in ids else free.pop() for k in want]
                new = ids.copy()
                new[at] = want
                in_pool = PIDX[new[new < len(PIDX)]]
                if (np.bincount(pool[in_pool[in_pool >= 0]], minlength=len(CAP)) <= CAP).all():
                    break
            else:
                continue
            for p, k in zip(c["pets"], at):
                specs[i, k] = render_pet(p["id"], AWAKE[PIDX[p["id"]]], int(self.suit[me[i]]), rng, "strong", combos.moves(p, rng), p.get("adv"))
            hit[i // 2] = True
            if rng.random() < combos.FORCE:
                force[int(i)] = at
        combos.strip(specs, rng)                                          # 库坦这类常有人不带魂印，每局重新抽
        return hit, force

    def _pick_a(self, k, rng):
        c = self.rows[k][rng.integers(len(self.rows[k]), size=8)]
        w = np.exp((self.rating[c] - 1500) / 400) / np.sqrt(1 + self.games[c])
        return c[min(int(np.searchsorted(w.cumsum(), rng.random() * w.sum())), 7)]

    def _pick_b(self, k, a, rng):
        c = self.rows[k][rng.integers(len(self.rows[k]), size=8)]
        if rng.random() >= .2:
            w = np.exp(-((self.rating[c] - self.rating[a]) / 200) ** 2) + 1e-9
            j = min(int(np.searchsorted(w.cumsum(), rng.random() * w.sum())), 7)
        else:
            j = 0
        if c[j] == a:
            c[j] = self.rows[k][(np.searchsorted(self.rows[k], a) + 1) % len(self.rows[k])]
        return c[j]

    _KEYS = list(PAIRS)
    _CUM = np.cumsum(list(PAIRS.values()))

    def pair(self, rng):
        """抽一局双方的背包。"""
        ka, kb = self._KEYS[min(int(np.searchsorted(self._CUM, rng.random() * self._CUM[-1], "right")), 5)]
        a = self._pick_a(ka, rng)
        b = self._pick_b(kb, a, rng)
        if rng.random() < .5:
            a, b = b, a
        return a, b

    def draw(self, rng):
        """抽背包并按旧规则选人。"""
        a, b = self.pair(rng)
        return dict(pair=(int(self.kind[a]), int(self.kind[b])), sides=[self._side(a, b, rng), self._side(b, a, rng)])

    # ───── 在线评分与进化 ─────
    def record(self, sides, score0):
        a, b = sides[0]["row"], sides[1]["row"]
        if self.uid[a] != sides[0]["uid"] or self.uid[b] != sides[1]["uid"]:
            return                                                        # 该行已被进化替换
        ra, rb = self.rating[a], self.rating[b]
        e = 1 / (1 + 10 ** ((rb - ra) / 400))
        for row, d in ((a, score0 - e), (b, e - score0)):
            self.rating[row] += max(8, 40 / (1 + self.games[row] / 20)) * d
            self.games[row] += 1
        ia, ib = (PIDX[np.asarray(s["pets"]) if "pets" in s else s["team"][:, 0]] for s in sides)
        w = self.pet_rating
        g = score0 - 1 / (1 + math.exp(min(30, max(-30, float(w[ib].sum() - w[ia].sum())))))
        for i, s in ((ia, 1), (ib, -1)):
            w[i] += .01 * (s * g - .002 * w[i])
        w -= w.mean()

    def _put(self, row, specs, suit, tag, rating, added, era=0):
        self.specs[row], self.suit[row], self.tag[row], self.era[row] = specs, suit, tag, era
        self.rating[row], self.games[row], self.uid[row] = rating, 0, self.next_uid
        self.next_uid += 1
        added.append((int(self.uid[row]), KINDS[self.kind[row]], specs.copy()))

    def plan_evolution(self, seed):
        """在本批记完分的副本上进化，按新 uid 顺序传递替换行。"""
        copy = Squads(dict(next_uid=self.next_uid, **{k: getattr(self, k).copy() for k in self.ARRAYS}))
        added = copy.evolve(np.random.default_rng(seed))
        rows = np.flatnonzero(copy.uid != self.uid)
        rows = rows[np.argsort(copy.uid[rows])]
        if not np.array_equal(copy.uid[rows], [uid for uid, _, _ in added]):
            raise ValueError("进化行与新增队伍顺序不一致")
        return rows, copy.next_uid, {k: getattr(copy, k)[rows] for k in self.ARRAYS if k != "pet_rating"}

    def commit_evolution(self, patch):
        rows, self.next_uid, data = patch
        for k, values in data.items():
            getattr(self, k)[rows] = values
        self._derive()
        return [(int(self.uid[i]), KINDS[self.kind[i]], self.specs[i].copy()) for i in rows]

    def evolve(self, rng, min_games=20):
        self._spread()
        added = []
        strong, normal, weird = self.rows
        k = len(strong)
        lo, hi = math.ceil(MIN_SHARE * k), int(MAX_SHARE * k)
        count = np.bincount(PIDX[self.specs[strong, :, 0]].ravel(), minlength=NP)
        ripe = strong[self.games[strong] >= min_games]
        losers = list(ripe[np.argsort(self.rating[ripe])][: int(.08 * k)])
        median = np.median(self.rating[strong])
        grads = weird[(self.games[weird] >= min_games) & (self.rating[weird] > median)]
        grads = list(grads[np.argsort(-self.rating[grads])])[: max(1, len(losers) // 4)]
        parents = strong[~np.isin(strong, losers)]
        groups = {}
        for future in (False, True):                                     # 当期行由当期父代补，假想期同理
            g = parents[(self.era[parents] > 0) == future]
            if len(g):
                w = np.exp((self.rating[g] - self.rating[g].max()) / 100)
                groups[future] = (g, w / w.sum())
        excess = int((self.era[strong] > 0).sum()) - k // 2
        for row in losers:
            was_future = bool(self.era[row] > 0)
            # 旧库已经偏斜时，只在正常淘汰时校正，保留现役高分阵容。
            future = False if excess > 0 else True if excess < 0 else was_future
            out = [int(x) for x in PIDX[self.specs[row, :, 0]]]
            g = next((x for x in grads if (self.era[x] > 0) == future), None)
            if g is not None:
                grads.remove(g)
                new = [int(x) for x in PIDX[self.specs[g, :, 0]]]
                after = count.copy()
                after[out] -= 1
                after[new] += 1
                if (after[out] >= lo).all() and (after[new] <= hi).all():
                    count = after
                    self._put(row, self.specs[g].copy(), self.suit[g], -1, self.rating[g], added, self.era[g])
                    excess += int(future) - int(was_future)
                    continue
            for _ in range(20 if future in groups else 0):
                p = int(rng.choice(groups[future][0], p=groups[future][1]))
                pets = [int(x) for x in PIDX[self.specs[p, :, 0]]]
                c = mutate(pets, self.specs[p], int(self.suit[p]), rng, self.pet_rating, count, lo, hi, out=out, era=int(self.era[p]))
                if c:
                    count[out] -= 1
                    count[c[0]] += 1
                    self._put(row, c[1], self.suit[p], -1, (self.rating[p] + 1500) / 2, added, self.era[p])
                    excess += int(future) - int(was_future)
                    break
        new_era = lambda row: int(rng.integers(1, NERA)) if self.era[row] else 0
        for row in rng.choice(normal, len(normal) // 10, replace=False):
            era = new_era(row)
            pets, suit, profile = training_squad(lambda g: normal_squad(g, era), rng)
            self._put(row, build(pets, suit, rng, profile), suit, -1, 1500, added, era)
        for row in rng.choice(weird, len(weird) // 10, replace=False):
            tag, era = int(self.tag[row]), new_era(row)
            pets, suit, profile = training_squad(lambda g: weird_squad(g, tag, era), rng)
            self._put(row, build(pets, suit, rng, profile), suit, tag, 1500, added, era)
        self._derive()
        return added

    # ───── 存取与统计 ─────
    def state(self):
        import torch
        out = {k: torch.from_numpy(np.array(getattr(self, k))) for k in self.ARRAYS}
        out.update(next_uid=int(self.next_uid), pet_ids=[int(x) for x in IDS], version=se.__version__, schema=str(se.schema()["sign"]))
        return out

    def load(self, state):
        assert state["pet_ids"] == [int(x) for x in IDS] and state["schema"] == str(se.schema()["sign"]), "队伍库与当前引擎不匹配"
        for k in self.ARRAYS:
            setattr(self, k, state[k].numpy().copy())
        self.next_uid = state["next_uid"]
        self._derive()

    @classmethod
    def from_state(cls, state):
        self = cls.__new__(cls)
        self.pet_ids = IDS
        self.load(state)
        return self

    def stats(self):
        out = {"kinds": {n: int(len(r)) for n, r in zip(KINDS, self.rows)}}
        for n, r in zip(KINDS, self.rows):
            count = np.bincount(self.pidx[r].ravel(), minlength=NP)
            out[n] = dict(species=int((count > 0).sum()), max_share=float(count.max() / len(r)), min_share=float(count.min() / len(r)),
                          rating=[float(x) for x in np.percentile(self.rating[r], [5, 50, 95])], games=float(self.games[r].mean()))
        top = np.argsort(-self.pet_rating)
        share = np.bincount(self.pidx.ravel(), minlength=NP) / len(self.specs)
        out["banned"] = {se.PETS[int(IDS[i])]["name"]: float(share[i]) for i in BANNED}
        out["top_pets"] = [[se.PETS[int(IDS[i])]["name"], round(float(self.pet_rating[i]), 3)] for i in top[:8]]
        return out


def evolve_apart(data, seed):
    """在独立进程里算一次进化，返回替换行。data 是各数组的副本和 next_uid。"""
    return Squads(data).plan_evolution(seed)


def held_out(seed, pairs):
    """评测专用背包，两两一对：strong×strong、normal×normal、weird×weird 各 pairs 对；都在 0 号桶，与训练库不重复。"""
    rng = np.random.default_rng((seed, 991))
    arena = Arena()
    rating = fit_pets(arena, rng, 60000)
    cores = core_pool()

    def held(make):
        while True:
            pets, suit, profile = make()
            if not bucket(pets):
                return pets, suit, profile

    n = 2 * pairs
    strong = [held(lambda: (strong_candidate(cores, rating, rng), meta_suit(rng), "strong")) for _ in range(3 * n)]
    specs = np.stack([build(p, s, rng, pr) for p, s, pr in strong])
    refs = np.stack([build(cores[i], meta_suit(rng), rng, "strong") for i in rng.permutation(len(cores))[:128]])
    best = np.argsort(-Evaluator(arena, refs, 24, int(rng.integers(1 << 30)))(specs))[:n]
    items = [(specs[i], strong[i][1], -1) for i in rng.permutation(best)]
    for i in range(n):
        p, s, pr = held(lambda: normal_squad(rng))
        items.append((build(p, s, rng, pr), s, -1))
    for i in range(n):
        tag = i % len(TAGS)
        p, s, pr = held(lambda: weird_squad(rng, tag))
        items.append((build(p, s, rng, pr), s, tag))
    k = len(items)
    lib = Squads(dict(specs=np.stack([x[0] for x in items]), kind=np.repeat(np.arange(3), n).astype(np.int8),
                      uid=-1 - np.arange(k, dtype=np.int64), rating=np.full(k, 1500.), games=np.zeros(k, np.int64),
                      suit=np.array([x[1] for x in items], np.int32), tag=np.array([x[2] for x in items], np.int8),
                      pet_rating=rating, next_uid=0))
    return lib, rng


def holdout(seed, pairs):
    """固定评测对局：双方按旧规则选好人，只考对战。"""
    lib, rng = held_out(seed, pairs)
    out = []
    for a in range(0, len(lib.specs), 2):
        kind = int(lib.kind[a])
        out.append(dict(pair=(kind, kind), sides=[lib._side(a, a + 1, rng), lib._side(a + 1, a, rng)]))
    return out


def held_squads(seed, pairs, rating):
    """选人评测的固定背包。旧规则按 rating（训练到现在的精灵强度）选人，之后不再变，当标尺用。"""
    lib, _ = held_out(seed, pairs)
    return dict(specs=fill_res(lib.specs), kind=lib.kind, uid=lib.uid, rating=lib.rating, games=lib.games, suit=lib.suit, tag=lib.tag, pet_rating=rating.copy(), next_uid=0)


def holdout_future(seed, pairs, fresh=False):
    """换期评测：strong / normal / weird 各 pairs 对，双方都是假想期背包，每对至少一方出战带原禁止池精灵（轮流）。0 号桶。
    fresh=True 时改测 1.2.0 新精灵：当期与假想期各半，双方背包各带 4 只，轮流覆盖全部新精灵，每对至少一方出战带指定的一只。"""
    rng = np.random.default_rng((seed, 993 if fresh else 992))
    focus = rng.permutation(FRESH) if fresh else BANNED
    arena = Arena()
    rating = fit_pets(arena, rng, 60000, future=True)
    cores = core_pool()
    k = 6 * pairs

    def held(kind, force, tag):
        for _ in range(4096):
            era = 0 if fresh and rng.random() < .5 else int(rng.integers(1, NERA))
            if force and not legal(force, era):
                continue
            if kind == 0:
                pets, suit, profile = strong_candidate(cores, rating, rng, era), meta_suit(rng), "strong"
            elif kind == 1:
                pets, suit, profile = normal_squad(rng, era)
            else:
                pets, suit, profile = weird_squad(rng, tag, era)
            if force is not None and not set(force) <= set(pets):
                pets = fill([*force, *pets], rng, USAGE, era=era)
            if not bucket(pets):
                return pets, suit, profile, era
        raise RuntimeError(f"无法生成合规评测背包：{kind=} {force=}")

    refs = np.stack([build(cores[i], meta_suit(rng), rng, "strong") for i in rng.permutation(len(cores))[:128]])
    # 每组正好 3 个候选各 24 局。用 4096 并行局会重复计算 4024 局。
    ev = Evaluator(Arena(3 * 24), refs, 24, int(rng.integers(1 << 30)))
    items = []
    for i in range(k):
        kind, j = i // (2 * pairs), i % (2 * pairs)
        force = [int(focus[(j // 2) % len(BANNED)])] if j % 2 == 0 else None
        if fresh:
            force = [int(focus[(4 * i + d) % len(focus)]) for d in range(4)]
        tag = (j // 2) % len(TAGS) if kind == 2 else -1
        cand = [held(kind, force, tag) for _ in range(3 if kind == 0 else 1)]
        specs = np.stack([build(p, x, rng, pr) for p, x, pr, _ in cand])
        best = int(ev(specs).argmax()) if kind == 0 else 0
        items.append((specs[best], cand[best][1], tag, cand[best][3]))
    lib = Squads(dict(specs=np.stack([x[0] for x in items]), kind=np.repeat(np.arange(3), 2 * pairs).astype(np.int8),
                      uid=-1 - np.arange(k, dtype=np.int64), rating=np.full(k, 1500.), games=np.zeros(k, np.int64),
                      suit=np.array([x[1] for x in items], np.int32), tag=np.array([x[2] for x in items], np.int8),
                      era=np.array([x[3] for x in items], np.int8), pet_rating=rating, next_uid=0))
    out = []
    for m in range(3 * pairs):
        a, b = 2 * m, 2 * m + 1
        force = int(IDS[focus[(4 * a) % len(focus)] if fresh else BANNED[(m % pairs) % len(BANNED)]])
        if force not in lib.specs[a, :, 0]:
            raise RuntimeError(f"评测背包缺少指定精灵 {force}")
        for _ in range(512):
            sa = lib._side(a, b, rng)
            if force in sa["team"][:, 0]:
                break
        else:
            raise RuntimeError(f"评测出阵未能抽到 {force}")
        sides = [sa, lib._side(b, a, rng)]
        if rng.random() < .5:
            sides.reverse()
        out.append(dict(pair=(m // pairs, m // pairs), sides=sides))
    return out


if __name__ == "__main__":
    import time
    import torch
    t = time.time()
    lib = Squads.create(20261227, log=lambda s: print(f"[{time.time() - t:6.1f}s] {s}", flush=True))
    path = BASE / "training/data/squads-v6.pt"
    path.parent.mkdir(exist_ok=True)
    torch.save(lib.state(), path)
    print(f"生成耗时 {time.time() - t:.1f}s，对局 {lib.arena_games}，保存 {path}")
    print(json.dumps(lib.stats(), ensure_ascii=False))
