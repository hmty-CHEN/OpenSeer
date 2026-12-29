"""1.2.0 核心改动与跨组联动：狂信的信仰对象、无人生还、娜诺的场下保护、复活计数、龙焉免控只管当回合。"""
from seer_env import *
from seer_env import custom_skill
from test_g1 import mk, FAST, SLOW, N, HIT, NOP

POPE, NANO, POLO = 4898, 4814, 4956
FAITH, MOUSI, QI = 5815, 5816, 5817
MK_RUNE, IMM_ATK_N = 5454, 570
KX = ST['狂信']


def atk(i, power=60, *eff, **kw): return custom_skill(i, '物理', power, effects=[e if isinstance(e, tuple) else (e,) for e in eff], **kw)
def nop(i=7): return custom_skill(i, '属性', 0, [])


def test_faith_controls_only_against_its_object():                     # 狂信只在对手是信仰对象时不能行动（cv48362149）
    b = Battle([spec(POPE, stats=FAST, skills=[nop(0)]), spec(0, stats=FAST, skills=[nop(1)])], [spec(0, stats=SLOW, skills=[atk(3, 60)])])
    b.op('inflict', 1, KX, 3)
    assert b.get('fx_a', 1, 0, FAITH) == 1                              # 来源是教皇
    h = b.hp(0); b.step(0, 0); assert b.hp(0) == h                      # 面对教皇：动不了
    h = b.get('hp', 0, 1); b.step(6, 0); assert b.get('hp', 0, 1) < h, '教皇下场后对手不是信仰对象，可以行动'


def test_faith_kept_and_not_overwritten():                             # 已有信仰对象时，再次狂信不改
    b = Battle([spec(0, stats=FAST, skills=[nop(0)]), spec(POPE, stats=FAST, skills=[nop(1)])], [spec(0, stats=SLOW, skills=[nop(2)])])
    b.op('inflict', 1, KX, 2); assert b.get('fx_a', 1, 0, FAITH) == 2
    b.step(6, 0); b.op('inflict', 1, KX, 2); assert b.get('fx_a', 1, 0, FAITH) == 2


def test_other_control_still_blocks():
    b = Battle([spec(0, stats=FAST, skills=[nop(0)])], [spec(0, stats=SLOW, skills=[atk(3, 60)])])
    b.op('inflict', 1, ST['害怕'], 2); h = b.hp(0); b.step(0, 0); assert b.hp(0) == h


def test_nobody_left_counts_mousi_as_dead():                           # 无人生还：对方有谋死的存活精灵在 50 回合胜负里按阵亡算（opus1259736606837833751）
    def go(stage, marked):
        b = Battle([spec(POLO, stats=FAST, skills=[nop(0)])], [spec(0, stats=SLOW, skills=[nop(2)])] * 3, max_turn=1)
        b.set('fx_a', stage, 0, 0, QI)
        for i in range(marked): b.op('mark_at', 1, i, MOUSI, 1)
        b.step(0, 0); assert b.over; return b.winner
    assert go(4, 3) == 0 and go(4, 2) == 2 and go(4, 1) == 1 and go(3, 3) == 1


def test_nano_protects_wounded_bench():                                # 娜诺存活时己方场下体力不为满的不掉体力，满体力的和对方的不受保护（官方修复 2026-03-06）
    def go(owner, hp):
        a = [spec(0, stats=FAST, skills=[nop(0)]), spec(NANO if owner == 0 else 0), spec(0)]; f = [spec(0, stats=SLOW, skills=[nop(2)]), spec(NANO if owner == 1 else 0), spec(0)]
        b = Battle(a, f); full = b.get('hp', 1, 2); b.set('hp', full - hp, 1, 2); h = b.get('hp', 1, 2); b.op('bench_hurt', 1, 2, 100); return h - b.get('hp', 1, 2)
    assert go(1, 50) == 0 and go(1, 0) == 100 and go(0, 50) == 100 and go(None, 50) == 100


def test_1598_immunity_ends_with_round():                              # 龙焉“当回合免疫”只管当回合：下一回合开始前的登场附加不再被挡
    b = Battle([spec(4373, stats=FAST, skills=[nop(0)])], [spec(0, stats=SLOW, skills=[nop(2)])])
    b.step(0, 0); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 2


def test_1612_and_976_immunity_end_with_round():                       # 祭空墟祖、擎空·凡尔斯的“当回合免疫异常”同样只管当回合
    for pet in (4394, 3697):
        b = Battle([spec(pet, stats=FAST, skills=[nop(0)])], [spec(0, stats=SLOW, skills=[nop(2)])]); b.set_hp(1, 500)
        b.step(0, 0); b.op('cure', 0); b.op('inflict', 0, ST['害怕'], 2); assert b.status(0, '害怕') == 2, pet


