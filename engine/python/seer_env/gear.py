"""养成与装备：按性格、学习力、刻印、套装、称号、目镜算面板，并生成实战配置的 spec。

面板 = floor((种族值×2 + 天赋 + 学习力/4 + 5) × 性格)（体力为 +110、不吃性格）+ 刻印 + 战队 + 年费 + 称号 + 目镜 + 套装固定值，再乘套装百分比，最后加体力药剂 20。
核对过的实例：天堂极龙兽 3 个 135 体力刻印、晨曦+神话+漫游者-AH 为 1249，换圣芒佑界为 1289（配置记录第 67 期）；套装百分比的先后顺序只有社区口径，没有实测。
六维顺序一律为 体力 攻击 防御 特攻 特防 速度。"""
import functools, json, math, re
import numpy as np
from ._lib import ROOT
from .data import by_name, GEMS, PETS, ST_CLASS, TRAITS, spec
from .moves import check_moves, default_moves, is_stone, random_moves, to_move

_G = json.loads((ROOT / 'gen' / 'gear.json').read_text())
SUITS = {v['name']: int(k) for k, v in _G['suits'].items()}                  # 套装名 -> 编号
SUIT_INFO = {int(k): v for k, v in _G['suits'].items()}
TITLES = {k: v['id'] for k, v in _G['titles'].items()}                      # 称号名 -> 编号
TITLE_INFO = {v['id']: v | {'name': k} for k, v in _G['titles'].items()}
VISORS, MARKS = _G['visors'], _G['marks']                                    # 目镜、腰带；刻印（满级值，已含隐藏属性）
DIM = ['体力', '攻击', '防御', '特攻', '特防', '速度']
_N = '孤独12 固执13 调皮14 勇敢15 大胆21 顽皮23 无虑24 悠闲25 保守31 稳重32 马虎34 冷静35 沉着41 温顺42 慎重43 狂妄45 胆小51 急躁52 开朗53 天真54'
NATURES = {x[:-2]: (int(x[-2]), int(x[-1])) for x in _N.split()} | {'认真': (0, 0)}      # 性格 -> (提升项, 降低项)
TEAM, YEAR, POTION = (30, 15, 15, 15, 15, 10), (10,) * 6, 20                # 满级战队、年费、体力上限药剂
ALIAS = {'晨曦': '晨曦之星战甲', '圣芒': '圣芒佑界套装', '影翼': '影翼裁决', '天光': '天光云影战甲', '时空': '时空战甲套装', '毒液': '毒液战甲', '皇御': '皇御神临战甲', '胜天': '胜天之命战甲', '御风': '御风套装', '腐蚀者': '腐蚀者套装', '永夜': '永夜玄铠', '耀世': '耀世战铠', '苍星': '苍星战甲', '空元': '空元战甲'}


def suit_id(x): return x if isinstance(x, (int, np.integer)) else SUITS[ALIAS.get(x, x)] if x else 0
def title_id(x): return x if isinstance(x, (int, np.integer)) else TITLES[x] if x else 0


def race(pet, adv=0):
    """种族值六维。未收录的精灵按占位精灵。"""
    p = PETS.get(pet) or PETS[0]; return (p['race_adv'] if (adv & 1) and p['race_adv'] else p['race'])


def six(x, fill=0):
    """六维写法统一成长度 6 的列表：数字（全部相同）、{'攻击': 0}（没写的取 fill）、六个数。"""
    v = [int(x)] * 6 if isinstance(x, (int, np.integer)) else [int(x.get(k, fill)) for k in DIM] if isinstance(x, dict) else [int(k) for k in x] or [fill] * 6
    assert len(v) == 6 and (not isinstance(x, dict) or set(x) <= set(DIM)), f'六维写法有误：{x}'; return v


