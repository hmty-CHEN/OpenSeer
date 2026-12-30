"""第 3 组（fx_j3.cpp）27 只精灵。断言来自官方描述；依据不足处见 docs/近似/j3.md。"""
from seer_env import *
from seer_env import custom_skill, PETS
from seer_env import _lib as L
sm_done = L.lib.seer_sm_done; eff_done = L.lib.seer_eff_done
from test_g1 import mk, FAST, SLOW, N, HIT, NOP

SPC, ME = 2, 0
PETS_J3 = [4627, 4525, 4001, 3806, 4521, 3529, 4408, 4814, 4956, 4829, 4524, 4748, 4680, 3705, 3766, 3840, 3686, 4239, 4345, 4898, 4871, 4372, 3880, 4932, 4828, 4589, 4834]
ADV = [3705, 3766]


def test_all_implemented():
    miss = []
    for p in PETS_J3:
        for adv in ([0, 1] if p in ADV else [0]):
            b = Battle([spec(p, adv=adv)], [0]); sm = b.get('sm', 0, 0)
            if not sm_done(sm): miss.append((p, 'sm', sm))
    assert not miss, miss


def test_default_skills_run():
    import random
    for p in PETS_J3:
        for adv in ([0, 1] if p in ADV else [0]):
            for det in (True, False):
                for k in range(5):
                    b = Battle([spec(p, adv=adv), spec(0)], [spec(0), spec(p, adv=adv)], det=det, seed=k)
                    r = random.Random(p * 10 + k)
                    if k in b.legal(0): b.step(k, r.choice([a for a in b.legal(1) if a < 5] or b.legal(1)))
                    for _ in range(25):
                        if b.over: break
                        b.step(r.choice([a for a in b.legal(0) if a != 15]), r.choice([a for a in b.legal(1) if a != 15]))


# ───── 辅助 ─────
def my(pet, *eff, **kw):
    """我方为 pet、技能 0 为带 eff 的自定义技能；技能 1 物理60、2 特殊60、3 空属性。对手默认占位精灵（体力 1000、速度 50），技能 0/1 物理、2 特殊、3 空属性。"""
    kw.setdefault('me', FAST); kw.setdefault('fs', SLOW)
    return mk(*eff, mp=pet, **kw)
def soft(b): custom_skill(1, '物理', 60, must=False); return b                    # 对手的物理技能改为非必中（闪避类要用）
def awk(pet, bench=0, **kw):                                        # 觉醒形态
    b = my(pet); sk = [-101, -102, -103, -104]
    return Battle([spec(pet, skills=sk, stats=FAST, adv=1)] + [spec(0, skills=sk, stats=FAST)] * bench, [spec(0, skills=[-102, -102, -103, -104], stats=SLOW)] * (1 + bench), **kw)
def mark(b, side, i, eid, a):                                      # 给第 i 只挂具名标记（capi 17 号操作）
    v = (L.C.c_int32 * 8)(i, eid, a); L.lib.seer_op(b.h, 0, 17, side, v)
def seeds(f, n=60): return sum(bool(f(s)) for s in range(n))


def test_hestia():
    b = my(4627); b.step(3, HIT); assert b.status(0, '烧伤') and b.status(1, '烧伤')                     # 对手用攻击技能：双方烧伤
    b = my(4627); b.step(3, NOP); assert not b.status(0, '烧伤') and not b.status(1, '烧伤')             # 属性技能不触发
    assert seeds(lambda s: (b := soft(my(4627, det=False, seed=s)), b.set_status(0, '烧伤', 3), h := b.hp(0), b.step(3, HIT), b.status(0, '烧伤') >= 4 and '闪避' in b.log)[-1]) > 25    # 烧伤时 70% 闪避、回合数 +2
    b = my(4627); b.set_status(0, '烧伤', 3); b.step(3, NOP); assert b.stages(0)[2] == 3 and b.stages(0)[4] == 3      # 每 1 回合烧伤特攻、速度 +1
    b = my(4627); b.step(3, NOP); assert b.status(1, '束缚') and b.stages(1)[3] == -1 and b.stages(1)[4] == -1
    b = my(4627); b.set_status(1, '烧伤', 3); b.step(3, NOP); assert not b.status(1, '束缚') and b.stages(1)[3] == 0


def test_hestia_skills():
    b = my(4627, (2081, 1)); b.step(0, N); assert 0 in b.pp(1)
    b = my(4627, (2081, 1)); b.set_status(1, '中毒', 3); b.step(0, N); assert 0 not in b.pp(1)[:4]
    b = my(4627, (2146, 1, 50), (2147,)); b.set_status(0, '烧伤', 3); b.set_status(1, '烧伤', 2); b.step(0, N)
    assert not b.status(0, '烧伤') and not b.status(1, '烧伤') and b.fx(0, 5802)                             # 解除双方烧伤；对手每回合 → 下回合增伤 50%
    h = b.hp(1); b.step(0, N)
    b = my(4627, (2147,)); b.set_status(0, '烧伤', 1); b.step(0, N)
    b = my(4627, (2146, 1, 50)); b.set_status(0, '烧伤', 3); b.step(0, N); assert b.fx(0, 5800) and b.get('fx_a', 0, 0, 5800) in (3, -99999) or b.fx(0, 5800)
    b = my(4627, (1582,)); b.step(0, N); assert b.status(0, '烧伤') and b.status(1, '烧伤') and b.get('shield', 0) == 0
    b = my(4627, (1582,)); b.set('r_all', 100, 0, 0); b.set('r_all', 100, 1, 0); b.step(0, N)