def test_poison_becomes_qiong_only_with_lingshou():                    # 始祖灵兽存活于出战背包：对手的中毒按琼花仙荼结算（1/6），不再另扣 1/8
    def go(pet):
        b = Battle([spec(0, stats=FAST, skills=[nop(0)]), spec(pet)], [spec(0, stats=SLOW, skills=[nop(2)])]); b.op('inflict', 1, ST['中毒'], 2); h = b.hp(1); b.step(0, 0); return h - b.hp(1), b.get('hpmax', 1, 0)
    d, m = go(0); assert d == m // 8
    d, m = go(4750); assert d == m // 6


def test_2532_works_for_ice():                                        # 极度冰凌“冰凌·拥天”：场下每受 260 伤害汲取 260（官方技能描述）；之前只认帝皇铠甲，从不生效
    b = Battle([spec(4942, stats=FAST, skills=[custom_skill(0, '属性', 0, [(2532, 260, 260, 100)])]), spec(0), spec(0)], [spec(0, stats=SLOW, skills=[nop(2)])])
    h = b.hp(1); b.step(0, 0); assert b.hp(1) == h                       # 还没受过伤
    b.op('bench_hurt', 0, 1, 300); b.op('bench_hurt', 0, 2, 230); assert b.get('v', 0, 0, 6) == 530
    b.step(0, 0); assert h - b.hp(1) == 520 and b.get('hp', 0, 1) == b.get('hpmax', 0, 1)


def test_ignore_down_covers_special_cuts():                           # 帝戎强化（2586）无视通用和“额外减少”的百分比减伤，不无视点数减伤；进攻方自己的削弱照算
    def go(ign, foe_fx, side=1):
        b = Battle([spec(0, stats=FAST, skills=[custom_skill(0, '属性', 0, [(2586, 2, 100)] if ign else []), atk(1, 90)])], [spec(0, stats=SLOW, skills=[nop(2)])])
        b.step(0, 0)
        if foe_fx: b.op('turns_fx', side, *foe_fx)
        h = b.hp(1); b.step(1, 0); return h - b.hp(1)
    full = go(0, None); half = go(0, (127, 3)); flat = go(0, (1153, 1, 50))
    assert half <= full // 2 + 1 and flat == full - 50
    assert go(1, (127, 3)) == full and go(1, (1153, 1, 50)) == flat


def test_2551_bonus_after_paralysis():                               # 术语表“神圣之霆”：触发成功则本场战斗自身获得神圣之霆时数量+1，第五技能击杀给的也算
    def go(bonus):
        b = Battle([spec(4004, adv=1, stats=FAST, skills=[custom_skill(0, '物理', 100, [(2551,)])])], [spec(0, stats=SLOW, skills=[nop(2)]), spec(0)])
        b.set('v', bonus, 0, -1, 1); b.set('v', 0, 0, -1, 0); b.set_hp(1, 1); b.step(0, 0); return b.get('v', 0, -1, 0)
    assert go(1) == go(0) + 1


def test_xuanwu_turns_voluntary_switch_into_expel():                 # 玄武存活于任一方出战背包：主动下场视为驱逐下场，“主动下场/主动切换”类效果都不触发（cv53161127）
    for own in (0, 1):
        for xw in (0, 1):                                            # 2040：对手主动切换精灵出战时 100% 臣服
            b = Battle([spec(0, stats=FAST, skills=[custom_skill(0, '属性', 0, [(2040, 3, 100, ST['臣服'])])]), spec(0), spec(4995 if own and xw else 0)],
                       [spec(0, stats=SLOW, skills=[nop(2)]), spec(0), spec(4995 if xw and not own else 0)])
            b.step(0, 0); b.step(0, 6)
            assert ('臣服' in b.statuses(1)) == (not xw), (own, xw, b.statuses(1))


def test_oracle_guard_survives_death():                              # 启灵元神·神谕：元神阵亡不影响场下保护，消逝才失效（cv25787453 作者回复）
    b = Battle([spec(0, stats=FAST, skills=[nop(0)]), spec(3986), spec(0)], [spec(0, stats=SLOW, skills=[nop(2)])])
    b.set('hp', 100, 0, 2)
    b.set('dead', 1, 0, 1); b.op('bench_hurt', 0, 2, 50); assert b.get('hp', 0, 2) == 100
    b.set('gone', 1, 0, 1); b.op('bench_hurt', 0, 2, 50); assert b.get('hp', 0, 2) == 50


# ── “技能无效时”包含被闪避（术语表“闪避”：被闪避的攻击计为无效），与 test_r5 同类 ──
def _dodged(*eff, hp=800):
    b = Battle([spec(0, stats=SLOW, skills=[atk(0, 60, *eff, must=False)]), spec(0, stats=SLOW)], [spec(0, stats=FAST, skills=[custom_skill(1, '属性', 0, effects=[(426, 3, 100)], prio=6)]), spec(0, stats=FAST)], det=True, seed=1)
    b.set_hp(0, hp); b.step(0, 0)
    return b


