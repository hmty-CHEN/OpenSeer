"""第4批 B 的场景测试：镇世·乔特鲁德、圣光格劳瑞、乔列尼德、冰魄·柯尔德、枫眠的觉醒技能与魂印。断言依据官方描述。
多数用自定义技能单独挂一个效果（参数取官方值）；依赖觉醒魂印层数/印记的用觉醒形态精灵。占位精灵 id 为 0。"""
from seer_env import *
from seer_env import custom_skill
from seer_env._lib import lib
from seer_env.data import pet_table

DRAGON, COLD, GLORY, ANCIENT, MAPLE = 4186, 3886, 4004, 3524, 3954
N = 11
ME = (1000, 300, 200, 300, 200, 200)    # 体力 攻 防 特攻 特防 速
FOE = (1000, 300, 200, 300, 200, 100)
FAST = (1000, 300, 200, 300, 200, 400)
PARA, POISON, BURN, FEAR, TIRED, SLEEP, FROST, RAGE, ASH, SILENCE, SUBMIT = 0, 1, 2, 6, 7, 8, 5, 14, 22, 30, 31
ATK, DEF, SPA, SPD, SPEED, ACC = range(6)


def S(*effects, cat='属性', power=0, prio=0, type=0, must=True, crit=0):
    return ('自定义', cat, power, tuple(tuple(e) for e in effects), prio, type, must, crit)


def hit(power=100, *effects, **kw):
    return S(*effects, cat=kw.pop('cat', '物理'), power=power, **kw)


def nop(prio=0):
    return S(prio=prio)


def mk(me=0, sk=(), foe=0, fsk=(), team=(), fteam=(), stats=ME, fstats=FOE, adv=0, det=True):
    """sk/fsk/tsk 里的元组是自定义技能描述（同一局共用编号表，相同描述只注册一次），整数是官方技能 id。"""
    seen = {}

    def reg(lst):
        out = []
        for x in lst:
            if isinstance(x, tuple):
                if x not in seen:
                    _, cat, power, eff, prio, type, must, crit = x
                    assert len(seen) < 8
                    seen[x] = custom_skill(len(seen), cat, power, list(eff), prio=prio, type=type, must=must, crit=crit)
                x = seen[x]
            out.append(x)
        return out
    sk, fsk = reg(sk), reg(fsk)
    a = [spec(me, skills=sk or None, stats=stats, adv=adv)] + [spec(p, stats=ME, skills=sk or None) for p in team]
    b = [spec(foe, skills=fsk or None, stats=fstats)] + [spec(p, stats=FOE, skills=fsk or None) for p in fteam]
    return Battle(a, b, det=det)


def base(power, a=300, d=200):
    return int(42 * power * a / d / 50 + 2)


def lost(b, side):
    return b.get('hpmax', side) - b.hp(side)


def fxa(b, side, eid, k=0):
    return b.get('fx_a', side, k, eid)


# ═════════ 镇世·乔特鲁德 ═════════
def test_implemented():
    got = implemented(awakened=True)
    assert all(p in got for p in (DRAGON, GLORY, ANCIENT)), got
    for k in (1730, 2028, 2121, 2005, 1971):
        assert lib_sm_done(k)


def lib_sm_done(k):
    return any(int(r[14]) == k and r[27] for r in pet_table())


