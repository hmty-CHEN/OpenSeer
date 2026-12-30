"""对照机制解析做的修正（docs/核对/机制解析_A.md）：每条一个场景，出处见各函数注释。"""
from seer_env import *
from seer_env.data import pet_table
from test_a2 import S, hit, NOP, mk, base, lost, N, ME, FOE, FEAR

_T = pet_table(); PID = {int(r[13]): int(r[0]) for r in _T if r[13]}; ADV = {int(r[14]): int(r[0]) for r in _T if r[14]}
B100 = base(100); FOE_FX = 128                       # TF_FOE
SEAL_ATTR, FX_OFF, SEAL_ANY = 478, 4001, 4009
def own(sm, sk=(NOP,), **kw): return mk(PID[sm], list(sk), **kw) if sm in PID else mk(ADV[sm], list(sk), adv=1, **kw)
def bound(b, side, eid): return b.fx(side, eid) and b.get('fx_fl', side, -1, eid) & FOE_FX


# ───── 内核：绑定对手的回合类效果 ─────
BIND = S((2097, 3)); CUT = S((1922, 1))              # 非满体力时对手 3 回合属性技能无效（绑定对手）；断回合

def bind_game(**kw):
    b = mk(0, [BIND, NOP, S((897, 1)), CUT], fsk=[S((57, 5, 2)), CUT, NOP], team=(0,), fteam=(0,), **kw); b.set_hp(0, 900); b.step(0, N); return b

def test_bind_seals_and_survives_own_switch():
    b = bind_game(); assert bound(b, 0, SEAL_ATTR)
    b.step(6, 0); assert not b.fx(1, 57) and b.fx(0, SEAL_ATTR)             # 自己换人不影响，对手照样被封

def test_bind_lost_when_foe_switches():
    b = bind_game(); b.step(N, 6); assert not b.fx(0, SEAL_ATTR)

def test_bind_foe_cannot_dispel():
    b = bind_game(); b.set('pp', 5, 1, -1, 1); hit_cut = hit((1922, 1))
    b = mk(0, [BIND, NOP], fsk=[hit_cut]); b.set_hp(0, 900); b.step(0, N); b.step(N, 0); assert b.fx(0, SEAL_ATTR)

def test_bind_own_dispel_clears_it():
    b = bind_game(); b.step(3, N); assert not b.fx(0, SEAL_ATTR)            # 我方断对手回合类会把它一起断掉


# ───── 星哲、砥砺 ─────
def test_xingzhe_heals_before_tick():                 # opus1129779477832794118（2025-10-31），取代 cv39189911
    b = mk(0, [NOP]); b.set_hp(0, 100); b.set_status(0, '星哲', 1); b.step(N, N); assert b.hp(0) == 350 and not b.status(0, '星哲')
    b = mk(0, [NOP]); b.set_hp(0, 100); b.set_status(0, '星哲', 2); b.step(N, N); assert b.hp(0) == 350

def test_dili_not_blocked_by_heal_ban():              # cv43171305
    b = mk(0, [NOP]); b.set_status(0, '砥砺', 5); b.set_status(0, '沉默', 0); b.op('turns_fx', 0, 679, 3); b.op('true', 0, 100); assert b.hp(0) == 980


# ───── 秒杀不算致死伤害 ─────
def test_kill_beats_lethal_guards():                  # opus1228100161218019337、opus1087810251407753220
    for sm in (753, 2097, 821):
        b = own(sm, fsk=[NOP] * 4 + [S((456, 9000))], fteam=(0,)); b.step(N, N); b.set_hp(0, 50); b.step(N, 4)   # 放第五：骑士决斗的首个技能只能是第五
        assert b.hp(0) == 0, sm

def test_821_true_damage_not_guarded():               # opus935258334518312960
    b = own(821, fsk=[S((1680, 500))], team=(0,)); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 0
    b = own(821, fsk=[hit(power=300)], team=(0,)); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) > 0


# ───── 谱尼 753 ─────
def test_753_seal_stays_with_owner():                 # cv27106515
    b = own(753, fsk=[hit(), S((57, 5, 2))], fteam=(0,), team=(0,)); b.step(6, 1); b.step(5, N); assert b.fx(0, SEAL_ANY)
    b.step(N, 6); assert b.fx(0, SEAL_ANY)                                   # 对手换人不丢
    h = b.hp(0); b.step(N, 0); assert b.hp(0) == h and not b.fx(0, SEAL_ANY)


# ───── 2574、1803 ─────
def test_2574_cannot_be_dispelled():                  # opus1251889383786676260
    b = mk(0, [S((2574, 3))], fsk=[CUT], team=(0,)); b.step(0, 0); assert b.fx(0, 2574)
    b.step(6, N); assert b.fx(0, 2574)