def panel(pet, nature='认真', ev=(), marks=(), suit=0, title=0, visor='', adv=0, race_=None, iv=31):
    """满级六维面板（开战前；个别魂印在开战时还会再改，见 battle_panel）。nature 为性格名；ev 学习力，如 {'攻击': 254, '体力': 252}；iv 天赋（个体值），默认全 31，可写 {'速度': 0} 只改一项；
    marks 为刻印名列表（或六维数组）；suit/title/visor 为名称或编号。"""
    r = race_ or race(pet, adv); e, g = six(ev), six(iv, 31); assert max(e) <= 255 and min(e) >= 0 and sum(e) <= 510, '学习力单项不超过 255、总和不超过 510'; assert 0 <= min(g) and max(g) <= 31, '天赋为 0～31'
    up, dn = NATURES[nature]; v = [r[0] * 2 + g[0] + e[0] / 4 + 110] + [(r[i] * 2 + g[i] + e[i] / 4 + 5) * (1.1 if i == up else .9 if i == dn else 1) for i in range(1, 6)]
    v = [math.floor(x + 1e-9) for x in v]; s = SUIT_INFO.get(suit_id(suit)); t = TITLE_INFO.get(title_id(title)); add = [TEAM, YEAR] + [MARKS[m]['stat'] if isinstance(m, str) else m for m in marks]
    if t: add.append(t['fix'])
    if visor and (not s or s['visor']): add.append(VISORS[visor]['fix'])                                                     # 五件套自带目镜位，不能另配
    if s: add.append(s['fix'])
    pct = [(s['pct'][i] if s else 0) + (VISORS[visor]['pct'][i] if visor and (not s or s['visor']) else 0) for i in range(6)]
    return [math.floor((v[i] + sum(a[i] for a in add)) * (100 + pct[i]) / 100 + 1e-9) + (POTION if i == 0 else 0) for i in range(6)]


USER_BUILDS = ROOT / 'my_builds.json'                                         # 手动配置：{"精灵 id 或名称": {nature, ev, iv, marks, trait, gems, status_res, res, skills、skills_adv（觉醒形态）…}}，写到的项覆盖默认


@functools.cache
def _builds():
    f = ROOT / 'gen' / 'builds.json'; b = {int(k): v for k, v in json.loads(f.read_text()).items()} if f.exists() else {}
    for v in b.values(): v['gems'] = dict(list((v.get('gems') or {}).items())[:3]) or None                                # 记录里第 4 颗是“或者”的另一种配法，每个刻印只有 1 颗
    return b


@functools.cache
def user_builds():
    """my_builds.json 里的手动配置。改了文件后调用 user_builds.cache_clear()。"""
    if not USER_BUILDS.exists(): return {}
    by = by_name(); out = {}
    for k, v in json.loads(USER_BUILDS.read_text()).items():
        if k.startswith('_'): continue
        i = int(k) if k.isdigit() else by.get(k); assert i in PETS, f'my_builds.json：没有收录 {k}'
        bad = set(v) - BUILD_KEYS; assert not bad, f'my_builds.json：{k} 的 {bad} 不是可配置的项，可用 {sorted(BUILD_KEYS)}'; out[i] = v
    return out


BUILD_KEYS = {'nature', 'ev', 'iv', 'marks', 'trait', 'trait_lv', 'gems', 'status_res', 'res', 'skills', 'skills_adv', 'tz', 'source'}


def own_mark(pet):
    """该精灵总和最高的专属刻印，没有则 ''。"""
    c = [(sum(m['stat']), n) for n, m in MARKS.items() if pet in m['pets']]; return max(c)[1] if c else ''


# ───── 刻印：规则、三档、按用途挑 ─────
def check_marks(marks, pet=None):
    """刻印携带规则：最多 3 个，同系列最多 2 个，专属最多 1 个且只能给对应精灵。合规返回 ''，否则返回原因。"""
    n = [m for m in marks if isinstance(m, str)]; miss = [m for m in n if m not in MARKS]
    if miss: return f'没有这些刻印：{miss}'
    if len(marks) > 3: return '最多 3 个刻印'
    own = [m for m in n if MARKS[m]['pets']]; ser = [MARKS[m]['class'] or m for m in n if not MARKS[m]['pets']]
    if len(own) > 1: return '专属刻印最多 1 个'
    if own and pet is not None and pet not in MARKS[own[0]]['pets']: return f'{own[0]} 不能给这只精灵'
    return next((f'{s} 最多 2 个' for s in ser if ser.count(s) > 2), '')


