"""第六轮（2026-12-27，没有定论的条目重新查资料）改过的地方。依据写在 docs/排查记录.md。"""
from seer_env import *
from seer_env import custom_skill
from test_g1 import mk, FAST, SLOW, NOP, N
PRIO, NOSW, SATTR, SATK, DISPEL = 4003, 4002, 478, 4306, 180
P2080, P694, P1992, P999, P748, P2117 = 4364, 3378, 4219, 3724, 3432, 4921


def duel(pet, **kw):                                                # 0 方被测精灵先动、用空技能；1 方：技能 0 消除对手回合类效果、1 物理、3 空技能；两边都有替补
    a = custom_skill(0, '属性', 0, effects=[(DISPEL,)]); custom_skill(1, '物理', 60); custom_skill(3, '属性', 0)
    return Battle([spec(pet, skills=[-104, -102], stats=FAST)] + [spec(0, skills=[-104], stats=FAST)], [spec(0, skills=[a, -102, -102, -104], stats=SLOW)] * 2, **kw)


def test_soulmark_not_round():                                      # 魂印给的“下回合先制+1”没标“回合类效果”：消回合清不掉（官方名词解释 2026-01：回合类效果由技能效果附加）
    for pet in (P1992, P999):
        for foe in (NOP, 0):
            b = duel(pet); b.set_hp(1, 500)
            if pet == P1992: b.set_status(1, '烧伤', 5)
            b.step(0, foe); assert b.fx(0, PRIO), (pet, foe)
    b = duel(P999); b.set_hp(1, 500); b.step(0, NOP); assert '断回合' not in b.log


def test_748_round():                                               # 柯尔霍德的免异常是回合类：文字相同的霍德尔·觉醒有解析写明（opus916604058866810880）
    for fx, got in (([(15, 100)], 0), ([(DISPEL,), (15, 100)], 1)):
        b = duel(P748); b.step(0, NOP); assert b.fx(0, 4210); custom_skill(0, '属性', 0, effects=fx); b.step(0, 0); assert bool(b.status(0, '害怕')) == got, fx


def test_seal_bound_to_foe():                                       # 魂印封对手的属性、攻击：绑定对手在场精灵，对手断不掉、换下就没了（神觉·米斯蒂克、玛洛迪斯、环·源、黄月英四篇解析同口径）
    b = duel(P694); custom_skill(0, '物理', 40, effects=[(DISPEL,)]); b.step(0, 0); assert b.fx(0, SATK)
    h = b.hp(0); b.step(0, 1); assert b.hp(0) == h                  # 对手断过回合，下回合攻击仍被封
    b = duel(P694); b.step(0, NOP); b.step(6, 1); assert b.hp(0) == 1000 and b.get('act', 0) == 1                       # 自己换下不影响
    b = duel(P694); b.set_hp(1, 1); b.step(1, NOP); assert b.fx(0, SATK); b.step(N, 6); assert b.turn == 2 and not b.fx(0, SATK)      # 对手被击败、换人：封攻击随之消失


# ───── 嬴政：永昌玺、君临天下（术语表与新版结构化描述一致） ─────
P1678, P1940, P1569 = 4468, 4706, 4344


def ying(**kw):
    b = duel(P1678, **kw); b.set('v', 6, 0, -1, 1); return b


def test_junlin():
    b = ying(); b.step(0, NOP); assert b.get('w', 0, -1, 2) == 5                                        # 首次在回合开始时达到 6 方即开启，当回合算第 1 回合
    h = b.hp(1); b.set_stages(1, [0] * 6); b.step(1, NOP); x = '221' in b.log and '真实伤害' in b.log; assert x, b.log
    for _ in range(3): b.set_hp(1, 1000); b.step(0, NOP)
    assert b.get('w', 0, -1, 2) == 1 and b.hp(0) > 1; b.step(0, NOP)
    assert b.get('w', 0, -1, 2) == 0 and b.hp(0) == 1 and max(b.pp(0)) == 0                              # 6 回合后：PP 归 0、体力 1
    b = ying(); b.set_hp(1, 1); b.step(1, NOP); assert b.get('v', 0, -1, 1) == 0                        # 击败对手后清空
    b = ying(); b.step(0, NOP); b.set('v', 0, 0, -1, 1); b.set('w', 0, 0, -1, 2); b.set('v', 6, 0, -1, 1); b.step(0, NOP); assert b.get('w', 0, -1, 2) == 0   # 每次在场限 1 次


# ───── 潘克多斯：鬼火缠绕 ─────
def test_guihuo():                                                  # 伤害在回合结束时；施加方在场精灵 0 血时只打到剩 1 血（回合流程总表 05[37]，2026-11-24）
    b = duel(P1569); b.set_hp(0, 1); b.set_hp(1, 80); b.step(0, 1); assert b.hp(0) <= 0 and b.hp(1) == 1, (b.hp(0), b.hp(1))


