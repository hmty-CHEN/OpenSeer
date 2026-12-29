"""第5批 A 的场景测试。技能效果用自定义技能单独挂（参数取官方值），魂印用真实精灵 id。对手默认是占位精灵。"""
from seer_env import *
from seer_env import custom_skill
from seer_env.data import pet_table

N = 11
ME = (1000, 300, 200, 300, 200, 200)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
FAST = (1000, 300, 200, 300, 200, 400)
PARA, POISON, BURN, PARASITE, FROST, FEAR, TIRED, SLEEP, STONE, CONFUSE, WEAK, FREEZE, BLEED, PALSY, BLIND, ASH, CURSE, INFECT, BIND, SILENCE, SUBMIT, SHENYOU = 0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 15, 16, 19, 20, 22, 23, 27, 28, 30, 31, 41
ATK, DEF, SPA, SPD, SPEED, ACC = range(6)


def S(k, effects=(), cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def ids(*lists):
    seen, out = {}, []
    for lst in lists:
        row = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    assert len(seen) < 8
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            row.append(x)
        out.append(row)
    return out


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, det=True, seed=1, tsk=(), host=0):
    sk, fsk, tsk = ids(sk, fsk, tsk)
    a = [spec(me, skills=sk or None, stats=stats)] + [spec(p, stats=ME, skills=tsk or None) if isinstance(p, int) else p for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, stats=FOE, skills=fsk or None) if isinstance(p, int) else p for p in fteam]
    return Battle(a, b, det=det, seed=seed, host=host)


def E(*effects, **kw):
    return S(0, effects, **kw)


def hit(power=100, *effects, **kw):
    return S(6, effects, cat='物理', power=power, **kw)


def spe(power=100, *effects, **kw):
    return S(6, effects, cat='特殊', power=power, **kw)


NOP = E()
BUFF = E((585, 2, 2, 2, 2, 2, 0))                # 自身强化（给对手挂提升状态用）
TURNS = E((191, 5))                              # 给自己挂一个回合类效果
SEAL_ATTR, SEAL_ATK_T, NODMG = 478, 4306, 5007


def dmg(b, side):
    return b.get('atk_taken', side)


def base(power, a=300, d=200):
    return int(42 * power * a / d / 50 + 2)


def has(b, side, eid):
    return b.fx(side, eid)


# ═════ 蒂朵 4377 ═════
def test_tiduo_field_by_parity_and_leave():
    b = mk(4377, [NOP], team=(0,)); b.set_hp(0, 100); b.step(N, N)
    assert b.get('fx_a', 0, 0, 5000) == 1 and b.hp(0) == 400                 # 奇数回合：泳馆，战斗阶段结束 +300
    b.step(6, N); assert not has(b, 0, 5000)                                 # 下场消除
    b = mk(0, [NOP], team=(4377,)); b.step(N, N); b.step(6, N); assert b.get('fx_a', 0, 0, 5000) == 2   # 第 2 回合切换上场：偶数回合 → 星璨舞台
def test_1813_and_fields():
    b = mk(0, [E((1813, 130, 130, 130, 5, 130, 5)), NOP], fsk=[NOP]); b.set_hp(0, 500); b.step(0, N)
    assert b.get('shield', 0) == 260 and b.get('cover', 0) == 130 and b.hp(1) == 870 and b.hp(0) == 630
    assert has(b, 0, 5001) and not has(b, 0, 5000)
    b.step(N, N); assert b.get('fx_a', 0, 0, 5000) == 2                       # 下回合开始时换成星璨舞台
    b.set('shield', 0, 0); b.set('cover', 0, 0); b.step(0, N)
    assert b.get('shield', 0) == 130 and b.get('cover', 0) == 260
    b.step(N, N); assert b.get('fx_a', 0, 0, 5000) == 1
    b = mk(0, [E((1813, 130, 130, 130, 5, 130, 5)), hit(100, (1813, 130, 130, 130, 5, 130, 5))]); b.step(0, N); b.step(N, N); b.set_hp(0, 100); b.step(1, N)
    d = base(100) * 230 // 100; assert dmg(b, 1) == d and b.hp(0) == 100 + d * 130 // 100      # 舞台：伤害 +130%，并恢复造成伤害的 130%
def test_field_pool_must_hit():
    b = mk(4377, [hit(100, must=False)]); b.set_stages(0, [0, 0, 0, 0, 0, -6]); b.step(0, N); assert dmg(b, 1) > 0
def test_field_stage_pp():
    b = mk(0, [E((1813, 130, 130, 130, 5, 130, 5)), NOP]); b.step(0, N); b.set('pp', 1, 0, -1, 1); b.step(N, N); assert b.pp(0)[1] == 2