def test_1803_binds_foe():
    b = mk(0, [S((1803,))], fsk=[NOP], fteam=(0,)); b.op('turns_fx', 1, SEAL_ATTR, 1); b.set_hp(0, 300); b.step(0, N)
    assert b.hp(0) == 300 + 666 and bound(b, 0, FX_OFF); b.step(N, 6); assert not b.fx(0, FX_OFF)


# ───── 咤克斯 1973、圣光灵神 638 ─────
def test_1973_works_dead_but_not_gone():              # opus1070968894373494784
    for gone in (0, 1):
        b = mk(0, [NOP], fsk=[S((456, 9000))], team=(PID[1973],)); b.step(N, N); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set('gone', gone, 0, 1); b.step(N, 0)
        assert (b.hp(0) > 0) == (gone == 0), gone

def test_1973_kill_takes_same_hp():
    b = own(1973, [S((456, 9000))], fteam=(0, 0)); b.set_hp(1, 700); b.set_hp(1, 700, 1); b.step(0, N)
    assert b.hp(1, 0) == 0 and b.hp(1, 1) == 0 and b.hp(1, 2) == 1000

def test_638_revives_on_bench_once():                 # cv49718804
    b = mk(0, [NOP], team=(PID[638],)); b.op('bench_hurt', 0, 1, 9999, 0); assert b.hp(0, 1) == b.get('hpmax', 0, 1) and not b.get('dead', 0, 1)
    b.op('bench_hurt', 0, 1, 9999, 0); assert b.get('dead', 0, 1) == 1


# ───── 天启星魂 ─────
def test_xinghun_new_xingzhe_waits_a_turn():          # opus1129779477832794118：魂印在回合结束后给的星哲，当回合不回血
    b = own(1879); b.step(N, N)
    for x in ('星赐', '星哲'): b.set_status(0, x, 0)
    b.set('st', 100, 0, -1, 0); b.set('st', 300, 0, -1, 2); b.set('w', 1, 0, -1, 1); b.set_hp(0, 100)      # 特攻高于攻击；星启倒计时剩 1
    b.step(N, N); assert b.status(0, '星哲') == 2 and b.hp(0) == 100
    b.step(N, N); assert b.hp(0) == 100 + b.get('hpmax', 0) // 4

def test_1879_pink_cut_is_round_fx():                 # cv39189911
    b = own(1879, fsk=[CUT, hit(power=10)]); b.step(N, N); b.set_status(0, '中毒', 1); b.step(N, N); assert b.get('fx_fl', 0, -1, 4171) & 1
    h = b.hp(0); b.op('fix', 0, 100); assert b.hp(0) == h - 1

def test_2210_can_crit():
    crit = 0
    for seed in range(200):
        b = own(1879, [S((2210,))], det=False, seed=seed); b.step(N, N); b.set_status(0, '星哲', 0); b.set_status(0, '星赐', 3); b.step(0, N); crit += '致命一击' in b.log
    assert 2 <= crit <= 40, crit


# ───── 无极圣武 2009 ─────
def test_2009_ignores_speed_up():                     # cv43252575、opus1122038306084749312
    for sk, first in ((hit(power=10), 0), (NOP, 1)):
        b = own(2009, [sk], fsk=[hit(power=10)], stats=(1000, 300, 200, 300, 200, 200)); b.set_stages(1, [0, 0, 0, 0, 6, 0]); b.step(0, 0); assert b.get('first') == first
    b = own(2009, [hit(power=10)], fsk=[hit(power=10)], stats=(1000, 300, 200, 300, 200, 200)); b.op('turns_fx', 1, 4162, 3); b.set_stages(1, [0, 0, 0, 0, 6, 0]); b.step(0, 0); assert b.get('spd', 1) == 400   # 有武诛：速度照算

def test_qie_cuts_typed_damage():                     # cv43171305
    b = mk(0, [S((2253, 100, 8))]); b.set_hp(1, 500); b.step(0, N); full = 500 - b.hp(1)
    b = mk(0, [S((2253, 100, 8))]); b.set_hp(1, 500); b.op('turns_fx', 0, 4161, 3); b.step(0, N); assert 500 - b.hp(1) == full * 40 // 100

def test_2344_disables_chance_traits():
    b = mk(0, [S((2344,))], team=(3311,)); b.step(0, N); assert b.get('tr_off', 0, 1) != 0


