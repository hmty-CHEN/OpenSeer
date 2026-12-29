"""魂印私有计数、印记层数进观测（src/obs_cnt.cpp）。重点是两条自动检查：用到的槽都登记了；声明“不给”的槽清零后对局走向不变。"""
import ctypes as C, functools
import numpy as np
from seer_env import *
from seer_env import _lib as L
N_SOULMARK = L.N_SOULMARK
from test_a2 import S, hit, NOP, ME, FOE, N
from test_check_a import own

HID = ('shown', 'skip')


@functools.cache
def offs():
    """状态内存里 v、w、sm、eq 的字节位置：改一个值，看哪里变了。返回 (字段起点, 精灵间隔, 一方间隔)。"""
    b = Battle([5000, 3432], [5000, 3432])
    def at(f, side, slot, k):
        o = b.get(f, side, slot, k); b.set(f, 0x5A5B, side, slot, k); x = np.frombuffer(b.save().raw, np.uint8); b.set(f, 0x2526, side, slot, k); y = np.frombuffer(b.save().raw, np.uint8); b.set(f, o, side, slot, k); return int(np.flatnonzero(x != y)[0])
    v = at('v', 0, 0, 0); assert at('v', 0, 0, 1) == v + 2 and at('w', 0, 0, 0) == v + 28
    return dict(v=v, sm=at('sm', 0, 0, 0), eq=at('eq', 0, 0, 0), suit=at('suit', 0, 0, 0)), at('v', 0, 1, 0) - v, at('v', 1, 0, 0) - v


def saves(e, buf):
    for i in range(e.n): L.lib.seer_save(e._h, i, C.c_void_p(buf[i].ctypes.data))
def i16(buf, o, n=1): return np.ndarray((len(buf), n), np.int16, buf.data, o, (buf.shape[1], 2))      # 直接指向 buf 的视图，可写
def world(seed, N, awakened=.5):
    s, n = random_teams(1024, mode='狂野', weighted=False, seed=seed, placeholder=.02, awakened=awakened, traits=PVP_TRAITS); r = np.random.default_rng(seed); su = [i for i in range(1, 512) if lib_equip(i)]; s[..., 21] = r.choice(su, (len(s), 1))
    e = BatchEnv(N, 2, teams=(s, n), items=5, info='full'); e.reset(seed); return e, r


def test_table_is_well_formed():
    for suit, ids in ((False, range(1, N_SOULMARK)), (True, range(1, 512))):
        for i in ids:
            r = counter_rows(i, suit); k = [x[1] in HID for x in r]; assert k == sorted(k), (i, '不占位的行要放在最后')
            assert len(counter_names(i, suit)) <= (4 if suit else L.OCN) and all(x[3] for x in r) and all(0 <= x[0] < (8 if suit else 22) for x in r), i
            assert len(set(counter_names(i, suit))) == len(counter_names(i, suit)), (i, '名称重复')


def test_every_nonzero_slot_is_declared():
    f, dp, ds = offs(); known = {i: {x[0] for x in counter_rows(i)} for i in range(1, N_SOULMARK)}; ks = {i: {x[0] for x in counter_rows(i, True)} for i in range(512)}; bad = set(); seen = set()
    for seed in (1, 2):
        e, r = world(seed, 128); buf = np.zeros((128, L.STATE_SIZE), np.uint8)
        for t in range(90):
            e.step(e.random_actions(r).copy())
            if t % 2: continue
            saves(e, buf)
            for q in (0, 1):
                for i, k in zip(*np.nonzero(i16(buf, f['eq'] + q * ds, 8))):
                    if k not in ks[int(i16(buf, f['suit'] + q * ds)[i, 0])]: bad.add(('套装', int(i16(buf, f['suit'] + q * ds)[i, 0]), int(k)))
                for p in range(6):
                    sm = i16(buf, f['sm'] + q * ds + p * dp)[:, 0]
                    for i, k in zip(*np.nonzero(i16(buf, f['v'] + q * ds + p * dp, 22))):
                        seen.add(int(sm[i]))
                        if int(k) not in known.get(int(sm[i]), ()): bad.add(('魂印', int(sm[i]), int(k)))
    assert not bad, f'这些槽没在 obs_cnt.cpp 登记：{sorted(bad)}'; assert len(seen) > 110, len(seen)


