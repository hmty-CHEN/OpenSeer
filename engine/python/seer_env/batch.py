"""批量对战环境。所有数组都是引擎直接写入的 numpy 视图：step/reset 后内容就地更新，要保留请自行 copy()。"""
import ctypes as C, os
import numpy as np
from . import _lib as L
from ._lib import lib, Opt, Buf
from .data import team

INFO = {'seen': 0, 'names': 1, 'full': 2}      # 对手信息：只给见过的 / 6 只名单公开但技能用过才公开 / 全公开
MODES = {'竞技': 0, 'ranked': 0, '狂野': 1, 'wild': 1}
A_SKILL, A_SWITCH, A_PASS, A_ITEM, A_FLEE, A_HP, A_PP, N_ACT = 0, 5, 11, 12, 15, 16, 17, L.N_ACT      # 12-14：修的神奇药水、雷诺的急救包、龙的振奋药水；16、17：普通体力、活力药剂


def z(shape, dtype):
    """64 字节对齐的零数组（引擎用流式写入，需要对齐）。"""
    n = int(np.prod(shape)) * np.dtype(dtype).itemsize; a = np.zeros(n + 64, np.uint8); o = -a.ctypes.data % 64; return a[o:o + n].view(dtype).reshape(shape)


class BatchEnv:
    """env = BatchEnv(1024, teams=random_teams(4096)); obs = env.reset(0); obs, rew, done, info = env.step(actions)   # actions: [N,2] int32

    每个环境两方同时行动；N 局 × 2 视角。撤换阶段只有阵亡方有选择，另一方只能选 11（不出手）。
    obs 键：g [N,2,62]、pet [N,2,2,6,83]、pet_id [N,2,2,6,12]、sk [N,2,2,6,5,10]、sk_id [N,2,2,6,5]、sm_cnt [N,2,2,6,12]、fx [N,2,2,24,17]、fx_id [N,2,2,24]、suit_id [N,2,2,2]、gem_id [N,2,2,6,5]、mask [N,2,18]。
    items：三种巅峰药剂各带几个（规则上限 5，0=不能用药）；pots：普通药剂 0 没有、1 不限量（体力 250、PP 20）、2 各方随机一种档次；retreat=True 时第 10 回合之后可以撤退（撤退方判负，对训练没有好处，默认关闭），也可直接给回合数。
    foe_stats=True 时连对手的五项能力值也写进观测（游戏里看不到，默认不给；对手体力始终可见）。
    第 3 维 0=自己 1=对手。half=True 时浮点观测用 float16，带宽减半，环境多时更快。"""
    def __init__(self, n_envs, threads=None, mode='竞技', teams=None, info='seen', max_turn=49, w_win=1.0, w_hp=0.0, w_ko=0.0, auto_reset=True, allow_pass=False, obs=True, half=False, det=False, status_turns=(2, 3), items=5, retreat=False, foe_stats=False, pots=0):
        self.n = N = int(n_envs); self.mode = MODES[mode]; self.threads = threads or min(16, os.cpu_count() or 1)
        o = Opt(mode=self.mode, max_turn=max_turn, allow_pass=allow_pass, det=det, info=INFO[info], auto_reset=auto_reset, st_min=status_turns[0], st_max=status_turns[1], w_hp=w_hp, w_ko=w_ko, w_win=w_win, crit_res_def=1, half=half, items=items, flee=10 if retreat is True else int(retreat), foe_stats=foe_stats, pots=pots)
        self._h = lib.seer_new(N, self.threads, C.byref(o)); f, s = np.float16 if half else np.float32, np.int16
        self.obs = {'mask': z((N, 2, N_ACT), np.uint8)}
        if obs: self.obs |= {'g': z((N, 2, L.OG), f), 'pet': z((N, 2, 2, 6, L.OP), f), 'pet_id': z((N, 2, 2, 6, L.OI), s), 'sk': z((N, 2, 2, 6, 5, L.OSK), f), 'sk_id': z((N, 2, 2, 6, 5), s), 'fx': z((N, 2, 2, L.NFXO, L.OFX), f), 'fx_id': z((N, 2, 2, L.NFXO), s), 'suit_id': z((N, 2, 2, 2), s), 'gem_id': z((N, 2, 2, 6, 5), s), 'sm_cnt': z((N, 2, 2, 6, L.OCN), f)}
        self.mask = self.obs['mask']; self.rew = z((N, 2), np.float32); self.done = z(N, np.uint8); self.info = z((N, 8), np.int32)
        self._buf = Buf(rew=self.rew.ctypes.data, done=self.done.ctypes.data, info=self.info.ctypes.data, **{k: v.ctypes.data for k, v in self.obs.items()}); lib.seer_bind(self._h, C.byref(self._buf)); self.illegal = 0
        if teams is not None: self.set_teams(*teams)

    def __del__(self):
        if getattr(self, '_h', None): lib.seer_free(self._h); self._h = None

    def set_teams(self, specs, n):
        """队伍库 specs [T,6,36] int32、n [T]。reset 和自动重开时双方各随机抽一队，第一只首发。"""
        specs = np.ascontiguousarray(specs, np.int32); n = np.ascontiguousarray(n, np.int32); assert specs.shape[1:] == (6, L.SPEC_N) and len(specs) == len(n) and n.min() >= 1 and n.max() <= 6
        lib.seer_set_pool(self._h, specs.ctypes.data, n.ctypes.data, len(n)); self.n_teams = len(n)

    def reset(self, seed=0): lib.seer_reset(self._h, seed); return self.obs

    def step(self, actions):
        """actions [N,2]。返回 (obs, rew[N,2], done[N], info[N,8])。done=1 的环境已自动重开，obs 属于新的一局；info 为刚结束那局：胜方(0/1，2 平局，-1 未结束)、回合、步数、双方存活数、房主、双方队伍编号。
        非法动作会被换成第一个合法动作，并计入 env.illegal。"""
        a = np.ascontiguousarray(actions, np.int32); assert a.shape == (self.n, 2)
        self.illegal = lib.seer_step(self._h, a.ctypes.data); return self.obs, self.rew, self.done, self.info

    def random_actions(self, rng):
        """在合法动作里均匀随机。"""
        return (rng.random(self.mask.shape, np.float32) * self.mask).argmax(-1).astype(np.int32)

    def begin(self, i, team0, team1, host=0, seed=0):
        """用指定阵容重开第 i 个环境（BP 之后、评测、复盘）。team 为 team() 的返回值，或精灵 id 列表。"""
        (a, na), (b, nb) = (t if isinstance(t, tuple) else team(t) for t in (team0, team1)); lib.seer_begin(self._h, i, a.ctypes.data, na, b.ctypes.data, nb, host, seed)

    def begin_all(self, specs, n, hosts, seed=0):
        """specs [N,2,6,36]、n [N,2]、hosts [N]：整批用指定阵容开局。"""
        for i in range(self.n): lib.seer_begin(self._h, i, specs[i, 0].ctypes.data, int(n[i, 0]), specs[i, 1].ctypes.data, int(n[i, 1]), int(hosts[i]), seed * 1000003 + i)

    def save(self, i): s = C.create_string_buffer(L.STATE_SIZE); lib.seer_save(self._h, i, s); return s
    def load(self, i, state): lib.seer_load(self._h, i, state)          # 可载入到任意环境：树搜索时把一个局面铺开
    def copy_from(self, src, src_idx, dst_idx, seed=0):
        """批量复制局面：self 的第 dst_idx[k] 局 = src 的第 src_idx[k] 局。src 可以是另一个 BatchEnv；seed 非 0 时每个副本换一个随机种子。"""
        a, b = (np.ascontiguousarray(x, np.int32) for x in (dst_idx, src_idx)); assert len(a) == len(b); lib.seer_copy(self._h, a.ctypes.data, src._h, b.ctypes.data, len(a), seed)
    def reseed(self, i, seed): lib.seer_reseed(self._h, i, seed)
    def check(self):
        """状态自检，正常返回 (0, 0)，否则 (错误编号, 环境下标)，编号见 capi.cpp 的 check_state。"""
        w = C.c_int32(0); return lib.seer_check(self._h, C.byref(w)), w.value
    def bench(self, steps=1000, seed=1): return lib.seer_bench(self._h, steps, seed)
