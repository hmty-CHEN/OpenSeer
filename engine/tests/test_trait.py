"""普通特性测试。概率类用大量随机重复，容差按 4.5 个标准差。"""
from seer_env import *
N = 11
def rate(f, n=4000): return sum(bool(f(i)) for i in range(n)) / n
def near(x, p, n=4000): assert abs(x - p) < 4.5 * (p * (1 - p) / n) ** .5 + 1e-9, (x, p)
def one(a, d, cat='物理', seed=0, det=False, hp=None, power=100, acc=100, must=True, eff=()):
    custom_skill(0, cat, power, eff, acc=acc, must=must, crit=0); b = Battle([spec(0, skills=[-101], **a)], [spec(0, skills=[-101], **d)], det=det, seed=seed + 1)
    if hp: b.set_hp(1, hp)
    b.step(0, N); return b
def dmg(a, d, **k): return 541 - one(a, d, det=True, **k).hp(1)
def test_percent():
    x = dmg({}, {}); assert dmg(dict(trait='强袭', trait_lv=5), {}) == x * 108 // 100 and dmg(dict(trait='精神', trait_lv=5), {}) == x; y = dmg({}, dict(trait='坚硬', trait_lv=3)); assert y == x - x * 10 // 100
    t = Battle([0], [0]).get('type', 0); assert dmg(dict(trait='平衡', trait_lv=5), {}) in (x, x * 110 // 100)
def test_kill():
    near(rate(lambda i: one(dict(trait='瞬杀', trait_lv=5), {}, seed=i).get('dead', 1)), .03); near(rate(lambda i: one(dict(trait='瞬杀', trait_lv=0), {}, seed=i).get('dead', 1), 6000), .003, 6000); assert rate(lambda i: one(dict(trait='瞬杀', trait_lv=5), {}, cat='属性', power=0, seed=i).get('dead', 1), 500) == 0
def test_tough_and_refill():
    near(rate(lambda i: one({}, dict(trait='顽强', trait_lv=5), seed=i, hp=10).hp(1) == 2), .07); near(rate(lambda i: one({}, dict(trait='回神', trait_lv=5), seed=i, hp=110, power=60).hp(1) == 541), .07)
def test_evade_void():
    near(rate(lambda i: one({}, dict(trait='回避', trait_lv=5), must=False, seed=i).hp(1) == 541), .10); near(rate(lambda i: one(dict(trait='精准', trait_lv=5), {}, acc=50, must=False, seed=i).hp(1) < 541), .55); near(rate(lambda i: one({}, dict(trait='虚无', trait_lv=5), must=False, seed=i).hp(1) == 541), .03); assert rate(lambda i: one({}, dict(trait='虚无', trait_lv=5), seed=i).hp(1) == 541, 500) == 0
def test_crit():
    c = lambda b: '致命一击' in b.log; near(rate(lambda i: c(one(dict(trait='会心', trait_lv=5), {}, seed=i))), .14); near(rate(lambda i: c(one(dict(trait='会心', trait_lv=0), {}, seed=i))), 1 / 16)
def test_status_and_stage():
    near(rate(lambda i: one(dict(trait='颤栗', trait_lv=5, res=(0,) * 6), dict(res=(0, 0, 0, 100, 0, 0)), seed=i).status(1, '害怕')), .08); near(rate(lambda i: one({}, dict(trait='带电', trait_lv=5), seed=i).status(0, '麻痹')), .08); assert rate(lambda i: one({}, dict(trait='带电', trait_lv=5), cat='特殊', seed=i).status(0, '麻痹'), 500) == 0
    near(rate(lambda i: one({}, dict(trait='反击', trait_lv=5), seed=i).stages(1)[0] == 1), .14); near(rate(lambda i: one({}, dict(trait='慌张', trait_lv=5), cat='特殊', seed=i).stages(0)[4] == -1), .14)
def test_flat_thorns_leech():
    x = dmg({}, {}); near(rate(lambda i: '护盾' and one(dict(trait='反弹', trait_lv=5), {}, seed=i).hp(0) == 541, 200), 1.0, 200); near(rate(lambda i: one({}, dict(trait='反弹', trait_lv=5), seed=i).hp(0) == 541 - 110), .45)
    custom_skill(0, '物理', 100, crit=0, must=True); b = Battle([spec(0, skills=[-101], trait='吸血', trait_lv=5)], [0]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + x * 11 // 100
def test_hidden_in_obs():
    s, n = random_teams(8, pets=list(PETS)[1:9], seed=0, traits=PVP_TRAITS); e = BatchEnv(4, 1, teams=(s, n)); o = e.reset(0); assert (o['pet_id'][:, :, 0, :, 3] > 0).all() and (o['pet_id'][:, :, 1, :, 3] == -1).all()
    e = BatchEnv(4, 1, teams=(s, n), info='full'); o = e.reset(0); assert (o['pet_id'][:, 0, 1, :, 3] == o['pet_id'][:, 1, 0, :, 3]).all()