def hidden_slots_do_not_matter(seed, steps=60, N=192, ahead=2, switchy=.4):
    """每局随机挑一个“观测里看不到”的非 0 槽清零，之后用同样的动作和随机数走 ahead 步，观测必须完全一样。switchy：额外强制换人的比例（换人时的效果早于回合开始，最容易撞上“持续到下次回合开始”）。
    返回 [(魂印号或'套装', 编号, 槽)]：不一样的、检查过的。"""
    f, dp, ds = offs(); a, r = world(seed, N); b = BatchEnv(N, 2, teams=None, items=5, info='full'); b.set_teams(*random_teams(64, seed=seed)); buf = np.zeros((N, L.STATE_SIZE), np.uint8); bad = set(); done = set()
    def act():
        x = a.random_actions(r).copy(); m = a.mask[:, :, 5:11] * r.random((N, 2, 6)); s = (r.random((N, 2)) < switchy) & (m.max(-1) > 0); return np.where(s, 5 + m.argmax(-1), x).astype(np.int32)
    def pick_slot(R, x, o):                                   # 该精灵（或套装）里可清零的槽
        vis = {}; k = 0
        for s, op, _, _ in R:
            if op == 'skip': vis.setdefault(s, 0); continue
            vis[s] = 1. if op in ('shown', 'since') else vis.get(s, 0) or float(o[k]); k += op != 'shown'      # since 的 0 也是有效信息
        return [s for s, v in vis.items() if x[s] and not v]
    for t in range(steps):
        a.step(act()); saves(a, buf); cn, g = a.obs['sm_cnt'][:, 0].copy(), a.obs['g'][:, 0].copy(); pick = {}
        sm = np.stack([np.stack([i16(buf, f['sm'] + q * ds + p * dp)[:, 0] for p in range(6)], 1) for q in (0, 1)], 1); su = np.stack([i16(buf, f['suit'] + q * ds)[:, 0] for q in (0, 1)], 1)
        V = [[i16(buf, f['v'] + q * ds + p * dp, 22) for p in range(6)] for q in (0, 1)]; Q = [i16(buf, f['eq'] + q * ds, 8) for q in (0, 1)]
        for i in range(N):
            c = [(int(sm[i, q, p]), s, V[q][p]) for q in (0, 1) for p in range(6) for s in pick_slot(counter_rows(int(sm[i, q, p])), V[q][p][i], cn[i, q, p])]
            c += [(-int(su[i, q]), s, Q[q]) for q in (0, 1) for s in pick_slot(counter_rows(int(su[i, q]), True), Q[q][i], g[i, 43 + 8 * q:47 + 8 * q])]
            if c: id, s, arr = c[r.integers(len(c))]; arr[i, s] = 0; pick[i] = (id, s)
        keep = [a.save(i) for i in range(N)]; live = set(pick); done |= set(pick.values())
        for i in range(N): b.load(i, buf[i].tobytes())
        for _ in range(ahead):
            x = act(); a.step(x); b.step(x); live -= {i for i in live if a.done[i] or b.done[i]}; diff = np.zeros(N, bool)
            for k in a.obs: diff |= (a.obs[k] != b.obs[k]).reshape(N, -1).any(1)
            for i in list(live):
                if diff[i]: bad.add(pick[i]); live.discard(i)
        for i in range(N): a.load(i, keep[i]); a.reseed(i, int(r.integers(1, 1 << 60)))
    return bad, done


def test_hidden_slots_do_not_matter():
    bad, done = hidden_slots_do_not_matter(5); assert not bad, f'(编号，负数为套装；槽)：{sorted(bad)}'; assert len(done) > 80, len(done)


# ───────── 数值 ─────────
def view(b, side=0, info='full'):
    """把单局状态载入批量环境，取某一方视角的观测。"""
    e = BatchEnv(1, 1, info=info); e.load(0, b.save()); L.lib.seer_refresh(e._h, 0); return {k: v[0, side].copy() for k, v in e.obs.items()}
def cnt(b, name, q=0, p=0, side=0, info='full'): sm = b.get('sm', q if side == 0 else 1 - q, p); return float(view(b, side, info)['sm_cnt'][q, p, counter_names(sm).index(name)])
def near(a, b): assert abs(a - b) < 1e-5, (a, b)


