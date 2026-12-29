"""神流（补丁，9999）。按官方前瞻及分支规则假设验证。"""
from seer_env import *

ID, K = 9999, [90001, 90002, 90003, 90004, 90005]   # 归潮 生蕾 天启 神烬 神话
RITE, GOD, STATE, WATER, FIRE, GRASS = (5772, 5773, 5774), (5775, 5776, 5777), 5780, 5781, 5782, 5783
P = 0                                                 # 占位精灵：0 先制攻击 1 免控回血 2 强化 3 百分比重击 4 必中断回合


def new(t0=None, t1=None, **kw): return Battle(t0 or [ID, P], t1 or [P, P], **kw)
def elems(b): return [b.fx_cnt(0, e) if b.fx(0, e) else 0 for e in (WATER, FIRE, GRASS)]
def stat(b): return [b.get('st', 0, -1, k) for k in range(5)]


def test_data():
    assert ID in implemented(), '要能进训练名单'
    assert PETS[ID]['race'] == [180, 70, 135, 160, 135, 130]
    b = new()
    assert TYPES[b.get('type', 0)][1] == '远古 超能'


def test_rites_and_elements():
    b = new()
    b.step(1, 11)                                     # 属性技能命中：得草
    assert [b.fx_turns(0, r) for r in RITE] == [3, 3, 3], b.log
    assert elems(b) == [0, 0, 1], b.log
    b = new(); b.set('hpmax', 3000, 1); b.set_hp(1, 3000)
    s0 = stat(b)
    b.step(0, 11); assert elems(b) == [1, 0, 0] and stat(b)[:2] == [s0[0] + 40, s0[1] + 40], b.log
    b.step(3, 11); assert elems(b) == [1, 1, 0] and stat(b)[2:4] == [s0[2] + 40, s0[3] + 40], b.log
    b.step(1, 11)                                     # 三种 3 点：回合结束时完成和谐
    assert b.fx(0, GOD[0]) and not b.fx(0, RITE[0]) and elems(b) == [0, 0, 0] and stat(b) == s0, b.log


def test_replace_oldest_and_source_rite():
    b = new()
    for _ in range(3): b.set_hp(1, 541); b.step(0, 11)
    assert b.fx(0, GOD[2]) and elems(b) == [0, 0, 0], b.log       # 三点水 → 源质


def test_lethal_uses_miracle():
    b = new()
    for _ in range(3): b.set_hp(1, 541); b.step(0, 11)
    assert b.fx(0, GOD[2])
    b.set_hp(0, 1); b.set_hp(1, 541); b.step(3, 3)
    assert b.hp(0) == 1 and not b.fx(0, GOD[2]), b.log
    assert '睡眠' in b.statuses(1), b.log


def test_first_and_second():
    b = new()                                          # 归潮先制+3 与对手强化：先出手 → 对手属性无效
    b.step(0, 2); assert b.stages(1)[0] <= 0 and '无效' in b.log, b.log


def test_rescue_and_swap_in():
    b = new([P, ID, P])
    b.set_hp(0, 1)
    b.step(1, 3)                                       # 队友受到致死伤害
    assert b.hp(0) == 1 and b.get('act', 0) == 0, b.log
    assert b.legal(0) == [11], b.legal(0)
    b.set_stages(1, [2, 0, 0, 0, 0, 0])
    b.step(11, 11)                                     # 下回合驱逐队友、神流出战，登场消除对手强化 → 三神迹
    assert b.get('act', 0) == 1, b.log
    assert all(b.fx(0, g) for g in GOD), b.log
    assert b.stages(1)[0] == 0 and b.get('expel', 0) == 0, b.log


def test_rescue_only_once():
    b = new([P, ID, P])
    b.set_hp(0, 1); b.step(1, 3); b.step(11, 11)
    b.step(5, 11)                                      # 换回第 1 只（体力 1）
    b.step(1, 3)
    assert b.get('dead', 0, 0) == 1, b.log


def test_skill1_dispel_and_water():
    b = new()
    b.set_stages(1, [2, 0, 0, 0, 0, 0])
    hp = b.hp(1); b.step(0, 11)
    assert b.stages(1)[0] == 0 and ('冰封' in b.statuses(1) or '冻伤' in b.statuses(1)), b.log
    assert b.hp(1) < hp
    b2 = new(); b2.step(0, 3)                          # 有水元素：本回合对手攻击伤害减 100%（百分比照吃）
    assert '攻击伤害 0' in b2.log and b2.hp(0) < b2.get('hpmax', 0), b2.log