TIERS = ('标准', '高配', '顶配')       # 标准：两个同款圣战 α + 专属或 V8（总和 240 上下；配置记录第 64～68 期 17 只里 15 只这样搭）；高配：总和不超过 265 的都可用（和平星、赫星千年、群星、K13 等限定）；顶配：不限（赤洲龙子、黄金残影、铠甲勇士 280，螭吻、帝皇·无极 310）
STYLES = {                             # 用途 -> (学习力, 性格提升项, 刻印偏重)；主 = 主攻。写法取自配置记录第 64～68 期的常见刷法
    '攻体': ({'主': 254, '体力': 252, '速度': 4}, '主', '体'), '攻速': ({'速度': 254, '主': 252, '体力': 4}, '速度', '速'), '速体': ({'速度': 254, '体力': 252, '主': 4}, '速度', '速'), '爆攻': ({'主': 254, '速度': 252, '体力': 4}, '主', '攻'),
    '物盾': ({'防御': 254, '体力': 252, '特防': 4}, '防御', '体'), '特盾': ({'特防': 254, '体力': 252, '防御': 4}, '特防', '体'), '双防': ({'防御': 254, '特防': 252, '体力': 4}, '防御', '盾')}
_W = {'体': (1, .8, .5, .5, .4), '速': (.4, .8, .4, .4, 3), '攻': (.4, 3, .4, .4, .6), '盾': (.7, .3, 1.5, 1.5, .2), '压防': (.5, .9, -1.2, -1.2, .9), '总': (1, 1, 1, 1, 1)}      # 挑刻印时各项的权重：体力 主攻 防御 特防 速度；'总' 连副攻一起算
LOWDEF_PETS = {3056, 3512, 3637}        # 靠挨高伤触发魂印的精灵（圣甲·盖亚、帝皇之御、不灭地威·萨瑞卡）：刻印要不带双防的二角、三角款（cv54177347）
SUM_PETS = {4661}                      # 开战时六项都变成总和一半的精灵（无为觉者）：只看刻印总和


@functools.cache
def best_marks(pet, role='体', tier='标准', phys=True):
    """在某一档里按用途挑 3 个刻印（遵守携带规则）。role：体、速、攻、盾、总。"""
    assert tier in TIERS; w = _W[role]; w6 = (w[0], w[1] if phys else 0, w[2], 0 if phys else w[1], w[3], w[4]) if role != '总' else (1,) * 6
    val = lambda m: sum(a * b for a, b in zip(w6, m['stat'])); top = lambda f: min(((-val(m), n) for n, m in MARKS.items() if f(m)), default=(0, ''))[1]
    if role == '压防': cap = {'标准': 240, '高配': 265, '顶配': 9999}[tier]
    if tier == '标准' and role != '压防': a = top(lambda m: m['class'] == '巅峰圣战系列' and not m['pets']); return [a, a, top(lambda m: pet in m['pets']) or top(lambda m: m['class'] == 'V8系列')]
    c = sorted(((val(m), n) for n, m in MARKS.items() if (pet in m['pets'] if m['pets'] else tier == '顶配' or sum(m['stat']) <= 265) and (role != '压防' or sum(m['stat']) <= cap)), key=lambda x: (-x[0], x[1])); out = []
    for _, n in c:                                                            # 同系列 2 个、专属 1 个的限制互不交叉，按分数从高到低依次取就是最优
        while len(out) < 3 and not check_marks(out + [n], pet): out.append(n)
        if len(out) == 3: break
    return out


def is_phys(pet, adv=0): r = race(pet, adv); return r[1] >= r[3]
def _nature(up, phys):
    i = DIM.index(up); return next(n for n, (a, b) in NATURES.items() if a == i and b == (3 if phys else 1))             # 降低用不到的那项攻击


def style_of(b):
    """由学习力反推用途（配置记录里给了刷法的精灵）。"""
    e = dict(b['ev']); g = lambda k: e.get(k, 0)
    return '双防' if g('防御') > 200 and g('特防') > 200 else '物盾' if g('防御') > 200 else '特盾' if g('特防') > 200 else ('速体' if g('体力') > 200 else '攻速') if g('速度') > 200 else '攻体'


# 必定变威力的效果：连击（core.cpp combo，概率触发的 612 除外），以及 +0 层也算变威力的。威力宝石会被覆盖，不给它们配（作者 2026-05-04：6 级威力“除了变威力用不了”）
VARY = frozenset((31, 1108, 1141, 1172, 1454, 1500, 1546, 1577, 1666, 1685, 1795, 1863, 1930, 2268, 882, 1652, 2204, 2237, 2377))


