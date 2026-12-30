"""无极圣武·英雄之诫（效果 2344，cv43171305）。"""
from seer_env import Battle, custom_skill, spec

N = 11


def vow(hero, seed):
    sacrifice = custom_skill(0, effects=[(2344,)])
    rage = custom_skill(1, '物理', 10, [(1098,)])
    strike = custom_skill(2, '物理', 100, must=False)
    team = [spec(4800, skills=[sacrifice]), spec(hero, skills=[rage]), *[spec(0) for _ in range(4)]]
    b = Battle(team, [spec(0, skills=[strike]), spec(0)], seed=seed, det=False)
    b.step(0, N)
    b.step(6, N)
    assert b.get('gone', 0, 0) and b.get('act', 0) == 1
    return b


def test_vow_emperor_no_bench_kill():
    for seed in range(32):
        b = vow(3550, seed)
        b.set_hp(0, 1)
        b.step(N, 0)
        assert b.get('dead', 0, 1) and not b.get('dead', 1, 1)


def test_vow_tianzun_no_dodge():
    for seed in range(32):
        b = vow(3788, seed)
        for i in range(2, 6):
            b.set('dead', 1, 0, i)
        b.step(N, 0)
        assert '被闪避' not in b.log


def test_vow_suppresses_only_soul_rage():
    for seed in range(16):
        b = vow(3291, seed)
        b.op('count_fx', 0, 4010, 1)  # 技能无效，魂印的 50% 归零
        b.step(0, N)
        assert '星皇之怒' not in b.log
        b.op('count_fx', 0, 4535, 1)  # 技能自带的 50% 仍能翻倍
        b.step(0, N)
        assert '星皇之怒' in b.log
