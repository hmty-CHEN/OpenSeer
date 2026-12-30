"""1.2.1：按作者回答第 1 批第 1 份核对后的改动。注释里是 rpid 和回答日期。"""
from seer_env import Battle, custom_skill, spec

N = 11
FAST, SLOW = (1000, 300, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 50)
ATTR = lambda k, eff=(): custom_skill(k, '属性', 0, effects=list(eff))


def test_lose_mark_mutes_all_defeat_effects():
    """321946014513（2026-12-02）：挂了“骑士决斗·落败”击败系效果全部无效，连对手的被击败效果也不触发。"""
    def run(holder):
        b = Battle([spec(0, skills=[ATTR(2), custom_skill(0, '物理', 200)], stats=FAST), spec(0)],
                   [spec(0, skills=[ATTR(1, [(587, 3, 100)])], stats=SLOW), spec(0)])
        b.step(0, 0)                                    # [1] 挂“3 回合内被击败则附加 100 点真实伤害”
        if holder is not None:
            b.op('count_fx', holder, 4601, -1)
        b.set_hp(1, 1); h = b.hp(0); b.step(1, 0)
        assert b.hp(1) == 0
        return h - b.hp(0)
    assert run(None) == 100
    assert run(0) == 0                                 # 落败者击败对手
    assert run(1) == 0                                 # 落败者被击败


def test_lose_mark_from_this_death_does_not_mute():
    """152056 第 1 局第 2 步：“骑士决斗”因这次阵亡才变成“落败”，对手这次的击败类效果照样触发（图标 860）。"""
    b = Battle([spec(0, skills=[custom_skill(0, '物理', 200, [(1156, 3)])], stats=FAST), spec(0)], [spec(0, skills=[ATTR(1)], stats=SLOW), spec(0)])
    b.op('count_fx', 1, 4600, -1, 0, -1); b.op('count_fx', 0, 4600, -1, 0, -1)
    b.set_hp(0, 100); b.set_hp(1, 1); b.step(0, 0)
    assert b.get('dead', 1, 0) and b.fx(1, 4601) and b.hp(0) > 100


def test_zero_star_instant_kill_is_plain_kill():
    """314082227249（2026-09-16）：瞬杀特性各星级现在一样，就是秒杀，没有红伤修正。"""
    hit = custom_skill(0, '物理', 100, must=True, crit=0)
    for seed in range(1, 6000):
        b = Battle([spec(0, skills=[hit], trait='瞬杀', trait_lv=0)], [spec(0, skills=[ATTR(1)]), spec(0)], det=False, seed=seed)
        b.op('shield', 1, 30000)
        b.step(0, 0)
        if b.get('dead', 1, 0):
            return
    raise AssertionError('0 星瞬杀应当穿过护盾直接秒杀')