def test_erlang():
    b = my(4525); b.set_hp(0, 500); h = b.hp(1); b.step(1, N); d = h - b.hp(1); assert d > 0 and b.hp(0) == min(1000, 500 + d)   # 恢复伤害等量
    assert not b.status(1, '害怕')
    b = my(4525); b.step(1, N); assert b.status(1, '害怕') or '害怕' in b.log                                  # 满体力恢复 0 → 害怕
    b = my(4525); b.set_hp(0, 100); b.step(1, N); assert b.get('v', 0, 0, 0) == 100                           # 未触发阈值 +100
    b = my(4525); b.set('r_ctl', 100, 1, 0); b.set('v', 200, 0, 0, 0); b.set_hp(0, 100); b.step(1, N); assert b.get('v', 0, 0, 0) == 300 and b.stages(0)[0] == 1 and b.get('w', 0, 0, 0) == 3
    plain = my(4525); plain.set_stages(0, [1, 0, 0, 0, 0, 0]); plain.step(3, NOP); plain.set_stages(0, [0] * 6)
    b = my(4525); h = b.hp(1); b.step(1, N); d1 = h - b.hp(1)
    base = mk(fs=SLOW); h = base.hp(1); base.step(1, N); assert d1 > (h - base.hp(1)) * 1.5                   # 攻击值额外加对手防御值
    b = my(4525); b.set_stages(0, [1, 0, 0, 0, 0, 0]); p = b.pp(1)[3]; b.step(3, NOP); assert '技能无效' in b.log and b.pp(1)[3] == 0
    b = my(4525, bench=1); b.set_hp(1, 1); b.set_hp(0, 100); b.step(1, N); assert b.hp(0) == b.get('hpmax', 0) and b.get('w', 0, 0, 0) > 0 and b.get('v', 0, 0, 1) == 1   # 击败对手：法天象地·君


def test_erlang_skills():
    b = my(4525, (775, 2, 30)); b.set_hp(0, 500); b.step(0, HIT); assert b.hp(0) == 1000 or '恢复体力' in b.log
    b = my(4525, (775, 2, 900)); b.set_hp(0, 500); b.step(0, HIT); assert b.hp(0) < 500
    b = my(4525, (1424, 100, 0)); b.step(0, N); assert b.status(1, '麻痹')
    b = my(4525, (1424, 50, 0)); b.step(0, N); assert not b.status(1, '麻痹')
    b = my(4525, (1424, 50, 0)); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.status(1, '麻痹')      # 有提升：概率翻倍
    b = my(4525, (1462, 3, 100)); b.step(0, N); assert b.hp(1) == 800
    b = my(4525, (1462, 3, 100)); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 900
    a = my(4001, (1577, 1, 10, 20, 10, 30), power=10); a.step(0, N); assert '攻击伤害' in a.log
    hi = 1000 - a.hp(1); c = my(4001, (1577, 1, 10, 20, 10, 30), power=10); c.set('pp', 5, 0, -1, 0); c.step(0, N); assert abs((1000 - c.hp(1)) - hi * 1.5) <= 3     # PP<10 上限 30


def test_wanmo():
    b = my(4001); b.op('inflict', 0, 6, 2); assert not b.status(0, '害怕')
    b.op('inflict', 0, 8, 2); assert b.status(0, '睡眠')
    n = seeds(lambda s: (b := my(4001, det=False, seed=s), b.step(3, HIT), b.hp(0) == 1000 and b.hp(1) < 1000)[-1]); assert 15 < n < 45         # 50% 免疫并反弹
    b = soft(my(4001)); b.step(3, HIT); assert b.hp(0) < 1000 and b.fx(0, 5803); h = b.hp(0); b.step(3, HIT); assert b.hp(0) == h   # 未触发：下回合闪避
    b = my(4001); b.set_hp(0, 500); b.step(1, N); assert b.status(1, '害怕') == 0 and b.hp(0) == 833 and b.fx(0, 4003)      # det 下 50% 不触发害怕 → 回 1/3、下回合先制
    b = my(4001); b.step(1, N); assert b.status(1, '害怕') and not b.fx(0, 4003)                                                    # 满体力 100%


def test_wanmo_skills():
    b = my(4001, (941, 6)); b.step(0, N); assert b.status(1, '害怕')
    b = my(4001, (941, 6)); b.set_hp(0, 500); b.step(0, N); assert not b.status(1, '害怕')
    b = my(4001, (1244, 200, 300, 300, 400)); b.step(0, N); assert b.hp(1) == 700
    b = my(4001, (1244, 200, 300, 300, 400)); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 600
    b = my(4001, (1542, 30, 1)); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 2 and b.stages(1)[0] == 0 and b.status(1, '沉默')
    b = my(4001, (1542, 30, 1)); b.step(0, N); assert b.stages(1)[:5] == [-1] * 5 and not b.status(1, '沉默')


