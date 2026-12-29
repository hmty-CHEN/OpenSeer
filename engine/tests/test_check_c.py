"""第 5 批交叉复核：对着机制解析原文逐只再核一遍后补的断言（每条写明出处）。"""
from seer_env import *
from test_a2 import S, hit, NOP, mk, lost, N
from test_check_a import own

FEAR, PARA, BURN = ST['害怕'], ST['麻痹'], ST['烧伤']
SLEEP = S((936, 100, FEAR, 1), must=True)
def ctl(b, st='害怕'): b.op('inflict', 0, ST[st], 2); r = b.status(0, st) > 0; b.op('cure', 0); return r        # 现在能不能被控

# ───── 幻影蝶 128（cv28561752） ─────
def test_128_immunity_runs_until_third_round_start():
    b = own(128, team=(0,), fsk=[NOP]); b.step(N, N); assert not ctl(b); b.step(N, N); assert not ctl(b)      # 第 3 回合的回合开始时之前（出战、登场控）仍免疫
    b.step(N, N); assert ctl(b)
def test_128_cure_leaves_attached():
    b = own(128, fsk=[NOP]); b.set_status(0, '狂暴', 3); b.set_status(0, '山神守护', 3); b.set_status(0, '烧伤', 3); b.step(N, 0)
    assert not b.status(0, '烧伤') and b.status(0, '狂暴') and b.status(0, '山神守护')

# ───── 王之哈莫 396（opus856691554329296916） ─────
def test_396_needs_a_skill_to_activate():
    b = own(396, fsk=[NOP]); b.step(N, N); assert ctl(b)                                                     # 双方都不出手：拿不到高体免控
    b = own(396, fsk=[NOP]); b.set_hp(0, 300); b.step(N, N); assert b.hp(0) == 300                           # 也拿不到低体回血
    b.step(N, 0); assert b.hp(0) == 700
def test_396_immunity_kept_until_next_first_skill():
    b = own(396, fsk=[NOP, SLEEP]); b.step(N, 0); b.set_hp(0, 1); b.step(N, N); assert not ctl(b)             # 下场保留、双方不出手就一直免疫
    b.step(N, 1); assert b.status(0, '害怕')                                                                  # 低体：对手出手的命中前失效，挡不住技能控

# ───── 堕落泰坦 841（cv34199950）：弹控范围为回合开始～回合扣减点 ─────
def test_841_no_reflect_between_rounds():
    seen = set()
    for s in range(12):
        b = own(841, fsk=[NOP], det=False, seed=s); b.step(N, N); b.op('inflict', 0, PARA, 2); seen.add((b.status(0, '麻痹') > 0, b.status(1, '麻痹') > 0)); b.step(N, N); assert b.stages(1) == [0] * 6
    assert seen == {(True, False)}

# ───── 鬼神无双·吕布 1241（cv28556964） ─────
def test_1241_immunity_ends_at_tick():
    b = own(1241, fsk=[SLEEP, NOP]); b.step(N, 0); assert not b.status(0, '害怕'); assert ctl(b)

# ───── 堕息·迹 1745 的“痕”（opus933855692656214018） ─────
def hen_kill(*steps):                                             # 对手第 0 只带痕 → 依次执行对手动作 → 我方击败它 → 下一只上场是否被控
    b = own(1745, [hit()], fteam=(0, 0), fsk=[NOP]); b.step(N, N); assert b.fx(1, 5118)
    for x in steps: b.step(N, x)
    assert b.get('act', 1) == 0; b.set_hp(1, 1); b.step(0, N); b.step(N, 7); return any(b.status(1, s) for s in ('疲惫', '害怕'))
def test_hen_needs_action_after_reentry():
    assert hen_kill() and not hen_kill(6, 5) and hen_kill(6, 5, 0)                                            # 重新上场后没出过手就被击败，不触发