def test_forced_power_change_still_hits_block():
    """317792548337（2026-10-22）、316906761073（2026-10-13）：强制执行下变威力会重新判定伤害，不变威力仍为 0。"""
    def run(eff, low):
        sk = custom_skill(0, '物理', 100, effects=eff, must=True, crit=0)
        b = Battle([spec(0, skills=[sk], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
        b.op('count_fx', 1, 4620, 1); b.op('count_fx', 0, 4629, 1)          # 对手攻击技能无效；自身强制执行
        if low:
            b.set_hp(0, 100)
        h = b.hp(1); b.step(0, 0)
        return h - b.hp(1)
    assert run([], False) == 0
    assert run([(645, 2, 2)], False) == 0                                   # 条件不满足，威力没变
    assert run([(645, 2, 2)], True) > 0                                     # 体力低于 1/2：变威力


def test_old_dot_effects_deduct_at_once():
    """323478904305（2026-12-18）：效果 11/12/14 的中毒、烧伤、冻伤附加成功当回合立即扣 1/8；效果 1605 之类不扣。"""
    for eff, name in (((12, 100), '烧伤'), ((11, 100), '中毒'), ((14, 100), '冻伤')):
        b = Battle([spec(0, skills=[ATTR(0, [eff])], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
        h = b.hp(1); b.step(0, 0)
        assert b.status(1, name) and h - b.hp(1) == b.get('hpmax', 1) // 8, name
    from seer_env._lib import lib
    b = Battle([spec(0, skills=[ATTR(0, [(1605, 100, 2)])], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
    h = b.hp(1); b.step(0, 0)
    assert b.hp(1) == h


def test_eric_conditions_chain_in_order():
    """317996966641（2026-10-24）：千灭雷翼从上到下依次结算，前一条附加的弱化能触发后面的害怕。"""
    b = Battle([spec(3705, skills=[ATTR(1)], stats=FAST, adv=1)], [spec(0, skills=[ATTR(2)], stats=SLOW)])
    b.set_status(1, '中毒', 3); b.step(0, 0)
    assert b.stages(1) == [-1] * 6 and b.status(1, '害怕')


def test_hundi_shield_burst_is_one_pink():
    """329/303578148065、313214067473（2026-06-23、09-07）：混地自耗护盾时，护盾击破粉和第五消盾粉是一段。"""
    b = Battle([spec(3516, skills=[ATTR(0, [(2318,)])], stats=FAST, adv=1)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
    b.set_stages(0, [1, 0, 0, 0, 0, 0])                                        # 回合开始 +400 护盾，且战斗阶段结束不吸取
    b.step(0, 0)
    pinks = [s for s in b.log.splitlines() if '[1] 受到百分比伤害' in s]
    assert len(pinks) == 1, pinks


def test_sp_lethal_block_counts_as_damage_immunity():
    """321439670401（2026-11-27）：灵神SP 的免死挡也是挡伤，黄月英能记到“攻击伤害被免疫”。"""
    b = Battle([spec(4971, skills=[custom_skill(0, '物理', 200, must=True, crit=0)], stats=FAST)], [spec(13311, skills=[ATTR(1)], stats=SLOW)])
    b.set_hp(1, 10); b.step(0, 0)
    assert b.hp(1) > 0 and b.get('v', 0, 0, 3) == 1


def test_stat_based_amounts_use_panel_values():
    """304310723585（2026-06-30）：按能力值决定附加量的效果不吃强化和弱化。"""
    def run(stage):
        b = Battle([spec(3705, skills=[ATTR(1)], stats=FAST)], [spec(0, skills=[ATTR(2)], stats=SLOW)])
        b.set_stages(0, [0, 0, 0, 0, stage, 0]); h = b.hp(1); b.step(0, 0)
        return h - b.hp(1)
    assert run(0) == 150
    assert run(2) == run(-2) == 150


def test_non_true_cut_applies_to_type_direct_damage():
    """304950047729（2026-07-05）：“非真实伤害减少”对属性直接伤害也生效（乔列尼德的减半）。"""
    def run(cut):
        hit = custom_skill(0, '物理', 1, effects=[(2253, 50, 5)], must=True, crit=0)
        b = Battle([spec(3524, skills=[ATTR(1)], stats=SLOW, adv=1), spec(0)], [spec(0, skills=[hit], stats=FAST)])
        b.step(N, N); b.set_hp(1, 400); b.set('w', int(cut), 0, -1, 4); b.step(0, 0)
        return [int(x.split('受到属性伤害')[1].split('，')[0]) for x in b.log.splitlines() if '受到属性伤害' in x][0]
    assert run(True) == run(False) - run(False) // 2


def test_star_emperor_rage_blind_ignores_status_resist():
    """313827120017、313951266545、301618562945（2026-06-04～09-14）：星皇之怒二段的失明无视异常抗性。"""
    n = hit = 0
    for seed in range(1, 80):
        b = Battle([spec(3291, skills=[custom_skill(0, '属性', 0, effects=[(1097,)], must=True)], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW, status_res={'失明': 100})], det=False, seed=seed)
        b.step(0, 0)
        n += '抵抗' in b.log; hit += bool(b.status(1, '失明'))
    assert n == 0 and hit > 0, (n, hit)


def test_kubesa_type_damage_after_gem():
    """299083990065（2026-05-11）：库贝萨新技能的属性直接伤害晚于宝石，当回合就吃到刚附加的失神。"""
    got = {}
    for seed in range(1, 200):
        sk = custom_skill(0, '属性', 0, effects=[(2388, 35, 50, 5)], must=True)
        b = Battle([spec(0, skills=[sk], stats=FAST, gems=[108])], [spec(0, skills=[ATTR(1)], stats=SLOW)], det=False, seed=seed)
        b.op('turns_fx', 0, 2393, 3, 50); b.step(0, 0)
        d = [int(x.split('受到属性伤害')[1].split('，')[0]) for x in b.log.splitlines() if '受到属性伤害' in x][0]
        got.setdefault('进入失神' in b.log, d)
        if len(got) == 2: break
    assert got[True] == got[False] * 150 // 100, got