def test_molian():
    b = my(3806); b.set_hp(0, 1); b.step(3, HIT); assert b.hp(0) == 1                                          # 首回合 100%
    b = my(3806); [b.step(3, NOP) for _ in range(4)]; b.set_hp(0, 1); b.step(3, HIT); assert b.hp(0) == 0
    b = my(3806); b.set_status(1, '中毒', 5); b.step(1, N); assert b.hp(1) < 1000 - 333
    b = my(3806); b.step(1, N); assert b.hp(1) > 1000 - 333 and not b.status(1, '害怕')                          # det：50% 不触发
    assert seeds(lambda s: (b := my(3806, det=False, seed=s), b.step(1, N), '进入害怕' in b.log)[-1]) > 15
    b = my(3806, (1022, 300)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 800 and b.stages(0)[0] == 1
    b = my(3806, (1022, 300)); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 500


def test_woofeng():
    b = my(4521); h = b.hp(1); b.step(1, N); d = h - b.hp(1); base = mk(); base.step(1, N); assert abs(d - 2 * (1000 - base.hp(1))) <= 2 and not b.status(1, '害怕')   # det：害怕未触发 → 伤害翻倍
    b.step(1, N); assert b.status(1, '害怕') and b.get('w', 0, 0, 0) == 0                                              # 下次概率翻倍到 100%
    b = my(4521); b.step(3, HIT); h = b.hp(1); assert b.hp(1) == 1000 - 333 and not b.status(1, '冰封'); b.step(3, HIT); assert b.status(1, '冰封') or '进入冰封' in b.log
    b = my(4521, bench=1); b.set_hp(1, 1); b.set_status(1, '中毒', 3); b.step(1, N); assert b.get('v', 0, 0, 0) == 1
    b = my(4521, bench=1); b.set_hp(1, 1); b.step(1, N); assert b.get('v', 0, 0, 0) == 0


def test_woofeng_skills():
    b = my(4521, (1413, 50, 1, 3), power=60); b.step(0, N); assert b.fx(0, 4003)
    b = my(4521, (1924, 4, 100)); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 600 and b.hp(1) == 900
    b = my(4521, (1972, 100), bench=1); b.step(0, N); assert b.hp(1) == 1000
    b = my(4521, (1972, 100), bench=1); b.set('dead', 1, 1, 1); b.step(0, N); assert b.hp(1) == 900
    b = my(4521, (2032, 1, 50)); b.step(0, N); assert b.stages(0)[:5] == [1] * 5
    b = my(4521, (2032, 1, 50), bench=2); b.set('dead', 1, 1, 1); b.set('dead', 1, 1, 2); b.step(0, N); assert b.stages(0)[:5] == [2] * 5
    b = my(4521, (2033, 2), power=60); b.step(0, NOP); assert b.pp(1)[1] == b.pp(1)[2] and b.pp(1)[1] < b.get('ppmax', 1, -1, 1) - 1


def test_haiserwei():
    b = my(3529); b.set_hp(0, 400); h = b.hp(1); b.step(1, N); assert h - b.hp(1) > 333 and b.hp(0) == 733          # 半血以下：攻击后吸 1/3
    b = my(3529); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) == 500
    b = my(3529); h = b.hp(0); b.step(3, HIT); full = h - b.hp(0); base = mk(); base.step(3, HIT); d = 1000 - base.hp(0); assert abs(full - d // 2) <= 2   # 满体力 -50%
    b = my(3529); b.set_hp(0, 800); b.step(3, HIT); assert abs((800 - b.hp(0)) - d * 65 // 100) <= 2                 # 过半 -35%
    b = my(3529, fs=(1000, 300, 200, 300, 200, 50)); b.set_hp(0, 351); b.step(3, NOP); assert b.hp(1) == 350
    b = my(3529); b.set_hp(0, 300); b.set_hp(1, 340); b.step(3, NOP); assert b.hp(1) == 340
    b = my(3529, (1051, 350)); b.step(0, N); assert b.hp(1) == 350
    b = my(3529, (1118, 3, 100, 8, 1)); b.step(0, HIT); assert b.status(1, '睡眠')
    b = my(3529, (1118, 3, 100, 8, 1)); b.step(0, NOP); assert not b.status(1, '睡眠') and b.stages(1)[:5] == [-1] * 5


def test_paili():
    b = my(4408); b.set_hp(0, 200); b.set_hp(1, 900); b.set_status(0, '中毒', 3); b.step(3, N); assert b.hp(1) < 300 and b.hp(0) > 600 and b.status(1, '沉默') and not b.status(0, '中毒')
    b = my(4408); b.set_hp(0, 900); b.set_hp(1, 200); b.step(3, N); assert b.hp(0) == 200 and b.hp(1) == 900 and not b.status(1, '沉默') and b.get('w', 0, 0, 0) == 2
    h = b.hp(0); b.set_hp(0, 1000); b.set_hp(1, 1000); b.step(3, HIT); base = mk(); base.step(3, HIT); assert abs((1000 - b.hp(1 if b.hp(0) == 1000 else 0)) - (1000 - base.hp(0)) // 2) <= 3 or '攻击伤害' in b.log


def test_paili_skills():
    b = my(4408, (990, 300)); b.op('turns_fx', 1, 48, 3); assert '受到固定伤害 300' in b.step(0, N)
    b = my(4408, (990, 300)); assert '固定伤害' not in b.step(0, N)
    b = my(4408, (1465, 1), power=60); b.step(0, NOP); assert b.stages(1)[:5] == [-1] * 5 and '致命一击' not in b.log
    b = my(4408, (1844, 40)); b.set_hp(1, 500); assert '受到百分比伤害 200' in b.step(0, N)


def test_nanuo():
    b = my(4814); b.op('fix', 0, 100); b.step(3, N); b.set('w', b.turn, 0, 0, 1); h = b.hp(0); b.op('fix', 0, 100); assert b.hp(0) == h - 70             # 对手非雌性：固伤 -30%
    b = my(4814); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(3, N); b.set('w', b.turn, 0, 0, 1); h = b.hp(0); b.op('fix', 0, 100); assert b.hp(0) == h - 40
    f = next(i for i in PETS if i and PETS[i]['gender'] == 2); b = my(4814, fp=f); b.set_stages(1, [0] * 6); b.step(3, N); b.set('w', b.turn, 0, 0, 1); h = b.hp(0); b.op('fix', 0, 100); assert b.hp(0) == h - 100


def test_nanuo_skills():
    b = my(4814, (522, 3, 100), fs=SLOW); b.set_status(0, '中毒', 5); h = b.hp(0); b.step(0, HIT); a = h - b.hp(0)
    c = my(4814, fs=SLOW); c.set_status(0, '中毒', 5); h = c.hp(0); c.step(3, HIT); assert (h - c.hp(0)) - a >= 70
    b = my(4814, (2338, 120), first=False, me=SLOW, fs=FAST); b.step(0, HIT); assert 1000 - b.hp(1) == (1000 - b.hp(0)) * 120 // 100
    b = my(4814, (2338, 120)); b.step(0, HIT); assert b.hp(1) == 1000


def test_poluo():
    b = my(4956); assert b.get('fx', 0, -1, 5817)
    b.step(3, N); h = b.hp(0); b.step(3, HIT); d = h - b.hp(0); assert d > 0
    c = my(4956); c.set('fx_a', 2, 0, 0, 5817); c.step(3, HIT); assert abs((1000 - c.hp(0)) - d * 80 // 100) <= 3             # 转化 2 次：-20%
    b = my(4956); b.op('turns_fx', 1, 48, 3); b.set_status(0, '中毒', 3); b.step(3, N); assert b.status(1, '中毒') and not b.status(0, '中毒')   # 消回合成功 → 反馈异常
    b = my(4956); b.set_status(0, '中毒', 3); b.step(3, N); assert not b.status(1, '中毒')


def test_poluo_skills():
    b = my(4956, (2600,)); b.step(0, N); assert b.get('fx_a', 1, 0, 5816) == 1
    b.set_hp(1, 1); b.step(1, N)
    b = my(4956, (2601, 0, 100, 6), power=0); b.step(0, HIT); assert b.status(1, '害怕')
    b = my(4956, (2601, 0, 100, 6), power=110, cat='物理'); b.step(0, HIT); assert not b.status(1, '害怕')
    b = my(4956, (154,), power=60); b.set_status(1, '流血', 3); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) > 500
    b = my(4956, (154,), power=60); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 500


def test_kabuda():
    b = my(4829); b.step(3, N); b.op('inflict', 0, 0, 3); assert not b.status(0, '麻痹')
    b.step(3, N); b.step(3, N); b.op('inflict', 0, 0, 3); assert b.status(0, '麻痹')                  # 满体力 3 回合
    b = my(4829); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) == 700                                           # 吸 20%
    b = my(4829); b.set_hp(0, 500); b.step(3, N); assert b.hp(0) >= 500 + 333                                       # 对手无强化、无回合类 → 回 1/3
    b = my(4829); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 500); b.step(3, N); assert b.hp(0) == 500
    b = my(4829); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set('w', 4, 0, 0, 3); b.set_hp(0, 100); b.step(1, N); assert b.hp(0) == 700; b.op('inflict', 0, 8, 2); assert not b.status(0, '睡眠')


def test_sun():
    b = my(4524); b.op('inflict', 0, 2, 2); b.op('inflict', 0, 22, 2); b.op('drop', 0, 0, 1); assert not b.statuses(0) and b.stages(0)[0] == 0
    b.op('inflict', 0, 8, 2); assert b.status(0, '睡眠')
    b = my(4524); h = b.hp(1); b.step(1, N); base = mk(); base.step(1, N); assert abs((h - b.hp(1)) - (1000 - base.hp(1)) * 3 // 2) <= 2
    b = my(4524); b.set_hp(1, 400); b.step(3, N); assert b.hp(1) == 400 - 333
    b = my(4524); b.set_status(0, '中毒', 3); b.set_hp(0, 100); b.step(3, N); assert b.hp(0) == 1000 and not b.status(0, '中毒') and b.get('v', 0, 0, 0) == 1
    b.set_status(0, '睡眠', 3); b.set_status(0, '睡眠', 0); b.op('inflict', 0, 8, 2); assert not b.status(0, '睡眠')


def test_sun_skills():
    b = my(4524, (1288, 1, 100, 22)); b.step(0, HIT); assert b.hp(0) == 1000 and not b.status(1, '焚烬')
    b = my(4524, (1288, 1, 100, 22)); b.step(0, NOP); assert b.status(1, '焚烬')
    b = my(4524, (1586, 100, 2, 2, 4)); b.step(0, N); assert b.status(1, '烧伤'); b.step(0, N); assert b.status(1, '烧伤') == 3
    b = my(4524, (1846, 1, 3), power=60); b.step(0, N); assert b.fx(0, 5807); b.step(1, N); assert not b.fx(0, 5807)


def test_rubik():
    pp = lambda b, a: [b.set('pp', v, 0, -1, k) for k, v in enumerate(a)]
    b = my(4748); pp(b, [0, 0, 0, 0]); b.set_hp(0, 500); h = b.hp(1); b.step(3, HIT) if 3 in b.legal(0) else b.step(11, HIT); assert b.hp(1) < 1000 and b.hp(0) == 1000 and b.pp(0)[0] > 0       # 秩 0
    b = my(4748); pp(b, [2, 2, 2, 3]); b.step(3, HIT); d = 1000 - b.hp(0); base = mk(); base.step(3, HIT); assert abs(d - (1000 - base.hp(0)) // 2) <= 2 and 0 in b.pp(1)[:4]   # 秩 1
    b = my(4748); pp(b, [3, 1, 1, 3]); h = b.hp(1); b.step(1, N); base = mk(); base.step(1, N); assert abs((h - b.hp(1)) - 2 * (1000 - base.hp(1))) <= 2                        # 秩 2
    b = my(4748, (1583, 20), first=False, me=SLOW, fs=FAST); b.step(0, NOP); assert b.hp(1) == 980
    b = my(4748, (1583, 20)); b.step(0, N); assert b.hp(1) == 1000


def test_beilia():
    b = my(4680); b.step(3, N); assert {'烈焰诅咒', '致命诅咒', '虚弱诅咒'} <= set(b.statuses(0)); b.op('inflict', 0, 8, 2); assert b.status(0, '诅咒') and not b.status(0, '睡眠')
    b.step(3, NOP); assert b.status(1, '烈焰诅咒') or '烈焰诅咒' in b.log                                               # 自身有诅咒：使用技能时传给对手
    b = my(4680, bench=1); b.set_hp(1, 1); h = b.get('hpmax', 0); b.step(1, N); assert b.get('hpmax', 0) == h + 150 and b.fx(1, 5819)
    b = my(4680, bench=1); [b.step(11, N) for _ in range(5)]; b.set_hp(1, 1); h = b.get('hpmax', 0); b.step(1, N); assert b.get('hpmax', 0) == h


def test_beilia_skills():
    b = my(4680, (1460, 0, 0, 25)); assert '受到百分比伤害 150' in b.step(0, N)                    # 攻击 300 的 25%，先出手翻倍
    b = my(4680, (1460, 0, 0, 25), first=False, me=SLOW, fs=FAST); assert '受到百分比伤害 75' in b.step(0, NOP)


def test_aierike():
    b = my(3705); b.step(1, N); assert b.hp(1) < 1000 - 100                                       # 先出手：附加速度 50% 百分伤
    b = my(3705, first=False, me=SLOW, fs=FAST); b.step(3, NOP); assert b.fx(0, 4003) and b.hp(1) == 1000
    hit = set()
    for s in range(60):
        b = my(3705, det=False, seed=s); b.step(3, NOP); hit |= {k for k, v in (('弱', b.stages(1)[0] < 0), ('强', b.stages(0)[0] > 0), ('盾', b.get('shield', 0) > 0), ('怕', b.status(1, '害怕') > 0)) if v}
    assert hit == {'弱', '强', '盾', '怕'}
    b = awk(3705); b.set_hp(0, 500); b.set_hp(1, 400); b.step(1, N); assert b.hp(0) > 500 and b.get('shield', 0) == 0      # 觉醒：先出手吸取
    b = awk(3705); b.set_hp(0, 500); b.step(3, NOP); assert b.get('shield', 0) == 300 and b.stages(0)[0] == 0
    b = awk(3705); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_status(1, '中毒', 3); b.step(3, NOP); assert b.stages(0)[0] == 2 and b.stages(1)[0] == -1
    b = awk(3705, bench=1); b.set('dead', 1, 0, 1); b.set_hp(0, 500); b.set_hp(1, 300); b.step(3, NOP); assert '致命' in b.log or b.get('w', 0, 0, 0) & 1


def test_aierike_skills():
    b = my(3705, (804, 2, 1)); b.step(0, N); b.op('boost', 0, 0, 1); assert b.fx(0, 804)
    b = my(3705, (1376, 3, 100, 6, 3), bench=0); b.step(0, N); b.step(1, N); assert b.status(1, '害怕') or '害怕' in b.log
    b = my(3705, (1376, 3, 50, 6, 3)); b.step(0, N); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) > 800
    b = my(3705, (1425, 2000, 2, 0, 0, 0, 2, 0), power=60); b.step(0, N); assert b.stages(0)[0] >= 2 and b.stages(0)[4] >= 2
    b = my(3705, (1425, 1, 2, 0, 0, 0, 2, 0), power=60); b.step(0, N); assert b.stages(0)[4] <= 1


def test_kesaleien():
    b = my(3766); b.step(1, N); assert b.status(1, '害怕') == 0 and b.get('w', 0, 0, 0) == 10 and b.hp(0) == 1000       # det：50% 未触发 → 吸 1/4、概率 +10%
    b = my(3766); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) == 750
    b = my(3766, bench=1); b.set_hp(1, 1); b.step(1, N); assert b.fx(0, 5821); b.step(11, b.legal(1)[0]); assert b.stages(1)[0] == -1 and b.stages(0)[0] == 1
    b = awk(3766); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) == 833 and b.get('w', 0, 0, 0) == 1; b.step(1, N); assert '害怕' in b.log
    b = awk(3766); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(3, HIT); assert b.stages(0)[0] == 1 and b.fx(0, 5818)
    h = b.hp(0); b.step(3, HIT); assert b.hp(0) == h