# ───── 奥菲利娅：宿命之佑 ─────
def test_same_source_shield():                                      # 同一来源的护盾、护罩不叠加，只补到 140（opus1015549320716353536）
    custom_skill(3, '属性', 0); a = custom_skill(0, '属性', 0, effects=[(15, 100)])
    b = Battle([spec(0, skills=[-104], stats=FAST), spec(P1940, skills=[-104], stats=FAST)], [spec(0, skills=[a, -102, -102, -104], stats=SLOW)])
    b.step(0, 0); assert b.get('shield', 0) == b.get('cover', 0) == 140
    b.set_status(0, '害怕', 0); b.step(0, 0); assert b.get('shield', 0) == b.get('cover', 0) == 140
    b.op('shield', 0, 50); b.set_status(0, '害怕', 0); b.step(0, 0); assert b.get('shield', 0) == 190    # 别的来源照常叠加



# ───── 击败系四段：被击败时 → 击败时 → 被击败后 → 击败对手后（术语表；cv40778673） ─────
def test_defeat_order():                                            # 西塔伦“被击败后”断回合：清得掉对手“击败时”拿到的回合类（910），清不掉“击败对手后”拿到的（2013）
    for e, keep in ((910, 0), (2013, 1)):
        a = custom_skill(0, '物理', 160, effects=[(e, 2)]); custom_skill(1, '属性', 0)
        b = Battle([spec(0, skills=[a], stats=FAST)], [spec(4636, skills=[-102], stats=SLOW), spec(0, skills=[-102])]); b.set_hp(1, 1); b.step(0, 0)
        assert b.fx(0, SATTR) == keep, (e, b.log)
    custom_skill(1, '物理', 60)