def test_1371():
    b = mk(0, [S((1371, 5))], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.hp(0) == 700 and b.hp(1) == 800
    b = mk(0, [S((1371, 5))], fsk=[nop()]); b.step(0, 0)                # 满体力不吸取
    assert b.hp(1) == 1000


def test_2361():
    b = mk(0, [S((2361, RAGE))], fsk=[nop()]); b.set_stages(1, [2, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0)[ATK] == 2 and b.stages(1)[ATK] == 0 and b.status(0, '狂暴') > 0
    b = mk(0, [S((2361, RAGE))], fsk=[nop()]); b.step(0, 0); assert b.status(0, '狂暴') == 0


def test_831():
    b = mk(0, [S((831, 20))], fsk=[nop()], stats=(800, 300, 200, 300, 200, 200)); b.step(0, 0)
    assert lost(b, 1) == 160                                            # 自身最大体力 800 的 20%


def test_2360():
    b = mk(0, [S((2360, 50))], fsk=[nop(), hit(100)]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1) == [0] * 6 and lost(b, 1) == 500                 # 消除成功：对手最大体力 50%
    hp = b.hp(1)
    b.step(N, 1)                                                        # 免疫下次对手攻击并附加免疫量的真实伤害
    assert lost(b, 0) == 0 and hp - b.hp(1) == base(100)
    b.step(N, 1); assert lost(b, 0) == base(100)                        # 只有 1 次
    b = mk(0, [S((2360, 50))], fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == 0      # 什么都没消掉
    b = mk(0, [S((2360, 50))], fsk=[nop()]); b.set('shield', 100, 1); b.set('cover', 100, 0); b.step(0, 0)
    assert b.get('shield', 1) == 0 and b.get('cover', 0) == 0 and lost(b, 1) == 500


def test_2365():
    b = mk(0, [S((2365,)), hit(100)], fsk=[nop()]); t0 = b.get('type', 1)
    b.op('count_fx', 0, 4011, 1); b.step(0, 0); assert b.fx_cnt(0, 4902) == 2    # 封属性让本次技能无效
    b.step(1, 0); assert b.get('type', 1) == tix(15) != t0 and b.fx_cnt(0, 4902) == 1     # 攻击时把对手系别变为龙系
    b.step(1, 0); assert not b.fx(0, 4902)
    b = mk(0, [S((2365,))], fsk=[nop()]); b.step(0, 0); assert not b.fx(0, 4902)  # 技能生效时不触发


def test_2365_dragon_revert():
    b = mk(0, [S((2365,)), hit(100)], fsk=[nop()], fteam=[0]); t0 = b.get('type', 1)
    b.op('count_fx', 0, 4011, 1); b.step(0, 0); b.step(1, 0); t1 = b.get('type', 1)
    assert t1 != t0
    b.step(N, 6); assert b.get('type', 1, 0) == t0                       # 下场后系别恢复


def test_1665():
    b = mk(0, [S((1665, 1, 20))], fsk=[nop()]); b.step(0, 0); assert b.stages(0) == [1] * 6
    b = mk(0, [S((1665, 1, 20))], fsk=[nop()], team=[0, 0, 0, 0, 0])
    for i in range(1, 6):
        b.set('dead', 1, 0, i); b.set_hp(0, 0, i)                        # 5 只阵亡 → 100% 翻倍
    b.step(0, 0); assert b.stages(0) == [2] * 6


def test_1932():
    b = mk(0, [S((1932, 5, RAGE)), nop()], fsk=[nop()]); b.step(0, 0)
    b.op('inflict', 0, FEAR, 2); assert b.status(0, '害怕') == 0 and b.status(1, '害怕') > 0
    b.op('inflict', 0, RAGE, 2); assert b.status(0, '狂暴') > 0          # 除狂暴外
    for _ in range(3):
        b.step(1, 0)
    assert b.fx(0, 1932)                                                # 第 4 回合结束时还在
    b.step(1, 0); assert not b.fx(0, 1932)                              # 共 5 回合


def test_2222():
    b = mk(0, [hit(100, (2222, 20))], fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == base(100) * 120 // 100
    b.set_hp(1, 900); b.step(0, 0); assert 900 - b.hp(1) == base(100)


def test_964():
    b = mk(0, [S((964,))], fsk=[nop()]); b.set_stages(0, [1, 2, 0, -1, 4, 0]); b.step(0, 0)
    assert b.stages(0) == [2, 4, 0, -1, 6, 0]
    b = mk(0, [hit(100, (964,))], fsk=[nop()], fteam=[0]); b.set_stages(0, [1, 0, 0, 0, 0, 0]); b.set_hp(1, 10); b.step(0, 0)
    assert b.stages(0)[ATK] == 1                                        # 击败了对手不翻倍


def test_2358_2359():
    # 金祖/玄源阵亡后：对应技能不受 PP 限制；2358 无视对手能力提升，2359 无视对手攻击免疫
    b = mk(DRAGON, [hit(100, (2358,)), hit(100, (2359,)), nop()], adv=1, fsk=[nop(), S((570, 3))], fstats=FAST)
    b.step(0, 0); b.step(1, 0)
    for k in (0, 1):
        b.set('pp', 0, 0, -1, k)
    b.step(2, 0); assert 0 not in b.legal(0) and 1 not in b.legal(0)    # 两龙存活：受 PP 限制
    b.set('v', 1, 0, -1, 2); b.step(2, 0); assert 0 in b.legal(0) and 1 not in b.legal(0)
    b.set_stages(1, [0, 4, 0, 0, 0, 0]); b.set_hp(1, 1000); b.set('shield', 0, 1); b.step(0, 0)
    d1 = 1000 - b.hp(1)
    b.set('v', 0, 0, -1, 2); b.set_hp(1, 1000); b.set('pp', 5, 0, -1, 0); b.step(0, 0)
    assert d1 > (1000 - b.hp(1)) * 2                                    # 无视防御 +4
    b.set('v', 1, 0, -1, 1); b.step(2, 0); assert 1 in b.legal(0)
    b.set_hp(1, 1000); b.step(1, 1); assert b.hp(1) < 1000              # 对手挂免疫攻击仍然打中
    b.set('v', 0, 0, -1, 1); b.set_hp(1, 1000); b.set('pp', 5, 0, -1, 1); b.step(1, 1); assert b.hp(1) == 1000


def test_dragon_real_skills():
    b = mk(DRAGON, [38147, 29187, 29188, 38148, 34900], adv=1, fsk=[nop()], fteam=[0, 0])
    for a in (2, 1, 0, 3, 4):
        if a in b.legal(0):
            b.step(a, 0)


# ═════════ 圣光格劳瑞 ═════════
def test_994():
    b = mk(0, [S((994, 1, 3)), nop()], fsk=[nop(2)])
    b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.stages(1) == [0] * 6 and b.fx(0, 4904)
    b.step(1, 0); assert b.get('first') == 0 and not b.fx(0, 4904)        # 下 1 次技能 +3 > 对手 +2
    b.step(1, 0); assert b.get('first') == 1
    b = mk(0, [S((994, 1, 3))], fsk=[nop()]); b.step(0, 0); assert not b.fx(0, 4904)


def test_2549():
    sk = [S((2549, 100, PARA, 70), cat='物理', power=1)]
    b = mk(0, sk, fsk=[hit(100)]); b.step(0, 0)                          # 先出手 → 麻痹
    assert b.status(1, '麻痹') > 0 and lost(b, 0) == 0
    b = mk(0, sk, fsk=[hit(100)], fstats=FAST); b.step(0, 0)             # 后出手 → 未触发：当回合受到攻击伤害减 70%（对手已经打完）
    assert b.status(1, '麻痹') == 0 and b.fx_turns(0, 4905) <= 0
    b = mk(0, sk, fsk=[hit(100)]); b.op('turns_fx', 1, 48, 3); b.step(0, 0)     # 先出手但麻痹被免疫 → 未触发
    assert b.status(1, '麻痹') == 0
    assert lost(b, 0) == base(100) - base(100) * 70 // 100


def test_2550():
    b = mk(0, [S((2550, 1, 2)), hit(100)], fsk=[nop()])
    for n in (1, 2, 3):
        b.step(0, 0); assert fxa(b, 1, 4440) == n and not b.fx(0, 58)
    b.step(0, 0); assert fxa(b, 1, 4440) == 3 and b.fx(0, 58)            # 溢出
    for _ in range(2):
        b.set_hp(1, 1000); b.step(1, 0); assert lost(b, 1) == base(100) * 2
    b.set_hp(1, 1000); b.step(1, 0); assert lost(b, 1) == base(100)


def test_2553():
    kings = [DRAGON, COLD, ANCIENT, MAPLE, 0]
    b = Battle([spec(GLORY, adv=1, stats=ME, skills=[38472])] + [spec(p, stats=ME, adv=1) for p in kings], [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])])
    for i in (1, 2, 5):
        b.set_hp(0, 100, i)
    b.set('pp', 0, 0, 1, 0); b.set('dead', 1, 0, 4); b.set_hp(0, 0, 4)
    b.step(0, 0)
    assert b.get('dead', 0, 0) == 1                                      # 消耗 100% 体力
    assert b.fx_cnt(1, 4012) == 1                       # 对手下 1 次技能无效
    assert b.hp(0, 1) == 1000 and b.hp(0, 2) == 1000 and b.hp(0, 5) == 100   # 只恢复精灵王
    assert b.get('pp', 0, 1, 0) > 0
    assert b.get('dead', 0, 4) == 1                                      # 阵亡的不恢复
    # 精灵王计数：自身 + 未加入战斗的 4 只精灵王（含阵亡者不计入存活）不足 5，不发标记
    assert b.get('v', 0, 2, 0) == 0


def test_2553_marks():
    kings = [DRAGON, COLD, ANCIENT, GLORY, 0]
    b = Battle([spec(GLORY, adv=1, stats=ME, skills=[38472])] + [spec(p, stats=ME, adv=1) for p in kings], [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])])
    b.step(0, 0)
    assert b.get('dead', 0, 0) == 1                                      # 恰好 5 只：仍消耗 100%
    assert b.get('v', 0, 1, 1) == 1                                      # 龙王：金祖之龍
    assert b.get('v', 0, 2, 0) == 3                                      # 冰王 3 魄
    assert b.get('v', 0, 3, 0) == 5                                      # 古龙 5 威
    assert b.get('v', 0, 4, 0) == 6                                      # 圣逼 6 霆
    kings = [DRAGON, COLD, ANCIENT, GLORY, GLORY]
    b = Battle([spec(GLORY, adv=1, stats=ME, skills=[38472])] + [spec(p, stats=ME, adv=1) for p in kings], [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])])
    b.step(0, 0)
    assert b.hp(0) == 1 and b.get('dead', 0, 0) == 0                     # 高于 5 只：消耗至 1 点
    b = Battle([spec(GLORY, adv=1, stats=ME, skills=[38472]), spec(0, stats=ME)], [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])])
    b.step(0, 0); b.step(6, 11)                                          # 每场限 1 次（只有 1 次机会，第二只无法再用）
    assert b.get('act', 0) == 1


