"""没有手写魂印的精灵（1.3.0）：真实系别、面板、技能，魂印和少数技能效果按原文拆出的条目执行（src/fx_ir.cpp、tools/soul_ir.py）。"""
import numpy as np
from seer_env import *
from test_a2 import hit, NOP, N, mk as _mk
BIG = (3000, 300, 200, 300, 200, 300)


def mk(pet, me=None, foe=None, **kw): return _mk(pet, me or [NOP], fsk=foe or [NOP], stats=BIG, fstats=BIG, **kw)


def test_listed_with_real_data():
    t = tail_pets(); assert len(t) > 1600 and not set(t) & set(implemented()) and {3329, 3463} <= set(t)
    assert {4459, 4756, 3809} <= set(implemented())
    b = Battle([4459], [0]); assert b.get('type', 0) and min(b.pp(0)[:4]) > 0 and b.get('sm', 0) == 1672


def test_tujia():
    """恶鬼·图伽：战斗阶段结束时随机附加 2 种弱化类异常，未触发则吸取对手最大体力的 1/3；回合开始时对手每处于 1 种异常则当回合使用技能后吸取 100。"""
    b = mk(4459, det=False, seed=3); b.step(0, N); assert len(b.statuses(1)) == 2
    h = b.hp(1); b.step(0, N); assert h - b.hp(1) >= 200, b.log
    b = mk(4459); b.op('turns_fx', 1, 48, 5); b.set_hp(0, 500); b.step(0, N); assert b.hp(1) == 2000 and b.hp(0) == 1500, b.log        # 免异常：未触发，吸取 1/3


def test_taqila():
    """梦魇塔奇拉顿：对手不处于能力提升则当回合减伤 50%；处于能力提升则反转；对手能力下降时随机一个技能 PP 归零。"""
    b = mk(4756, foe=[hit()]); b.step(N, 0); d = b.get('atk_taken', 0); b2 = mk(0, foe=[hit()]); b2.set('type', b.get('type', 0), 0); b2.step(N, 0); assert abs(b2.get('atk_taken', 0) - 2 * d) <= 2, (d, b2.get('atk_taken', 0))
    b = mk(4756); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(N, N); assert b.stages(1)[0] < 0 and 0 in b.pp(1)[:1], (b.stages(1), b.pp(1))


def test_reflect_is_seen():
    """带弹伤条目的精灵：挨打后真的弹，而且条目表里写着弹伤（动作 33）。"""
    items = soulmark_items(); REFLECT = 33; k = n = 0
    for i in tail_pets():
        x = [r for r in items.get(PETS[i]['soulmark'], ()) if r[5] == REFLECT and r[0] == 6 and r[1] == r[3] == 0 and r[9] == 100]
        if not x: continue
        n += 1; b = mk(i, foe=[hit()]); b.set('type', 0, 0); b.step(N, 0); k += '反弹伤害' in b.log
    print('    无条件弹伤的精灵', n, '真的弹了', k); assert n >= 3 and k == n


def test_unknown_premise_never_fires():
    from seer_env import soulmark_items
    assert all(len(r) == 14 for v in soulmark_items().values() for r in v)
    b = mk(4400, [hit()], foe=[hit()]); b.step(0, 0)
    assert b.get('prio', 0) == 0  # 圣律剑灵未满足三柄圣剑的条件，不能平白获得先制。
    b = mk(3809, [hit()], foe=[hit()]); b.step(0, 0); assert '先制 0:' in b.log, b.log                              # 龙神哈莫的“战之龙魂”先制 +3 必须由技能开启，不能一直生效


def test_fuzz_tail():
    s, n = random_teams(400, mode='狂野', pets=tail_pets(), weighted=False, seed=4); e = BatchEnv(100, 2, teams=(s, n), items=5, pots=2); e.reset(4); r = np.random.default_rng(1); fin = 0
    for _ in range(400): fin += int(e.step(e.random_actions(r).copy())[2].sum())
    assert e.check() == (0, 0) and fin > 300 and not e.illegal
