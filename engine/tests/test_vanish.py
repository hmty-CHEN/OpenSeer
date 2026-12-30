"""消逝：消逝的精灵视为没有携带，算位置、算数量都跳过；薇尔诗看到目标位置死亡就拿到“本场战斗”效果，之后消逝、复活都不收回。
依据：cv50104526；作者回答 2026-06-07、2026-08-26、2026-09-05；用户 2026-12-28 确认。"""
from seer_env import *
from seer_env import custom_skill

N, FEAR = 11, 6
ME = (1000, 300, 200, 300, 200, 300)
FOE = (1000, 300, 200, 300, 200, 100)


def field(lead, idx=1, n=5, mates=None):
    """首发用 lead 里的效果，薇尔诗在第 idx 位；对手什么都不做。"""
    k, nop, big = custom_skill(0, effects=lead), custom_skill(1), custom_skill(2, '特殊', 900)
    a = [spec((mates or {}).get(i, 0), stats=ME) for i in range(n)]
    a[0] = spec((mates or {}).get(0, 0), skills=[k], stats=ME)
    a[idx] = spec(4000, skills=[nop], stats=ME)
    return Battle(a, [spec(0, skills=[nop, big], stats=FOE)] * 2)


def immune_drop(b):
    b.op('drop', 0, 0, 1); return b.stages(0)[0] == 0


def immune_pct(b):
    h = b.hp(0); b.op('pct', 0, 100); return b.hp(0) == h


def test_dead_then_vanish_at_once():
    for eff in ([(2546, 1)], [(2344,)]):                          # 太古的至宝、英雄之诫：耗尽体力后随即消逝，没有停在“阵亡”状态
        b = field(eff); b.step(0, N); assert b.hp(0) <= 0
        b.step(6, N)
        assert b.get('gone', 0, 0) == 1 and b.get('sm', 0) == 2098
        assert immune_drop(b) and immune_pct(b), eff              # 相邻位、首位都死过


def test_belliant_vanishes_when_defeated():
    b = field([], mates={0: 4643}); b.set_hp(0, 1); b.step(0, 1); assert b.get('gone', 0, 0) == 1
    b.step(6, N); assert immune_drop(b) and immune_pct(b)


def test_vanish_without_death_gives_nothing():
    b = field([], idx=2); b.set('gone', 1, 0, 1); b.step(7, N); assert not immune_drop(b)      # 只是不在了，没有死过


def test_places_skip_vanished():
    b = field([], idx=2); b.set_hp(0, 0, 4); b.set('dead', 1, 0, 4); b.set('gone', 1, 0, 3); b.step(7, N)
    assert immune_drop(b)                                         # 3 号位消逝后，4 号位（阵亡）顶上来成为相邻


def test_kept_after_revive():
    b = field([], idx=1); b.set_hp(0, 1); b.step(0, 1); b.step(6, N)
    b.set('dead', 0, 0, 0); b.set_hp(0, 500, 0); b.step(0, 0); assert immune_drop(b) and immune_pct(b)


def test_counts_skip_vanished():
    b = Battle([spec(4717, skills=[custom_skill(0)], stats=ME)] + [spec(0, stats=ME)] * 4, [spec(0, skills=[custom_skill(0)], stats=FOE)])
    b.step(0, 0); assert b.get('v', 0, -1, 0) == 0                 # 自己 1000，全队 5000，不到一半
    for i in (2, 3, 4): b.set('gone', 1, 0, i)
    b.step(0, 0); assert b.get('v', 0, -1, 0) == 1                 # 只剩两只算携带：1000×2 ≥ 2000 左右


def test_obs_tells_dead_from_vanished():
    a = [spec(0, stats=ME)] * 3; b = Battle(a, a)
    for i in (1, 2): b.set_hp(0, 0, i); b.set('dead', 1, 0, i)
    b.set('gone', 1, 0, 2)
    e = BatchEnv(1, 1); e.begin(0, [0] * 3, [0] * 3, host=0, seed=1); e.load(0, b.save())
    assert [float(x) for x in e.obs['pet'][0, 0, 0, :3, 3]] == [0, 1, 2]
