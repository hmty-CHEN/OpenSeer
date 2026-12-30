"""配招：可学技能名单、技能石、合法性检查、随机配招。
一只精灵带 5 个技能：前四位从可学普通技能（含特训，觉醒后含进阶）里任选，第五位从第五技能里选；前四位里最多一个可以换成技能石。"""
import numpy as np
from .data import PETS, ROSTER, SKILL_INDEX, SKILL_NAMES, TYPES

STONE0 = -20000; LEVELS = 'DCBAS'                                              # 威力 40/60/90/120/160，PP 30/25/15/5/2
PERFECT = ('普通', '专属', '攻击', '防御', '特攻', '特防', '速度', '命中')          # 0 = 没有隐藏效果；1 = 该系专属效果；2～7 = 15% 该项 +1
STONES = {(TYPES[t][1], m['level']): m for m in ROSTER['stones'] for t in range(1, len(TYPES)) if TYPES[t][0] == m['type']}      # (系别, 等级) -> 官方资料
STONE_TYPES = sorted({t for t, _ in STONES})
_BY = {m['id']: m for m in ROSTER['stones']}


def stone(type, level='S', cat='物理', perfect=0):
    """技能石的技能 id，可填进前四位任一格。type 系别名（只有单属性），level D C B A S，cat 物理或特殊（安装时自选），perfect 见 PERFECT（名称或 0～7；游戏里安装时随机决定是不是完美、是哪一种）。"""
    assert (type, level) in STONES, f'没有 {type}石-{level}'
    return STONE0 - (STONES[type, level]['id'] * 16 + {'物理': 0, '特殊': 8}[cat] + (PERFECT.index(perfect) if isinstance(perfect, str) else int(perfect)))


def is_stone(k): return k < STONE0
def move_name(k):
    """技能 id 的中文名，技能石写成“火石之力-S（特殊·完美速度）”。"""
    k = int(k)
    if is_stone(k): i, e = divmod(STONE0 - k, 16); return f"{_BY[i]['name']}（{'特殊' if e & 8 else '物理'}{'·完美' + PERFECT[e & 7] if e & 7 else ''}）"
    return '' if not k else SKILL_NAMES.get(k) or SKILL_NAMES.get(str(k)) or f'#{k}'


def learnable(pet, adv=0):
    """(前四位可选, 第五位可选)，都是技能 id。adv=1 为觉醒形态，多出进阶技能。"""
    p = PETS[pet]; return p['learn'] + (p['learn_adv'] if adv & 1 else []), p['fifths'] + (p['fifths_adv'] if adv & 1 else [])


def check_moves(pet, skills, adv=0):
    """配招合不合游戏规则，合规返回 ''，否则返回原因。0 为空位；占位精灵（id 0）和自定义技能（-101～-108）不检查。"""
    ks = [int(k) for k in skills]; four, five = learnable(pet, adv) if pet in PETS and pet else ((), ()); used = [k for k in ks if k]
    if len(ks) > 5: return f'最多 5 个技能，给了 {len(ks)} 个'
    for k in used:
        if k not in SKILL_INDEX: return f'没有收录技能 {k}'
    if len(set(used)) < len(used): return '技能重复：' + '、'.join(sorted({move_name(k) for k in used if used.count(k) > 1}))
    if sum(map(is_stone, used)) > 1: return '每只精灵最多一颗技能石'
    if not four: return ''
    p = PETS[pet]
    for i, k in enumerate(ks):
        if not k or -109 < k < 0: continue
        if is_stone(k):
            if i == 4: return '技能石只能放前四位'
        elif k in (five if i < 4 else four): return f"{move_name(k)} 是{'第五' if i < 4 else '普通'}技能，不能放第 {i + 1} 位"
        elif k not in (four if i < 4 else five): return f"{move_name(k)} 是进阶技能，要觉醒形态（adv=1）才能用" if k in p['learn_adv'] + p['fifths_adv'] else f"{p['name']} 学不会 {move_name(k)}（{k}）"
    return ''


