"""第二阶段复核（ops 组：fx_a1～a4、adv、b1）。"""
from seer_env import *
from seer_env import _lib as L

FAST, SLOW = [800, 300, 300, 300, 300, 300], [800, 300, 300, 300, 300, 100]


def hit(i): return custom_skill(i, '物理', 200, [])
def wait(i): return custom_skill(i, '属性', 0, [])


# 帝君之援：帝君阵亡后仍在出战背包，满体力登场的队友照样先制+1（作者回答 opus/1209595878709395459#reply311425608977，2026-08-23）
def test_tianqi_prio_from_dead_king():
    a, c = hit(0), wait(1)
    b = Battle([spec(3550, stats=SLOW, skills=[c]), spec(0, stats=SLOW, skills=[a])], [spec(0, stats=FAST, skills=[a])], det=True, seed=1)
    b.set_hp(0, 1)
    b.step(0, 0)                  # 帝君出手后被打死
    b.step(6, 11)                 # 换上满体力队友
    b.set_hp(1, 1)
    b.step(0, 0)
    assert b.hp(0) == 800         # 靠先制+1 先打死更快的对手，一点血没掉


# 艾欧丽娅 2503 无视的是所有百分比和点数减伤，非通用减伤（如暗冰的动态减伤）也在内
# 作者回答 read/cv50462359#reply309286610833（2026-08-07）、opus/1212937741234339858#reply302471317345（2026-06-13）
def test_2503_ignores_soulmark_reduction():
    def lost(adv):
        a = custom_skill(0, '物理', 150, [(2503,)])
        b = Battle([spec(0, stats=FAST, skills=[a])], [spec(3432, adv=adv, stats=SLOW, skills=[wait(1)])], det=True, seed=1)
        b.op('count_fx', 1, 4600, -1, 0, -1)     # 对手处于骑士决斗
        h = b.hp(1); b.step(0, 0); return h - b.hp(1)
    assert lost(1) == lost(0) > 0


# “下 n 次攻击无视伤害减少类效果”（2586）能无视柯尔霍德的减伤。官方修复记录 opus1277912831159697447（2026-12-04）
def test_2586_ignores_koerhuode_reduction():
    def lost(adv, hp=800, ign=True):
        a = custom_skill(0, '物理', 150, [(2586, 2, 100)] if ign else [])
        buff = custom_skill(1, '属性', 0, [(2586, 2, 100)] if ign else [])
        hit_ = custom_skill(2, '物理', 150, [])
        b = Battle([spec(0, stats=FAST, skills=[buff, hit_])], [spec(3432, adv=adv, stats=[hp, 100, 100, 100, 100, 100], skills=[wait(3)])], det=True, seed=1)
        b.step(0, 0)
        b.set_hp(1, hp); b.step(1, 0); return hp - b.hp(1)
    assert lost(1) > lost(1, ign=False) > 0      # 觉醒 2150：动态减伤被无视
    assert lost(0, hp=300) > lost(0, hp=300, ign=False) > 0    # 普通 748：高于自身体力 1/2 时的减半被无视
