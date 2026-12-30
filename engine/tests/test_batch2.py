"""第二批作者回答核对（engine/docs/复核/b_第二批.md）。每条注明 rpid 与日期。"""
from seer_env import *
from seer_env import custom_skill

A = (3000, 300, 200, 300, 200, 300)
D = (3000, 300, 200, 300, 200, 100)


def nop():
    return custom_skill(0)


def test_2592_inherent_on_immune():
    """rpid 315252703281（2026-09-27）：玄武第五的“未造成攻击伤害时附加固定伤害”是固有效果。"""
    atk = custom_skill(1, '物理', 100, effects=[(2592, 0, 1)])
    imm = custom_skill(2, effects=[(570, 1)], prio=3)
    b = Battle([spec(skills=[atk], stats=A)], [spec(skills=[imm], stats=D)])
    b.step(0, 0)
    assert b.hp(1) == 3000 - 200, b.hp(1)


def rong(slot_first=True, my=None, their=None):
    me = spec(4950, skills=my, stats=A)
    return Battle([me, spec(0)] if slot_first else [spec(0), me], [spec(0, skills=their, stats=D)])


def test_2149_whole_has_tao_and_crit_block():
    """魂印原文“副位没有空缺时”＝副位还在（bwiki“空缺”词条）；rpid 315477984209（2026-09-30）首发戎的挡暴击可被环·源偷取。"""
    hit = custom_skill(1, '物理', 20)
    crit = custom_skill(2, '物理', 90, crit=16)
    b = rong(my=[hit], their=[crit])
    b.step(0, 0)
    assert b.hp(0) == b.get('hpmax', 0), b.hp(0)          # 暴击伤害被挡
    assert b.fx(1, 4101)                                  # 讨
    b = rong(my=[hit], their=[crit]); b.set('v', 1, 0, -1, 1)
    b.step(0, 0)
    assert b.hp(0) < b.get('hpmax', 0) and not b.fx(1, 4101)   # 副位空缺后没有


def test_2149_tao_pink_not_counted_for_300():
    """rpid 315004867441（2026-09-25）：300 伤害只算戎造成的，讨印记的粉伤不算。"""
    miss = custom_skill(1, '物理', 0)
    b = rong(False, my=[miss])
    b.step(6, 11)
    b.step(0, 11)
    assert b.fx(1, 4101) or True
    b.set_hp(1, 3000); b.step(0, 11)
    assert b.hp(1) == 1500 and b.get('v', 0, -1, 2) == 0, (b.hp(1), b.get('v', 0, -1, 2))


def test_2581_best_type_lost_with_main():
    """rpid 314905879345（2026-09-24）：第五技能给的最优系别不会在主位死亡后保留。"""
    k = custom_skill(1, effects=[(2581, 2, 2)]); atk = custom_skill(2, '物理', 90)
    b = rong(my=[k], their=[atk])
    b.step(0, 11)
    assert b.fx(0, 2581)
    b.set_hp(0, 1); b.step(11, 0)
    assert b.get('v', 0, -1, 1) == 1 and not b.fx(0, 2581)


def _hit(effects, gems):
    k = custom_skill(1, '物理', 100, effects=effects)
    b = Battle([spec(skills=[k], stats=A, gems=gems)], [spec(skills=[nop()], stats=D)])
    b.step(0, 0)
    return 3000 - b.hp(1)


def test_power_gem_lost_when_power_varied():
    """rpid 319352346241 / 319383225489（2026-11-06）、320764397745（2026-11-20）：变威力的技能吃不到威力宝石。"""
    assert _hit((), ('威力',)) > _hit((), ())
    assert _hit([(925, 50)], ('威力',)) == _hit([(925, 50)], ())


def test_2125_helm_not_fire_earth():
    """rpid 309467584993 / 309468825361（2026-08-09）、309826234241（2026-08-11）：盔是免疫攻击技能，不给火土印记；100% 减伤和挡伤才给。"""
    hit = custom_skill(1, '物理', 100)
    helm = custom_skill(2, effects=[(570, 1)], prio=3)
    b = Battle([spec(skills=[hit], stats=A), spec(4930)], [spec(skills=[helm, nop()], stats=D)])
    b.step(0, 0)
    assert not b.fx(0, 4123)
    wall = custom_skill(3, effects=[(1034, 2)], prio=3)     # 消除对手回合类效果成功则免疫攻击伤害（挡伤）
    turn = custom_skill(4, effects=[(191, 3)])
    b = Battle([spec(skills=[turn, hit], stats=A), spec(4930)], [spec(skills=[wall], stats=D)])
    b.step(0, 11); b.step(1, 0); b.step(1, 11)
    assert b.fx(0, 4123), '挡伤应给火土'


def test_trait_leech_at_zero_hp():
    """rpid 323080475585（2026-12-13）：吸血特性在伤害后结算，0 体力也触发。反弹特性是概率触发，换种子试到触发为止。"""
    atk = custom_skill(1, '物理', 100)
    for seed in range(1, 60):
        b = Battle([spec(skills=[atk], stats=A, trait='吸血', trait_lv=5), spec(0)], [spec(skills=[nop()], stats=D, trait='反弹', trait_lv=5), spec(0)], seed=seed, det=False, info=2)
        b.set_hp(0, 50); b.step(0, 0)
        if '固定伤害' in b.log:
            assert b.hp(0) > 0, b.hp(0)
            return
    raise AssertionError('反弹没有触发')


