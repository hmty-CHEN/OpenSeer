"""静态数据：精灵、技能名称与数值表，队伍描述与合法性检查。"""
import ctypes as C, functools, json
import numpy as np
from ._lib import ROOT, lib, N_PET, N_SKILL, N_TYPE, SPEC_N

ROSTER = json.loads((ROOT / 'gen' / 'roster.json').read_text())
PETS = {p['id']: p for p in ROSTER['pets']}                     # 精灵 id -> 名称、热度、默认配招、可选技能、魂印
SKILL_NAMES = {int(k): v for k, v in ROSTER['skill_names'].items()}   # 技能 id -> 名称
TYPES = ROSTER['types']                                                # 引擎系别下标 -> [官方编号, 名称]；0 为无系别
SKILL_INDEX = {int(k): v for k, v in ROSTER['skills'].items()}         # 技能 id -> 引擎下标


# 异常名称 -> 编号
ST = {n: i for i, n in enumerate('麻痹 中毒 烧伤 _3 寄生 冻伤 害怕 疲惫 睡眠 石化 混乱 衰弱 山神守护 易燃 狂暴 冰封 流血 _17 _18 瘫痪 失明 异常免疫 焚烬 诅咒 烈焰诅咒 致命诅咒 虚弱诅咒 感染 束缚 失神 沉默 臣服 凝滞 星赐 星哲 超频 沸涌 砥砺 星赎 神游 空定 狂信 雷解 渐冻 魇昧'.split())}
ST_CLASS = {n: '控制' for n in '麻痹 害怕 疲惫 睡眠 石化 冰封 瘫痪 焚烬 诅咒 感染 神游 空定 狂信'.split()} | {n: '弱化' for n in '中毒 烧伤 寄生 冻伤 混乱 衰弱 易燃 流血 失明 束缚 失神 沉默 臣服 凝滞 沸涌 魇昧'.split()}   # 其余为附属类；限制类是瘫痪、凝滞、魇昧


def by_name():
    """名称 -> id；重名时以手写实现的那只为准。"""
    return {p['name']: i for i, p in sorted(PETS.items(), key=lambda x: not x[1].get('tail'))}


@functools.cache
def tail_pets():
    """没有手写魂印的精灵 id（1.3.0）：真实系别、面板、技能，魂印和少数没实现的技能效果按原文拆出的条目近似执行，看不懂的部分不生效。"""
    return [i for i, p in PETS.items() if p.get('tail')]


@functools.cache
def soulmark_items():
    """{魂印编号: [[时机, 条件1, 参数, 条件2, 参数, 动作, a, b, 持续, 概率, 引用, 每次增加, 上限, 次数限制], ...]}，由 tools/soul_ir.py 从原文拆出，动作 127 为没看懂。已手写实现的魂印也有，供模型认效果用。"""
    return {int(k): v for k, v in json.loads((ROOT / 'gen/ir.json').read_text()).items()}


@functools.cache
def pet_table():
    """[N_PET,28]：id、属性下标、体力 攻 防 特攻 特防 速、5 个技能下标、魂印、觉醒魂印、魂印是否已实现；16 列起为觉醒形态：六项面板、5 个技能下标、魂印是否已实现。下标 0 为占位精灵。"""
    t = np.zeros((N_PET, 28), np.int32)
    for i in range(N_PET): lib.seer_pet_static(i, t[i].ctypes.data)
    return t


@functools.cache
def skill_table():
    """[N_SKILL,21]：id、类别(0物理 1特殊 2属性)、属性下标、威力、PP、命中、必中、先制、致命(n/16)、连击、效果数、9 个效果号、已实现效果数。下标 0 为空位。"""
    t = np.zeros((N_SKILL, 21), np.int32)
    for i in range(N_SKILL): lib.seer_skill_static(i, t[i].ctypes.data)
    return t


@functools.cache
def skill_effects():
    """[N_SKILL,9,5]：每个技能的效果组成，(效果号, 前 4 个参数)，空位效果号为 -1。"""
    t = np.zeros((N_SKILL, 9, 5), np.int32)
    for i in range(N_SKILL): lib.seer_skill_effects(i, t[i].ctypes.data)
    return t


@functools.cache
def type_chart(): return np.array([[lib.seer_type_mul(a, d) for d in range(N_TYPE)] for a in range(N_TYPE)], np.float32)


CNT_OPS = 'num on eq bit left ifleft since wait seg foeat foetime pos status subpp many drops shown skip'.split()      # 与 src/obs_cnt.h 的 CntOp 同序