# ───── 神殇 1294（opus1005888594927157250） ─────
def test_1294_checks_status_after_applying():
    def run(prep):
        b = mk(0, [S((1294,))], fsk=[NOP]); prep(b); b.step(0, N); return b, 1000 - b.hp(1)
    up = lambda b: b.set_stages(0, [1, 0, 0, 0, 0, 0])
    b, v = run(up); assert v == 0 and b.log.count('进入') == 2
    assert run(lambda b: None)[1] == 0                                                                        # 什么都没消到：也不吸
    assert run(lambda b: b.set_status(1, '麻痹', 3))[1] == 0                                                   # 没消到，但对手本来就处于异常
    b, v = run(lambda b: (up(b), b.op('turns_fx', 1, 48, 3))); assert v == 333 and '进入' not in b.log         # 消到了，异常全被免疫
    b, v = run(lambda b: (up(b), b.op('turns_fx', 1, 4440, -1, 1))); assert v == 0 and b.log.count('进入') == 2   # 荣光之裁的持有者附上了异常，也算触发

# ───── 霜域血装 2141（cv52952828、术语表 566） ─────
def test_2141_guards_hp_changes():
    from test_check_a import PID
    A = PID[2141]
    def one(eff, hp0, hp1, team, foe=0):
        b = mk(0, [NOP], foe=foe, fsk=[S(eff)], team=team); b.set_hp(0, hp0); b.set_hp(1, hp1); b.step(N, 0); return b
    assert one((773,), 900, 100, (0,)).hp(0) == 100 and one((773,), 900, 100, (A,)).hp(0) == 900               # 换血
    assert one((1551, 0, 100), 900, 900, (0,)).hp(0) == 0 and one((1551, 0, 100), 900, 900, (A,)).hp(0) == 900   # 令对手消耗全部体力
    for team, left in (((0,), 1), ((A,), 700)):                                                                 # 大威势明王被击败后锁 1 体力
        b = mk(0, [hit()], foe=PID[560], fsk=[NOP], fteam=(0,), team=team); b.set_hp(0, 700); b.set_hp(1, 1); b.step(0, N); assert b.hp(0) == left, (team, b.hp(0))
    b = mk(0, [S((574,))], fsk=[NOP], team=(A,)); b.step(0, N); assert b.hp(0) == 0                             # 自己的自爆不受影响

# ───── 回合类效果绑哪一方：看描述的主语（百科“对战机制”页、opus494223634804941756） ─────
BOUND = {679: (679, 3), 761: (761, 3, 50), 1449: (1449, 3, 1), 1684: (1684, 3), 440: (440, 3, 3), 766: (766, 3, 100), 2116: (2116, 3, 50)}   # 主语是对手 → 绑对手
OWN = {478: (478, 3), 944: (944, 3, 100), 1311: (1311, 3, 1), 1140: (1140, 3, FEAR)}                                                          # “令对手……”、反应类 → 绑自身
def bind_case(e, me=(), foe=()):
    """我方第 1 回合用效果 e，随后双方依次行动；返回我方一侧还剩几条回合类记录。0=e 1=空 2=断回合；对手 0=空 1=断回合。"""
    b = mk(0, [S(e), NOP, S((180,))], fsk=[NOP, S((180,), cat='物理', power=1, must=True)], team=(0,), fteam=(0,), stats=(1000, 300, 200, 300, 200, 400)); b.set_stages(1, [1, 0, 0, 0, 0, 0])
    b.step(0, N)
    for x, y in zip(me, foe): b.step(x, y)
    return b.get('nfx', 0)
def test_binding_follows_subject():
    for k, e in BOUND.items():
        assert bind_case(e) == 1, k
        assert bind_case(e, [6], [N]) == 1 and bind_case(e, [N], [6]) == 0, k                                 # 我方换人保留，对手换人消失
        assert bind_case(e, [N], [1]) == 1 and bind_case(e, [2], [N]) == 0, k                                 # 对手断回合清不掉，我方断回合会清掉
    for k, e in OWN.items():
        assert bind_case(e) == 1, k
        assert bind_case(e, [6], [N]) == 0 and bind_case(e, [N], [6]) == 1, k
        assert bind_case(e, [N], [1]) == 0 and bind_case(e, [2], [N]) == 1, k