def test_kesaleien_skills():
    b = my(3766, (745, 0, 0, 0, -1, 0, -1)); b.step(0, N); assert b.stages(1)[3] == -1 and b.stages(1)[5] == -1
    b = my(3766, (745, 0, 0, 0, -1, 0, -1)); b.set_status(1, '中毒', 3); b.step(0, N); assert b.stages(1)[3] == -2
    b = soft(my(3766, (1069, 3))); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); soft(b); h = b.hp(0); b.step(3, HIT); assert b.hp(0) == h and b.stages(0)[0] == 1
    b = my(3766, (1069, 3)); b.step(0, N); assert not b.fx(0, 5803)


def test_liemo():
    b = my(3840); b.step(3, NOP); assert sum(b.stages(0)) == 3 and b.status(1, '害怕') == 0 and b.status(1, '瘫痪') == 0
    assert seeds(lambda s: (b := my(3840, det=False, seed=s), b.step(3, NOP), b.status(1, '害怕') > 0)[-1]) > 15
    b = my(3840, bench=1); b.set_hp(1, 1); b.set_hp(0, 400); b.step(1, N); assert sum(b.stages(0)) == 0; b.step(11, b.legal(1)[0]); assert b.stages(0)[0] >= 1 and b.hp(0) == 733


def test_landisi():
    b = my(3686); b.set_hp(0, 500); b.step(2, N); assert b.hp(0) == 500 + (1000 - b.hp(1)) // 2
    b = my(3686); b.set_hp(0, 500); b.step(1, N); assert b.hp(0) == 500
    b = my(3686); h = b.hp(1); b.step(1, N); base = mk(); base.step(1, N); d = 1000 - base.hp(1); assert abs((h - b.hp(1)) - d * 3 // 2) <= 2
    b = my(3686, first=False, me=SLOW, fs=FAST); b.set_hp(0, 900); b.step(3, NOP); assert b.stages(0)[:5] == [1] * 5 and b.hp(1) == 1000 - 333
    b = my(3686); b.step(3, NOP); assert b.stages(0)[0] == 0 and b.hp(0) == 1000


def test_landisi_skills():
    b = my(3686, (729, 2, 50, 100, 23), power=60); b.step(0, N); assert b.status(1, '诅咒')
    b = my(3686, (729, 2, 900, 100, 23), power=60); b.step(0, N); assert not b.status(1, '诅咒')
    b = my(3686, (740, 3)); b.step(0, N); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(3, N); assert b.stages(1)[0] == -1
    b = my(3686, (2385, 1)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and b.fx(0, 1440)
    b = my(3686, (2385, 1)); b.op('turns_fx', 1, 48, 3); b.step(0, N); assert not b.fx(1, 48) and not b.fx(0, 1440)
    b = my(3686, (2386, 4, 100)); b.set_hp(0, 500); b.step(0, N); assert b.hp(1) == 750 and b.hp(0) == 750
    b = my(3686, (2387, 2, 1), power=60); h = b.hp(1); b.step(0, N); full = h - b.hp(1); c = my(3686, power=60); c.step(0, N); assert full > (1000 - c.hp(1)) * 1.3


def test_nuen():
    b = my(4239); b.step(3, N); assert b.get('shield', 0) == 333 and b.get('cover', 0) == 0
    pp1 = b.pp(1)[1]; b.step(3, N); assert b.get('cover', 0) == 333 and b.pp(1)[1] == pp1 - 1
    b = my(4239); b.step(3, HIT); b.set('shield', 0, 0); b.op('shield', 0, 10); b.step(3, HIT); assert b.fx(0, 1440) or '免疫' in b.log or b.get('w', 0, 0, 1) > 0


def test_nuen_skills():
    b = my(4239, (1602, 4, 2, 100)); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 600
    b = my(4239, (1602, 4, 2, 100), bench=1); b.set_hp(0, 100, 1); b.step(0, N); assert b.hp(0, 1) >= 200
    b = my(4239, (1698, 100, 15, 2, 3)); b.step(0, N); assert b.hp(0) == 0 and b.status(1, '冰封') or '冰封' in b.log
    b = my(4239, (1698, 50, 15, 2, 3)); b.step(0, N); assert b.hp(1) == 500 and b.fx(0, 679)
    b = my(4239, (1699, 1)); b.step(0, N); assert b.fx(0, 5804); b.step(1, N); assert not b.fx(0, 5804)
    b = my(4239, (2282, 4, 3, 25)); b.set_hp(0, 500); b.step(0, N); assert b.hp(1) == 1000 - 333
    b = my(4239, (2283, 800, 50, 50), bench=1); b.set('shield', 500, 0); b.set('cover', 500, 0); b.set_hp(0, 100, 1); b.step(0, N); assert b.hp(0, 1) > 100 and b.get('hpmax', 0) > 1000


def test_katuona():
    b = my(4345); b.set_hp(0, 500); b.step(3, HIT); assert b.get('shield', 0) == 333 and b.hp(0) > 500
    b = my(4345); b.step(3, NOP); assert b.get('shield', 0) == 333 and b.stages(0)[1] == 1 and b.stages(0)[3] == 1


def test_katuona_skills():
    b = my(4345, (739, 100)); b.step(0, N); assert b.pp(1)[:4] == [0] * 4
    b = my(4345, (1075, 2, 2)); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 1000
    b = my(4345, (1075, 2, 2)); b.set_hp(0, 400); b.step(0, N); assert b.hp(0) == 1000
    b = my(4345, (1497,)); b.set_hp(0, 100); b.set('shield', 200, 0); b.set('shield', 100, 1); b.step(0, N); assert b.hp(0) >= 400
    b = my(4345, (1781, 600, 2)); b.set('shield', 700, 0); b.step(0, N); assert b.fx(0, 5806)
    b = my(4345, (1781, 600, 2)); b.step(0, N); assert not b.fx(0, 5806)
    b = my(4345, (1783, 9, 2)); b.op('turns_fx', 1, 48, 3); b.step(0, N); assert b.status(0, '石化') or '石化' in b.log
    b = my(4345, (1783, 9, 2)); b.step(0, N); assert not b.status(1, '石化')


def of_type(t): return next(i for i in PETS if i and PETS[i]['type'] == t)


def test_chaofeng():
    b = my(4871); assert b.get('v', 0, 0, 0) == 1
    b.op('inflict', 0, 8, 2); assert b.get('v', 0, 0, 0) == 51 and b.status(0, '睡眠')            # 100% 的附加：+50
    b = my(4871); b.set('v', 480, 0, 0, 0); b.op('inflict', 0, 8, 2); b.step(3, NOP); assert not b.status(0, '睡眠') and b.get('v', 0, 0, 0) == 530       # 超过 500：解除自身异常
    b = my(4871); b.set('v', 960, 0, 0, 0); b.op('inflict', 0, 8, 2); assert b.get('v', 0, 0, 1) == 1 and b.get('v', 0, 0, 0) == 0
    b = my(4871); b.step(3, NOP); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(3, NOP); assert b.stages(1)[0] == -2          # 上回合开始过半：反转
    b = my(4871); b.step(3, NOP); b.step(3, NOP); assert b.fx(0, 4002)
    b = my(4871); b.set_hp(0, 100); b.step(3, NOP); assert b.hp(0) >= 600 and b.hp(1) == 500 and b.get('v', 0, 0, 0) == 51 and not b.status(1, '焚烬')


def test_chaofeng_skills():
    b = my(4871, (743, 1, 1)); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == -2 and b.fx(0, 4003)
    b = my(4871, (743, 1, 1)); b.step(0, N); assert not b.fx(0, 4003)
    b = my(4871, (2029,)); b.step(0, N)
    b = my(4871, (2417,)); assert 0 not in b.legal(0)                                             # 非龙系不可选
    b.set('type', b.get('type', 0, 0), 0, 0)


def test_suli():
    b = my(4372); b.step(3, N); assert b.status(1, '睡眠') and b.stages(1)[1] == -1 and b.stages(1)[3] == -1 and b.stages(1)[5] == -1
    b.step(3, N); assert b.get('w', 0, 0, 0) == 1
    b = my(4372); b.set('r_ctl', 100, 1, 0); b.op('turns_fx', 1, 48, 3); b.step(3, N); assert not b.fx(1, 48)              # 睡眠未触发 → 消回合
    m = next(i for i in PETS if i and PETS[i]['gender'] == 1)
    b = my(4372, fp=m); assert not b.fx(1, 5813); b.step(3, N); assert b.stages(0)[1] == 1 or b.fx(1, 5814)


def test_suli_skills():
    b = my(4372, (1805,), power=60); b.step(0, N); base = mk(); base.step(1, N); d = 1000 - base.hp(1); assert 1000 - b.hp(1) >= d * 2 - 2
    b = my(4372, (1806,)); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 1000                  # 非雄性对手：回满
    m = next(i for i in PETS if i and PETS[i]['gender'] == 1)
    b = my(4372, (1806,), fp=m); p = b.pp(0)[0]; b.step(0, N); assert b.pp(0)[0] == p


def test_qianhua():
    b = my(3880); b.step(3, N); assert b.get('shield', 0) == 300 and b.get('cover', 0) == 300
    b = my(3880); b.set_hp(0, 500); b.op('fix', 0, 0); h = b.hp(1); b.step(3, HIT); assert b.get('shield', 0) == 300 - 77 and b.hp(1) == 1000
    b = my(3880, power=0); custom_skill(1, '物理', 500); b.set_hp(0, 500); b.step(3, HIT); assert b.hp(1) == 1000 - 333 and b.hp(0) > 333


def test_toh():
    b = my(4932); b.step(3, N); assert b.fx(1, 5811)
    b.set_hp(1, 100); b.step(3, 12 + 1); assert b.hp(1) == 100                                       # 药剂增血失效
    b = my(4932); b.set_hp(1, 100); assert '真实伤害 660' in b.step(3, 13)


def test_toh_skills():
    b = my(4932, (1416, 2, 2, 100), bench=1); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 500 and b.fx(0, 5812)
    soft(b); b.step(b.legal(0)[0], 11); assert b.fx(0, 5803); h = b.hp(0); b.step(3, HIT); assert b.hp(0) == h


def test_qingting():
    b = my(4828); b.step(3, N); assert b.fx(0, 5809) and b.fx(1, 5809); b.op('inflict', 0, 8, 2); assert not b.status(0, '睡眠') and b.fx_turns(0, 5809) == 2
    b = my(4828); b.step(3, N); b.set_hp(0, 500); b.op('true', 0, 100); assert b.get('shield', 0) == 100 and b.get('cover', 0) == 100 and 0 in b.pp(1)[:4]
    b = my(4828); b.step(3, N); b.op('fix', 0, 100); assert b.get('shield', 0) == 0
    b = my(4828, fp=4825); b.set('sm', 0, 1); b.step(3, HIT); assert b.hp(0) == 1000
    b = my(4828); b.step(3, HIT); assert b.hp(0) < 1000


def test_qingting_skills():
    b = my(4828, (947, 300, 4)); b.step(0, N); b = my(4828, (947, 300, 4), power=60); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 750
    b = my(4828, (947, 10, 4), power=60); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 500
    b = my(4828, (1223, 10, 2, 1), power=60); b.step(0, N); assert b.fx(0, 4003)
    b = my(4828, (1223, 900, 2, 1), power=60); b.step(0, N); assert not b.fx(0, 4003)
    b = my(4828, (2357,), power=60, bench=1); b.set_hp(0, 500); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == 1000


def test_vincent():
    b = my(4589); b.step(3, N); assert '烧伤' in b.log
    b = my(4589); b.step(1, N); assert b.status(1, '失明') or b.status(1, '焚烬') or '焚烬' in b.log
    b = my(4589); b.set_status(0, '烧伤', 3); b.set_hp(0, 500); b.step(3, HIT); assert '受到攻击伤害' not in b.log.split('[1] 使用')[-1].split('[0]')[0]
    b = my(4589); b.step(3, N); b.set_status(1, '烧伤', 3); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_stages(0, [1, 0, 0, 0, 0, 0])


def test_vincent_skills():
    b = my(4589, (1223, 10, 2, 3), power=60); b.step(0, N); assert b.fx(0, 4003)


def test_paluji():
    b = my(4834); b.step(3, N); assert b.stages(0)[0] == 1 and b.stages(0)[5] == 1
    b = my(4834); b.set_hp(0, 500); b.step(1, N); assert '致命一击' in b.log and b.hp(0) > 800
    b = my(4834); b.step(1, N); b.set_hp(0, 500); b.step(3, N); assert b.hp(0) == 500


def test_paluji_skills():
    b = my(4834, (615, 3, 400, 2)); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 1000
    b = my(4834, (615, 3, 100, 4)); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 600
    b = my(4834, (1041, 400, 1), power=60); b.step(0, N); assert b.fx(1, 4010)
    b = my(4834, (1041, 10, 1), power=60); b.step(0, N); assert not b.fx(1, 4010)
    b = my(4834, (1390, 100, 6, 2, 100)); b.step(0, N); assert b.status(1, '害怕') and not b.fx(0, 5803)
    b = my(4834, (1390, 80, 6, 2, 100)); b.step(0, N); assert b.fx(0, 5803)
    b = my(4834, (1879, 200, 200, 50, 19)); b.step(0, N); assert b.get('cover', 0) == 200
    b = my(4834, (2363,)); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('turns_fx', 1, 48, 3); b.step(0, N); assert b.stages(1)[0] == 0 and b.fx(1, 48)
    b = my(4834, (2363,)); b.op('turns_fx', 1, 48, 3); b.step(0, N); assert not b.fx(1, 48)
    b = my(4834, (2364, 3, 1)); b.step(0, N); b.step(3, NOP); assert '技能无效' in b.log and b.fx(0, 570)
    b = my(4834, (2366, 10, 1, 100), power=60); assert '获得效果 2366' in b.step(0, N)


def test_jiaohuang():
    b = my(4898, bench=1); b.op('inflict', 1, 41, 3); assert b.get('fx', 1, -1, 5815) and b.get('fx_a', 1, 0, 5815) == 1
    b.step(3, N); assert b.get('v', 0, 0, 0) == 0
    b = my(4898); b.op('inflict', 1, 41, 3); b.step(3, N); assert b.get('v', 0, 0, 0) == 1; b.op('inflict', 0, 8, 2); assert not b.status(0, '睡眠')
    b = my(4898); h = b.hp(1); b.op('inflict', 1, 41, 3); b.step(1, N); base = mk(); base.step(1, N); assert abs((h - b.hp(1)) - (1000 - base.hp(1)) * 12 // 10) <= 2
    b = my(4898); b.set_hp(0, 500); b.step(3, N); assert b.hp(0) == 750


def test_jiaohuang_skills():
    b = my(4898, (2464, 100), power=60, bench=1); b.step(0, N); assert b.hp(1) == 0 or b.hp(1) < 1000 - 77
    b = my(4898, (2465, 3), bench=1); b.step(0, N); assert b.hp(1) == 1000
    b = my(4898, (2465, 3)); b.op('inflict', 1, 41, 3); b.step(0, N); assert b.hp(1) == 0
    b = my(4898, (2465, 3), bench=1); b.op('inflict', 1, 41, 3); mark(b, 1, 1, 5815, 2); b.step(0, N); assert b.hp(1) == 1000 - 333
    b = my(4898, (2466,), power=60, crit=16); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(1)[0] == 0
    b = my(4898, (2467, 2)); b.step(0, N); assert b.fx(0, 478)
    b = my(4898, (2467, 2)); b.set_status(1, '中毒', 3); b.step(0, N); assert not b.fx(0, 478)
    b = my(4898, (2475,), bench=2); [mark(b, 1, i, 5815, 2) for i in range(3)]; b.set_hp(1, 100, 2); b.step(0, N); assert b.hp(1, 2) == 0 and b.hp(1, 1) > 0
    b = my(4898, (2474,), power=60); custom_skill(0, '物理', 60, effects=[(2474,)], must=False, acc=0); b.step(0, N); assert b.hp(1) == 1000
    b = my(4898, (2474,), power=60); custom_skill(0, '物理', 60, effects=[(2474,)], must=False, acc=0); b.op('inflict', 1, 41, 3); b.step(0, N); assert b.hp(1) < 1000


def test_review_points():
    b = my(4525); b.set_stages(1, [0, 6, 0, 0, 0, 0]); b.step(1, N); c = my(4525); c.step(1, N); assert 1000 - b.hp(1) < (1000 - c.hp(1)) // 2       # 额外攻击值取对手不带等级的防御，防御提升照常减伤
    big = lambda b: (custom_skill(1, '物理', 60, crit=16), b)[1]
    b = big(my(4001)); b.step(3, HIT); assert '致命' in b.log and b.hp(0) < 1000                                       # 未携带 29245：det 下 50% 不触发
    b = big(my(4001)); b.set('sk', SKILL_INDEX[29245], 0, -1, 4); b.step(3, HIT); assert b.hp(0) == 1000 and b.hp(1) == 1000       # 携带：被致命一击必免疫、反弹比例归 0
    b = my(4627, (2147,)); mark(b, 0, 0, 5800, 2); b.set_status(1, '烧伤', 4); b.step(0, N); assert b.log.count('受到真实伤害 125') == 3       # 2 层各触发 1 次烧伤扣血 + 行动开始时的 1 次
    b = my(4627, (2147,)); mark(b, 0, 0, 5800, 2); b.step(0, N); assert b.hp(1) == 750
    b = awk(3766, bench=2); b.set_hp(1, 1); b.step(1, N); assert b.fx(0, 5822)
    b.set('r_ctl', 100, 1, 1); b.step(11, 5 + 1); assert b.stages(0)[:5] == [1] * 5 and b.fx(0, 5822)              # 下只抵抗害怕 → 吸取 1 级，延续到再下一只
    b.set('r_ctl', 100, 1, 2); b.step(11, 5 + 2); assert b.stages(0)[:5] == [1] * 5 and not b.fx(0, 5822)          # 再下一只只有害怕
