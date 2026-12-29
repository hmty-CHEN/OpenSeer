"""动态库加载与 C 接口声明。环境变量 SEER_LIB 可指定别的库（例如 build/libseer_asan.so）。"""
import ctypes as C, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
_p = os.environ.get('SEER_LIB') or str(ROOT / 'build' / 'libseer.so')
if not os.path.exists(_p): raise ImportError(f'找不到 {_p}，请先运行 engine/build.sh')
lib = C.CDLL(_p)
i32, vp, i64, u64, cs = C.c_int32, C.c_void_p, C.c_int64, C.c_uint64, C.c_char_p


class Opt(C.Structure):
    _fields_ = [(k, i32) for k in 'mode max_turn allow_pass det info auto_reset st_min st_max'.split()] + [(k, C.c_float) for k in ('w_hp', 'w_ko', 'w_win')] + [('crit_res_def', i32), ('half', i32), ('items', i32), ('flee', i32), ('foe_stats', i32), ('pots', i32)]


class Buf(C.Structure):
    _fields_ = [(k, vp) for k in 'g pet pet_id sk sk_id fx fx_id mask rew done info suit_id gem_id sm_cnt'.split()]


def _f(name, res, *args): f = getattr(lib, name); f.restype = res; f.argtypes = list(args)
_f('seer_abi', C.c_int); _f('seer_dim', C.c_int, C.c_int)
_f('seer_new', vp, C.c_int, C.c_int, C.POINTER(Opt)); _f('seer_free', None, vp); _f('seer_bind', None, vp, C.POINTER(Buf)); _f('seer_set_pool', None, vp, vp, vp, C.c_int)
_f('seer_reset', None, vp, u64); _f('seer_step', C.c_int, vp, vp); _f('seer_begin', None, vp, C.c_int, vp, C.c_int, vp, C.c_int, C.c_int, u64); _f('seer_refresh', None, vp, C.c_int)
_f('seer_save', None, vp, C.c_int, vp); _f('seer_load', None, vp, C.c_int, vp); _f('seer_reseed', None, vp, C.c_int, u64)
_f('seer_step1', C.c_int, vp, C.c_int, C.c_int, C.c_int, vp, C.c_int); _f('seer_begin_trace', None, vp, C.c_int, vp, C.c_int, vp, C.c_int, C.c_int, u64, vp, C.c_int); _f('seer_bench', i64, vp, i64, u64)
_f('seer_peek', i64, vp, C.c_int, cs, C.c_int, C.c_int, C.c_int); _f('seer_poke', i64, vp, C.c_int, cs, C.c_int, C.c_int, C.c_int, i64); _f('seer_op', None, vp, C.c_int, C.c_int, C.c_int, vp)
_f('seer_copy', None, vp, vp, vp, vp, C.c_int, u64); _f('seer_pet_index', C.c_int, C.c_int); _f('seer_check', C.c_int, vp, vp); _f('seer_def_skill', C.c_int, C.c_int, vp, vp, vp, vp); _f('seer_pet_static', None, C.c_int, vp); _f('seer_skill_static', None, C.c_int, vp); _f('seer_skill_effects', None, C.c_int, vp); _f('seer_type_mul', C.c_float, C.c_int, C.c_int); _f('seer_eff_done', C.c_int, C.c_int); _f('seer_sm_done', C.c_int, C.c_int); _f('seer_type_id', C.c_int, C.c_int); _f('seer_equip_done', C.c_int, C.c_int); _f('seer_counter', C.c_int, C.c_int, C.c_int, C.c_int, vp, vp, C.c_int)
if lib.seer_abi() != 5: raise ImportError('动态库版本与 Python 封装不一致，请重新运行 engine/build.sh')
OG, OP, OI, OSK, NFXO, OFX, N_ACT, SPEC_N, STATE_SIZE, N_PET, N_SKILL, N_TYPE, N_EFFECT, N_SOULMARK, N_STATUS = (lib.seer_dim(k) for k in range(15)); N_EQUIP, TITLE0, OCN = lib.seer_dim(16), lib.seer_dim(17), lib.seer_dim(18)