def test_2548():
    b = mk(0, [hit(1, (2548, 35, 35))], fsk=[nop()]); b.set_status(0, '中毒', 3); b.set_status(1, '烧伤', 3); b.set_hp(0, 500)
    b.step(0, 0)
    assert b.status(0, '中毒') == 0 and b.status(1, '烧伤') == 0
    assert b.get('true_taken', 1) >= 140 and b.get('pink_taken', 1) == 140  # 双防 400 的 35% 真伤；解除之后对手不处于异常，吸取同时触发（官方 2026-08-28）
    b = mk(0, [hit(1, (2548, 35, 35))], fsk=[nop()]); b.set_hp(0, 500); b.step(0, 0)
    assert b.get('pink_taken', 1) == 140                                  # 对手无异常 → 吸取
    assert b.get('true_taken', 1) == 0
    b = mk(0, [S((2550, 1, 2)), hit(1, (2548, 35, 35))], fsk=[nop()]); b.step(0, 0); b.set_status(1, '中毒', 3); b.set_hp(1, 1000); b.step(1, 0)
    assert b.get('pink_taken', 1) == 140 and b.get('true_taken', 1) >= 140    # 荣光之裁视为不处于异常：两项都拿到


def test_2552():
    b = mk(0, [S((2552, 30)), S((2550, 1, 2)), nop()], fsk=[nop()])
    b.step(1, 0); b.step(0, 0); assert b.fx(0, 4906)
    hp = b.hp(1); b.step(2, 0)
    assert not b.fx(1, 4440) and not b.fx(0, 4906)                        # 消耗 1 层荣光之裁
    assert hp - b.hp(1) == int(60 * lib.seer_type_mul(tix(80), b.get('type', 1)))   # 速度 200 的 30%，电·圣灵系直接伤害
    b = mk(0, [S((2552, 30)), nop()], fsk=[nop()]); b.step(0, 0); hp = b.hp(1); b.step(1, 0); assert b.hp(1) == hp   # 没有裁不附加