def test_layers_flags_and_expiry():
    b = own(1014, [hit()], fsk=[NOP], fstats=(9000, 300, 200, 300, 200, 100)); b.step(0, N); near(cnt(b, '本次在场使用攻击技能次数'), .25); b.step(0, N); near(cnt(b, '本次在场使用攻击技能次数'), .5)
    b = own(821, fsk=[NOP]); b.step(N, N); near(cnt(b, '首次登场效果剩余回合'), .5); b.step(N, N); near(cnt(b, '首次登场效果剩余回合'), 0); near(cnt(b, '已首次登场'), 1)
    b = own(1966, [NOP]); b.step(N, N); b.set('v', 2, 0, 0, 0); b.set('v', 3, 0, 0, 1); b.set('v', 1, 0, 0, 2); near(cnt(b, '技能 3 的点亮次序'), .25); near(cnt(b, '技能 1 的点亮次序'), .5); near(cnt(b, '技能 2 的点亮次序'), 0); near(cnt(b, '雷辰点亮数'), .5)
    b = own(1724, [NOP]); b.step(N, N); assert [cnt(b, f'{c}色龙鳞') for c in '红黄蓝'] == [1, 1, 1]; b.set('v', 5, 0, 0, 0); assert [cnt(b, f'{c}色龙鳞') for c in '红黄蓝'] == [1, 0, 1]
    b = own(2139, [NOP], fsk=[NOP]); b.step(N, N); near(cnt(b, '源式阵列还要等几回合'), .2); near(cnt(b, '源式阵列触发次数'), .25); b.step(N, N); near(cnt(b, '源式阵列还要等几回合'), 0)          # 第 1 回合触发，第 3 回合才能再用
    b = own(2172, [NOP]); b.step(N, N); b.set('v', 1 + 6, 0, 0, 4); near(cnt(b, '循天机记录的异常：控制类'), 1); near(cnt(b, '循天机记录的异常：弱化类'), 0); near(cnt(b, '循天机记录的异常：编号'), 7 / L.N_STATUS)     # 害怕=6

def test_opponent_sees_public_counters_only():
    b = own(1014, [hit()], fsk=[NOP], team=(spec(3432, stats=ME),), fstats=(9000, 300, 200, 300, 200, 100)); b.step(0, N)
    near(cnt(b, '本次在场使用攻击技能次数', q=1, p=0, side=1, info='seen'), .25)                              # 对手见过的精灵：计数公开
    b = own(2149, [hit(), NOP], fsk=[NOP]); b.step(0, N); own_pp = cnt(b, '副位技能 1 PP'); assert own_pp > 0 and cnt(b, '副位技能 2 PP') > 0
    near(cnt(b, '副位技能 1 PP', q=1, side=1, info='seen'), own_pp); near(cnt(b, '副位技能 2 PP', q=1, side=1, info='seen'), 0); assert cnt(b, '副位技能 2 PP', q=1, side=1, info='full') > 0     # 没用过的技能不公开
    b = Battle([3432, 5000], [3432, 5000]); b.set('sm', 1791, 1, 1); b.set('v', 6, 1, 1, 0); assert cnt(b, '空妄诗章数', q=1, p=1, info='full') == .5
    assert (view(b, 0, 'seen')['sm_cnt'][1, 1] == 0).all() and (view(b, 0, 'names')['sm_cnt'][1, 1] != 0).any()      # 没见过的精灵全 0

def test_marks_scaled_and_kept_on_bench():
    b = own(1932, [hit()], fsk=[NOP], team=(0,), fstats=(30000, 300, 200, 300, 200, 100))
    for _ in range(8): b.step(0, N); b.set('pp', 9, 0, -1, 0)
    row = lambda: next((x for i, x in zip(o['fx_id'][0], o['fx'][0]) if i == 5201), None)
    o = view(b); x = row(); near(x[8], .08); near(x[15], 1.6); near(x[16], 0); near(x[9], .01)
    b.step(6, N); o = view(b); x = row(); assert x is not None and x[0] == 1; near(x[15], 1.6); near(x[16], 1 / 6)      # 换下后层数还在，标出是第 1 只
    o = view(b, 1); r = next(x for i, x in zip(o['fx_id'][1], o['fx'][1]) if i == 5201); near(r[16], 1 / 6)

def test_suit_counters():
    from seer_env.data import spec as sp
    b = Battle([sp(3432, suit=435, stats=ME)], [sp(0, stats=(9000, 300, 200, 300, 200, 100))]); b.op('drop', 0, 0, 0); b.step(0, N); v = b.get('eq', 0, 0, 0); assert v > 0; near(view(b)['g'][43], v / 10); assert counter_names(435, True) == ['胜天之力层数']
    b = Battle([sp(3432, suit=427, stats=ME)], [0]); b.step(N, N); near(view(b)['g'][43], 0); b.set_hp(0, 10); b.step(N, N); near(view(b)['g'][43], 1); near(view(b, 1)['g'][51], 1)                                          # 记的是回合号：只在有效的那回合为 1
