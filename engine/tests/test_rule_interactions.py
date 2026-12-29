"""规则回归测试。"""
from seer_env import *
from test_b1 import mk, S, nop, hit, lost, base, N, ME

PID_MI, ARMOR, OPHELIA = 4676, 4930, 4706
QUICK = (1000, 300, 200, 300, 200, 400)


def test_first_mover_controlled_is_not_first():
    b = mk(3797, [hit(10)], fsk=[nop()], fstats=QUICK); b.step(0, 0); assert '致命一击' in b.log                  # 对手先出手：必定致命一击
    b = mk(3797, [hit(10)], fsk=[nop()], fstats=QUICK); b.set_status(1, '害怕', 3); b.set_hp(0, 500); b.step(0, 0)
    assert '致命一击' not in b.log and b.hp(0) == 500                                                           # 先手方被控没出手：谁都不算先出手


def test_same_effect_takes_new_rounds():
    b = mk(0, [nop()]); b.op('turns_fx', 0, 47, 10); b.op('turns_fx', 0, 47, 5); assert b.fx_turns(0, 47) == 5
    b.op('turns_fx', 0, 47, 7); assert b.fx_turns(0, 47) == 7


def expelled(fteam):
    b = mk(3788, [nop()], fsk=[hit(100)], fteam=fteam); b.step(0, N); b.set('v', 30, 0, -1, 0); b.op('fix', 0, 100); return b


def test_expel_takes_the_next_action():
    b = expelled([0, 0]); h = b.hp(0); assert b.legal(1) == [N]
    try: b.step(0, 0); assert 0
    except ValueError: pass
    b.step(0, 7); assert b.get('act', 1) == 2 and b.get('expel', 1) == 0 and b.hp(0) == h
    assert 0 in b.legal(1)
    b = expelled([0, 0]); b.step(0, N); assert b.get('act', 1) in (1, 2)                                         # 不指定就随机
    b = expelled([]); assert not b.get('expel', 1) and 0 in b.legal(1)                                           # 没有别的精灵：驱逐不了


def test_879_reacts_even_when_killed():
    b = mk(3586, [nop()], fsk=[hit(40)], team=[0]); b.set('v', 1, 0, -1, 0); b.set_hp(0, 1); b.step(N, 0)
    assert b.get('dead', 0, 0) and b.pp(1)[0] == 0


def test_lock_stays_the_turn_owner_dies():
    b = mk(0, [hit(100), nop()], foe=PID_MI, fsk=[nop()], fteam=[0]); b.op('count_fx', 0, 4500, 3); b.step(1, N); assert b.fx_cnt(0, 4500) == 3
    b.set_hp(1, 1); b.step(0, N); assert b.hp(1) == 0 and b.fx_cnt(0, 4500) == 3
    b.step(N, 6); b.step(1, N); assert b.fx_cnt(0, 4500) == 2


def test_1791_only_raises_the_cap():
    b = mk(0, [nop()], fsk=[nop()], team=(4586,), fteam=(0,)); b.set_hp(0, 500, 1); top = b.get('hpmax', 0, 1)
    b.set_hp(1, 0, 1); b.set('dead', 1, 1, 1); b.step(N, N); assert b.get('hpmax', 0, 1) == top + 100 and b.hp(0, 1) == 500


