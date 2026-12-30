"""实战推演用的重建接口：只凭一方的观测，在新开的局面上还原出看得见的部分，且能继续推演。"""
import ctypes as C
import numpy as np
import seer_env as se
from seer_env import _lib as L

lib = L.lib
lib.seer_rebuild.argtypes = [C.c_void_p] * 14
lib.seer_rebuild.restype = None
lib.seer_side_get.argtypes = lib.seer_side_put.argtypes = [C.c_void_p] * 2
lib.seer_side_get.restype = lib.seer_side_put.restype = None
N = 48


def test_rebuild_from_one_view():
    rng = np.random.default_rng(5)
    kw = dict(threads=1, half=False, retreat=False, auto_reset=False)
    a, b = se.BatchEnv(N, **kw), se.BatchEnv(N, **kw)
    specs, n = se.random_teams(2 * N, seed=9)
    specs = specs.reshape(N, 2, 6, -1).astype(np.int32)
    host = rng.integers(0, 2, N).astype(np.int32)
    a.begin_all(specs, np.full((N, 2), 6, np.int32), host, seed=3)
    top = np.ascontiguousarray(se.skill_table()[:, 4], np.int32)
    mem, msk = np.zeros((12, 16), np.float32), np.zeros((12, 5, 4), np.float32)
    checked = far = shown = 0
    side = C.create_string_buffer(lib.seer_side_size())
    for turn in range(24):
        for _ in range(2):
            a.step(a.random_actions(rng))
        b.begin_all(specs, np.full((N, 2), 6, np.int32), host, seed=turn)
        o = {k: v[:, 0].copy() for k, v in a.obs.items()}
        for i in np.flatnonzero(~a.done.astype(bool)):
            p = o['pet'][i, 1]
            stat = np.full((6, 6), 300, np.float32)
            stat[:, 0] = 700
            pp = np.where(o['sk_id'][i, 1] > 0, .5, 1).astype(np.float32)
            args = [np.ascontiguousarray(o[k][i], t) for k, t in (('g', np.float32), ('pet', np.float32), ('pet_id', np.int32), ('sk', np.float32), ('sk_id', np.int32))]
            args += [msk, mem, top, np.ascontiguousarray(o['fx'][i], np.float32), np.ascontiguousarray(o['fx_id'][i], np.int32), stat, pp, np.ascontiguousarray(o['sm_cnt'][i], np.float32)]
            s = b.save(i)
            lib.seer_rebuild(s, *[x.ctypes.data for x in args])
            lib.seer_side_get(a.save(i), side)
            lib.seer_side_put(s, side)
            b.load(i, s)
            q = b.obs['pet'][i, 0]
            me = int(o['pet'][i, 0, :, 2].argmax())
            assert np.array_equal(q[0, :, 3] > 0, o['pet'][i, 0, :, 3] > 0) and int(q[0, :, 2].argmax()) == me
            assert np.allclose(q[0, :, 6], o['pet'][i, 0, :, 6], atol=.0011) and np.allclose(q[0, me, 12:18], o['pet'][i, 0, me, 12:18], atol=.01)
            assert np.allclose(b.obs['sk'][i, 0, 0, me, :, 2], o['sk'][i, 0, me, :, 2], atol=.051), (int(o['pet_id'][i, 0, me, 2]), o['sk_id'][i, 0, me], b.obs['sk_id'][i, 0, 0, me], o['sk'][i, 0, me, :, 2], b.obs['sk'][i, 0, 0, me, :, 2])
            assert np.array_equal(q[0, me, 25:56] > 0, o['pet'][i, 0, me, 25:56] > 0)
            seen = p[:, 1] > 0
            assert np.array_equal((q[1, :, 3] > 0)[seen], (p[:, 3] > 0)[seen]) and np.array_equal(q[1, seen, 25:56] > 0, p[seen, 25:56] > 0)
            time = o['pet_id'][i, :, :, 2] == 1967                       # 武道记着“对手第几次登场”，这里没给登场次数（mem 全 0），第 8 列不比
            got, real = b.obs['sm_cnt'][i, 0].copy(), o['sm_cnt'][i].copy()
            got[time, 8] = real[time, 8] = 0
            hp = o['pet_id'][i, 1, :, 2]                                 # 副位和辛的体力，模型输入里对手的是比例，这里的观测是点数，不比
            got[1, hp == 2149, 2] = real[1, hp == 2149, 2] = got[1, hp == 1061, 0] = real[1, hp == 1061, 0] = 0
            assert np.array_equal(got[0], real[0]) and np.array_equal(q[0], o['pet'][i, 0])                         # 己方分毫不差
            want = real[1][seen]                                                                          # 对手看得见的计数，少数要几个槽合起来才定得下的不还原
            shown += (want != 0).sum()
            far += ((want != 0) & (np.abs(got[1][seen] - want) > .051)).sum()
            checked += 1
        assert b.check() == (0, 0), b.check()
        for _ in range(3):
            b.step(b.random_actions(rng))
            assert not b.illegal and b.check() == (0, 0)
    assert checked > 200 and shown > 500 and far < shown * .01, (checked, shown, far)
