"""单局调试对局：文字过程、读写内部状态。测试和人工核对用，训练请用 BatchEnv。"""
import ctypes as C
import numpy as np
from ._lib import lib, Opt, Buf, N_ACT, STATE_SIZE
from .data import ST, team

OPS = dict(turns_fx=0, count_fx=1, inflict=2, boost=3, shield=4, cover=5, fix=6, pct=7, true=8, drop=9, heal=10, bench_hurt=11, bench_pp=12, cure=13, clear_shield=14, pp_zero=15, typed=16, mark_at=17)


class Battle:
    """b = Battle([5000], [0]); b.step(0, 4); print(b.log); b.hp(1)。det=True 为确定模式：伤害浮动取最大、不自然暴击、概率<100% 的效果视为不触发。"""
    def __init__(self, t0, t1, host=0, seed=1, det=True, info=2, **kw):
        o = Opt(mode=0, max_turn=49, allow_pass=1, det=det, info=info, st_min=2, st_max=3, w_win=1.0, crit_res_def=1, items=5, flee=10, pots=0)
        for k, v in kw.items(): setattr(o, k, v)
        self.h = lib.seer_new(1, 1, C.byref(o)); self._m = np.zeros((2, N_ACT), np.uint8); lib.seer_bind(self.h, C.byref(Buf(mask=self._m.ctypes.data))); self._b = C.create_string_buffer(1 << 18)
        (a, na), (b, nb) = team(t0), team(t1); lib.seer_begin_trace(self.h, 0, a.ctypes.data, na, b.ctypes.data, nb, host, seed, self._b, len(self._b)); self.log = self._b.value.decode(errors='replace'); self.full = self.log
    def __del__(self):
        if getattr(self, 'h', None): lib.seer_free(self.h); self.h = None
    def items(self, side): return [self.get('item', side, -1, k) for k in range(3)]
    def step(self, a0, a1):
        """推进一步；动作 0-4 技能、5-10 换第 i 只、11 不出手、12-14 巅峰药剂（修、雷诺、龙）、15 撤退、16 普通体力药剂、17 普通活力药剂。非法动作抛异常。返回文字过程。"""
        if not lib.seer_step1(self.h, 0, a0, a1, self._b, len(self._b)): raise ValueError(f'非法动作 {a0},{a1}；合法：{self.legal(0)} {self.legal(1)}')
        self.log = self._b.value.decode(errors='replace'); self.full += self.log; return self.log
    def legal(self, side): return [int(i) for i in np.flatnonzero(self._m[side])]
    def get(self, f, side=0, slot=-1, k=0):
        v = lib.seer_peek(self.h, 0, f.encode(), side, slot, k)
        if v == -99999: raise KeyError(f)
        return v
    def set(self, f, val, side=0, slot=-1, k=0): return lib.seer_poke(self.h, 0, f.encode(), side, slot, k, int(val))
    def op(self, name, side, *a): v = (C.c_int32 * 8)(*a); lib.seer_op(self.h, 0, OPS[name], side, v)
    def hp(self, side, slot=-1): return self.get('hp', side, slot)
    def set_hp(self, side, v, slot=-1): self.set('hp', v, side, slot)
    def status(self, side, name): return self.get('status', side, -1, ST[name])
    def set_status(self, side, name, turns): self.set('status', turns, side, -1, ST[name])
    def statuses(self, side): return [n for n, k in ST.items() if k != 21 and self.get('status', side, -1, k) > 0]      # 身上所有异常的名字（不含抗性触发的“异常免疫”）
    def stages(self, side): return [self.get('stage', side, -1, k) for k in range(6)]
    def set_stages(self, side, v):
        for k, x in enumerate(v): self.set('stage', x, side, -1, k)
    def pp(self, side): return [self.get('pp', side, -1, k) for k in range(5)]
    def fx(self, side, eid): return bool(self.get('fx', side, -1, eid))
    def fx_turns(self, side, eid): return self.get('fx_turns', side, -1, eid)
    def fx_cnt(self, side, eid): return self.get('fx_cnt', side, -1, eid)
    def save(self): s = C.create_string_buffer(STATE_SIZE); lib.seer_save(self.h, 0, s); return s
    def load(self, s): lib.seer_load(self.h, 0, s)
    @property
    def turn(self): return self.get('turn')
    @property
    def winner(self): return self.get('winner')
    @property
    def over(self): return self.get('phase') == 2