@functools.lru_cache(None)
def counter_rows(id, suit=False):
    """魂印（suit=True 为套装）私有计数的说明表，每行 (槽, 换算方式, 参数, 名称)。槽 0-13 为 p.v、14-21 为 p.w，套装为 eq 下标；shown、skip 两种不占观测位。"""
    v = np.zeros(3, np.int32); s = C.create_string_buffer(256); n = lib.seer_counter(suit, int(id), -1, None, None, 0); out = []
    for k in range(n): lib.seer_counter(suit, int(id), k, v.ctypes.data, s, 256); out.append((int(v[0]), CNT_OPS[v[1]], int(v[2]), s.value.decode()))
    return tuple(out)


def counter_names(id, suit=False):
    """观测 sm_cnt 里该魂印各位的含义（suit=True：g 里套装 4 项的含义），按位置排列；没有计数的返回空表。"""
    return [r[3] for r in counter_rows(id, suit) if r[1] not in ('shown', 'skip')]


def implemented(level=1.0, awakened=False):
    """默认配招的效果实现比例 >= level 且魂印已实现（或没有魂印）的精灵 id，按热度排序。awakened=True 时按觉醒形态判断（没有觉醒形态的不列）。不含按原文条目执行的那批（见 tail_pets）。"""
    pt, st = pet_table(), skill_table(); out = []
    for r in pt[1:]:
        if PETS[int(r[0])].get('tail'): continue
        ks = [k for k in (r[22:27] if awakened else r[8:13]) if k]; tot = sum(int(st[k][10]) for k in ks); dn = sum(int(st[k][20]) for k in ks)
        bare = not awakened and not PETS[int(r[0])]['soulmark']                 # 本来就没有魂印的（雷神雷伊 2394）算魂印已完成
        if (bare or r[27 if awakened else 15]) and ks and dn >= level * tot: out.append(int(r[0]))
    return out


_T = ['', 'ELEM', 'HITRATE', 'CRIT', 'HARD', 'EVADE', 'TOUGH', 'KILL', 'REFILL', 'PASSIVE_ST', 'WEAKEN', 'BOOST', 'ABSORB', 'VOID', 'FLAT_PHY', 'FLAT_SPE', 'NOCRIT', 'STRONG_PHY', 'STRONG_SPE', 'ST_PHY', 'ST_SPE', 'THORNS', 'LEECH']   # 与 seer.h 的 enum Trait 同序
TRAITS = {n: _T.index('ELEM') | (i + 1) << 8 for i, n in enumerate('叶绿 流水 炎火 飞空 蓄电 机能 碎裂 平衡 冰霜 魔幻 战意 光环 黑夜 奇异 威严'.split())}   # 依次对应单属性 1～15
TRAITS |= {n: _T.index(k) | a << 8 for n, k, a in [('精准', 'HITRATE', 0), ('会心', 'CRIT', 0), ('坚硬', 'HARD', 0), ('回避', 'EVADE', 0), ('顽强', 'TOUGH', 0), ('瞬杀', 'KILL', 0), ('回神', 'REFILL', 0), ('带电', 'PASSIVE_ST', 0), ('高热', 'PASSIVE_ST', 2), ('冰冷', 'PASSIVE_ST', 5), ('阴森', 'PASSIVE_ST', 6),
    ('反抗', 'WEAKEN', 0), ('反驳', 'WEAKEN', 1), ('忽略', 'WEAKEN', 2), ('草率', 'WEAKEN', 3), ('慌张', 'WEAKEN', 4), ('反击', 'BOOST', 0), ('抵抗', 'BOOST', 1), ('反攻', 'BOOST', 2), ('坚韧', 'BOOST', 3), ('借风', 'BOOST', 4), ('吸收', 'ABSORB', 0), ('虚无', 'VOID', 0), ('强攻', 'FLAT_PHY', 0), ('强念', 'FLAT_SPE', 0), ('免爆', 'NOCRIT', 0),
    ('强袭', 'STRONG_PHY', 0), ('精神', 'STRONG_SPE', 0), ('颤栗', 'ST_PHY', 6), ('静电', 'ST_PHY', 0), ('火热', 'ST_SPE', 2), ('极寒', 'ST_SPE', 5), ('反弹', 'THORNS', 0), ('吸血', 'LEECH', 0)]} | {'乱舞': 0}      # 乱舞：多人模式的残余，早已没有实际效果，按白板处理