def tix(official):
    """属性官方编号在引擎里的下标：读一只该属性精灵的静态 type。"""
    who = {80: GLORY, 15: DRAGON}[official]
    return next(int(r[1]) for r in pet_table() if int(r[0]) == who)


def test_2551():
    b = mk(GLORY, [S((2551,), cat='物理', power=100), nop()], adv=1, fsk=[S((47, 3)), nop()], fteam=[0, 0])
    b.set_hp(1, 10); b.step(0, 1)
    assert b.get('v', 0, -1, 0) >= 1 and b.fx(0, 4907)                    # 获得 1 层神圣之霆
    b.step(N, 6)                                                          # 换上下一只
    b.step(1, 0); assert not b.fx(1, 47)                                  # 属性技能命中效果失效
    b.set('v', 0, 0, -1, 0); b.step(1, 0); assert b.fx(1, 47) and not b.fx(0, 4907)    # 神圣之霆减少后解除


def test_2551_next_only():
    b = mk(GLORY, [S((2551,), cat='物理', power=100), nop()], adv=1, fsk=[S((47, 3)), nop()], fteam=[0, 0])
    b.set_hp(1, 10); b.step(0, 1); b.step(N, 6); b.step(N, 7)             # 再换一只
    b.step(1, 0); assert b.fx(1, 47)