def test_mute_defeated():                                           # “无法触发被击败效果”对“被击败后”同样有效
    a = custom_skill(0, '物理', 160); b = Battle([spec(0, skills=[a], stats=FAST)], [spec(4636, skills=[a], stats=SLOW), spec(0, skills=[a])]); b.op('turns_fx', 1, 4426, 5); b.set_hp(1, 1); b.set_stages(0, [2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[0] == 2 and b.get('gone', 1, 0) == 1


def test_seal_leaves():                                             # 永昌玺下场不保留（BWIKI 2026-05-28）
    b = ying(); b.step(6, NOP); assert b.get('v', 0, 0, 1) == 0


def test_dili_to_curse():                                           # 佩洛瑟斯：砥砺也会被转成诅咒，其他附属类不会
    for s, ok in (('砥砺', 1), ('星哲', 0)):
        a = custom_skill(0, '物理', 40); b = Battle([spec(4618, skills=[a], stats=FAST)], [spec(0, skills=[custom_skill(3, '属性', 0)], stats=SLOW)]); b.step(0, 0); b.set_status(1, s, 5); b.set_hp(1, 1000); b.step(0, 0)
        assert bool(b.status(1, '诅咒')) == ok, (s, b.log)



# ───── 特性：反弹、偷来的坚硬 ─────
def test_thorns_on_attr_skill():                                    # 反弹特性：对手用属性技能也会触发（cv11125941）
    for cat, pw in (('物理', 40), ('属性', 0)):
        a = custom_skill(0, cat, pw); n = 0
        for sd in range(60):
            b = Battle([spec(0, skills=[a], stats=FAST)], [spec(0, skills=[custom_skill(3, '属性', 0)], stats=SLOW, trait=21, trait_lv=5)], seed=sd, det=False); h = b.hp(0); b.step(0, 0); n += h - b.hp(0) == 110
        assert 12 <= n <= 42, (cat, n)                              # 5 星 45%


def test_stolen_hard():                                             # 偷来的坚硬 14%，自带的坚硬这时不再结算；浮世络结束后恢复自带的 10%
    a = custom_skill(0, '物理', 100)
    def go(own, foe, web):
        b = Battle([spec(4872, skills=[custom_skill(3, '属性', 0)], stats=SLOW, trait=own, trait_lv=5)], [spec(0, skills=[a], stats=FAST), spec(0, skills=[a], trait=foe)])
        if not web:
            for _ in range(3): b.step(N, N)
        h = b.hp(0); b.step(0, 0); return h - b.hp(0)
    n = go(0, 0, True); assert go(0, 4, True) == n - n * 14 // 100 and go(4, 4, True) == n - n * 14 // 100; x = go(4, 0, True); m = go(0, 4, False); y = go(4, 4, False); assert (n - x, m - y) == (n // 10, m // 10), (n, x, m, y)


# ───── 百罗鬼帝 2472 的场下固定伤害：抗性和免疫在场下也生效（opus1196947131330461698） ─────
def test_bench_fixed_immune():
    a = custom_skill(0, '属性', 0, effects=[(2472, )])
    def go(**kw):
        b = Battle([spec(4444, skills=[a], stats=FAST)], [spec(0, skills=[custom_skill(3, '属性', 0)], stats=SLOW), spec(**{'pet': 0, 'skills': [-102], **kw})]); b.set('v', 2, 0, -1, 0); h = b.hp(1, 1); b.step(0, 0); return h - b.hp(1, 1), b.get('v', 0, 0, 0)
    assert go() == (64, 2) and go(res=(0, 50)) == (32, 2)
    for k in ({'res': (0, 100)}, {'pet': 3291}, {'pet': 3550}): assert go(**k) == (0, 3), k



# ───── 通用规则组（2026-12-27） ─────
def test_1109_at_turn_end():                                        # 旧式“被消强”时点：回合扣减之后才吸，一回合只吸一次，0 血也能吸回来
    a = custom_skill(0, '属性', 0, effects=[(1109, 3, 3)]); c = custom_skill(1, '物理', 60, effects=[(33,)])
    def go(hp, st=None):
        b = Battle([spec(0, skills=[a], stats=FAST)], [spec(0, skills=[c], stats=SLOW)]); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.set_hp(0, hp)
        if st: b.set_status(0, st, 3)
        b.step(0, 0); return b
    b = go(500); assert b.hp(1) == 667 and b.log.index('攻击伤害') < b.log.index('百分比伤害'), b.log
    b = go(20); assert b.get('dead', 0, 0) == 1 and b.hp(1) == 1000                              # 被打死在战斗阶段：已经结算过死亡，不再触发


def test_tianzun_expel():                                           # 天尊被击败时辛还在：辛死亡并驱逐对手（术语表“辛”）
    a = custom_skill(0, '物理', 160); b = Battle([spec(0, skills=[a], stats=FAST), spec(0, skills=[a])], [spec(3788, skills=[a], stats=SLOW), spec(0, skills=[a])]); b.set_hp(1, 1); b.step(0, 0)
    assert b.get('dead', 1, 0) == 1; b.step(N, 6); assert b.get('act', 0) == 0 and b.get('expel', 0) == 1, b.log
    h = b.hp(1); b.step(N, 0); assert b.get('act', 0) == 1 and b.hp(1) == h and b.hp(0) < b.get('hpmax', 0, 1), b.log      # 对手补位后照常出招，被驱逐的一方这回合只换人（实战 4 次）


def test_sp_vs_hundi():                                             # 灵神SP 的固定、百分比伤害“视为致死”：混沌地王觉醒受大额粉伤后的回血不触发
    a = custom_skill(0, '属性', 0, effects=[]); r = json_pets()
    for pet, heal in ((0, True), (r[2162], False)):
        b = Battle([spec(pet, skills=[a], stats=FAST)], [spec(3516, skills=[custom_skill(3, '属性', 0)], stats=(1000, 300, 200, 300, 200, 50), adv=1)]); b.step(N, 0); b.set('shield', 300, 1); b.set_hp(1, 900)
        b.op('pct', 1, 400); assert (b.hp(1) > 900 - 400 + 300 - 1) == heal or b.hp(1) == 900, (pet, b.log)


def json_pets():
    import json, pathlib
    return {q[k]: q['id'] for q in json.loads((pathlib.Path(__file__).parents[1] / 'gen/roster.json').read_text())['pets'] for k in ('soulmark', 'soulmark_adv') if q[k]}


def test_2405_on_appear():                                          # “登场时”晚于“出战时”：对手登场首回合的免异常挡得住
    a = custom_skill(0, '属性', 0, effects=[(2405, 1, 100, 10, 9)]); c = custom_skill(3, '属性', 0)
    b = Battle([spec(0, skills=[a, -104], stats=FAST)], [spec(0, skills=[c], stats=SLOW)] * 2); b.set_stages(1, [-6] * 6); b.step(0, 0); b.step(1, 6)
    i = b.log.index('出战') if '出战' in b.log else 0; assert any(b.get('status', 1, -1, k) for k in (9, 10)), b.log[i:]



def test_zero_crit_skill():                                         # 客户端配置里致命率写 0 的技能（承影等）：基础致命率就是 0，生成数据时不能补成 1/16
    import pathlib, re
    row = re.search(r'\{38624,[^}]*\}', (pathlib.Path(__file__).parents[1] / 'gen/data.inc').read_text()).group(0).strip('{}').split(','); assert row[8] == '0', row


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print(k)