TZ = {'重伤': 401, '绝命': 402, '切割': 403, '守护': 404, '偷袭': 405, '抵挡': 406, '净化': 408, '强化': 410} | {n: 407 | s << 16 for n, s in zip('灼热 霜袭 毒攻 残忍 恐惧 困顿 操控 落石'.split(), (2, 5, 1, 0, 6, 8, 7, 9))} | {n: 409 | s << 16 for n, s in zip('灼烧 霜冻 毒伤 致麻 胆怯 睡意 致疲 致石'.split(), (2, 5, 1, 0, 6, 8, 7, 9))}   # 特质；净化、强化在 PVP 无效；致麻/致疲/致石 即官方的 麻痹/疲惫/石化（暴击时 5% 附加）
GEMS = {n: i for i, n in list(enumerate('冻伤 烧伤 中毒 速度 攻击 特攻 防御 特防 固伤 暴击 疲惫 麻痹 威力'.split(), 1)) + list(enumerate('活力维持 活力消耗 活力恢复 追命 逆命 绝命 失明 失神 冰封 焚烬 疾风 迅雷 真伤 真目 强能 感染 竭力 爆伤 秘咒 失力 活力保留 护盾回溯 护罩回溯'.split(), 101))}   # 宝石 -> 官方 category，一律按满级


def spec(pet=0, skills=None, stats=None, bonus=None, res=(), trait=0, trait_lv=0, adv=0, suit=0, title=0, gems=(), status_res=None, tz=0):
    """一只精灵的 36 个 int32。skills：最多 5 个技能 id（第 5 个为第五技能），缺省用默认配招；stats：体力 攻 防 特攻 特防 速，缺省用默认面板；
    bonus：在默认面板上再加的六项（刻印、称号、套装等，顺序同 stats）；res：暴击、固定、百分比、控制、弱化、全异常 抗性百分数；adv=1 使用觉醒（进阶）形态：魂印、种族值对应的面板、默认配招都换成觉醒版；觉醒魂印未实现的按普通形态。adv 再加 2 可卸下魂印。未收录的精灵 id 自动落到占位精灵。
    suit/title：套装、称号编号（全队以首发那只的为准；这里只带战斗内效果，面板加成见 gear.py）；gems：各技能位的宝石，名称或 category，空位给 0，如 ['威力', 0, '真伤']；status_res：单项异常抗性，如 {'麻痹': 55, '睡眠': 55}，最多 6 项；tz：特质名称或编号。"""
    v = np.zeros(SPEC_N, np.int32); v[0] = pet      # v[35] 只看首发那只：选人背包里没出战的精灵王数量+1（0=不知道），MatchEnv 会填
    if skills is not None:
        bad = [k for k in skills if k and int(k) not in SKILL_INDEX and not -109 < k < 0]; assert not bad, f'没有收录技能 {bad}'
        v[1:1 + len(skills)] = skills
    if stats is not None: v[6:12] = stats
    elif bonus is not None: r = pet_table()[lib.seer_pet_index(int(pet))]; v[6:12] = (r[16:22] if (adv & 1) and r[27] else r[2:8]) + np.asarray(bonus)
    for i, x in enumerate(res): v[12 + i] = x
    v[18], v[19], v[20] = TRAITS[trait] if isinstance(trait, str) else trait, trait_lv, adv
    v[21], v[22], v[34] = suit, title, TZ[tz] if isinstance(tz, str) else tz
    for i, g in enumerate(gems): v[23 + i] = GEMS[g] if isinstance(g, str) else g
    assert not status_res or len(status_res) <= 6, '单项异常抗性最多 6 种'
    for i, (k, x) in enumerate((status_res or {}).items()): v[28 + i] = (ST[k] if isinstance(k, str) else k) | x << 8
    return v


def king(pet): """是不是精灵王。"""; return bool(lib.seer_king(int(pet)))


def custom_skill(k, cat='属性', power=0, effects=(), prio=0, acc=100, must=True, crit=0, hits=1, type=0):
    """改写第 k 个（0-7）自定义技能，返回可用于 spec(skills=...) 的 id。effects：[(效果号, 参数...), …]，最多 6 个。整个进程共用，须在开局前定义。"""
    assert 0 <= k < 8 and len(effects) <= 6; i32 = lambda x: np.array(list(x) or [0], np.int32)
    v, e, n, a = i32([{'物理': 0, '特殊': 1, '属性': 2}[cat], type, power, prio, acc, must, crit, hits, len(effects)]), i32(x[0] for x in effects), i32(len(x) - 1 for x in effects), i32(y for x in effects for y in x[1:])
    assert lib.seer_def_skill(k, v.ctypes.data, e.ctypes.data, n.ctypes.data, a.ctypes.data); skill_table.cache_clear(); return -101 - k


def team(pets):
    """队伍：1-6 个精灵 id 或 spec()，第一只首发。返回 ([6,36] int32, 只数)。"""
    out = np.zeros((6, SPEC_N), np.int32); pets = list(pets); assert 1 <= len(pets) <= 6, '一队 1-6 只'
    for i, p in enumerate(pets): out[i] = p if isinstance(p, np.ndarray) else spec(p) if not isinstance(p, dict) else spec(**p)
    return out, len(pets)
