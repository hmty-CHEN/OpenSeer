"""神流的实验性系别、技能和训练特征，编号仅用于模拟。"""
import json

TYPE_ID, TYPE_NAME, TYPE_PARTS = 227, '远古 超能', [18, 10]     # 游戏里还没有的系别组合
PET_ID, SM_ID = 9999, 2399
SK = [90001, 90002, 90003, 90004, 90005]
ST = dict(frost=5, freeze=15, poison=1, burn=2, ash=22, infect=27)

# 编号, 名称, 类别, 系别编号, 威力, PP, 必中, 先制, 效果
SKILLS = [
    (SK[0], '神海归潮', 0, 133, 130, 20, 0, 3, [(1138, [100, ST['frost'], 100, ST['freeze']]), (1398, [100, ST['freeze'], 100, ST['frost']]), (5752, []), (5753, [])]),
    (SK[1], '神木生蕾', 2, 8, 0, 5, 1, 1, [(48, [5]), (570, [1]), (5754, []), (5755, [4, ST['infect'], ST['poison']]), (5756, [4, ST['poison'], ST['infect']]), (5757, [])]),
    (SK[2], '神式天启', 2, 8, 0, 5, 1, 0, [(1344, [1]), (5760, [4]), (5762, [100, 50]), (5763, []), (843, [2, 2])]),
    (SK[3], '神烬讨邪', 1, 77, 220, 5, 1, 1, [(881, []), (1350, [1]), (5764, []), (5765, [])]),
    (SK[4], '拉卡伊神话', 1, TYPE_ID, 160, 5, 1, 0, [(699, []), (5766, []), (5767, []), (1767, []), (5768, [30]), (5769, [])]),
]


def chart(a_parts, d_parts, single):
    """双系克制倍率（与资料库里全部 19321 组一致）。single(a, d) 为单系对单系。"""
    def two(x, y):
        if x == 2 and y == 2: return 4
        if x == 0 or y == 0: return (x + y) / 4
        return (x + y) / 2
    if len(a_parts) == 1 and len(d_parts) == 1: return single(a_parts[0], d_parts[0])
    if len(a_parts) == 1: return two(single(a_parts[0], d_parts[0]), single(a_parts[0], d_parts[1]))
    if len(d_parts) == 1: return two(single(a_parts[0], d_parts[0]), single(a_parts[1], d_parts[0]))
    return two(*(two(single(a_parts[0], t), single(a_parts[1], t)) for t in d_parts))


def add_type(g):
    g['types'] = [*g['types'], {'id': TYPE_ID, 'name': TYPE_NAME, 'parts': json.dumps(TYPE_PARTS)}]
    g['tix'][TYPE_ID] = len(g['types'])
    g['parts'][TYPE_ID] = TYPE_PARTS


def fill_chart(g):
    M, tix, parts = g['M'], g['tix'], g['parts']
    single = lambda a, d: M[tix[a]][tix[d]]
    for other in list(tix):
        M[tix[TYPE_ID]][tix[other]] = chart(TYPE_PARTS, parts[other], single)
        M[tix[other]][tix[TYPE_ID]] = chart(parts[other], TYPE_PARTS, single)


def add_pet(g):
    sk_index, sk_rows, eff_rows, pool, tix = g['sk_index'], g['sk_rows'], g['eff_rows'], g['pool'], g['tix']
    for sid, name, cat, ty, power, pp, must, prio, effs in SKILLS:
        e0 = len(eff_rows)
        for eid, a in effs:
            eff_rows.append('{%d,%d,%d}' % (eid, len(a), len(pool))); pool.extend(a)
        sk_index[sid] = len(sk_rows) + 1
        sk_rows.append('{%d,%d,%d,%d,%d,%d,%d,%d,%d,1,%d,%d}' % (sid, cat, tix[ty], power, pp, 100, must, prio, 0, e0, len(effs)))
        g['NAMES'][sid] = name
    race = dict(hp=180, atk=70, defense=135, sp_atk=160, sp_def=135, spd=130)
    pan = g['panel'](race)
    g['pets'].append('{%d,%d,{%s},{%s},%d,%d,{%s},{%s},%d}' % (PET_ID, tix[TYPE_ID], ','.join(map(str, pan)), ','.join(str(sk_index[s]) for s in SK), SM_ID, 0, '0,0,0,0,0,0', '0,0,0,0,0', 2))
    r = list(race.values())
    g['roster'].append({'id': PET_ID, 'name': '神流', 'type': TYPE_NAME, 'gender': 2, 'usage': 12.0, 'skills': SK, 'extra_skills': [], 'soulmark': SM_ID, 'soulmark_adv': 0,
                        'skills_adv': [], 'race_adv': [], 'panel_adv': [], 'race': r, 'panel': pan, 'extra_fifth': [], 'learn': SK[:4], 'fifths': SK[4:], 'learn_adv': [], 'fifths_adv': [], 'alts': [], 'alts_adv': []})


def add_ir(g):
    """前瞻魂印经 soul_ir 提取的网络输入特征。实际效果由 fx_shenliu.cpp 结算。"""
    g['smir'][SM_ID] = [
        [7, 0, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [5, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [0, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [5, 45, 0, 0, 0, 36, 1, 0, 1, 100, -1, 0, 0, 0],
        [5, 45, 0, 0, 0, 64, 75, 0, 1, 100, -1, 0, 0, 0],
        [2, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
        [2, 45, 0, 0, 0, 127, 0, 0, 0, 100, -1, 0, 0, 0],
    ]