def to_move(pet, x, adv=0):
    """技能 id、技能名称或“火石-S-特殊[-完美效果]”转成技能 id。同名技能取这只精灵学得会的那个。"""
    if not isinstance(x, str): return int(x or 0)
    if '石-' in x: t, *r = x.split('-'); return stone(t.removesuffix('石').removesuffix('石之力'), *r)
    four, five = learnable(pet, adv); o = [k for k in four + five if SKILL_NAMES[k] == x]; assert len(o) == 1, f"{PETS[pet]['name']} {'学不会' if not o else '有多个同名技能'} {x}{'：请写编号 ' + str(o) if o else ''}"; return o[0]


def _cat(k): from .data import skill_table; return int(skill_table()[SKILL_INDEX[k]][1])            # 0 物理 1 特殊 2 属性


def default_moves(pet, adv=0): p = PETS[pet]; return list(p['skills_adv'] if (adv & 1) and p['skills_adv'] else p['skills'])


def random_stone(pet, rng, phys=None):
    """随机一颗技能石：八成 S 级，一半按自身系别，类别按主攻，四成是完美的（其中三成专属效果，其余六种平分）。"""
    p = PETS[pet]; own = [t for t in p['type'].split('·') if t in STONE_TYPES]; t = own[rng.integers(len(own))] if own and rng.random() < .5 else STONE_TYPES[rng.integers(len(STONE_TYPES))]
    phys = p['race'][1] >= p['race'][3] if phys is None else phys; e = 0 if rng.random() >= .4 else 1 if rng.random() < .3 else int(rng.integers(2, 8))
    return stone(t, 'S' if rng.random() < .8 else 'A', '物理' if phys else '特殊', e)


FIRST = {2038, 2046}      # 1 号位放哪一招有讲究：梅赫维特主动切换上场时自动使用它，涂蝶按它的名字染幕


def random_moves(pet, rng, adv=0, base=None, swap=.35, fifth=.5, stones=.1, wild=0.):
    """在 base（缺省为推荐配招）上随机换招，结果一定合法。
    fifth：有备选第五技能时换掉的概率；swap：前四位再换一个的概率（换完一个后按同样概率继续，最多全换），候选是特训、进阶和高等级可学技能；stones：换上一颗技能石的概率；
    wild：完全随机的概率（前四位从全部可学技能里任抽，给探索用，大多偏弱）。原来带攻击技能的至少留一个攻击技能。"""
    p = PETS[pet]; ks = list(base or default_moves(pet, adv)); ks += [0] * (5 - len(ks)); four, five = learnable(pet, adv); had = any(k and _cat(k) < 2 for k in ks[:4]); keep = lambda i, k: not had or any(x and _cat(x) < 2 for x in ks[:i] + [k] + ks[i + 1:4])
    if five and len(five) > 1 and rng.random() < fifth: o = [k for k in five if k != ks[4]]; ks[4] = o[rng.integers(len(o))]
    if wild and rng.random() < wild:
        for _ in range(20):
            x = [four[i] for i in rng.permutation(len(four))[:4]]
            if not had or any(_cat(k) < 2 for k in x): ks[:4] = x + ks[len(x):4]; break
    else:
        pool = [k for k in p['alts'] + (p['alts_adv'] if adv & 1 else [])]
        for i in rng.permutation(4):
            if rng.random() >= swap: break
            o = [k for k in pool if k not in ks]; same = [k for k in o if ks[i] and (_cat(k) == 2) == (_cat(ks[i]) == 2)]; o = same if same and rng.random() < .75 else o; o = [k for k in o if keep(i, k)]
            if o: ks[i] = o[rng.integers(len(o))]
    if p['soulmark'] in FIRST and rng.random() < .5: i = rng.integers(1, 4); ks[0], ks[i] = ks[i], ks[0]
    if rng.random() < stones and not any(map(is_stone, ks)):
        at = [i for i in range(4) if ks[i] and _cat(ks[i]) < 2] or list(range(4)); ks[at[rng.integers(len(at))]] = random_stone(pet, rng)
    return ks