# ───── 艾夏拉、枫眠：体力为 0 时的时点 ─────
def test_1218_works_at_zero_hp():                     # cv34789644
    for sm in (1218, 1730):
        b = own(sm, fsk=[hit(power=900), NOP], team=(0,)); b.set_status(1, '中毒', 5); b.step(0, 0); p = b.pp(1)[1]
        assert b.hp(0, 0) == 0 and p < b.get('ppmax', 1, -1, 1), sm


# ───── 乔列尼德 832 / 2005 ─────
def test_832_attr_skill_consumes_cut():               # opus1092043972454383635
    b = own(832, fsk=[NOP, hit(power=300)]); b.step(N, 0); b.step(N, 0); b.set_hp(0, 1000); b.set('shield', 0, 0); b.step(N, 1); assert b.get('atk_dealt', 1) == base(300)

def test_2005_accuracy_and_extra_hit():               # cv43015197
    b = own(2005, [hit()], fsk=[S((2253, 100, 8))], team=(0, 0, 0))
    b.step(N, N); b.set('v', 3, 0, -1, 0); b.set_stages(0, [0] * 5 + [-6]); b.set('shield', 0, 0); b.step(0, N); assert b.hp(1) < 1000


# ───── 空元行者 1791 ─────
def kong(sk, **kw): return own(1791, sk, **kw)

def test_1791_poem_needs_effect():                    # opus881360154234191936
    for eid in (2087, 2088, 2089, 2090):
        for sealed in (True, False):
            b = kong([S((eid,))], fsk=[hit(power=1)], fstats=(1500, 300, 200, 300, 200, 100)); b.set('v', 3, 0, -1, 0); b.op('turns_fx', 1, 57, 5, 2); b.set_status(1, '害怕', 3); b.set('pp', 1, 1, -1, 0)
            if sealed: b.op('turns_fx', 1, SEAL_ATTR, 2)
            b.step(0, N); assert b.get('v', 0, -1, 0) == (3 if sealed else 2), (eid, sealed)

def test_1791_poem_2086_counts_miss_not_seal():
    b = kong([S((2086,))], fsk=[NOP]); b.set('v', 3, 0, -1, 0); b.op('turns_fx', 1, SEAL_ATTR, 2); b.op('turns_fx', 1, 57, 5, 2); b.step(0, N); assert b.fx(1, 57)
    b = kong([S((2086,), cat='物理', power=10, must=False)], fsk=[NOP]); b.set('v', 3, 0, -1, 0); b.op('turns_fx', 1, 57, 5, 2); b.set_stages(0, [0] * 5 + [-6])
    for _ in range(3):
        if b.fx(1, 57): b.step(0, N)
    assert '未命中' not in b.full or not b.fx(1, 57)

def test_2095_2097_bind():
    b = mk(0, [S((2095, 0, 0, 2, 2))], fteam=(0,)); b.step(0, N); assert bound(b, 0, 4004)


# ───── 伽玛星魂、启灵元神、冰魄 ─────
def test_1959_overclock_vs_kill():
    for sk, alive in ((hit(power=900), True), (S((456, 9000)), False)):
        b = own(1959, fsk=[sk], team=(0,)); b.set_status(0, '超频', 3); b.set_hp(0, 100); b.step(N, 0); assert (b.hp(0, 0) > 0) == alive

def test_1246_ends_at_tick():                         # opus893433921519222787
    b = mk(3986, [NOP], fsk=[NOP]); b.step(N, N); b.op('drop', 0, 0, 1); assert b.stages(0)[0] == -1

def test_1155_1971_ignore_speed_up():                 # cv41848324
    for sm in (1155, 1971):
        b = own(sm, [hit(power=10)], fsk=[hit(power=10)], stats=(1000, 300, 200, 300, 200, 200)); b.set_stages(1, [0, 0, 0, 0, 6, 0]); b.step(0, 0); assert b.get('first') == 0, sm

def test_4447_locks_typed_damage():
    b = mk(0, [S((2253, 100, 8))]); b.set_hp(1, 400); b.op('turns_fx', 0, 4447, 3, 90); b.step(0, N); assert b.hp(1) == 400 - 90


# ───── 梅赫维特 2038 ─────
def test_2038_lyrics_cap_and_prio():                  # opus1150573561999523865
    b = own(2038, [NOP], fsk=[NOP]); b.step(N, N)
    for k in range(1, 5): b.set('w', 1, 0, -1, k)
    b.step(0, N); assert sum(b.get('w', 0, -1, k) for k in range(1, 5)) <= 4

def test_2038_yongmu_blocks_low_chance():
    bad = 0
    for seed in range(80):
        b = own(2038, fsk=[S((936, 50, FEAR, 2))], det=False, seed=seed); b.step(N, 0); bad += b.status(0, '害怕') > 0
    assert bad == 0