def test_dodge_counts_as_invalid():
    b = _dodged((2280,)); assert b.hp(1) == 1000 and 6 not in b.legal(1)    # 对手下回合不能主动切换
    b = _dodged((1861,)); assert not b.fx(1, 426) and b.status(1, '沉默')   # 消回合并沉默 3 回合
    b = _dodged((2175,)); assert len(b.statuses(1)) == 2                    # 随机 2 种非限制类异常
    b = _dodged((2394,)); assert b.fx(0, MK_RUNE)
    b = _dodged((2203,)); assert b.fx(0, IMM_ATK_N)


def test_628_reads_its_own_percentage():                                    # {0} 是回复比例；只给一个参数的技能（37390）此前读到参数外
    b = Battle([spec(0, stats=FAST, skills=[atk(0, 60, (628, 100))])], [spec(0, stats=SLOW, skills=[nop(1)])], det=True, seed=1)
    b.set_hp(0, 100); b.set_stages(1, [0, 0, 0, 0, -1, 0]); h = b.hp(1); b.step(0, 0)
    assert b.hp(0) - 100 == h - b.hp(1) > 0


def test_670_uses_the_named_stat():                                         # {1} 指定用攻击还是特攻
    for k, v in ((0, 200), (2, 400)):
        b = Battle([spec(0, stats=(1000, 200, 100, 400, 100, 300), skills=[custom_skill(2, '属性', 0, effects=[(670, 3, 0, k, 50)])])], [spec(0, stats=SLOW, skills=[nop(1)])], det=True, seed=1)
        h = b.hp(1); b.step(0, 0); lost = h - b.hp(1)
        assert lost > 0 and lost % (v // 2) == 0 and lost < v, (k, lost)


def test_attr_sealed_covers_every_source():                                 # 2626“对手的属性技能处于无效状态时”、940、2393 共用同一张清单
    def typ(eff):                                                           # 第一回合后手挂封属，第二回合抢先手用 2626
        b = Battle([spec(0, stats=SLOW, skills=[custom_skill(3, '属性', 0, [eff]), atk(4, 60, (2626,), prio=6)])], [spec(0, stats=FAST, skills=[nop(1)])], det=True, seed=1)
        t = b.get('type', 1); b.step(0, 0); b.step(1, 0); return b.get('type', 1) != t
    assert typ((478, 3)) and typ((884,)) and typ((2364, 3, 1))
    assert not typ((690, 3)), '690 只在能力提升消失后才封'
    assert not typ((57, 3, 2))


def test_1413_prio_uses_the_right_argument():                               # {1} 是回合数、{2} 是先制（1413 [50,1,3]：下 1 回合先制 +3）
    b = Battle([spec(0, stats=SLOW, skills=[atk(0, 60, (1413, 0, 1, 3)), atk(2, 60)])], [spec(0, stats=FAST, skills=[nop(1), custom_skill(3, '属性', 0, [], prio=2)])], det=True, seed=1)
    b.step(0, 0); b.step(1, 1)
    assert b.get('first') == 0                                              # +3 压过对手的 +2


def test_damage_immunity_is_not_attack_immunity():                          # 术语表“攻击免疫效果”只指“免疫 n 次/n 回合对手的攻击”；“免疫攻击伤害”是挡伤，不被“无视攻击免疫”（699）穿透
    b = Battle([spec(4500, stats=SLOW, skills=[nop(0)])], [spec(0, stats=FAST, skills=[atk(1, 80, (699,))])], det=True, seed=1)
    h = b.hp(0); b.step(0, 0); assert b.hp(0) == h                          # 武心婵红色龙鳞
    b = Battle([spec(0, stats=FAST, skills=[custom_skill(2, '属性', 0, [(570, 1)])])], [spec(0, stats=SLOW, skills=[atk(1, 80, (699,))])], det=True, seed=1)
    h = b.hp(0); b.step(0, 0); assert b.hp(0) < h                           # 免疫下 1 次攻击：照旧被穿透


def test_round_length_when_used_late():                                     # 官方名词解释：后出手附加、当回合用不上时回合数 +1。439 看对手出手（用不上，+1）；740 看自己出手（当回合就结算，不加）
    def left(eff):
        b = Battle([spec(0, stats=SLOW, skills=[custom_skill(3, '属性', 0, [eff])])], [spec(0, stats=FAST, skills=[nop(1)])], det=True, seed=1)
        b.step(0, 0); return b.fx_turns(0, eff[0])
    assert left((439, 4, 300)) == left((740, 4)) + 1