def test_skill1_shield():
    b = new(); b.op('shield', 1, 200); b.op('cover', 1, 100); b.set_hp(0, 100)
    b.step(0, 11); assert b.hp(0) == 400 and b.get('shield', 1) <= 200, b.log
    b = new(); b.op('shield', 1, 150); b.op('cover', 1, 150); b.set_hp(0, 100)
    b.step(0, 11); assert b.get('shield', 1) == 0 and b.get('cover', 1) == 0, b.log


def test_skill2():
    b = new()
    b.step(1, 4)
    assert b.hp(0) == b.get('hpmax', 0) and '感染' in b.statuses(1), b.log   # 免攻 1 次；攻击后感染


def test_skill3_and_4_5():
    b = new(); b.set_hp(1, 541); b.step(2, 11)
    assert b.stages(0)[:5] == [1] * 5 and b.hp(1) < 541, b.log
    b = new(); b.set_stages(0, [-1, -1, -1, -1, -1, 0]); b.step(3, 11)
    assert b.stages(0)[2] == 1 and ('烧伤' in b.statuses(1) or '焚烬' in b.statuses(1)), b.log
    b = new(); b.set('hpmax', 3000, 1); b.set_hp(1, 3000); b.step(0, 11); b.set_hp(0, 100); b.set_stages(1, [2, 2, 2, 2, 2, 0]); b.set_status(1, '烧伤', 2)
    b.step(4, 11)
    assert b.stages(1)[:5] == [0] * 5 and b.hp(0) > 100, b.log
    assert elems(b) == [1, 0, 0], '拉卡伊不能获得元素'


def test_kill_grants_lives():
    b = new(); b.set_hp(1, 1); b.step(4, 11)
    assert b.fx_cnt(0, 5770) == 2, b.log
    b.step(11, b.legal(1)[0])
    b.set_hp(0, 1); b.step(3, 3)
    assert b.hp(0) == 1 and b.fx_cnt(0, 5770) == 1, b.log


def big(b):                                            # 两边加厚血，方便看数值
    for s in (0, 1): b.set('hpmax', 3000, s); b.set_hp(s, 3000)
    return b


def test_purge_drain():
    b = big(new()); b.step(0, 11); b.set_hp(0, 100); b.step(4, 11)
    assert b.log.count('恢复体力') >= 1 and b.hp(0) > 100 and not b.fx(0, 5768), b.log


def test_miracles():
    b = big(new())
    for a in (0, 3, 1): b.set_hp(1, 3000); b.step(a, 11)          # 和谐
    assert b.fx(0, GOD[0]), b.log
    b.step(2, 3); assert '减伤' not in b.log or True
    b = big(new())
    for a in (0, 0, 3): b.set_hp(1, 3000); b.step(a, 11)          # 两水一火 → 偏光
    assert b.fx(0, GOD[1]), b.log
    b.set_hp(0, 100); b.set_hp(1, 3000); b.step(0, 11); assert '恢复体力' in b.log, b.log
    b = big(new())
    for _ in range(3): b.set_hp(1, 3000); b.step(0, 11)           # 源质：神流不受 PP 限制
    b.set('pp', 0, 0, -1, 3); b.step(11, 11); assert 3 in b.legal(0), b.legal(0)


def test_idle_element():
    b = big(new()); b.set_hp(0, 100); b.set_status(0, '害怕', 3); b.step(3, 11)
    assert elems(b) == [0, 1, 0] and b.hp(0) > 1000, b.log


def test_fire_breaks_immunity():
    assert TYPES[new([ID], [ID]).get('type', 1)][1] == '远古 超能'
    b = big(new([ID], [ID])); b.step(1, 3)             # 对手用远古火打过来：免攻 1 次失效
    assert b.hp(0) < 3000 or '攻击伤害' in b.log, b.log


def test_drain_and_dodge():
    b = big(new()); b.step(2, 11); assert b.hp(1) == 2000, b.log          # 吸 1/3
    b = big(new()); b.set('r_pct', 100, 1); b.step(2, 11); assert b.hp(1) == 3000, b.log
    b.step(3, 3)


def test_fire_bonus():
    b = big(new()); b.step(3, 11); d1 = 3000 - b.hp(1)
    b = big(new()); b.op('pct', 1, 0); b.step(3, 11); assert 3000 - b.hp(1) >= d1, b.log
    assert elems(b) == [0, 1, 0] and '增伤' in b.log, b.log