def test_521_and_4():
    b = mk(0, [E((521,), (4, 1, 100, 1), (4, 3, 100, 1))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N)
    assert b.stages(0)[:4] == [2, 1, 0, 1]
    b = mk(0, [E((4, 1, 30, 1))]); b.step(0, N); assert b.stages(0)[1] == 0


# ═════ 克劳里菲 4633 ═════
def test_klo_round_start():
    b = mk(4633, [hit(90), NOP], fsk=[hit(900)], fstats=FAST)
    b.set_hp(0, 500); b.step(1, 0)
    assert b.stages(1)[SPEED] == -3 and dmg(b, 0) == 90          # 锁伤 = 携带攻击技能威力和
    assert b.hp(1) == 910                                        # 使用技能后吸取 90
def test_klo_round_start_not_when_bad_state():
    b = mk(4633, [hit(90), NOP], fsk=[hit(300)]); b.set_status(1, '中毒', 3); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(1, 0)
    assert b.stages(1)[SPEED] == 0 and b.hp(1) == 1000 - 125                  # 无减速；我方未攻击、无吸取，只有中毒扣血

def test_klo_on_foe_skill():
    b = mk(4633, [NOP], fsk=[NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(N, 0); assert b.status(1, '寄生') > 0
    b = mk(4633, [NOP], fsk=[NOP]); b.set_status(0, '中毒', 3); b.step(N, 0); assert b.status(1, '流血') > 0
    b = mk(4633, [NOP], fsk=[NOP]); b.set('r_all', 100, 1); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(N, 0); assert b.hp(0) == 300
    b = mk(4633, [NOP], fsk=[NOP]); b.set('r_all', 100, 1); b.set_status(0, '麻痹', 3); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_hp(0, 100); b.step(N, 0)
    assert b.hp(0) == 500 and b.status(0, '麻痹') == 0            # 翻倍：恢复 400、回合数-2（3→1，回合结束后解除）
def test_klo_skills():
    b = mk(0, [E((2165, 300))]); b.set_status(0, '异常免疫', 0); b.set_status(1, '中毒', 3); b.set_status(1, '烧伤', 3); b.step(0, N)
    assert b.status(1, '中毒') == 0 and b.status(0, '中毒') > 0 and b.status(0, '烧伤') > 0 and 1000 - b.hp(1) == 250 + 600      # 两种持续扣血 + 每项吸取 300
    b = mk(0, [hit(100, (513,))]); b.set_status(0, '中毒', 3); b.step(0, N); assert dmg(b, 1) == base(100) * 2 and b.status(0, '中毒') == 0      # 2026-12-28 第三批：早期“威力翻倍”是伤害翻倍
    b = mk(0, [hit(100, (513,))]); b.step(0, N); assert dmg(b, 1) == base(100)
    b = mk(0, [E((1364,))], fsk=[NOP]); b.step(0, N); assert sum(b.status(1, n) > 0 for n in ('烧伤', '冻伤', '中毒', '焚烬', '冰封', '感染')) == 2
    b = mk(0, [E((1364,))], fsk=[NOP]); b.set('r_all', 100, 1); b.step(0, N); assert has(b, 0, SEAL_ATTR)
    b = mk(0, [E((1895, 300, 100, 23))]); b.step(0, N); assert b.hp(1) == 700 and b.status(1, '诅咒') == 0
    b = mk(0, [E((1895, 300, 100, 23))]); b.set('r_fix', 100, 1); b.step(0, N); assert b.status(1, '诅咒') > 0
    b = mk(0, [hit(100, (1198, 100))]); b.step(0, N); assert dmg(b, 1) == base(100) * 2
    b = mk(0, [hit(100, (1198, 100))]); b.set_stages(1, [0, -1, 0, 0, 0, 0]); b.step(0, N); assert dmg(b, 1) == base(100, 300, 200 * 2 // 3)
    b = mk(0, [E((1877, 300, 300))], fsk=[TURNS]); b.set_hp(0, 100); b.step(N, 0); b.step(0, N); assert b.hp(0) == 700 and b.hp(1) == 700
    b = mk(0, [E((1877, 300, 300))]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 400 and b.hp(1) == 1000
    b = mk(0, [E((812, 4))]); b.set_stages(0, [0, 0, 0, 0, 2, 0]); b.step(0, N); assert b.hp(1) == 500
    b = mk(0, [E((812, 4))]); b.set_stages(0, [0, 0, 0, 0, -2, 0]); b.step(0, N); assert b.hp(1) == 1000
    b = mk(0, [E((2116, 2, 100))], fsk=[E((43, 1))]); b.set_hp(1, 100); b.step(0, 0); assert b.hp(1) == 100
    b = mk(0, [E((2116, 2, 100))], fsk=[E((43, 1))], fstats=FAST); b.set_hp(1, 100); b.step(0, 0); b.set_hp(1, 100); b.step(N, 0); assert b.hp(1) == 1000


# ═════ 混沌魔尊 3683 ═════
CTRL = ['麻痹', '害怕', '疲惫', '睡眠', '石化', '冰封', '焚烬', '诅咒', '感染']
def abn(b, side):
    return bin(sum(1 << i for i in range(40) if b.get('status', side, -1, i) > 0))
def test_mozun_appear():
    b = mk(3683, [NOP], fsk=[NOP]); b.step(N, N); assert any(b.status(1, n) > 0 for n in CTRL)
    b = mk(0, [NOP], team=(3683,)); b.set('v', 1, 0, 1, 0); b.step(6, N); assert abn(b, 1) != '0b0'
def test_mozun_damage_thresholds():
    b = mk(3683, [hit(100)], stats=(1000, 300, 200, 300, 200, 50)); b.step(N, N)
    for n in CTRL: b.set_status(1, n, 0)
    b.set('status', 0, 1, -1, 21); b.step(0, N); assert dmg(b, 1) == base(100) and dmg(b, 1) < 280 and b.get('w', 0, -1, 0) == 3
    b.step(0, N); assert '致命一击' in b.log
    b = mk(3683, [hit(300)], fsk=[NOP]); b.set('r_all', 100, 1); b.step(0, N); assert dmg(b, 1) > 280 and '抵抗' in b.log and b.get('w', 0, -1, 0) == 0
def test_mozun_skills():
    b = mk(0, [E((1032, 1))], fsk=[TURNS, hit()]); b.step(N, 0); b.step(0, N); b.step(N, 1); assert b.hp(0) == 1000 and '无效' in b.log
    b = mk(0, [E((1032, 1))], fsk=[NOP, hit()]); b.step(0, N); b.step(N, 1); assert b.hp(0) < 1000
    b = mk(0, [E((1367, 2, 2))]); b.step(0, N); assert len(b.statuses(1)) == 2 and not has(b, 0, SEAL_ATTR)
    b = mk(0, [E((1367, 2, 2))]); b.set('r_all', 100, 1); b.step(0, N); assert has(b, 0, SEAL_ATTR)
    b = mk(0, [E((938, 1))]); b.step(0, N); assert b.stages(1) == [-2] * 6
    b = mk(0, [E((938, 1))], fstats=FAST, fsk=[NOP]); b.step(0, 0); assert b.stages(1) == [-1] * 6
    b = mk(0, [hit(100, (731, 1), crit=16), hit(10), hit(20)]); b.step(0, N); b.step(1, N); assert '致命一击' in b.log
    b = mk(0, [hit(100, (731, 1), crit=16)]); b.step(0, N); b.step(0, N)
    b = mk(0, [E((1038, 300))]); b.set_stages(0, [-2, -1, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[:2] == [4, 2] and b.get('shield', 0) == 300
    b = mk(0, [E((1038, 300))]); b.step(0, N); assert b.get('shield', 0) == 0


# ═════ 莱布缇 4902 ═════
def test_laibu_turn_end():
    b = mk(4902, [NOP, hit()], stats=(1000, 300, 200, 300, 200, 200)); b.step(N, N)
    p = b.pp(0); assert p[:2] == [pp for pp in p[:2]]
    # 满血：m=0 n=10，det 取 10；自定义技能只有 2 个，总和=20 → 护罩 200，且总和<=30 → 护盾
    lost = sum(b.get('ppmax', 0, -1, i) - p[i] for i in range(2))
    assert p[:2] == [min(10, b.get('ppmax', 0, -1, i)) for i in range(2)] and b.get('cover', 0) == sum(p) * 10 * (sum(p) >= 20)
    assert b.get('shield', 0) == lost * 10 and has(b, 0, 48) and has(b, 0, 5031)
def test_laibu_pink_and_immune():
    b = mk(4902, [E((1772, 15)), NOP]); b.step(N, N); b.set_stages(1, [-2, 0, 0, 0, 0, 0]); b.step(0, N); assert 1000 - b.hp(1) == 30 + 30 // 4
def test_laibu_low_sum():
    b = mk(4902, [NOP]); b.step(N, N); assert not has(b, 0, 5031) and has(b, 0, 48)      # 总和 10：只给护盾
def test_laibu_hit():
    b = mk(4902, [hit()], fsk=[NOP]); b.set('pp', b.get('ppmax', 0) - 5, 0, -1, 0); b.step(0, N); assert b.status(1, '神游') > 0
    b = mk(4902, [hit()], fsk=[NOP]); b.set('pp', b.get('ppmax', 0) - 2, 0, -1, 0); n = b.pp(1)[0]; b.step(0, 0); assert b.pp(1)[0] == n - 1 - 2 and b.status(1, '神游') == 0
def test_laibu_skills():
    b = mk(0, [E((2134,))], fsk=[BUFF]); b.set_hp(0, 100); b.step(N, 0); b.set('pp', 1, 0, -1, 0); b.step(0, N)
    assert b.stages(1)[0] == -2 and b.hp(0) == 1000 and b.pp(0)[0] == b.get('ppmax', 0) - 1
    b = mk(0, [E((2035, 1, 3, 1)), hit()]); b.step(0, N); n = b.pp(0)[1]; b.step(1, N); assert b.pp(0)[1] == 0 and b.stages(1) == [-(n // 3)] * 6
    b = mk(0, [E((1168, 1))]); b.step(0, N); assert b.stages(0) == [1] * 6
    b = mk(0, [E((1168, 1))]); b.set_status(1, '中毒', 3); b.step(0, N); assert b.stages(0) == [2] * 6
    b = mk(0, [E((1668, 10))], fsk=[NOP, hit()]); b.set('pp', 1, 1, -1, 0); l = b.get('ppmax', 1, -1, 0) - 1; b.step(0, N); assert 1000 - b.hp(1) == l * 10   # 计对手已损失 PP（对照 2261、1737 的措辞，见 test_check_c1）
    b = mk(0, [E((1668, 10))], fsk=[NOP, hit()]); b.op('turns_fx', 1, 4126, 9); b.set('pp', 1, 1, -1, 0); l = b.get('ppmax', 1, -1, 0) - 1; b.step(0, N); assert b.get('true_taken', 1) == l * 10
    b = mk(0, [E((1822, 20, 40, 1)), NOP], fsk=[hit()]); b.set('pp', 5, 0, -1, 0); b.set('pp', 5, 0, -1, 1); b.step(0, N); assert 1000 - b.hp(1) == 200 and sum(b.pp(0)) == 0 and not has(b, 1, 4010)
    b = mk(0, [E((1822, 20, 40, 1)), NOP, NOP], fsk=[hit()]); b.set('ppmax', 40, 0, -1, 1); b.set('pp', 40, 0, -1, 1); b.step(0, N)
    assert 1000 - b.hp(1) == 400 and has(b, 1, 4010)


# ═════ 天堂极龙兽 4921 ═════
def test_tianlong_start():
    b = mk(4921, [NOP]); assert b.get('hpmax', 0) == 800 and b.get('st', 0, -1, 0) == 500 and b.get('v', 0, -1, 0) == 800
    b.step(N, N); assert b.get('hpmax', 1) == 1000                             # 对手上限高于记录值
    b = mk(4921, [NOP], fstats=(500, 300, 200, 300, 200, 100)); b.step(N, N)
    assert b.get('hpmax', 1) == 600 and b.hp(1) == 600 and b.get('st', 1, -1, 0) == 200
def test_tianlong_status_slots():
    b = mk(4921, [NOP]); b.set('pp', 0, 0, -1, 0); b.op('inflict', 0, FEAR, 2); assert b.pp(0)[0] == b.get('ppmax', 0)
    b = mk(4921, [NOP]); b.op('inflict', 0, ASH, 2); assert has(b, 0, SEAL_ATTR)
    b = mk(4921, [NOP]); b.op('inflict', 0, BLIND, 2); assert has(b, 0, SEAL_ATK_T)
    b = mk(4921, [NOP]); b.set('pp', 0, 0, -1, 0); b.op('inflict', 0, PARA, 2); assert b.pp(0)[0] == 0 and not has(b, 0, SEAL_ATTR) and not has(b, 0, SEAL_ATK_T)
def test_tianlong_heal_overflow():
    b = mk(4921, [NOP]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 300 and b.get('hpmax', 0) == 800 and has(b, 0, 5014)
    b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 350                       # 第 2 次效果 +1/4
    b = mk(4921, [NOP]); b.set_hp(0, 700); b.step(N, N); assert b.get('hpmax', 0) == 900 and b.hp(0) == 900 and not has(b, 0, 5014)
def test_tianlong_skills():
    b = mk(0, [E((2226, 1))], fsk=[hit()]); b.set_status(1, '中毒', 3); b.step(0, 0); b.step(N, 0); assert b.status(1, '中毒') == 0
    b = mk(0, [E((2226, 1))], fsk=[hit()]); b.set_status(1, '中毒', 3); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1000 and '无效' in b.log
    b = mk(0, [E((2226, 1))], fsk=[hit()]); b.step(0, N); b.step(N, 0); assert b.hp(0) < 1000
    b = mk(0, [E((2144, 2)), NOP], team=(0,), fteam=(0,)); b.step(0, N); assert 6 not in b.legal(0) and 6 not in b.legal(1); b.step(1, N); assert 6 not in b.legal(1); b.step(1, N); assert 6 in b.legal(1) and 6 in b.legal(0)
    b = mk(0, [E((707, 4, 3, 2)), NOP]); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 933; b.set_hp(0, 100); b.step(1, N); assert b.hp(0) == 766
    b = mk(0, [hit(100, (2524,))], fsk=[BUFF]); b.step(N, 0); b.step(0, N); assert dmg(b, 1) == base(100, 300 + 300, 200 * 2)   # 对手只计面板值（作者 2026-08-05，opus1224044694214803480#reply308999824881），原断言计了强化
    b = mk(0, [hit(100, (2524,))]); b.step(0, N); assert dmg(b, 1) == base(100)
    b = mk(0, [E((664,))], fsk=[hit()]); b.step(0, 0); assert b.hp(0) == 1000
    b = mk(0, [E((664,))], fsk=[hit()], fstats=FAST); b.step(0, 0); assert b.hp(0) < 1000


# ═════ 黄月英 4971 ═════
ICE = 6
def test_yueying_appear_clears():
    b = mk(0, [NOP], fsk=[BUFF], team=(4971,)); b.set_status(1, '中毒', 3); b.step(N, 0); b.set('shield', 100, 1); b.step(6, N)
    assert b.stages(1)[0] == 0 and b.status(1, '中毒') == 0 and b.get('w', 0, -1, 1) == 3 and '获得效果 478（回合 1' in b.log
    b = mk(4971, [NOP]); b.step(N, N); assert b.get('w', 0, -1, 1) == 0 and not has(b, 0, SEAL_ATTR)
def test_yueying_appear_after_immune():                                          # “盔”（免疫攻击）不算被免疫（作者回答 2026-11-27）
    b = mk(0, [hit()], team=(4971,), fsk=[E((570, 1))]); b.step(N, 0); b.step(0, N); b.step(6, N); assert not has(b, 0, SEAL_ATK_T)
def test_yueying_down_and_heal():
    b = mk(4971, [NOP], fsk=[hit(100)]); b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(N, 0); d = base(100, 300, 200 * 2 // 3); assert dmg(b, 0) == d - d * 50 // 100
    b = mk(4971, [NOP], fsk=[hit(100)]); b.set_hp(0, 500); b.step(N, N); assert b.hp(0) == 500
    b = mk(4971, [NOP], fsk=[BUFF]); b.set_hp(0, 500); b.step(N, 0); assert b.hp(0) == 833
def test_yueying_tianji():
    b = mk(4971, [NOP], fsk=[hit(100, type=3)]); assert b.get('fx_a', 0, 0, 5006) == 1        # 对手 1 种攻击系别
    b.step(N, 0); assert b.hp(0) == 1000 and b.get('fx_a', 0, 0, 5006) == 0                 # 非同系：无法造成攻击伤害
    b = mk(4971, [NOP], fsk=[hit(100, type=3), hit(100, type=2)]); b.step(N, 0)
    assert b.get('fx_a', 0, 0, 5006) == 0 and b.hp(0) == 1000 and b.status(1, '害怕') > 0       # 非同系+非本系各耗 1 点
    b = mk(4971, [NOP], team=(0,), fsk=[hit(100, type=3)]); b.step(6, N); b.step(N, 0); assert b.hp(0) == 1000     # 队友可用
def test_yueying_dongtian():
    b = mk(4971, [NOP], fsk=[hit(100)]); b.step(N, N); b.set('w', 1, 0, -1, 1); b.step(N, 0)
    assert b.hp(0) == 1000 and b.get('w', 0, -1, 1) == 0
    b = mk(4971, [hit(1)], fsk=[hit(100, type=3), hit(100, type=2)]); b.set('w', 2, 0, -1, 2); b.step(0, N); assert b.status(1, '害怕') > 0 and b.get('fx_a', 0, 0, 5006) == 0      # 变天机：我方 PP 最高的攻击耗天机
def test_yueying_xun():
    b = mk(4971, [NOP], team=(0,), fsk=[NOP]); b.op('inflict', 0, BURN, 2); assert b.get('v', 0, -1, 4) == BURN + 1   # 战斗阶段开始前
    b.step(N, N); b.set_status(0, '烧伤', 0); b.op('inflict', 0, FEAR, 2); assert b.get('v', 0, -1, 4) == BURN + 1      # 之后不再记录
    b.set_status(0, '害怕', 0); b.step(6, N); b.step(5, N); assert has(b, 0, 5005) and has(b, 1, 5005)
    b.op('inflict', 0, BURN, 2); assert b.status(0, '烧伤') == 0
    b.op('inflict', 1, BURN, 2); assert b.status(1, '烧伤') == 0
def test_yueying_skills():
    b = mk(0, [E((2625, 2))], fsk=[BUFF, hit()]); b.step(N, 0); b.step(0, N); assert b.stages(1)[0] == -2 and not has(b, 1, 4010)
    b = mk(0, [E((2625, 2))], fsk=[E((585, 2, 0, 0, 0, 0, 0), (47, 5)), hit()]); b.step(N, 0); b.step(0, N); assert b.stages(1)[0] == 0 and has(b, 1, 4010)
    b = mk(0, [E((1438, 2))]); b.step(0, N); assert not has(b, 0, SEAL_ATTR); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert has(b, 0, SEAL_ATTR)
    b = mk(4971, [E((2624,))]); b.set('w', 2, 0, -1, 1); b.step(0, N); assert b.get('w', 0, -1, 1) == 0 and b.get('w', 0, -1, 2) == 2
    b = mk(0, [E((1111, 100, 6, 3, 100)), hit()]); b.step(0, N); assert b.status(1, '害怕') > 0 and not has(b, 0, 5008)
    b = mk(0, [E((1111, 100, 6, 3, 100)), hit()]); b.set('r_all', 100, 1); b.step(0, N); b.step(1, N); assert dmg(b, 1) == base(100) * 2
    b = mk(0, [E((926, 2, 1)), NOP]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and has(b, 0, 4003)
    b = mk(0, [E((478, 2)), hit(100, (2626,))]); b.step(1, N); t = b.get('type', 1); b.step(0, N); b.step(1, N); assert b.get('type', 1) != t
    b = mk(0, [hit(100, (2630, 100, 30, 100))]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + base(100) and b.hp(1) == 1000 - base(100)
    b = mk(0, [hit(100, (2630, 100, 30, 100))]); b.set_hp(1, 300); b.step(0, N); assert b.hp(1) == max(0, 300 - 2 * base(100))
    b = mk(0, [E((2627, 5, 50))]); b.set_stages(1, [2, 1, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 850
    b = mk(0, [E((2628, 5, 50))], fsk=[hit(100)]); b.set_stages(1, [4, 0, 0, 0, 0, 0]); b.step(0, 0); assert dmg(b, 0) == base(100, 900, 200) - base(100, 900, 200) * 20 // 100
    b = mk(4971, [hit(500, (2629, 1))], fstats=(10, 1, 1, 1, 1, 1), fteam=(0,)); b.step(0, N); assert b.get('w', 0, -1, 1) == 1


# ═════ 嬴政 4468 ═════
def seals(b):
    return b.get('v', 0, -1, 1)
def test_yingzheng_appear():
    b = mk(4468, [NOP], fsk=[NOP]); b.step(N, N); assert b.status(1, '臣服') > 0 and seals(b) == 3   # 登场 +2，对手未用技能 +1
    b = mk(0, [NOP], team=(4468,), fteam=(0,)); b.step(N, 6); b.step(6, N); assert seals(b) == 5      # 上回合对手主动切换额外 +2
    b = mk(4468, [NOP]); b.op('inflict', 0, SUBMIT, 2); assert b.status(0, '臣服') == 0
def test_yingzheng_battle_end():
    b = mk(4468, [NOP], fsk=[NOP]); b.step(N, 0); assert seals(b) == 1
def test_yingzheng_tiers():
    b = mk(4468, [hit(100)], fsk=[NOP]); b.step(N, N); n = seals(b); assert n >= 2; b.step(0, N)
    assert dmg(b, 1) == base(100) * (100 + 11 * n) // 100 and 1000 - b.hp(1) == dmg(b, 1) + 37 * n
    b = mk(4468, [hit(100)], fsk=[NOP, hit(100)], fstats=FAST); b.set('v', 6, 0, -1, 1); b.set('v', 1, 0, -1, 0); b.set_hp(0, 100); b.set('pp', 0, 0, -1, 0)
    b.step(N, 0); assert b.hp(0) == 321 and b.pp(0)[0] == 1 and has(b, 0, 4002)
    b = mk(4468, [NOP], fsk=[E((936, 100, FEAR, 1)), hit(100, prio=3)]); b.set('v', 1, 0, -1, 0); b.set('v', 5, 0, -1, 1)
    b.step(0, 0); assert b.status(0, '害怕') == 0
    b.set('v', 5, 0, -1, 1); b.step(0, 1); assert '[0] 使用技能' in b.log.split('[1] 使用技能')[0]
def emp(sk, v, fsk=(), fstats=FOE):
    b = mk(4468, sk, fsk=fsk or [NOP], fstats=fstats); b.step(N, N); b.set('v', v, 0, -1, 1); return b
def test_yingzheng_skills():
    b = emp([hit(10, (1899,))], 3, [hit(10, prio=2)], FAST); b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    b = emp([E((1900, 7, 1))], 0); b.step(0, N); assert seals(b) == 2                        # 无回合类 → +1；对手没用技能战斗阶段结束再 +1
    b = emp([E((1900, 7, 1))], 0, [TURNS]); b.step(N, 0); b.step(0, N); assert b.status(1, '疲惫') > 0
    b = emp([E((1901, 1, 3))], 3); b.step(0, N); assert b.stages(0) == [2] * 6
    b = emp([E((1901, 1, 3))], 2); b.step(0, N); assert b.stages(0) == [1] * 6
    b = emp([E((1902, 2))], 0); b.step(0, 0); assert seals(b) == 1                            # +2，对手用了技能 -1
    b = emp([E((1903, 2, 221))], 4); b.set_hp(1, 1000); b.step(0, 0); assert 1000 - b.hp(1) == 442
    b = emp([hit(1, (1904,))], 0, [hit(1, prio=2)], FAST); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    b = emp([hit(100, (1905,))], 3); b.step(0, N); assert dmg(b, 1) == base(100, 300, 126) * 133 // 100
def test_yingzheng_1906():
    sk = hit(10, (1906,))
    b = mk(4468, [sk], fsk=[TURNS, NOP]); b.set('v', 1, 0, -1, 0); b.step(N, 0); b.set_hp(0, 100); b.set('shield', 200, 1); b.set('cover', 200, 1); b.step(0, 1)
    assert b.hp(0) >= 540 and seals(b) == 6 and b.get('shield', 1) == 0 and b.get('cover', 1) == 0 and not has(b, 1, 191)
    for _ in range(5): b.step(N, 1); assert seals(b) == 6                                     # 不消耗
    b.step(N, 1); assert b.hp(0) == 1 and sum(b.pp(0)) == 0 and has(b, 0, 5011)               # 第 7 回合结束
    b = mk(4468, [sk, NOP], team=(0,), fsk=[NOP]); b.step(0, N); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100 + 221 and '无效' in b.log
    b = mk(4468, [hit(900, (1906,))], team=(0,), fteam=(0,), fstats=(10, 1, 1, 1, 1, 1)); b.step(0, N); assert b.hp(0) == 1 and has(b, 0, 5011)


# ═════ 倪克斯 4329 ═════
def test_nyx_first_turn():
    b = mk(4329, [NOP], fsk=[hit(100), E((585, 1, 0, 0, 0, 0, 0))]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(N, 0)
    assert dmg(b, 0) == base(100, 450, 200) - base(100, 450, 200) * 50 // 100 and has(b, 0, SEAL_ATTR)
    b = mk(4329, [NOP], fsk=[hit(100)]); b.step(N, 0); assert dmg(b, 0) == base(100) and not has(b, 0, SEAL_ATTR)
def test_nyx_veil():
    b = mk(4329, [hit(100, must=False), NOP], fsk=[hit(10, prio=3)], fstats=FAST); b.set_stages(0, [2] * 6); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.set_stages(1, [-1] * 6)
    b.set_status(0, '中毒', 5); b.step(N, N); assert has(b, 0, 5013) and b.status(0, '中毒') == 0
    b.set('pp', 0, 0, -1, 0); b.set('pp', 1, 0, -1, 1); b.set_stages(0, [0, 0, 0, 0, 0, -6]); b.step(1, 0); assert b.pp(0)[1] == b.get('ppmax', 0, -1, 1)
    assert '先制 1:0' in b.log                                       # 对手的先制失效（我方 +1 来自魂印）
    b.step(0, N)
def test_nyx_veil_not_when_small():
    b = mk(4329, [NOP]); b.set_stages(0, [1] * 6); b.step(N, N); assert not has(b, 0, 5013)
def test_nyx_hp_branch():
    b = mk(4329, [hit(100), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 433 and b.hp(1) == 667 and has(b, 0, 4003)
    b = mk(4329, [E((43, 1)), hit(100), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); assert has(b, 0, 5012) and b.hp(1) == 1000
    b.step(1, N); assert b.stages(1) == [-1] * 6 and '致命一击' in b.log
    b = mk(4329, [E((43, 1)), NOP], fsk=[NOP]); b.set_hp(0, 100); b.step(0, N); b.step(1, N); assert b.status(1, '沉默') > 0
def test_nyx_skills():
    b = mk(0, [hit(100, (1750,))]); b.set_stages(0, [-3, 0, 0, 0, 0, 0]); b.step(0, N); assert dmg(b, 1) == base(100)
    b = mk(0, [E((1773, 50))]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_stages(1, [-2, 0, 0, 0, 0, 0]); b.step(0, N); assert 1000 - b.hp(1) == 150
    b = mk(0, [hit(100, (844, 3))]); b.step(0, N); assert 1000 - b.hp(1) == base(100) + 333
    b = mk(0, [hit(100, (844, 3), crit=16)]); b.step(0, N); assert 1000 - b.hp(1) == dmg(b, 1)


# ═════ 霍光 4515 ═════
def test_huoguang_crit_and_form():
    b = mk(4515, [hit(100)]); b.step(0, N); assert dmg(b, 1) == base(100) * 2 * 150 // 100 and '致命一击' in b.log
    b = mk(4515, [E((2014,)), hit(100)]); b.step(0, N); assert b.get('v', 0, -1, 2) == 2; b.step(1, N); assert dmg(b, 1) == base(100) * 2
    b.step(0, N); assert b.get('v', 0, -1, 2) == 1
def test_huoguang_break_form():
    b = mk(4515, [E((2015,))], fteam=(0,)); b.step(0, N); assert b.get('v', 0, -1, 2) == 3; b.step(N, 6); assert b.status(1, '束缚') > 0
    b = mk(4515, [E((2015,))], fteam=(0,)); b.step(0, N); b.set('v', 3, 0, -1, 0); b.step(N, 6); assert b.status(1, '害怕') > 0
    b = mk(4515, [NOP], fteam=(0,)); b.step(N, 6); assert b.status(1, '束缚') == 0
def test_huoguang_mad():
    b = mk(4515, [hit(100)], fteam=(0, spec(0, stats=(9000, 1, 9000, 1, 9000, 1))), fsk=[NOP]); b.set_hp(1, 10); b.step(0, N); assert b.get('v', 0, -1, 0) == 3
    k = b.get('v', 0, -1, 1); assert k > 0; b.step(N, 7); b.step(0, N); assert b.get('true_taken', 1) == k
    b.step(N, N); b.step(N, N); assert b.get('v', 0, -1, 0) == 0
def test_huoguang_skills():
    b = mk(4515, [hit(100, (2011, 100))]); b.set('v', 2, 0, -1, 0); b.step(0, N); assert dmg(b, 1) == base(100) * 8        # 必暴 2 倍、狂刃暴伤 +100%、提升 100%
    b = mk(4515, [hit(100, (2011, 100))]); b.step(0, N); assert dmg(b, 1) == base(100) * 2 * 150 // 100
    b = mk(0, [E((1928, 4))]); b.step(0, N); assert b.hp(1) == 750
    b = mk(0, [E((1928, 4))]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 1000 and b.stages(0)[0] == 1
    b = mk(0, [hit(900, (2013,)), E((43, 1))], fteam=(0,), fsk=[BUFF]); b.step(0, N); b.step(N, 6); b.step(N, 0); assert b.stages(1)[0] == 0
    b = mk(4515, [E((2016, 5, 100, 1))]); b.step(0, N); assert any(b.status(1, n) > 0 for n in CTRL)


# ═════ 重生之翼 2987 ═════
def test_chongsheng_revive():
    b = mk(2987, [NOP], team=(0, 0), fsk=[hit(900)]); b.set_hp(0, 0, 1); b.set('dead', 1, 0, 1); b.set_hp(0, 100); b.step(N, 0)
    assert b.get('dead', 0, 1) == 0 and b.hp(0, 1) == 1000
def test_shenyao_layers():
    b = mk(2987, [NOP], fsk=[hit(100)]); b.set('v', 1, 0, -1, 0); b.step(N, 0); assert dmg(b, 0) == base(100) - base(100) * 8 // 100
    b = mk(2987, [NOP], fsk=[hit(100)]); b.set('v', 2, 0, -1, 0); b.op('inflict', 0, BURN, 2); b.op('drop', 0, 0, 1); assert b.status(0, '烧伤') == 0 and b.stages(0)[0] == 0
    b = mk(2987, [NOP]); b.set('v', 3, 0, -1, 0); b.set_hp(0, 100); b.step(N, N); assert b.hp(0) == 100; b.step(0, N); assert b.hp(0) == 433; b.step(N, N); assert b.hp(0) == 766
    b = mk(2987, [NOP], fsk=[E((1772, 15)), NOP]); b.set('v', 4, 0, -1, 0); b.set_stages(0, [0, 0, 0, 0, -2, 0]); b.step(N, 0); assert b.hp(0) == 1000 and b.hp(1) == 970
    b = mk(2987, [hit(100)], fsk=[hit(10, prio=0)], fstats=FAST); b.set('v', 5, 0, -1, 0); b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    b = mk(2987, [hit(100)]); b.set('v', 6, 0, -1, 0); b.step(0, N); assert dmg(b, 1) == base(100) * 160 // 100
def test_shenyao_clear():
    b = mk(2987, [hit(900), hit(1)], fsk=[hit(1, prio=2)], fteam=(0,)); b.set('v', 6, 0, -1, 0); b.step(0, N); assert b.get('v', 0, -1, 2) == 1
    b.step(N, 6); b.step(1, 0); assert b.get('v', 0, -1, 0) == 0 and b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
def test_shenyao_skills():
    b = mk(2987, [hit(100, (866, 2, 1))]); b.step(0, N); assert b.get('v', 0, -1, 0) == 1
    b = mk(2987, [hit(100, (866, 2, 1), crit=16)]); b.step(0, N); assert b.get('v', 0, -1, 0) == 2
    b = mk(2987, [E((860, 2))]); b.step(0, N); assert b.get('v', 0, -1, 0) == 2
    b = mk(2987, [hit(900, (865, 2))], fteam=(0,)); b.step(0, N); assert b.get('v', 0, -1, 0) == 2
    b = mk(0, [E((756, 70, 20))]); b.step(0, N); assert b.status(1, '失明') == 0
    b = mk(0, [E((756, 100, 20))]); b.step(0, N); assert b.status(1, '失明') > 0
    b = mk(2987, [E((807,))], fsk=[hit(100)], fstats=FAST); b.step(0, 0); assert 1000 - b.hp(1) == dmg(b, 0)
    b = mk(2987, [hit(100, (862, 50))]); b.set('v', 3, 0, -1, 0); b.step(0, N); assert dmg(b, 1) == base(250) and b.get('v', 0, -1, 0) == 0
    b = mk(2987, [hit(100, (862, 50))]); b.set('v', 6, 0, -1, 0); b.step(0, N); assert dmg(b, 1) == base(400) * 160 // 100 and b.get('v', 0, -1, 0) == 6


# ═════ 艾恩斯 3467 ═════
def test_aien_guard():
    b = mk(3467, [NOP], fsk=[hit(900), TURNS], fstats=FAST); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.set_hp(0, 100)
    b.step(N, 0); assert b.hp(0) == 1 + 499 and b.stages(0)[0] == 0 and b.stages(1)[0] == 0 and b.status(1, '烧伤') > 0
    b.set_hp(0, 100); b.step(N, 0); assert b.get('dead', 0) == 1                     # 仅首次
def test_aien_no_guard_own_turn():
    b = mk(3467, [NOP]); b.op('fix', 0, 9999); assert b.hp(0) == 0
def test_aien_round_start_and_end():
    b = mk(3467, [NOP], fsk=[hit(10)]); b.set_hp(1, 500); b.step(N, 0); assert b.status(1, '焚烬') > 0
    b = mk(3467, [NOP], fsk=[E((48, 5)), hit(10)]); b.set_hp(1, 500); b.step(N, 0); assert has(b, 1, 48); b.step(N, 1); assert not has(b, 1, 48)    # 附加焚烬未成功 → 消除回合类
    b = mk(3467, [NOP], fsk=[hit(10)]); b.set_hp(0, 500); b.step(N, 0); assert b.status(1, '焚烬') == 0 and b.hp(0) == 500 - dmg(b, 0) + (1000 - 500 + dmg(b, 0)) // 2
def test_777():
    b = mk(0, [E((777, 1)), hit(10)], fsk=[BUFF, hit(10, prio=5)], fstats=FAST); b.step(N, 0); b.step(0, N); b.step(1, 1)
    assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')


# ═════ 苍月影 3507 ═════
def test_cangyue():
    b = mk(3507, [hit(100)], fsk=[TURNS, hit(10)], fstats=FAST); b.step(N, 0); b.step(0, 1)
    assert not has(b, 1, 191) and b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    b = mk(3507, [hit(100)], fsk=[hit(10)], fstats=FAST); b.set_status(1, '冰封', 3); b.step(0, 0); assert 1000 - b.hp(1) == dmg(b, 1) + 333
    b = mk(3507, [hit(100)], fsk=[hit(10)], fstats=FAST); b.set_status(1, '冰封', 3); b.step(0, 0); assert '先制 1:0' not in b.log                # 对手冰封时不加先制
    b = mk(3507, [NOP], fsk=[TURNS]); b.step(N, 0); b.step(0, N); assert not has(b, 1, 191)
    b = mk(0, [hit(100, (671, 100))]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100
    b = mk(0, [hit(100, (671, 100))]); b.set_hp(0, 100); b.set_status(1, '中毒', 3); b.step(0, N); assert b.hp(0) == 100 + base(100)


# ═════ 潘克多斯 4344 ═════
def test_panke_boost():
    b = mk(4344, [NOP]); b.step(N, N); assert sum(b.stages(0)) == 2
    b = mk(4344, [NOP]); b.set_hp(0, 100); b.step(N, N); assert sum(b.stages(0)) == 3
def test_guihuo():
    b = mk(4344, [NOP], team=(0,), fsk=[hit(900), hit(10)]); b.set_hp(0, 100); b.step(N, 0); assert has(b, 1, 5018)
    a = b.get('fx_a', 1, 0, 5018); b.step(6, N); n = b.hp(1); b.step(N, N); assert n - b.hp(1) == a // 2
def test_guihuo_amp():
    b = mk(0, [hit(100)]); b.op('turns_fx', 1, 5018, 5); b.step(0, N); assert dmg(b, 1) == base(100) * 150 // 100
    b.step(0, N); assert dmg(b, 1) == base(100) * 2
    b.step(0, N); b.step(0, N); assert dmg(b, 1) == base(100) * 250 // 100
def test_panke_skills():
    b = mk(0, [hit(100, (132,))]); b.set_hp(0, 100); b.step(0, N); assert dmg(b, 1) == base(100) * 2      # 2026-12-28 第三批：早期“威力翻倍”是伤害翻倍
    b = mk(0, [hit(100, (132,))]); b.step(0, N); assert dmg(b, 1) == base(100)
    b = mk(0, [E((1570, 80, 22, 3))]); b.set_hp(1, 900); b.step(0, N); assert b.hp(1) == 900 - 333
    b = mk(0, [E((1570, 100, 22, 3))]); b.set_hp(1, 900); b.step(0, N); assert b.hp(1) == 900 and b.status(1, '焚烬') > 0
    b = mk(0, [E((1570, 80, 22, 3))]); b.step(0, N); assert b.hp(1) == 1000                                                                                # 体力不高于对手：整条不执行未触发
    b = mk(0, [hit(0, (1780, 8, 5, 2, 2, 1000))], team=(0,), fsk=[NOP]); b.set_hp(1, 800); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 700
    b.step(6, N); assert b.get('shield', 0) == 200 and b.fx_cnt(0, 5025) == 2


# ═════ 斯布林蒂 4600 ═════
def link(b, i, side=0):
    n = b.get('fx_a', side, 0, 5019)
    return n
def test_sibulin_link_attack():
    b = mk(4600, [NOP], team=(0, 0), fsk=[hit(100)]); b.step(N, N); b.step(6, N); b.step(N, 0)
    assert has(b, 0, 5019) and '未来链接' in b.log
def test_sibulin_sync():
    b = mk(4600, [NOP], team=(spec(0, stats=(500, 1, 1, 1, 1, 1)),)); b.set_hp(0, 700); b.set('pp', 2, 0, -1, 0); b.step(6, N)
    assert b.get('hpmax', 0) == 1000 and b.hp(0) == 700 and b.pp(0)[0] == 2
def test_sibulin_death_heals():
    b = mk(4600, [NOP], team=(0,), fsk=[hit(900)]); b.set_hp(0, 100, 1); b.set('pp', 1, 0, 1, 0); b.set_hp(0, 50); b.step(N, 0)
    assert b.hp(0, 1) == 1000 and b.pp(0)[0] >= 0 and not has(b, 0, 5019)
def test_sibulin_skills():
    b = mk(0, [E((1754, 300, 300, 1)), hit(100)], fsk=[hit(10)]); b.step(0, N); assert b.get('shield', 0) == 300
    b.op('clear_shield', 0); assert b.hp(1) == 700 and has(b, 0, 5021); b.step(1, N); assert dmg(b, 1) == base(100) * 2 and not has(b, 0, 5021)
    b = mk(0, [E((1388, 300, 1)), NOP], fsk=[hit(100)]); b.step(0, N); assert b.get('cover', 0) == 300
    b.op('fix', 0, 300); b.step(N, 0); assert b.hp(0) == 1000 and '无效' in b.log
    b = mk(0, [E((2109, 1))], fsk=[E((936, 100, BURN, 1)), TURNS, BUFF]); b.step(0, N); b.step(N, 1); b.step(N, 2); b.step(N, 0)
    assert b.status(0, '烧伤') == 0 and b.stages(1)[0] == 0 and not has(b, 1, 191)
    b = mk(0, [E((81, 2)), hit(100, must=False)]); b.step(0, N); b.set_stages(0, [0] * 5 + [-6]); b.step(1, N); assert dmg(b, 1) > 0
    b = mk(0, [E((1192,))]); b.set_stages(0, [-2, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 0 and b.stages(1)[0] == -2
    b = mk(0, [E((1135, 2))]); b.set_hp(0, 400); b.step(0, N); assert b.hp(0) == 1000 and b.hp(1) == 400
    b = mk(0, [E((1135, 2))]); b.set_hp(0, 600); b.step(0, N); assert b.hp(0) == 600 and b.hp(1) == 1000
    b = mk(4600, [hit(100, (2110,))], team=(0,)); b.step(0, N); assert dmg(b, 1) == int(base(100) * 2.5)


# ═════ 幻影蝶 2724 ═════
def test_butterfly_soulmark():
    b = mk(2724, [NOP], fsk=[hit(900), E((936, 100, BURN, 1))]); b.step(N, 0); assert b.hp(0) == 1
    b.step(N, 0); assert b.hp(0) == 1; b.step(N, 0); assert b.get('dead', 0) == 1
    b = mk(2724, [NOP], fsk=[E((936, 100, BURN, 1))]); b.step(N, 0); assert b.status(0, '烧伤') == 0
    b.step(N, N); b.step(N, 0); assert b.status(0, '烧伤') > 0
def test_butterfly_754():
    b = mk(0, [E((754, 2))], team=(0,), tsk=[hit(100, must=False)], fsk=[hit(10, prio=5)], fstats=FAST); b.step(0, N); assert b.hp(0) == 0
    b.step(6, N); b.step(0, 0); assert '致命一击' in b.log and b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能'); b.step(0, 0)
    assert '致命一击' in b.log
    b.step(0, 0); assert b.log.index('[0] 使用技能') > b.log.index('[1] 使用技能')
def test_butterfly_755():
    args = (755, 250, 350, 300, 400, 6, 1)
    b = mk(0, [hit(0, args)], team=(0,)); b.set_hp(1, 800); b.step(0, N); assert b.hp(0) == 1 and b.hp(1) == 450
    b = mk(0, [hit(0, args)], team=(0,)); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 0 and b.hp(1) == 600
    b = mk(0, [hit(0, args)], team=(0,)); b.set_hp(0, 100); b.set_hp(1, 200); b.step(0, N); assert b.hp(1) == 1 and b.status(1, '害怕') > 0


# ═════ 星光·魔焰猩猩 4649 ═════
def test_orangutan_soulmark():
    b = mk(4649, [hit(100), spe(100)], stats=(1000, 100, 200, 300, 200, 200), fsk=[E((43, 1)), hit(100)])
    assert b.get('st', 0, -1, 0) == 300 and b.get('st', 0, -1, 2) == 300
    b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 433 and has(b, 1, 4705)
    n = b.hp(1); b.step(0, N); assert n - b.hp(1) == dmg(b, 1) + dmg(b, 1) // 2                  # 星火之灼：额外 50%
    b.set_hp(1, 100); b.step(N, 0); assert b.hp(1) == 100                                        # 恢复 -100%
    b = mk(4649, [spe(100)]); b.step(0, N); assert 1000 - b.hp(1) == dmg(b, 1) + 333
def test_orangutan_skills():
    b = mk(0, [hit(100, (1481, 50))]); b.step(0, N); assert dmg(b, 1) == base(100)
    b = mk(0, [hit(100, (1481, 50))]); b.set_stages(1, [0, 0, 0, -1, 0, 0]); b.step(0, N); assert dmg(b, 1) == base(100) * 2
    b = mk(0, [E((1105, 3, 50)), hit(100)]); b.step(0, N); b.step(1, N); assert 1000 - b.hp(1) == dmg(b, 1) + 150
    b = mk(0, [E((657, 0, 400))]); b.step(0, N); assert b.hp(1) == 1000; b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 600
    b = mk(0, [hit(100, (2178, 75))]); b.op('turns_fx', 1, 5140, 3); b.step(0, N); assert dmg(b, 1) == base(100) * 175 // 100
    b = mk(0, [hit(100, (496,), crit=16)]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 1000
    b = mk(0, [hit(100, (496,))]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100
    b = mk(0, [E((548, 400))]); b.set_hp(0, 100); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == 500
    b = mk(0, [E((427, 3, -1)), hit(100)]); b.step(0, N); b.step(1, N); assert b.stages(1)[DEF] == -1 and b.stages(1)[SPD] == -1


# ═════ 吕布 3940 ═════
def test_lvbu():
    b = mk(3940, [hit(100)], fsk=[E((936, 100, BURN, 1)), E((749, 100, 1))]); b.step(0, 0); assert b.status(0, '烧伤') == 0 and '致命一击' in b.log
    b = mk(3940, [NOP], fsk=[E((749, 100, 1))]); b.step(N, 0); assert b.stages(0)[0] == 0
    b = mk(3940, [hit(100)]); b.set_hp(0, 500); b.step(0, N); assert b.hp(0) == 500 + dmg(b, 1) and '致命一击' not in b.log
def test_lvbu_surge():
    b = mk(3940, [hit(100), NOP], fsk=[hit(10, prio=2)], fstats=FAST); b.set_hp(0, 200); b.set_status(0, '中毒', 5); b.step(N, N)
    assert b.fx_cnt(0, 5032) == 3 and b.status(0, '中毒') == 0
    b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能') and dmg(b, 1) == base(100) * 2 and b.fx_cnt(0, 5032) == 2
    b.step(1, N); b.step(1, N); assert not has(b, 0, 5032)
    b.set_hp(0, 100); b.step(N, N); assert not has(b, 0, 5032)
def test_lvbu_skills():
    b = mk(0, [E((1350, 1))], fsk=[hit()]); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1000
    b = mk(0, [hit(100, (1356, 3), crit=16)]); b.step(0, N); assert 1000 - b.hp(1) == dmg(b, 1) + 333
    b = mk(0, [E((1370, 6, 2))], fsk=[TURNS]); b.step(N, 0); b.step(0, N); assert b.status(1, '害怕') > 0 and not has(b, 0, 679)
    b = mk(0, [E((1370, 6, 2))]); b.step(0, N); assert not has(b, 0, 679)
    b = mk(0, [E((1370, 6, 2))], fsk=[TURNS]); b.step(N, 0); b.op('count_fx', 1, 1440, 1); b.step(0, N); assert has(b, 0, 679)
    b = mk(0, [hit(100, (606, 1))]); b.set_hp(0, 100); b.step(0, N); assert dmg(b, 1) == base(200)


# ═════ 佩洛瑟斯 4618 ═════
def test_peiluo():
    dragon = 15
    b = mk(4618, [NOP], fsk=[hit(100)]); b.step(N, 0); assert has(b, 1, 5028) and b.hp(1) == 700       # 受到攻击：附加窥目、吸取 300
    b.step(N, 0); assert not has(b, 1, 5028) and b.status(1, '害怕') > 0
    b = mk(4618, [NOP], fsk=[hit(100)]); b.step(N, 0); b.set_status(1, '中毒', 3); b.step(N, 0); assert b.status(1, '中毒') == 0 and b.status(1, '诅咒') > 0
    b = mk(4618, [hit(100)]); b.step(0, N); assert has(b, 1, 5028)
def test_peiluo_dragon():
    b = mk(4618, [NOP], foe=4618, fsk=[hit(100, type=0)], fstats=FOE); b.step(N, N)
    b = mk(4618, [NOP], fsk=[hit(100, type=0), E((936, 100, BURN, 1))]); b.op('turns_fx', 1, 5028, 9); b.step(N, 1); assert b.status(0, '烧伤') == 0
    b = mk(4618, [NOP], fsk=[NOP, E((936, 100, BURN, 1))]); b.step(N, 1); assert b.status(0, '烧伤') > 0
def test_peiluo_skills():
    b = mk(0, [E((1068, 3, 1))], fsk=[hit(900)]); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1; b.step(N, 0); assert b.hp(0) == 1
    b = mk(0, [E((1159, 1))]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.stages(0)[0] == 1 and b.fx_cnt(0, 1440) == 1
    b = mk(0, [E((1159, 1))]); b.step(0, N); assert not has(b, 0, 1440)


# ═════ 肯扎特 4749 ═════
def test_ken_foe_skill():
    b = mk(4749, [hit(100), NOP], fsk=[NOP], fstats=FAST); b.step(N, 0); assert b.stages(1)[DEF] == -1 and b.stages(1)[SPEED] == -1 and has(b, 0, 5030)
    b.step(0, N); assert dmg(b, 1) == base(100, 300, 200 * 2 // 3) * 2
    b = mk(4749, [NOP], fsk=[hit(100, must=False), TURNS]); b.set_stages(1, [0, -6, 0, 0, -6, 0]); b.step(N, 0); assert b.hp(0) == 1000 and not has(b, 0, 5030)
    b = mk(4749, [NOP], fsk=[TURNS]); b.set_stages(1, [0, -6, 0, 0, -6, 0]); b.set_status(0, '中毒', 5); b.step(N, 0); assert not has(b, 1, 191) and b.status(0, '中毒') == 0
def test_ken_skills():
    b = mk(0, [hit(100, (1076,))], fsk=[hit(10, prio=1)], fstats=FAST); b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    b = mk(0, [E((923, 4, 300)), NOP]); b.step(0, N); b.step(1, N); assert b.hp(1) <= 700
    b = mk(0, [E((923, 4, 300)), NOP], fsk=[NOP], fstats=FAST); b.step(0, 0); b.step(1, 0); assert b.hp(1) == 1000
    b = mk(0, [E((1228, 3, 2))], fsk=[hit()]); b.step(0, N); b.step(N, 0); assert len(b.statuses(1)) == 2
    b = mk(0, [E((1228, 3, 2))], fsk=[TURNS, hit()]); b.set('r_all', 100, 1); b.step(0, 0); b.step(N, 1); assert not has(b, 1, 191)
    b = mk(0, [spe(100, (2220,))], stats=(1000, 600, 200, 300, 200, 200)); b.step(0, N); assert dmg(b, 1) == base(100, 600, 200)


# ═════ 明王 3237 ═════
def test_mingwang():
    b = mk(3237, [NOP], fsk=[hit(300)]); b.step(N, 0); d = dmg(b, 0); assert d > 300; b.step(N, 0); assert dmg(b, 0) == d - d // 2
    b = mk(3237, [NOP], fsk=[hit(100)]); b.step(N, 0); b.step(N, 0); assert dmg(b, 0) == base(100)
    b = mk(3237, [NOP], team=(0,), fsk=[hit(900), BUFF, TURNS]); b.step(N, 1); b.step(N, 2); b.set_hp(0, 100); b.step(N, 0)
    assert b.hp(1) == 1 and b.stages(1)[0] == -2 and not has(b, 1, 191)
def test_mingwang_skills():
    b = mk(0, [E((408, 3, 250))], fsk=[hit(300)]); b.step(0, N); b.step(N, 0); assert dmg(b, 0) == base(300) - 250
    b = mk(0, [hit(100, (986, 50))], fsk=[NOP], fstats=FAST); b.step(0, 0); assert dmg(b, 1) == base(100)
    b = mk(0, [hit(100, (986, 50))]); b.step(0, N); assert dmg(b, 1) == base(100) * 150 // 100
    b = mk(0, [E((660, 0, 100))]); b.set_hp(0, 100); b.step(0, N); assert b.hp(0) == 100; b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(0) == 1000


# ═════ 阿尔蒂克 3378 ═════
def test_artic():
    b = mk(3378, [NOP], fsk=[BUFF, hit()]); b.step(N, 0); assert b.stages(1)[0] == 0; b.step(N, 1); assert b.hp(0) == 1000
    b.step(N, 1); assert b.hp(0) < 1000
def test_artic_first_turn_attack():
    b = mk(3378, [hit(100)], fsk=[hit(10)], stats=FAST); b.step(N, 0); b.step(0, N); assert dmg(b, 1) == base(100) * 2 * 130 // 100
def test_artic_first_turn_attr_and_growth():
    b = mk(3378, [hit(100)], fsk=[NOP]); b.set_hp(0, 100); b.step(N, 0); assert b.hp(1) == 667 and b.hp(0) == 433
    for _ in range(6): b.step(N, N)
    b.step(0, N); assert dmg(b, 1) == base(100) * 250 // 100
def test_artic_twice():
    b = mk(3378, [NOP], team=(0,), fsk=[BUFF]); b.step(N, N); b.step(6, N); b.step(5, N); assert b.get('v', 0, -1, 0) == 2
    b = mk(0, [NOP], team=(3378,)); b.set('v', 2, 0, 1, 0); b.step(6, N); assert not has(b, 0, 478)            # 次数用完后不再封锁
def test_artic_skills():
    b = mk(0, [E((988, 1))], fsk=[hit()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1000 and '无效' in b.log
    b = mk(0, [E((850, 3, 100))], fsk=[hit()]); b.step(0, N); b.step(N, 0); assert b.hp(0) == 1000
    b = mk(0, [E((850, 3, 50))], fsk=[hit()]); b.step(0, N); b.step(N, 0); assert b.hp(0) < 1000
    b = mk(0, [E((979, 2, 1))], fsk=[TURNS]); b.step(N, 0); b.step(0, N); assert has(b, 0, 4003)


# ═════ 堕落泰坦 3532 ═════
def test_titan():
    b = mk(3532, [NOP], fsk=[hit(900), TURNS], fstats=FAST); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(N, 0)
    assert b.hp(0) == 1000 and b.stages(1)[0] == 0 and b.get('dead', 0) == 0
    b.step(N, 0); assert b.hp(0) == 1000                                    # 攻击技能无效
    b.step(N, 0); assert b.get('dead', 0) == 1                              # 超出首次登场 2 回合
def test_titan_reflect():
    b = mk(3532, [NOP], fsk=[E((936, 100, BURN, 1))]); b.step(N, 0); assert b.stages(1) == [-1] * 6 and b.status(0, '烧伤') > 0
    b = mk(3532, [NOP], fsk=[E((936, 100, BURN, 1))], det=False, seed=3)
    seen = set()
    for _ in range(12):
        b = mk(3532, [NOP], fsk=[E((936, 100, BURN, 1))], det=False, seed=_); b.step(N, 0); seen.add(b.status(1, '烧伤') > 0)
    assert seen == {True, False}
def test_titan_1017():
    b = mk(0, [E((1017,))]); b.set('shield', 0, 0); b.op('shield', 0, 250); b.step(0, N); assert b.hp(1) == 750 and b.get('shield', 0) == 0


# ═════ 圣霆雷伊 3406 ═════
def test_leiyi_up():
    b = mk(3406, [hit(100)], fsk=[BUFF, NOP]); b.step(N, 0); b.step(0, N); assert 1000 - b.hp(1) == dmg(b, 1) + 65 * 5
def test_leiyi_no_up():
    b = mk(3406, [hit(100)], fsk=[hit(10)], fstats=FAST); b.step(0, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')

def test_leiyi_recover():
    b = mk(3406, [hit(100), NOP], fsk=[TURNS]); b.set_hp(0, 200); b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.set_status(0, '中毒', 5); b.set('shield', 100, 1); b.step(N, 0)
    assert b.hp(0) == 1000 and b.stages(0)[0] == 0 and b.status(0, '中毒') == 0 and not has(b, 1, 191) and b.get('shield', 1) == 0 and b.fx_cnt(0, 5032) == 3
    b.step(0, N); assert dmg(b, 1) == base(100) * 2 and b.fx_cnt(0, 5032) == 2
    b.set_hp(0, 100); b.step(N, N); assert b.hp(0) < 200
def test_leiyi_skills():
    b = mk(0, [E((982, 50, 0, 8))]); b.step(0, N); assert b.status(1, '麻痹') == 0
    b = mk(0, [E((982, 50, 0, 10))]); b.set_stages(0, [1] * 5 + [0]); b.step(0, N); assert b.status(1, '麻痹') > 0
    b = mk(0, [E((695, 3, 100))], fsk=[BUFF]); b.step(0, N); b.step(N, 0); assert b.stages(1)[0] == 0
    b = mk(0, [E((695, 3, 70))], fsk=[BUFF]); b.step(0, N); b.step(N, 0); assert b.stages(1)[0] == 2
    b = mk(0, [E((429, 150, 100, 350)), NOP])
    got = []
    for _ in range(4):
        b.set_hp(1, 1000); b.step(0, N); got.append(1000 - b.hp(1))
    assert got == [150, 250, 350, 350]
    b.step(1, N); b.set_hp(1, 1000); b.step(0, N); assert b.hp(1) == 850
    b = mk(0, [E((1136, 2, 3))]); b.step(0, N); assert b.hp(1) == 1000 - 333; b.set_hp(0, 500); n = b.hp(1); b.step(0, N); assert b.hp(1) == n
    b = mk(0, [hit(900, (669,)), hit(10)], fteam=(0,), fsk=[hit(10, prio=0)]); b.step(0, N); b.step(N, 6); assert has(b, 0, 5026)


# ═════ 暴乱·格劳瑞 3994 ═════
def test_glory_thunder():
    b = mk(3994, [hit(100)], fsk=[NOP], stats=(1000, 300, 200, 300, 200, 50)); b.step(0, 0)
    d = dmg(b, 1); assert d == base(100) * 2 * 150 // 100 and 1000 - b.hp(1) == d + d // 2          # 首击必暴 + 50% 百分比；体力高：+50%
    b.set_hp(1, 1000); b.step(0, 0); assert dmg(b, 1) == base(100) * 150 // 100 and 1000 - b.hp(1) == dmg(b, 1)
def test_glory_first_and_low():
    b = mk(3994, [hit(100)], fsk=[NOP]); b.step(N, N); b.step(0, 0); assert dmg(b, 1) == base(100) * 2 * 2
    b = mk(3994, [hit(100)], fsk=[NOP]); b.set_hp(0, 400); b.step(0, 0); d = dmg(b, 1); assert 1000 - b.hp(1) == d + d // 2 + 600
def test_glory_skills():
    b = mk(0, [E((1310, 1)), hit(10)], fsk=[hit(10, prio=5)], fstats=FAST); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, N); b.step(1, 0); assert b.log.index('[0] 使用技能') < b.log.index('[1] 使用技能')
    for hp, k in ((1000, 1), (400, 2), (300, 3)):
        b = mk(0, [hit(100, (1252, 2, 2, 3, 3))]); b.set_hp(0, hp); b.step(0, N); assert dmg(b, 1) == base(100) * k
    b = mk(0, [hit(300, (1539, 300, 100, 0))]); b.step(0, N); assert b.status(1, '麻痹') > 0
    b = mk(0, [hit(10, (1539, 300, 100, 0))], fsk=[TURNS], fstats=FAST); b.step(0, 0); assert has(b, 1, 191) and b.status(1, '麻痹') == 0
    b = mk(0, [hit(300, (1539, 300, 0, 0))], fsk=[TURNS], fstats=FAST); b.step(0, 0); assert not has(b, 1, 191)
    b = mk(0, [E((1224, 2)), hit(10)], fsk=[TURNS]); b.step(N, 0); b.step(0, N); b.step(1, N); assert '致命一击' in b.log
    b = mk(0, [E((963, 3))]); b.step(0, N); assert b.hp(1) == 1000; b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.step(0, N); assert b.hp(1) == 667