def test_glory_real_skills():
    b = mk(GLORY, [38471, 27066, 29412, 38472, 38473], adv=1, fsk=[hit(100), nop()], fteam=[0, 0])
    for a in (2, 0, 4, 1, 3):
        if not b.over and a in b.legal(0):
            b.step(a, 0)
        if b.get('phase') == 1:
            b.step(b.legal(0)[0], b.legal(1)[0])


# ═════════ 乔列尼德 ═════════
def test_2329():
    b = mk(ANCIENT, [S((2329,))], adv=1, fsk=[nop()])
    b.set_stages(1, [2, 0, 0, 0, 0, 0]); v0 = b.get('v', 0, -1, 0); b.step(0, 0)
    assert b.stages(0) == [2, 0, 0, 0, 0, 0] and b.stages(1)[ATK] == 2 and b.get('v', 0, -1, 0) >= v0 + 1
    # 能力总和不增加：按逆命之威层数附加荒古之慑
    b = mk(ANCIENT, [S((2329,))], adv=1, fsk=[nop()]); b.set('v', 3, 0, -1, 0); b.set_stages(0, [1, 1, 0, 0, 0, 0]); b.set_stages(1, [-1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(0) == [-1, 0, 0, 0, 0, 0] and fxa(b, 1, 4443) >= 3


def test_2332():
    b = mk(0, [S((2332, 2)), nop()], fsk=[nop()], fteam=[0]); b.set_status(0, '中毒', 3); b.step(0, 0)
    assert b.status(0, '中毒') == 0
    b.step(1, 0); assert 6 not in b.legal(1)
    b.step(1, 0); assert 6 in b.legal(1)
    b = mk(0, [S((2332, 2))], fsk=[nop()], fteam=[0]); b.step(0, 0); assert 6 in b.legal(1)


def test_2330():
    b = mk(0, [S((2330, 200)), nop(), S((29, 100))], fsk=[nop(), S((29, 50))])
    b.step(1, 0); b.step(0, 0); assert lost(b, 1) == 0                    # 上回合没有固定伤害
    b.step(2, 1)                                                          # 这回合双方固伤 100 + 50
    hp = b.hp(1); b.step(0, 0); assert hp - b.hp(1) == 300


def test_2358_free_from_first_turn():                               # 不需要先用过：PP 被清空后，玄源阵亡即可选
    b = mk(DRAGON, [hit(100, (2358,)), nop()], adv=1, fsk=[nop()]); b.set('pp', 0, 0, -1, 0); assert 0 not in b.legal(0); b.set('v', 1, 0, -1, 2); b.step(1, 0); assert 0 in b.legal(0); b.set_hp(1, 1000); b.step(0, 0); assert b.hp(1) < 1000


def test_1234():
    b = mk(0, [S((1234, 1)), nop()], fsk=[nop()]); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert not b.fx(1, 48) and b.stages(1) == [-1] * 6
    b = mk(0, [S((1234, 1))], fsk=[nop()]); b.step(0, 0); assert b.stages(1) == [0] * 6


def test_1930():
    for prio, hits in ((0, 1), (1, 2), (3, 4), (6, 5)):
        b = mk(0, [hit(20, (1930, 1, 1, 5), prio=prio)], fsk=[nop()]); b.step(0, 0)
        assert lost(b, 1) == base(20) * hits, (prio, lost(b, 1))


def test_2337():
    b = mk(0, [hit(250, (2337, 300, 3))], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, 0)
    assert base(250) > 300
    assert len(b.statuses(1)) == 3
    b = mk(0, [hit(100, (2337, 300, 3))], fsk=[nop()]); b.step(0, 0); assert b.get('status', 1, -1, 0) == 0 and not b.status(1, '中毒')


def test_793():
    b = mk(0, [hit(50, (793, 300, 2, 300)), nop()], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100)); b.step(0, 0)
    assert lost(b, 1) == base(50)
    for _ in range(2):
        hp = b.hp(1); b.step(1, 0); assert hp - b.hp(1) == 300
    hp = b.hp(1); b.step(1, 0); assert hp == b.hp(1)
    b = mk(0, [hit(250, (793, 300, 2, 300)), nop()], fsk=[nop()]); b.step(0, 0); assert not b.fx(0, 5524)            # 5524=X_PCTFIX（实现在 fx_e2.cpp）


def test_2331():
    b = mk(0, [hit(100, (2331,))], fsk=[S((570, 1))], fstats=FAST); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert lost(b, 1) == base(100) and not b.fx(1, 48)                    # 无视成功 → 消回合
    b = mk(0, [hit(100, (2331,))], fsk=[nop()]); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert b.fx(1, 48)                                                    # 对手没有免疫攻击


def test_1837():
    b = mk(0, [S((1837, 100, SUBMIT, 1))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '臣服') > 0 and b.stages(0) == [0] * 6
    b = mk(0, [S((1837, 100, SUBMIT, 1))], fsk=[nop()]); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert b.status(1, '臣服') == 0 and b.stages(0) == [-1] * 6


def test_2334():
    b = mk(0, [hit(50, (2334, 1), crit=16), nop()], fsk=[hit(100), nop()])
    b.step(0, 1); b.step(1, 0); assert lost(b, 0) == 0                    # 下 1 回合免疫攻击
    b.step(1, 0); assert lost(b, 0) == base(100)
    b = mk(0, [hit(50, (2334, 1)), nop()], fsk=[hit(100), nop()]); b.step(0, 1); b.step(1, 0); assert lost(b, 0) == base(100)


def test_2333():
    b = mk(0, [hit(100, (2333, 45, 45))], fsk=[nop()]); b.set_hp(0, 200); b.step(0, 0)
    assert b.hp(0) == 200 + 800 * 45 // 100
    b = mk(0, [hit(100, (2333, 45, 45)), S((2329,))], fsk=[nop()], fteam=[0]); b.set_hp(0, 200); b.set_hp(1, 10)
    b.op('count_fx', 1, 4443, 1, 0); b.step(0, 0)
    assert b.get('hpmax', 0) == 1000 and b.hp(0) == 1000                  # 击败：恢复全部体力
    b = mk(ANCIENT, [hit(100, (2333, 45, 45)), S((2329,))], adv=1, fsk=[nop()], fteam=[0]); b.set('v', 2, 0, -1, 0); b.step(1, 0)
    n = fxa(b, 1, 4443); assert n >= 2
    b.set_hp(0, 200); b.set_hp(1, 10); b.step(0, 0)
    n += 1                                                                # 本次行动后魂印又附加 1 层
    assert b.get('hpmax', 0) == 1000 + 45 * n and b.hp(0) == 1000 + 45 * n


def test_ancient_real_skills():
    b = mk(ANCIENT, [38074, 25892, 29142, 38075, 38076], adv=1, fsk=[hit(100), nop()], fteam=[0, 0])
    for a in (2, 0, 3, 4, 1, 2):
        if not b.over and a in b.legal(0):
            b.step(a, 0)
        if b.get('phase') == 1:
            b.step(b.legal(0)[0], b.legal(1)[0])


# ═════════ 冰魄·柯尔德 ═════════
def test_747():
    b = mk(0, [S((747, 1))], fsk=[nop()], fstats=FAST); b.set_stages(0, [0, -1, 0, 0, 0, 0]); b.step(0, 0); assert b.get('first') == 0
    b = mk(0, [S((747, 1))], fsk=[nop()], fstats=FAST); b.step(0, 0); assert b.get('first') == 1


def test_2268():
    far = (30000, 300, 200, 300, 200, 100)
    sk = [hit(1, (2268, 90, 50, 10)), hit(1, (2266, 15))]
    b = mk(0, sk, fsk=[nop()], fstats=far); b.step(0, 0); assert lost(b, 1) == base(1) * 90      # 每一击都带“+2”（cv46281052，2026-02-27）
    b = mk(0, sk, fsk=[nop()], fstats=far); b.set_stages(0, [0, 0, 0, 1, 0, 0]); b.step(0, 0); assert lost(b, 1) == base(1) * 180
    b = mk(0, sk, fsk=[nop()], fstats=far)
    b.step(1, 0); assert fxa(b, 1, 4447) == 45                            # 攻击值 300 的 15%
    b.step(1, 0); assert fxa(b, 1, 4447) == 90
    b.set_hp(1, 30000); b.step(0, 0); assert lost(b, 1) == base(1) * 100  # 90 点肃霜 → 额外 10 次


def test_2266_cap():
    b = mk(0, [hit(1, (2266, 15))], fsk=[hit(500)], stats=(1000, 1000, 200, 300, 200, 400))
    b.step(0, 0)
    assert lost(b, 0) == 150                                              # 对手造成的技能伤害无法超过 150


def test_2143():
    b = mk(0, [S((2143,)), nop()], fsk=[nop()]); b.op('turns_fx', 1, 4004, 5, 3); b.step(0, 0); assert b.get('first') == 0
    b.step(1, 0); assert b.get('first') == 1


def test_914():
    b = mk(0, [S((914, FROST, 1, 100)), nop()], fsk=[S((48, 5)), nop()]); b.set_status(1, '冻伤', 3); b.step(0, 0)
    assert not b.fx(1, 48)
    b.step(1, 0); assert b.fx(1, 48)                                      # 只 1 回合
    b = mk(0, [S((914, FROST, 1, 100))], fsk=[S((48, 5))]); b.step(0, 0); assert b.fx(1, 48)


def test_2265():
    def run(n, fsk, pre=None):
        b = mk(COLD, [hit(100, (2265,))], adv=1, fsk=fsk, stats=ME, fstats=FAST)
        b.set('v', n, 0, -1, 0)
        if pre:
            pre(b)
        b.step(0, 0)
        return b
    down = lambda b: b.set_stages(0, [-2, 0, 0, 0, 0, 0])
    assert lost(run(0, [nop()], down), 1) == base(100, 150)
    assert lost(run(1, [nop()], down), 1) == base(100)                    # 无视自身能力下降
    sh = lambda b: b.set('shield', 5000, 1)
    assert lost(run(1, [nop()], sh), 1) == 0 and lost(run(2, [nop()], sh), 1) == base(100)
    cap = lambda b: b.op('count_fx', 0, 4447, -1, 10)
    assert lost(run(2, [nop()], cap), 1) == 10 and lost(run(3, [nop()], cap), 1) == base(100)


def test_cold_real_skills():
    b = mk(COLD, [37809, 26780, 28973, 37810, 37811], adv=1, fsk=[hit(100), nop()], fteam=[0, 0])
    for a in (3, 0, 4, 2, 1):
        if not b.over and a in b.legal(0):
            b.step(a, 0)
        if b.get('phase') == 1:
            b.step(b.legal(0)[0], b.legal(1)[0])


# ═════════ 枫眠 ═════════
def test_1730_round_start():
    b = mk(MAPLE, [hit(100), nop()], adv=1, fsk=[nop()]); b.step(0, 0)
    assert lost(b, 1) == base(100) * 2                                    # 对手无提升 → 必定致命
    b = mk(MAPLE, [hit(100), nop()], adv=1, fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.step(0, 0)
    assert b.stages(1) == [0] * 6 and b.status(1, '烧伤') > 0             # 消除成功 → 烧伤
    b = mk(MAPLE, [nop()], adv=1, fsk=[nop()]); b.set_stages(1, [1, 0, 0, 0, 0, 0]); b.op('turns_fx', 1, 48, 5); b.step(0, 0)
    assert b.status(1, '烧伤') == 0 and not b.fx(1, 48)                   # 烧伤未触发 → 消除回合类效果


def test_1730_battle_end():
    b = mk(MAPLE, [nop()], adv=1, fsk=[nop()]); b.set_hp(0, 400); pp = b.pp(1)[0]
    b.set_status(0, '中毒', 3); b.step(0, 0)
    assert b.pp(1)[0] == pp - 1 - 2                                       # 自身使用扣 1，魂印减 2
    assert b.log.count('恢复体力 300') == 1
    b = mk(MAPLE, [nop()], adv=1, fsk=[nop()]); b.set_hp(0, 400); pp = b.pp(1)[0]; b.step(0, 0)
    assert b.pp(1)[0] == pp - 1 and b.hp(0) == 400


def test_1731_can_be_dispelled():                                        # 2026-12-28 实战：消除回合类效果能消掉它，之后不再扣血扣 PP
    b = mk(0, [S((1731, 3, 300, 1)), nop()], fsk=[nop(), S((973, 0, 22))], fstats=(3000, 300, 200, 300, 200, 100))
    b.set_stages(0, [-1, 0, 0, 0, 0, 0]); b.step(0, 0); assert b.fx(0, 1731) and lost(b, 1) == 300
    b.step(1, 1); assert not b.fx(0, 1731) and lost(b, 1) == 300


def test_1731():
    b = mk(0, [S((1731, 3, 300, 1)), nop()], fsk=[nop()], fstats=(3000, 300, 200, 300, 200, 100))
    b.set_stages(0, [-1, 0, 0, 0, 0, 0]); pp = b.pp(1)[0]; b.step(0, 0)
    assert lost(b, 1) == 300 and b.pp(1)[0] == pp - 2
    for k in (2, 3):
        b.step(1, 0); assert lost(b, 1) == 300 * k
    b.step(1, 0); assert lost(b, 1) == 900
    b = mk(0, [S((1731, 3, 300, 1))], fsk=[nop()]); b.step(0, 0); assert lost(b, 1) == 0     # 无异常无下降


def test_2025():
    b = mk(0, [S((2025,))], fsk=[nop()], fstats=FAST); b.step(0, 0); assert b.get('first') == 0
    b = mk(0, [S((2025,))], fsk=[nop()], fstats=FAST); b.set_status(0, '中毒', 3); b.step(0, 0); assert b.get('first') == 1


def test_2026():
    b = mk(0, [S((2026, 100, SLEEP))], fsk=[nop()]); b.step(0, 0); assert b.status(0, '睡眠') > 0
    b = mk(0, [S((2026, 100, SLEEP))], fsk=[nop()]); b.set_status(1, '中毒', 3); b.step(0, 0); assert b.status(0, '睡眠') == 0


def test_1632():
    b = mk(0, [S((1632, 200, 2, 200))], fsk=[nop()]); b.set_hp(0, 100); b.step(0, 0); assert lost(b, 1) == 200 and b.hp(0) == 300
    b = mk(0, [S((1632, 200, 2, 200))], fsk=[nop(), hit(10)]); b.set('pp', 1, 1, -1, 1); b.set_hp(0, 100); b.step(0, 0)
    assert lost(b, 1) == 400 and b.hp(0) == 500


def test_973():
    b = mk(0, [S((973, 100, ASH))], fsk=[nop()]); b.op('turns_fx', 1, 47, 5); b.step(0, 0)
    assert not b.fx(1, 47) and b.status(1, '焚烬') > 0
    b = mk(0, [S((973, 100, ASH))], fsk=[nop()]); b.step(0, 0); assert b.status(1, '焚烬') == 0


def test_2027():
    b = mk(0, [hit(100, (2027, 2)), nop()], fsk=[nop()], fteam=[0]); b.set_hp(1, 10)
    pp = b.get('pp', 1, 1, 0); b.step(0, 0); b.step(N, 6)
    assert b.get('pp', 1, -1, 0) == pp - 2 and not b.fx(0, 4912)


def test_maple_real_skills():
    b = mk(MAPLE, [33751, 26949, 28341, 36669, 36670], adv=1, fsk=[hit(100), nop()], fteam=[0, 0])
    for a in (2, 3, 0, 4, 1):
        if not b.over and a in b.legal(0):
            b.step(a, 0)
        if b.get('phase') == 1:
            b.step(b.legal(0)[0], b.legal(1)[0])


def test_2553_waiting_kings():                                         # “未加入战斗”看选人背包里另外 6 只（cv51772254）；出战的精灵王拿标记
    def go(kings, team):
        t = [spec(GLORY, adv=1, stats=ME, skills=[38472])] + [spec(p, stats=ME, adv=a) for p, a in team]; t[0][35] = kings + 1
        b = Battle(t, [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])]); b.step(0, 0); return b
    assert king(GLORY) and king(3941) and not king(3291) and not king(0)
    b = go(0, [(DRAGON, 1), (COLD, 1), (ANCIENT, 1), (GLORY, 1)]); assert b.get('dead', 0, 0) == 1 and b.get('v', 0, 2, 0) == 0          # 另外 6 只里没有精灵王：不发
    b = go(5, [(0, 0)]); assert b.hp(0) == 1                             # 6 只：消耗至 1 点
    b = go(4, [(3941, 1), (3740, 1), (3407, 1), (4676, 0)]); assert b.get('dead', 0, 0) == 1
    assert b.get('fx_a', 0, 0, 5204) == 5 and [b.get('fx_a', 0, k, 5201) for k in (0, 1)] == [8, 1] and b.get('v', 0, 3, 0) == 3 and b.fx_cnt(0, 4500) == 3


def test_2553_marks_others():                                          # 莱茵哈特 4 嶂、列奥尼达 5 晷、柯尔霍德 4 镜；莫妮卡下次出战带 5 道宁界之律
    kings = [3516, 4125, 3432, 3711, 0]
    b = Battle([spec(GLORY, adv=1, stats=ME, skills=[38472])] + [spec(p, stats=ME, adv=1) for p in kings], [spec(0, stats=FOE, skills=[custom_skill(0, '属性', 0, [])])])
    b.step(0, 0); assert [b.get('v', 0, i, 0) for i in (1, 2, 3)] == [4, 5, 4], [b.get('v', 0, i, 0) for i in range(6)]
    b.step(8 + 1, N); assert b.get('id', 0) == 3711 and b.get('w', 0, -1, 0) == 5