@functools.lru_cache(None)
def _varied():
    from .data import skill_effects, skill_table
    st = skill_table(); return frozenset(np.flatnonzero((st[:, 1] < 2) & ((st[:, 9] > 1) | np.isin(skill_effects()[:, :, 0], list(VARY)).any(1))).tolist())


def is_varied(k):
    """这个攻击技能是不是必定变威力（吃不到威力宝石）。"""
    from .data import SKILL_INDEX
    return SKILL_INDEX[k] in _varied()


def default_gems(pet, skills, phys):
    """没有记录时的宝石：每个刻印 1 颗、共 3 颗，攻击技能给威力，剩下的给属性技能加主攻 +1（第五技能不能绑；技能石能不能绑没有资料，不绑）。"""
    from .data import SKILL_INDEX, skill_table
    st = skill_table(); skills = [k for k in skills[:4] if k and not is_stone(k)]; at = [k for k in skills if st[SKILL_INDEX[k]][1] < 2]; ab = [k for k in skills if st[SKILL_INDEX[k]][1] == 2]
    # 必定变威力的技能吃不到威力宝石，留空：89 局实战里对手这类技能 19 组有 16 组真伤为 0，猜别的宝石也没有依据
    # 威力 0 的攻击技能镶了威力宝石会按宝石威力打（ 156 点），但对手的梦觉星启三次只打 4、6、4，说明没镶，也留空
    return {k: '威力' for k in at[:3] if not is_varied(k) and st[SKILL_INDEX[k]][3] > 0} | {k: '攻击' if phys else '特攻' for k in ab[:3 - len(at[:3])]}


# 换宝石时的抽取权重，按配置记录第 64～68 期里“某技能绑某宝石”的次数定；攻略不推荐、没人用的给小概率。主攻 = 攻击+1 或 特攻+1
_GEM_ATK = '威力36 真伤8 强能6 爆伤6 追命3 绝命3 疾风2 麻痹1 疲惫1 迅雷1 竭力1 真目.5 秘咒.5 固伤.5 暴击.5 逆命.3 冰封.3 焚烬.3 感染.3 活力保留.3 失力.3 烧伤.2 冻伤.2 中毒.2 失明.1 失神.1 护盾回溯.3 护罩回溯.2 活力维持.2 活力消耗.2 活力恢复.1'
_GEM_ATTR = '主攻38 真目9 真伤8 麻痹6 疲惫6 秘咒2 护盾回溯2 冰封1.5 焚烬1.5 感染1.5 活力保留1.5 护罩回溯1 失力1 速度1 疾风1 迅雷1 活力维持.7 活力消耗.7 固伤.5 防御.4 特防.4 烧伤.3 冻伤.3 中毒.3 活力恢复.3 失明.2 失神.2'
_GEM_W = [[(m[1], float(m[2])) for m in re.finditer(r'(\D+?)(\.?\d[\d.]*)\s*', s)] for s in (_GEM_ATK, _GEM_ATTR)]


def random_gems(pet, skills, rng, adv=0, wild=0.):
    """给这套配招随机配 3 颗宝石（前四格、不含技能石），攻击技能优先；wild 为其中完全乱配的概率。返回 {技能 id: 宝石名}。"""
    from .data import SKILL_INDEX, skill_table
    st = skill_table(); ks = [k for k in skills[:4] if k and not is_stone(k)]; ks = [ks[i] for i in rng.permutation(len(ks))]; main = '攻击' if is_phys(pet, adv) else '特攻'; out = {}; odd = rng.random() < wild
    if rng.random() < .8: ks.sort(key=lambda k: st[SKILL_INDEX[k]][1] == 2)
    for k in ks[:3]:
        n, w = zip(*(q for q in _GEM_W[int(st[SKILL_INDEX[k]][1] == 2)] if q[0] != '威力' or not is_varied(k))); x = str(rng.choice(list(GEMS))) if odd else str(rng.choice(n, p=np.array(w) / sum(w))); out[k] = main if x == '主攻' else x
    return out