def test_728_seal_belongs_to_owner():
    def enter():
        b = mk(0, [nop()], fsk=[nop(), hit(100)], team=[3414]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(6, N); assert b.fx(0, 4009) and not b.fx(1, 4011); return b
    b = enter(); b.step(N, 1); assert '技能无效' not in b.log and b.fx(0, 4009)                                    # 只管属性技能
    b.step(N, 0); assert '技能无效' in b.log and not b.fx(0, 4009)
    b = enter(); b.set_hp(0, 1); b.step(N, 1); assert b.hp(0) == 0; b.step(5, N); assert not b.fx(0, 4009)
    b.step(N, 0); assert '技能无效' not in b.log                                                                 # 索伦森阵亡就没了


def test_1995_release_counts_as_vanishing():
    b = mk(4500, [nop(), S(1, [(1995,)])], fsk=[nop()]); b.set('v', 0, 0, -1, 0); b.set('v', 1, 0, -1, 2); b.set('v', 1, 0, -1, 3); b.set('w', 3, 0, -1, 0)
    b.op('turns_fx', 1, 47, 5); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('shield', 1, 900); b.step(1, N)
    assert not b.fx(1, 47) and b.stages(1) == [-2] * 6 and lost(b, 1) == 600 and b.get('w', 0, -1, 0) == 0


def test_1940_star_wish_ignores_armor():
    for foe in (0, ARMOR):
        b = mk(0, [nop()], foe=foe, fsk=[S(0, [(29, 2000)])], team=[OPHELIA]); b.op('turns_fx', 1, 679, 3); b.step(N, 0); assert b.hp(0) == 0 and not b.fx(1, 679), foe


def test_881_seal_survives_foe_switch():
    b = mk(3577, [hit(200)], fsk=[nop()], fteam=[0]); b.step(0, N); assert b.fx(0, 4215)
    b.step(N, 6); assert b.fx(0, 4215) or b.turn > 2; assert not b.fx(1, 4011)


# ───── 1.2.8：2026-12-28 新 6 局 ─────
def adv(pid, sk, fsk, foe=0, stats=ME, fstats=(1500, 300, 200, 300, 200, 100), fteam=(), team=(), fadv=0):
    from test_b1 import ids
    sk, fsk = ids(sk, fsk)
    return Battle([spec(pid, skills=sk, stats=stats, adv=1), *[spec(p, stats=ME, adv=1) for p in team]], [spec(foe, skills=fsk, stats=fstats, adv=fadv), *fteam])


def test_match_ends_after_round_49():
    b = mk(0, [nop()], fsk=[nop()], team=(0,), fteam=(0,)); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set('turn', 48); b.step(0, 0); assert b.winner == -1 and b.turn == 49
    b.step(0, 0); assert b.winner == 1                                                                           # 四局打满的都在第 49 回合结束后按存活只数判


def test_emptied_skill_still_goes_off():
    b = mk(0, [nop(), S(1, [(1222, 5)])], fsk=[hit(100)]); b.step(1, 0); assert b.get('pp', 1, -1, 0) == 0 and lost(b, 0) > 0      # 选好之后才被清 PP：照常放出
    assert 0 not in b.legal(1)
    b = mk(0, [nop(), S(1, [(39, 100, 60)])], fsk=[hit(100)]); b.step(1, 0); assert b.get('pp', 1, -1, 0) == 0 and lost(b, 0) == 0  # 写明“无法行动”的才拦


def test_1834_needs_low_hp():
    b = adv(3941, [nop()], [nop()]); assert b.get('sm', 0) == 1834
    b.set_hp(0, 600); b.set_status(1, '害怕', 3); h = b.hp(1); b.step(N, N); assert b.hp(1) == h and b.hp(0) == 600             # 不低于 1/2：不吸取
    b = adv(3941, [nop()], [nop()]); b.set_hp(0, 300); b.step(N, N); assert b.status(1, '害怕') > 0 and b.hp(0) == 300        # 害怕附上了：不吸取
    b = adv(3941, [nop()], [nop()]); b.set_hp(0, 300); b.op('turns_fx', 1, 48, 5); b.step(N, N); assert b.hp(0) == 800         # 免疫：吸取 1/3


def test_2351_kill_gives_no_switch_seal():
    b = mk(0, [S(0, [(2351, 1, 2)], cat='物理', power=3000)], fsk=[nop()], fteam=[0, 0]); b.step(0, N); assert not b.fx(0, 4002)


def test_2079_compares_converted_fifth():
    for state in (0, 1, 2):
        b = Battle([spec(4872, stats=(1000, 300, 200, 900, 200, 400)), 0], [spec(4354, stats=(1000, 300, 200, 300, 200, 100)), 0]); b.set('w', 0, 0, -1, 0); b.set('w', state, 0, -1, 2)
        b.step(3, N); assert '受到攻击伤害 500' in b.log, (state, b.log)                                         # 第四、第五同系，封顶恒为 1/2


def test_blessing_does_not_heal():
    b = adv(3613, [nop()], [hit(5000), nop()], team=(0,)); b.set_hp(0, 1); b.set_hp(0, 400, 1); b.step(N, 0); assert b.hp(0) == 0
    b.step(6, N); assert (b.get('shield', 0), b.get('cover', 0), b.hp(0), b.get('hpmax', 0)) == (500, 500, 400, 1500), b.log


def test_1985_shield_sources_stack():
    b = adv(3516, [nop()], [nop()]); sh = lambda: b.get('shield', 0); q = 1500 // 3; assert b.get('sm', 0) == 1985
    b.step(N, N); assert sh() == 400                                                                             # 吸取 500，这一来源最高 400
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, N); assert sh() == 800                                        # 回合开始的 400 另算
    b.op('shield', 0, 400); b.step(N, N); assert sh() == 1200                                                    # 技能给的也叠加，回合开始那份已满