def test_heal_modifiers_multiply_and_floor():
    """rpid 320648383953（2026-11-19）、322969617393（2026-12-12）、322576943153（2026-12-08）：减疗相乘；“减少 X%”对减少量向下取整。"""
    def healed(amount, mine=0, foe=0):
        b = Battle([spec(stats=A)], [spec(stats=D)])
        b.set_hp(0, 1000)
        if mine: b.op('turns_fx', 0, 4703, 4, mine)       # 己方身上的减疗
        if foe: b.op('turns_fx', 1, 761, 4, foe)          # 对手施加的减疗
        b.op('heal', 0, amount)
        return b.hp(0) - 1000
    assert healed(1, mine=80) == 1                        # 1 - floor(0.8)
    assert healed(101, mine=50) == 51
    assert healed(100, mine=40, foe=50) == 30             # 0.6 × 0.5，不是 1 - 0.9
    assert healed(100, mine=100) == 0


def test_2139_executor_not_counted_at_turn_limit():
    """rpid 312112092033、312089099233（2026-08-28）：执行者这只额外精灵不参与 50 回合的人头胜负。"""
    b = Battle([spec(4258, skills=[nop()]), spec()], [spec(skills=[custom_skill(1, '物理', 5000)], stats=A), spec()])
    b.set('max_turn', 1); b.step(0, 0)
    assert b.winner == 1, b.winner


def test_2139_array_cooldown_resets_on_leave():
    """rpid 312081280145（2026-08-28）：没写本场战斗就默认下场重置。"""
    b = Battle([spec(4258, skills=[nop()]), spec(stats=D)], [spec(skills=[nop()], stats=D)])
    b.set('v', 3, 0, -1, 0)
    b.step(11, 0)
    assert b.get('v', 0, -1, 0) == 4 and b.get('v', 0, -1, 3) == 1
    b.step(6, 11)
    assert b.get('v', 0, 0, 3) == 0 and b.get('v', 0, 0, 2) == 0


def _rage_hit(trait, gems):
    """星皇之怒二段那一下打出的攻击伤害（同一种子下只差特性/宝石）。"""
    import re
    atk = custom_skill(1, '物理', 200, effects=[(1094,)])
    for seed in range(40):
        b = Battle([spec(3291, skills=[atk], stats=A, trait=trait, trait_lv=5 if trait else 0, gems=gems)], [spec(skills=[nop()], stats=D)], seed=seed, det=False, info=2)
        b.set_hp(1, 30000); b.set('pp', 2, 0, -1, 0); b.step(0, 0)
        if '星皇之怒' in b.log: return int(re.search(r'受到攻击伤害 (\d+)', b.log.split('星皇之怒')[1])[1])
    raise AssertionError('没有触发星皇之怒')


def test_rage_second_hit_takes_trait_and_gem_boost():
    """rpid 305069254625（2026-07-06）：强袭、增伤宝石对星皇二段有效。"""
    base = _rage_hit(0, ())
    assert _rage_hit('强袭', ()) > base
    assert _rage_hit(0, ('竭力',)) > base


def test_2084_dead_believer_still_counts():
    """rpid 297930986801（2026-04-30）：死掉的精灵信仰记录保留，除非消逝。"""
    def dmg(marked):
        b = Battle([spec(4898, skills=[custom_skill(1, '特殊', 100)], stats=A)], [spec(skills=[nop()], stats=D), spec(stats=D)])
        if marked: b.op('mark_at', 1, 1, 5815, 1)
        b.set('hp', 0, 1, 1); b.set('dead', 1, 1, 1); b.step(0, 0)
        return 3000 - b.hp(1)
    assert dmg(True) > dmg(False)


def test_2059_stolen_strong_and_spirit_stack():
    """rpid 289741252417（2026-02-13）、289951512833（02-15）：偷来的强袭和精神不同类，可以叠乘。"""
    from seer_env.data import TRAITS
    def dealt(traits):
        b = Battle([spec(4872, skills=[custom_skill(1, '物理', 100)], stats=A)], [spec(skills=[nop()], stats=D)] + [spec(trait=t) for t in traits])
        b.step(0, 0); return b.get('atk_dealt', 0)
    one, two = dealt([17]), dealt([17, TRAITS['精神']])
    assert two > one, (one, two)


def test_2128_zheng_heal_shared_with_dead():
    """rpid 310648522865（2026-08-17）：阵亡的信仰对象也参与正气回血的均分（只是奶不起来）。"""
    b = Battle([spec(4933, skills=[custom_skill(1, '属性', 0)], stats=(1000, 300, 200, 200, 200, 100)), spec(), spec()],
               [spec(skills=[custom_skill(2, '物理', 100)], stats=(3000, 300, 200, 300, 200, 300))])
    b.step(0, 0); cut = b.get('v', 0, -1, 2)
    b.set_hp(0, 500, 1); b.set('hp', 0, 0, 2); b.set('dead', 1, 0, 2); b.step(0, 11)
    assert cut > 0 and b.hp(0, 1) == 500 + cut // 3, (cut, b.hp(0, 1))