# —— 单项异常抗性：控制类 3 项＋弱化类 3 项，另有 5% 全抗 ——
# 升级表 resistance.json：每项从 5% 起，前 15 级每级 +1、后 15 级每级 +2，升满 50%。绿宝石共 200：一项升满花 180，余 20 只够另一项升到 13%。
# 面板数值含全抗的 +5（作者 2026-03-31），所以常见的是 55 / 18 / 10 / 10 / 10 / 10；配置记录里的 39 / 37 也正好花光 200。
RES_GEMS, RES_ALL = 200, 5
RES_FACE = [5 + RES_ALL + k + max(0, k - 15) for k in range(31)]                              # 各级的面板数值：10 … 55
RES_COST = [sum(2 * min(5, 1 + j // 6) for j in range(k)) for k in range(31)]                 # 升到该级共花多少绿宝石
RES_CTRL = (('睡眠', 5), ('害怕', 5), ('疲惫', 4), ('冰封', 3), ('麻痹', 3), ('焚烬', 1), ('空定', 1), ('石化', 1), ('瘫痪', .3), ('感染', .3), ('神游', .3), ('诅咒', .3))
RES_WEAK = (('烧伤', 5), ('冻伤', 4), ('中毒', 4), ('易燃', 2), ('失明', 2), ('混乱', 1), ('衰弱', 1), ('流血', 1), ('束缚', .5), ('寄生', .5), ('失神', .5), ('沉默', .5), ('臣服', .5), ('凝滞', .3), ('沸涌', .3))
# 权重没有统计数据：控制类看配置记录，弱化类看作者文章里出现的组合（冻伤/烧伤/中毒、冻伤/烧伤/易燃、烧伤/中毒/失明），其余给小概率


def res_cost(v):
    """面板数值 v（含全抗的 5 点）要花多少绿宝石；不是整级的按升到够为止算。"""
    return next((c for f, c in zip(RES_FACE, RES_COST) if f >= v), 10 ** 6)


def res_top(gems):
    """还剩这么多绿宝石时，一项最高能升到多少。"""
    return max(f for f, c in zip(RES_FACE, RES_COST) if c <= gems)


def full_res(sr):
    """把单项异常抗性补满 6 项（控制类 3、弱化类 3，控制类在前）。已写的不动；没写的从 10% 起，剩下的绿宝石加在补的第一项上。"""
    sr = {str(k): int(v) for k, v in (sr or {}).items()}; left = max(0, RES_GEMS - sum(res_cost(v) for v in sr.values())); out = {}
    for cls, pool in (('控制', RES_CTRL), ('弱化', RES_WEAK)):
        own = {k: v for k, v in sr.items() if ST_CLASS.get(k) == cls}; out |= own
        for k in [k for k, _ in pool if k not in own][:max(0, 3 - len(own))]: out[k] = res_top(left); left -= res_cost(out[k])
    return out if len(out) <= 6 else sr


def random_res(rng):
    """随机一套花光绿宝石的单项异常抗性：八成是一项满级，其余两项平分或随意分。"""
    pick = lambda pool: [str(k) for k in rng.choice([k for k, _ in pool], 3, replace=False, p=np.array([w for _, w in pool]) / sum(w for _, w in pool))]
    names = pick(RES_CTRL) + pick(RES_WEAK); lv = [0] * 6; u = rng.random(); w = np.array([.65, .13, .07, .1, .03, .02]); a, b = rng.choice(6, 2, replace=False, p=w); left = RES_GEMS
    if u < .8: lv[a] = 30
    elif u < .9: lv[a] = int(rng.integers(19, 28))
    else:
        for i in rng.permutation(np.repeat(np.arange(6), 30)):                                # 一级一级随机加，直到哪项都加不动
            c = RES_COST[lv[i] + 1] - RES_COST[lv[i]] if lv[i] < 30 else 10 ** 6
            if c <= left: lv[i] += 1; left -= c
    if u < .9: left -= RES_COST[lv[a]]; lv[b] = max(k for k in range(31) if RES_COST[k] <= left)
    return {n: RES_FACE[k] for n, k in zip(names, lv)}


def default_build(pet, adv=0, tier='标准', style=None, user=True):
    """一只精灵的培养配置：天赋、学习力、性格、刻印、特性、宝石、抗性。
    来源依次为：my_builds.json 里手动写的（user=False 时忽略）> 配置记录整理出的（gen/builds.json）> 通用规则（主攻 254/体力 252/另 4，主攻性格，坚硬）。
    tier 见 TIERS；style 见 STYLES，给了就按该用途重配学习力、性格和刻印。手动写的项任何档位、用途下都不改。"""
    phys = is_phys(pet, adv); main = '攻击' if phys else '特攻'; x = {k: v for k, v in (_builds().get(pet) or {}).items() if v}; me = user_builds().get(pet, {}) if user else {}
    b = {'nature': '固执' if phys else '保守', 'ev': {main: 254, '体力': 252, '速度': 4}, 'iv': 31, 'marks': None, 'trait': '坚硬', 'trait_lv': 5, 'gems': None, 'status_res': {'疲惫': 55, '睡眠': 18, '害怕': 10}, 'source': '通用规则'} | x
    if style: e, up, _ = STYLES[style]; b |= {'ev': {main if k == '主' else k: v for k, v in e.items()}, 'nature': _nature(main if up == '主' else up, phys)}
    role = '总' if pet in SUM_PETS else '压防' if pet in LOWDEF_PETS else STYLES[style or style_of(b)][2]
    if style or tier != '标准' or pet in SUM_PETS or (pet in LOWDEF_PETS and not x.get('marks')): b['marks'] = best_marks(pet, role, tier, phys)
    v8 = 'V8-05' if phys else 'V8-06'; b['marks'] = [own_mark(pet) or v8 if m == '专属' else m for m in b['marks'] or ['圣战之渊α' if phys else '圣战之鸿α'] * 2 + ['专属']]
    b |= {k: v for k, v in me.items() if v is not None}; b['tier'], b['style'] = tier, style or style_of(b)
    b['status_res'] = full_res(b['status_res'])
    if me: b['source'] = 'my_builds.json'
    why = check_marks(b['marks'], pet); assert not why, f'{PETS[pet]["name"] if pet in PETS else pet}：{why}'; return b


def loadout(pet, build=None, suit='晨曦', title='神话', visor='漫游者-AH', res=(35, 35, 35, 0, 0, 5), adv=0, skills=None, tier='标准', style=None, **kw):
    """一只精灵的实战 spec（36 个 int32）。配招不合游戏规则（学不会、第五技能放错位、重复、多颗技能石、未觉醒用进阶）时报错。build 覆盖 default_build 的各项：nature、ev、iv、marks、trait、gems（{技能 id: 宝石名}）、status_res、res、skills（编号、名称或“火石-S-特殊”，见 moves.py）。套装按首发那只生效，全队应传同一套。"""
    b = default_build(pet, adv, tier, style) | (build or {}); p = PETS.get(pet) or PETS[0]; own = skills if skills is not None else (b.get('skills_adv') if adv & 1 else None) or b.get('skills')
    sk = [to_move(pet, k, adv) for k in own or default_moves(pet, adv)]; why = check_moves(pet, sk, adv) if own else ''; assert not why, f"{p['name']} 配招不合规：{why}"
    g = default_gems(pet, sk, is_phys(pet, adv)) if b['gems'] is None else b['gems']; assert len(g) <= 3, f"{p['name']} 配了 {len(g)} 颗宝石，三个刻印最多 3 颗"; gems = [g.get(k, g.get(str(k), 0)) for k in sk[:4]]                       # 第五技能不能绑刻印和宝石
    st = panel(pet, b['nature'], b['ev'], b['marks'], suit, title, visor, adv, iv=b['iv'])
    return spec(pet, sk if own else None, st, res=b.get('res') or res, trait=b['trait'] if b['trait'] in TRAITS else '坚硬', trait_lv=b['trait_lv'], adv=adv, suit=suit_id(suit), title=title_id(title), gems=gems, status_res=b['status_res'], tz=b.get('tz', 0), **kw)


def battle_panel(pet, **kw):
    """开战后的六维（体力为上限）。个别精灵的魂印在开战时会拿面板再算一次，刻印、战队、称号、套装都已计入：无为觉者六项变成总和的一半、天堂极龙兽把 20% 体力上限加到其他能力值、玄武把双防的 15% 加到速度以外的能力值等。
    kw 同 loadout。"""
    from .debug import Battle
    b = Battle([loadout(pet, **kw)], [0]); return [b.get('hpmax', 0)] + [b.get('st', 0, -1, k) for k in range(5)]


# 随机配置用的候选：特性取配置记录里反复出现的（2025-06 之后瞬杀被多只精灵针对，只给小概率）
_TR0 = (('精准', .04), ('反击', .03), ('反攻', .03), ('借风', .03), ('瞬杀', .03), ('会心', .01), ('回避', .01), ('顽强', .01), ('吸血', .01), ('?', .03))     # ? = 50 种里任取
_TR = {True: (('坚硬', .42), ('强袭', .35)) + _TR0, False: (('坚硬', .42), ('精神', .35)) + _TR0}


def random_build(pet, rng, adv=0, tiers=(.5, .3, .2), vary=.5, moves=.5, wild=0.):
    """随机培养配置（训练时让对战网络见过各种养成）。tiers 为三档概率；vary 为各项离开默认的概率；moves 为换招的概率（换法见 moves.random_moves，wild 为其中完全乱配的比例）。my_builds.json 手动写的项不变。"""
    tier = TIERS[rng.choice(3, p=np.asarray(tiers) / sum(tiers))]; style = list(STYLES)[rng.integers(len(STYLES))] if rng.random() < vary else None; b = default_build(pet, adv, tier, style); me = user_builds().get(pet, {})
    if 'trait' not in me and rng.random() < (max(vary, .6) if vary else 0): n, w = zip(*_TR[is_phys(pet, adv)]); t = str(rng.choice(n, p=np.array(w) / sum(w))); b['trait'] = str(rng.choice(list(TRAITS))) if t == '?' else t
    if 'status_res' not in me and rng.random() < (vary if pet in _builds() else max(vary, .7) if vary else 0): b['status_res'] = random_res(rng)   # 对手看得到抗性，多见些搭配
    key = 'skills_adv' if adv & 1 else 'skills'
    if key not in me and 'skills' not in me and rng.random() < moves: b[key] = random_moves(pet, rng, adv, base=[to_move(pet, k, adv) for k in b.get(key) or b.get('skills') or default_moves(pet, adv)], wild=wild)
    if 'gems' not in me and rng.random() < vary: b['gems'] = random_gems(pet, b.get(key) or b.get('skills') or default_moves(pet, adv), rng, adv, .1)
    return b


# 套装、称号、目镜的搭配和抽取权重。没有公开的使用率统计：主流是晨曦+神话+AH（配置记录第 60～68 期几乎全程使用），其余按专栏提及频度粗估
META_SUITS = [('晨曦', '神话', '漫游者-AH', 60), ('影翼', '星光之旅', '漫游者-AH', 10), ('天光', '神话', '漫游者-AH', 6), ('圣芒', '神话', '漫游者-AH', 6), ('时空', '神话', '漫游者-AH', 4), ('毒液', '神话', '漫游者-AH', 4), ('皇御', '神话', '漫游者-AH', 3), ('胜天', '神话', '漫游者-AH', 3), ('腐蚀者', '神话', '', 2), ('御风', '神话', '漫游者-AH', 2)]


def geared_teams(specs, n, seed=0, suits=META_SUITS, res=(35, 35, 35, 0, 0, 5), tiers=(1, 0, 0), vary=0., variants=8, moves=0., wild=0.):
    """把 random_teams 的结果换成实战配置：每队抽一套装备，每只用 default_build；已经指定的配招（extras）保留。返回新的 (specs, n)。
    tiers：标准、高配、顶配三档的概率（整队同档，模拟不同投入的玩家）；vary：各项培养离开默认的概率；variants：同一只在同一档、同一套装下准备几份随机配置轮流用；moves：换招的概率，wild：其中完全乱配的比例（见 moves.random_moves）。"""
    r = np.random.default_rng((seed, 7)); w = np.array([s[3] for s in suits], float); k = r.choice(len(suits), len(specs), p=w / w.sum()); tq = r.choice(3, len(specs), p=np.asarray(tiers, float) / sum(tiers)); out = specs.copy(); cache = {}
    for t in range(len(specs)):
        for i in range(6):
            x = specs[t, i]; q = (int(x[0]), int(x[20]), int(k[t]), int(tq[t]), tuple(int(v) for v in x[1:6]), int(r.integers(variants)) if vary or moves else 0)
            if q not in cache:
                s = suits[q[2]]; one = np.eye(3)[q[3]]; cache[q] = loadout(q[0], random_build(q[0], r, q[1], one, vary, moves, wild) if vary or moves else None, suit=s[0], title=s[1], visor=s[2], res=res, adv=q[1], tier=TIERS[q[3]], skills=q[4] if any(q[4]) else None)
            out[t, i] = cache[q]
    return out, n