def test_1985_newest_source_breaks_first():
    b = adv(3516, [nop()], [nop(), S(0, [(29, 1)])]); b.step(N, N); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, N); assert b.get('shield', 0) == 800
    b.set('shield', 700, 0); b.step(N, N); assert b.get('shield', 0) == 800 and b.get('w', 0, -1, 1) == 400      # 少的 100 算在后刷新的回合开始那份上，下回合补满
    b.set('shield', 300, 0); b.set_stages(0, [0] * 6); b.step(N, N); assert b.get('shield', 0) == 400            # 扣光那份、又扣吸取来的 100，再吸取补到 400


def test_1985_uplost_stacks():
    b = adv(3516, [nop()], [S(0, [(33,)])]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(N, 0); assert b.get('shield', 0) == 800   # 回合开始 400 + 被消强 400


def test_1985_curse_fades_after_death():
    for n in (1, 2):
        b = adv(3516, [nop()], [nop()], team=(0,)); b.op('count_fx', 1, 4301, 1, n); b.set_hp(1, 300)
        b.op('heal', 1, 50); assert b.hp(1) == 310 and b.get('fx_a', 1, 0, 4301) == n                            # 在世时吸了也不减
        b.set_hp(0, 0); b.set('dead', 1, 0, 0); b.step(6, N); b.set_hp(1, 300)
        b.op('heal', 1, 50); assert b.hp(1) == 310 and b.fx(1, 4301) == (n > 1)                                  # 阵亡后每触发一次少一只
        if n > 1: b.step(N, N); b.set_hp(1, 300); b.op('heal', 1, 50); assert b.hp(1) == 310 and not b.fx(1, 4301)
        b.op('heal', 1, 50); assert b.hp(1) == 360


def test_387_paralysis_lost_on_switch():
    for sw in (0, 1):                                                                                            # 挨打后换人，下回合不再麻痹对手
        b = Battle([spec(3432, suit=387), spec(0)], [0]); b.step(N, 4); b.step(6 if sw else N, N); assert ('进入麻痹' in b.log) == (not sw), b.log


def test_1040_is_a_turn_effect():
    """“当回合若未击败对手则…”是回合类效果：后手方消掉回合类效果后，异常和强化都不给（cv40778673；作者 2023-10-13“会被断，因为写着当回合”）。"""
    from test_batch3 import duel
    for pct in (0, 100):
        k = custom_skill(1, effects=[(1040, pct, 7, 1)], prio=3); b = duel([k], [custom_skill(2, effects=[(180,)])]); b.step(0, 0)
        assert b.stages(0) == [0] * 6 and b.status(1, '疲惫') == 0, (pct, b.stages(0), b.log)
    b = duel([custom_skill(1, effects=[(1040, 0, 7, 1)], prio=3)]); b.step(0, 0); assert b.stages(0) == [1] * 6


def test_4302_moon_leaves_with_its_holder():
    """规则回归测试。"""
    from test_batch3 import A, D, nop
    for sw in (0, 1):
        k = custom_skill(1, effects=[(2579, 1, 100, 15, 100, 6)])
        b = Battle([spec(3432, skills=[k, nop()], stats=A, adv=1), spec(0)], [spec(skills=[nop()], stats=D), spec(0, skills=[nop()], stats=D)]); b.set('v', 1, 0, -1, 0); b.step(0, 0)
        assert b.fx_turns(1, 4302) == 1          # 1 面镜：给 2 回合，当回合末扣 1
        b.step(1, 6 if sw else 0)
        assert ('[1] 进入魇昧' in b.log) == (not sw) and '[0] 进入魇昧' not in b.log, (sw, b.log)


def test_4302_moon_yanmei_respects_immunity():
    """回合开始给的魇昧照常过异常免疫：单纯免疫时挡下，谁都不会多出魇昧。"""
    from test_batch3 import duel, nop
    b = duel([nop(), nop()], [nop(), nop()]); b.op('turns_fx', 1, 4409, 3); b.op('turns_fx', 1, 4302, 3); b.step(1, 1)
    assert '免疫魇昧' in b.log and '进入魇昧' not in b.log and '反弹魇昧' not in b.log, b.log


def test_4302_new_moon_is_not_extended():
    """规则回归测试。"""
    from test_batch3 import nop
    for n in range(5):
        k = custom_skill(1, effects=[(2579, 1, 100, 15, 100, 6)])
        b = Battle([spec(3432, skills=[k], adv=1), spec(0)], [spec(0, skills=[nop()]), spec(0)]); b.set('v', n, 0, -1, 0); b.step(0, 0)
        assert (b.fx_turns(1, 4302) if b.fx(1, 4302) else 0) == n, (n, b.log)


def test_2150_mirror_counts_after_other_cuts():
    """规则回归测试。"""
    from test_batch3 import nop
    A = dict(skills=[nop(), nop()], adv=1); k = custom_skill(1, cat='物理', power=150)
    def go(*fx):
        b = Battle([spec(3432, **A), spec(0)], [spec(0, skills=[k]), spec(0)]); h = b.hp(0)
        for e in fx: b.op('turns_fx', 0, e, 3)
        b.step(0, 0); return h - b.hp(0), b.get('v', 0, -1, 0) * 500 + b.get('v', 0, -1, 1), b.log
    d0, m0, log = go(); assert d0 > 0 and m0 > 0, log
    d1, m1, log = go(5027); assert 0 < d1 < d0 and abs(m1 * d0 - m0 * d1) <= d0 + d1, (d0, m0, d1, m1, log)   # 别的减伤让两者同比缩小


def test_2581_zero_power_still_hits():
    """规则回归测试。"""
    from test_batch3 import duel, A, D, nop
    k = custom_skill(1, effects=[(2581, 2, 2)], cat='物理', power=0)
    b = Battle([spec(4950, skills=[k], stats=A)], [spec(0, skills=[nop()], stats=D)]); hp = b.hp(1); b.step(0, 0)
    assert 1 <= hp - b.hp(1) <= 3, (hp - b.hp(1), b.log)


def test_1905_divide_is_not_ignored():
    """规则回归测试。"""
    from test_batch3 import duel, A, D, nop
    got = []
    for effect in ([], [(2586, 2, 100)]):
        k = custom_skill(1, effects=effect); hit = custom_skill(2, cat='物理', power=100)
        b = Battle([spec(4950, skills=[k, hit], stats=A)], [spec(4358, skills=[nop()], stats=D)]); b.step(0, 0); hp = b.hp(1); b.set_hp(1, 3000); b.step(1, 0)
        got.append([x for x in b.log.split('\n') if '受到攻击伤害' in x][0].split('受到攻击伤害')[1].split('，')[0])
    assert got[0] == got[1], (got, b.log)


def test_1803_plain_miss_counts():
    """规则回归测试。"""
    from test_batch3 import duel, nop
    b = duel([custom_skill(1, effects=[(1803,)], cat='特殊', power=160, acc=0, must=False), nop()]); b.set_hp(0, 900); b.step(0, 0)
    assert b.hp(0) > 900, b.log


def test_1717_sits_on_the_foe():
    """规则回归测试。"""
    from test_batch3 import A, D, nop
    for effect in ((1717, 3, 2, 300), (738, 3, 2), (1266, 3, 1), (1637, 3, 2)):
        eid = effect[0]
        def mk():
            k = custom_skill(1, effects=[effect]); n = nop()
            b = Battle([spec(skills=[k, n], stats=A), spec(0, skills=[n], stats=A)],
                       [spec(skills=[n], stats=D), spec(0, skills=[n], stats=D)])
            return b
        has = lambda b: bool(b.fx(0, eid) or b.fx(1, eid))
        b = mk(); b.step(0, 6); assert has(b), (effect, b.log)               # 对手换人在前，本回合没用属性技能
        b.step(6, 0); assert not has(b), (effect, b.log)                     # 施加者换下，对手用属性技能：照样触发，一次即移除
        assert b.fx(1, 4701) if eid == 1717 else b.fx(0, 4104) if eid == 738 else True, (effect, b.log)
        b = mk(); b.step(0, 6); b.step(1, 5); assert not has(b), (effect, b.log)   # 对手换下即无
        b = mk(); b.step(0, 6); b.step(6, 5); assert not has(b), (effect, b.log)


def test_1791_vanish_right_after_own_replacement():
    """规则回归测试。"""
    from test_a2 import mk, hit, NOP, N
    b = mk(0, [NOP], fsk=[hit()], team=(4586, 0), fteam=(0,)); b.set_hp(0, 1); b.step(N, 0); b.step(7, N)
    assert b.get('gone', 0, 0) and b.get('hpmax', 0, 1) == 1100, b.log
    b = mk(0, [hit()], fsk=[NOP], team=(4586,), fteam=(0,)); b.set_hp(1, 1); b.step(0, N); b.step(N, 6)
    assert b.get('hpmax', 0, 1) == 1000 and not b.get('gone', 1, 0), b.log


def test_death_effects_run_for_the_host_too():
    """规则回归测试。"""
    from test_a2 import mk, NOP
    for me in (0, 1):
        rong, jia = (1000, 700, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 100)
        b = mk(4950, [38567], foe=3056, fsk=[NOP], stats=rong, fstats=jia) if me == 0 else mk(3056, [NOP], foe=4950, fsk=[38567], stats=jia, fstats=rong)
        b.step(0, 0)
        assert b.get('hp', me, 0) == b.get('hpmax', me, 0) and not b.get('dead', me, 0) and b.get('v', me, 0, 1) == 1, (me, b.log)
        assert '恢复体力 1，体力 1/1000' in b.log and not b.get('dead', 1 - me, 0), (me, b.log)       # 之后回合末再回 1/3


def test_410_reflects_attack_on_already_zero_hp():
    """规则回归测试。"""
    from test_b1 import mk, hit, nop, lost, base, N
    b = mk(3056, [nop()], team=[0], fsk=[hit(effects=[(1855, 3, 3, 2)])], fteam=[0]); b.set_hp(0, 100); b.step(N, 0)
    assert b.get('dead', 0) == 1 and lost(b, 1) == base(100), b.log


def test_2149_reflects_even_when_knocked_out():
    """规则回归测试。"""
    from test_a2 import mk, hit, NOP
    def play(main, empty, skill):
        b = mk(4950, [NOP], foe=0, fsk=[hit(power=60), hit((1855, 3, 3, 2), power=60)], team=(0,), fteam=(0,))
        b.set('v', main, 0, 0, 0); b.set('v', empty, 0, 0, 1); b.set_hp(0, 20); b.set_hp(1, 900); b.step(0, skill)
        return '受到真实伤害' in b.log, bool(b.get('dead', 0, 0)), b.log
    for main, empty, skill, want in ((1, 1, 0, (True, True)), (1, 0, 0, (True, False)), (0, 1, 0, (False, True)), (1, 0, 1, (False, False)), (1, 1, 1, (True, True))):
        r = play(main, empty, skill); assert r[:2] == want, (main, empty, skill, r)


def test_571_recast_restarts_the_countdown():
    """规则回归测试。"""
    from test_b2 import mk, nop, lost, N
    b = mk(0, [nop(effects=[(571, 2, 500)]), nop()], fsk=[nop()])
    b.step(0, N); b.step(1, N); b.step(0, N); assert lost(b, 1) == 0, b.log
    b.step(1, N); assert lost(b, 1) == 0, b.log
    b.step(1, N); assert lost(b, 1) == 500, b.log


def test_reflected_status_lasts_two_or_three_turns():
    """规则回归测试。"""
    from test_b2 import mk, nop
    seen = set()
    for sd in range(40):
        b = mk(0, [nop()], fsk=[nop()], seed=sd, det=False); b.op('turns_fx', 1, 191, 3); b.op('inflict', 1, 6)
        assert not b.status(1, '害怕'), b.log
        if b.status(0, '害怕'): seen.add(b.status(0, '害怕'))
    assert seen == {2, 3}, seen


def test_moon_status_is_reflected():
    """规则回归测试。"""
    from test_b2 import mk, nop
    seen = set()
    for sd in range(30):
        b = mk(0, [nop()], fsk=[nop()], seed=sd, det=False); b.step(0, 0); b.op('turns_fx', 1, 191, 4); b.op('turns_fx', 1, 4302, 5); b.step(0, 0)
        assert '反弹魇昧' in b.log and not b.status(1, '魇昧'), b.log
        seen |= {n for n in (1, 2, 3, 4, 5) if f'[0] 进入魇昧 {n} 回合' in b.log}
    assert seen == {2, 3}, seen


def test_marks_can_be_corrected():
    """规则回归测试。"""
    from test_b2 import mk, nop
    from seer_env._lib import lib
    put = lambda b, n: lib.seer_poke(b.h, 0, b'fx_turns', 1, -1, 4302, n)
    b = mk(0, [nop()], fsk=[nop()]); put(b, 3); assert b.fx_turns(1, 4302) == 3
    put(b, 2); assert b.fx_turns(1, 4302) == 2
    b.step(0, 0); assert '[1] 进入魇昧 2 回合' in b.log and b.fx_turns(1, 4302) == 1
    put(b, 0); assert not b.fx(1, 4302)
    b.step(0, 0); assert '魇昧' not in b.log or '进入魇昧' not in b.log


def test_1898_fixed_damage_before_skill_effects():
    """规则回归测试。"""
    from test_a2 import S, NOP, N
    from test_check_a import own
    b = own(1898, [S((946, 1))], fsk=[NOP]); b.set_hp(0, 700); b.step(N, N)
    b.set_hp(0, 800); b.set_hp(1, 900); b.step(0, N)
    assert b.hp(1) == 550 and b.stages(0)[0] == 1, b.log


def test_2121_ignores_paralysis_attached_at_turn_end():
    """规则回归测试。"""
    custom_skill(0, '属性', 0, []); custom_skill(1, '属性', 0, [(936, 100, ST['麻痹'], 2)])
    b = Battle([spec(3432, skills=[-101], adv=1)], [spec(4004, skills=[-102], adv=1)]); assert b.get('sm', 0) == 2150 and b.get('sm', 1) == 2121, b.log
    b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(11, 0)
    assert b.status(1, '麻痹') > 0 and b.stages(0)[0] == 1, b.log


def test_2284_soul_fires_once_per_action_starting_with_cast():
    """规则回归测试。"""
    from test_b2 import mk, nop, BIG, pet_type_of, lost
    b = mk(0, [nop(effects=[(2284, 2, 250)]), nop()], fsk=[nop()], fstats=BIG, fteam=[0]); b.set('type', pet_type_of(3541), 1)
    b.op('count_fx', 1, 1440, 5); b.step(0, 11); first = lost(b, 1); assert first > 0, b.log      # 两种异常都被挡下
    b.step(1, 11); assert lost(b, 1) == 2 * first, b.log


def test_immune_or_reflected_still_rolls_resistance():
    """规则回归测试。"""
    P100 = [(936, 100, ST['麻痹'], 2)]
    for fx in (48, 191):
        for r in (0, 100):
            b = mk(0, [S(0, P100)], fsk=[nop()]); b.op('turns_fx', 1, fx, 5); b.set('r_all', r, 1); b.step(0, N)
            assert b.status(1, '麻痹') == 0 and (b.status(1, '异常免疫') > 0) == (r == 100) and (b.status(0, '麻痹') > 0) == (fx == 191), (fx, r, b.log)
    b = mk(0, [S(0, P100)], fsk=[nop()]); b.set('r_all', 100, 1); b.step(0, N); assert b.status(1, '麻痹') == 0 and b.status(1, '异常免疫') > 0


def test_1246_mark_works_after_death():
    """规则回归测试。"""
    b = mk(3986, [nop()], fsk=[nop()], team=[0], fteam=[0, 0]); b.set_hp(0, 1); b.op('fix', 0, 100); b.step(N, N); assert b.get('dead', 0, 0) == 1, b.log
    b.step(6, N); h = b.hp(1, 1); b.step(N, 6); assert b.hp(1, 1) == h, b.log
    h = b.hp(1, 0); b.step(N, 5); assert b.hp(1, 0) < h, b.log
    b.set('gone', 1, 0, 0); h = b.hp(1, 2); b.step(N, 7); assert b.hp(1, 2) == h, b.log


def test_banish_and_mirror_can_be_corrected():
    """修改放逐名单、弥沦之镜面数后，合法动作和能力等级跟着变。"""
    b = mk(3986, [nop()], fsk=[nop()], fteam=[0, 0, 0]); b.step(N, N)
    b.set('banish', 0b0110, 1); assert 6 not in b.legal(1) and 7 not in b.legal(1) and 8 in b.legal(1)
    b.set('banish', 0, 1); assert {6, 7, 8} <= set(b.legal(1))
    b = Battle([spec(3432, skills=[-101], adv=1)], [spec(0)]); b.set('v', 2, 0, -1, 0); assert b.get('mirror', 0) == 2


def test_forced_switch_is_not_voluntary():
    """规则回归测试。"""
    b = mk(3986, [nop()], fsk=[nop()], fteam=[0, 0]); b.set('expel', 1, 1); b.step(N, 6); h = b.hp(1, 1); assert b.get('act', 1) == 1 and h == b.get('hpmax', 1, 1), b.log
    b.step(N, 7); assert b.hp(1, 2) < b.get('hpmax', 1, 2), b.log


def test_1987_equal_damage_is_what_was_healed():
    """极渊DS-001“恢复 200 体力并附加等量固定伤害”：满体力没有恢复，也就没有伤害；没满时按实际恢复量（6 次满体力的步真实都没掉血）。"""
    for hp, d in ((1000, 0), (950, 50), (500, 200)):
        b = mk(4797, [nop()], fsk=[nop()]); b.set('v', 1000, 0, -1, 0); b.set_hp(0, hp); b.step(N, N); assert lost(b, 1) == d, (hp, lost(b, 1), b.log)


def test_true_damage_and_drain_come_before_turn_heal():
    """规则回归测试。"""
    from test_b2 import mk, nop
    b = mk(0, [nop(effects=[(57, 4, 1), (1993, 4, 300)])], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 11)
    assert 0 <= b.log.find('受到真实伤害') < b.log.find('[0] 恢复体力'), b.log
    b = mk(0, [nop(effects=[(532, 4, 3), (597, 4, 3)])], fsk=[nop()]); b.set_hp(0, b.get('hpmax', 0) - 100); h = b.hp(1); b.step(0, 11)
    assert h - b.hp(1) == b.get('hpmax', 1) // 3, b.log


def test_1985_shield_even_if_drain_immune():
    """规则回归测试。"""
    custom_skill(0, '属性', 0, []); custom_skill(4, '属性', 0, [])
    b = Battle([spec(3516, skills=[-101], adv=1)], [spec(4500, skills=[-105])]); assert b.get('sm', 0) == 1985 and b.get('sm', 1) == 1724, b.log
    b.step(11, 11)
    assert b.hp(1) == b.get('hpmax', 1) and b.get('shield', 0) == min(400, b.get('hpmax', 1) // 3), b.log


def test_2101_noheal_is_not_a_turn_effect():
    """规则回归测试。"""
    from test_c2 import own, NOP, N, S
    b = own(2101, [NOP, S((1414, 30))], fsk=[S((29, 200))], fteam=(0,)); b.set('pp', 5, 0, -1, 0); b.set('pp', 3, 0, -1, 1); b.set('pp', 2, 1, -1, 0); b.set_hp(0, 500); b.step(N, 0)
    assert b.fx(0, 5139)
    b.step(1, N); assert b.status(0, '沉默') == 0 and b.status(1, '沉默') == 0, b.log
