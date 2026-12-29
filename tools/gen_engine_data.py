#!/usr/bin/env python3
"""由 data/seer.db 生成引擎静态数据 engine/gen/data.inc 和 engine/gen/roster.json。
用法：python3 -I tools/gen_engine_data.py [收录前N只，默认 120]"""
import json, math, pathlib, re, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import soul_ir as IR
import shenliu
R = pathlib.Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
d = sqlite3.connect(f'file:{R}/data/seer.db?mode=ro', uri=True); d.row_factory = sqlite3.Row
out = ['// 由 tools/gen_engine_data.py 生成，勿手改']
CAT = {'物理': 0, '特殊': 1, '属性': 2}

types = d.execute('select id,name,parts from types order by id').fetchall()
tix = {t['id']: i + 1 for i, t in enumerate(types)}           # 0 = 无系别
parts = {t['id']: json.loads(t['parts']) for t in types}
NAMES = {}
shenliu.add_type(globals())
out.append(f'constexpr int NTYPE={len(types)+1};')
out.append('const TypeDef TYPES[NTYPE]={{0,0,0},' + ','.join('{%d,%d,%d}' % (t['id'], parts[t['id']][0], (parts[t['id']] + [0])[1]) for t in types) + '};')
M = [[1.0] * (len(types) + 1) for _ in range(len(types) + 1)]
for a, b, m in d.execute('select * from type_multiplier'): M[tix[a]][tix[b]] = m
shenliu.fill_chart(globals())
out.append('const float TMUL[NTYPE][NTYPE]={' + ',\n'.join('{' + ','.join(f'{x:g}' for x in r) + '}' for r in M) + '};')

U = [dict(r) for r in d.execute('select * from pvp_usage')]
for u in U: u['w'] = (u['pick_pct'] or 0) + (u['ban_pct'] or 0)
U.sort(key=lambda u: -u['w']); U = U[:N]
# 热度榜一共只有 120 名；后面这些按“各段位前 100 名里的榜外精灵 + 官方大师赛费用表”补充，没有热度数据（usage=0）。一律接在最后生成，已有精灵和技能的下标不变
EXTRA = [2512, 3797, 4450, 4147, 3409, 4915, 2394, 4386, 4496, 3582, 4816, 3430, 3592, 3082, 4875, 3564, 3460, 4517, 3665, 2887,
         4338, 3142, 3506, 4604, 4169, 4865, 3482, 3932, 3623, 3488, 4541, 4387, 4503, 4184, 4321, 3763, 4333, 4454, 4745, 4361] if N >= 120 else []
PICK = {2394: [15894, 23245, 23244, 17677, 15895], 2887: [17979, 24376, 24377, 17977, 17980]}   # 资料里没有推荐技能的老精灵：按技能强度手工定的默认配招 [四个普通技能, 第五]

RELATED = {3488: ([25415], [38462, 38463])}                       # 阴灵魂姬：幽冥鬼甲；第五技能转化成的瑰·极天阴谕、瑰·伏心命朽
TRAIN = ('特训', '第五特训', '进阶', '第五进阶')                    # 默认配招以外的特训（契约羁绊、微光秘境商店、战令等途径开启的追加技能）、第五特训和进阶技能全部可自选
COMMON = {4903: [17589], 4872: [29267, 29268], 4947: [25784], 4942: [10210], 4866: [29254]}   # 配招文章推荐、但资料库没标推荐的普通技能

REFER = [16684, 16688, 23771, 17908, 17955, 35288, 22517, 19461]   # 只被别的技能引用、不能自选：神诏之诀别要用到的五个技能（辟邪斩等）、零·神庭轰坠、玛洛迪斯的苍茫之森和灵魂指引

eff_text = []                                                    # (参数位置, 效果号, 说明原文)
sk_index, sk_rows, pool, eff_rows, pets, roster, late, tail = {}, [], [], [], [], [], [], []
def add_skill(sid):
    if sid in sk_index: return sk_index[sid]
    s = d.execute('select * from skills where id=?', (sid,)).fetchone()
    e0 = len(eff_rows)
    for e in d.execute('select * from skill_effect_uses where skill_id=? order by idx', (sid,)):
        a = json.loads(e['args']); eff_rows.append('{%d,%d,%d}' % (e['effect_id'], len(a), len(pool))); a and e['text'] and eff_text.append((len(pool), e['effect_id'], e['text'])); pool.extend(a)
    sk_index[sid] = len(sk_rows) + 1
    sk_rows.append('{%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}' % (sid, CAT[s['category']], tix.get(s['type_id'], 0), s['power'] or 0, s['pp'] or 0,
        s['accuracy'] or 0, 1 if s['must_hit'] else 0, s['priority'] or 0, s['crit_16'] or 0, max(1, s['hits'] or 1), e0, len(eff_rows) - e0))
    return sk_index[sid]

nat = {}
def panel(p):
    """默认养成：31 个体；速度与主攻满学习力；主攻性格；满级战队+年费+体力上限 20。刻印另由环境配置给。"""
    phys = p['atk'] >= p['sp_atk']
    ev = {'atk': 255 if phys else 0, 'sp_atk': 0 if phys else 255, 'spd': 252, 'hp': 3, 'defense': 0, 'sp_def': 0}
    f = lambda k: p[k] * 2 + 31 + ev[k] / 4 + 5
    v = {k: f(k) for k in ('atk', 'defense', 'sp_atk', 'sp_def', 'spd')}
    v['atk' if phys else 'sp_atk'] *= 1.1; v['sp_atk' if phys else 'atk'] *= 0.9
    hp = math.floor(p['hp'] * 2 + 31 + ev['hp'] / 4 + 110) + 30 + 10 + 20
    return [hp, math.floor(v['atk'] + 1e-9) + 25, math.floor(v['defense'] + 1e-9) + 25, math.floor(v['sp_atk'] + 1e-9) + 25, math.floor(v['sp_def'] + 1e-9) + 25, math.floor(v['spd'] + 1e-9) + 20]

def awaken(p, pick):
    """觉醒（进阶）形态：六项种族值与 5 个默认技能；没有则 (None, None)。进阶技能的 tag 是它替换的技能位（1～4）；
    没有 tag 的按已有 tag 的规律推定：攻击技能换 1、4 号位（名字带“王·”的在 4），属性技能换 3 号位（两个时换 2、3）。"""
    a = json.loads(p['advance'] or '{}')
    if not a.get('skills') or not a.get('new_race_hp_first'): return None, None
    rows = [d.execute('select ps.skill_id,ps.tag,s.name,s.category from pet_skills ps join skills s on s.id=ps.skill_id where pet_id=? and skill_id=?', (p['id'], s)).fetchone() for s in a['skills']]; k = list(pick)
    for r in rows:
        if r['tag']: k[r['tag'] - 1] = r['skill_id']
    rest = [r for r in rows if not r['tag']]; at = sorted((r for r in rest if r['category'] != '属性'), key=lambda r: ('王·' in r['name'], r['skill_id'])); ab = [r for r in rest if r['category'] == '属性']
    for r, i in list(zip(at, (0, 3))) + list(zip(ab, (2,) if len(ab) == 1 else (1, 2))): k[i] = r['skill_id']
    if a.get('fifth'): k[4] = a['fifth']
    assert len(set(k)) == 5, (p['id'], k)
    return a['new_race_hp_first'], k

SK5 = ('hp', 'atk', 'defense', 'sp_atk', 'sp_def', 'spd')
def take(u):
    p = dict(d.execute('select * from pets where id=?', (u['pet_id'],)).fetchone())
    rows = d.execute("select ps.*, s.name, s.category from pet_skills ps join skills s on s.id=ps.skill_id where pet_id=? order by learn_lv", (u['pet_id'],)).fetchall()
    fifth = [r for r in rows if r['slot'] == '第五']
    rec = [r for r in rows if r['recommended'] and r['slot'] not in ('第五', '进阶', '第五进阶')]
    rec.sort(key=lambda r: (r['tag'] or 99))
    pick = [r['skill_id'] for r in rec[:4]]
    for r in reversed(rows):                                    # 不足 4 个时用等级最高的专属技能补
        if len(pick) >= 4: break
        if r['slot'] == '普通' and r['skill_id'] not in pick: pick.append(r['skill_id'])
    pick += [fifth[0]['skill_id'] if fifth else 0]
    pick = PICK.get(u['pet_id'], pick)
    extra = [r['skill_id'] for r in rec[4:]]
    sms = [dict(r) for r in d.execute('select s.id,s.is_adv from pet_soulmarks ps join soulmarks s on s.id=ps.soulmark_id where pet_id=? order by s.is_adv,s.id', (u['pet_id'],))]
    base = [s['id'] for s in sms if not s['is_adv']]; adv = [s['id'] for s in sms if s['is_adv']]
    ix = [add_skill(s) if s else 0 for s in pick]; [add_skill(s) for s in extra]
    race2, pick2 = awaken(p, pick)
    if race2 and not adv: adv = base[-1:]; tail.append(len(pets))          # 能力强化（圣光灵神）：换种族值和技能，魂印不变，借觉醒的通道
    pan2 = panel(p | dict(zip(SK5, race2))) if race2 else [0] * 6; late.append((len(pets), pick2))
    pets.append('{%d,%d,{%s},{%s},%d,%d,{%s},{@},%d}' % (p['id'], tix.get(p['type_id'], 0), ','.join(map(str, panel(p))), ','.join(map(str, ix)), base[-1] if base else 0, adv[-1] if adv else 0, ','.join(map(str, pan2)), {'无': 0, '雄': 1, '雌': 2}[p['gender']]))
    roster.append({'id': p['id'], 'name': p['name'], 'type': p['type'], 'gender': {'无': 0, '雄': 1, '雌': 2}[p['gender']], 'usage': round(u['w'], 3), 'skills': pick, 'extra_skills': extra, 'soulmark': base[-1] if base else 0, 'soulmark_adv': adv[-1] if adv else 0, 'skills_adv': pick2 or [], 'race_adv': race2 or [], 'panel_adv': pan2 if race2 else [],
                   'race': [p[k] for k in ('hp', 'atk', 'defense', 'sp_atk', 'sp_def', 'spd')], 'panel': panel(p)})

def fill():                                                     # 觉醒技能排在后面，不改变已有技能下标
    for i, k in late:
        if i not in tail: pets[i] = pets[i].replace('@', ','.join(str(add_skill(s)) if s else '0' for s in k or [0] * 5))
    late.clear()
for u in U: take(u)
fill()

# 统一占位精灵：种族值取收录名单的中位数，技能见 engine/src/fx_common.cpp 说明（只用通用效果）
med = lambda k: sorted(r['race'][k] for r in roster)[len(roster) // 2]
ph = dict(zip(('hp', 'atk', 'defense', 'sp_atk', 'sp_def', 'spd'), (med(i) for i in range(6))))
def custom(sid, cat, power, pp, acc, must, pri, crit, effs):
    e0 = len(eff_rows)
    for eid, a in effs: eff_rows.append('{%d,%d,%d}' % (eid, len(a), len(pool))); pool.extend(a)
    sk_index[sid] = len(sk_rows) + 1
    sk_rows.append('{%d,%d,0,%d,%d,%d,%d,%d,%d,1,%d,%d}' % (sid, cat, power, pp, acc, must, pri, crit, e0, len(effs)))
    return sk_index[sid]
phs = [custom(-1, 0, 90, 10, 100, 0, 3, 1, [(33, [])]), custom(-2, 2, 0, 5, 100, 1, 0, 0, [(191, [4]), (57, [4, 3])]),
       custom(-3, 2, 0, 5, 100, 1, 0, 0, [(885, [1]), (43, [2]), (843, [2, 2])]), custom(-4, 0, 150, 5, 100, 0, 0, 1, [(28, [3])]), custom(-5, 0, 160, 5, 95, 1, 0, 1, [(797, [2])])]
pets.insert(0, '{0,0,{%s},{%s},0,0,{0,0,0,0,0,0},{0,0,0,0,0},0}' % (','.join(map(str, panel(ph))), ','.join(map(str, phs))))
roster.insert(0, {'id': 0, 'name': '占位精灵', 'type': '', 'gender': 0, 'usage': 0, 'skills': [-1, -2, -3, -4, -5], 'extra_skills': [], 'soulmark': 0, 'soulmark_adv': 0, 'race': list(ph.values()), 'panel': panel(ph)})

# 预留 8 个可在运行时改写的自定义技能（id -101～-108，每个最多 6 个效果、每个效果 10 个参数），见 seer_def_skill
for k in range(8): sk_index[-101 - k] = custom(-101 - k, 2, 0, 20, 100, 1, 0, 0, [(0, [0] * 10)] * 6)
for i in EXTRA: take({'pet_id': i, 'w': 0})
fill()
for i, (pickable, hidden) in RELATED.items():                    # 默认配招之外、但魂印或技能会用到的技能：前一组可自选（进 extra_skills），后一组只能由转化得到
    r = next((r for r in roster if r['id'] == i), None)
    if r: r['extra_skills'] += pickable; [add_skill(s) for s in pickable + hidden]
def complete_moves(batch):
    for r in batch:                                             # 2026-12 补的特训、第五特训、进阶技能，同样接在最后
        have = set(r['skills'] + r['extra_skills'] + r['skills_adv'] + RELATED.get(r['id'], ([], []))[1])
        new = [s for s, in d.execute(f"select skill_id from pet_skills where pet_id=? and slot in ({','.join('?' * len(TRAIN))}) order by skill_id", (r['id'], *TRAIN)) if s not in have] + COMMON.get(r['id'], [])
        r['extra_skills'] += new; [add_skill(s) for s in new]
        r['extra_fifth'] = [s for s in r['extra_skills'] if (d.execute('select slot from pet_skills where pet_id=? and skill_id=?', (r['id'], s)).fetchone() or ('',))[0].startswith('第五')]      # 只能放第五技能位的
    for r in batch:                                             # 全部可学技能：learn 普通技能位（含特训），fifths 第五技能位；*_adv 只有觉醒后才能用
        for k, slots in (('learn', ('普通', '特训')), ('fifths', ('第五', '第五特训')), ('learn_adv', ('进阶',)), ('fifths_adv', ('第五进阶',))):
            r[k] = [s for s, in d.execute(f"select distinct skill_id from pet_skills where pet_id=? and slot in ({','.join('?' * len(slots))}) order by skill_id", (r['id'], *slots)) if s not in RELATED.get(r['id'], ([], []))[1]]
            [add_skill(s) for s in r[k]]
        lv = {}                                                          # 自动配招的候选：特训、进阶全要，普通的按学习等级取最高的几个（越靠后越强），默认配招里的不算
        for s, slot, l in d.execute("select skill_id, slot, max(learn_lv) from pet_skills where pet_id=? group by skill_id", (r['id'],)): lv[s] = (slot, l)
        top = sorted((s for s in r['learn'] if s not in r['skills'] and lv[s][0] == '普通' and lv[s][1] >= 33), key=lambda s: -lv[s][1])[:6]
        r['alts'] = [s for s in r['learn'] if lv[s][0] == '特训' and s not in r['skills']] + top
        r['alts_adv'] = [s for s in r['learn_adv'] if s not in (r['skills_adv'] or [])] + [s for s in r['skills'][:4] if s and r['skills_adv'] and s not in r['skills_adv']]
complete_moves(roster[1:])
for s in REFER: add_skill(s)
# 技能石：21 系 × 5 级 × 物理/特殊 × 8 种效果（0 普通石，1 本系专属，2～7 攻击、防御、特攻、特防、速度、命中 +1）
STONE_N = {4: 3, 5: 3, 10: 1, 11: 1, 12: 1, 14: 1, 15: 1, 16: 1, 22: 2, 32: 1, 39: 2, 88: 2, 93: 2, 99: 1, 127: 2, 482: 2, 598: 2, 756: 2}
stones, stone_eff, stone_names = [], {}, {}
for m in json.load(open(R / 'refs/SeerAPI__config-sources/unity/moveStones.json'))['root']['move_stone']:
    stones.append({'id': m['id'], 'type': m['type'], 'level': m['name'][-1], 'name': m['name'], 'power': m['power'], 'pp': m['max_pp']})
    for cat in (0, 1):
        for k in range(8):
            key = (m['type'], k); effs = []
            if k:
                e = m['move_effect'][k - 1]; assert e['id'] == k; a = list(e['side_effect_arg'])
                for x in e['side_effect']: effs.append((x, a[:STONE_N[x]])); a = a[STONE_N[x]:]
                assert not a, m
            if key not in stone_eff:
                stone_eff[key] = (len(eff_rows), len(effs))
                for x, y in effs: eff_rows.append('{%d,%d,%d}' % (x, len(y), len(pool))); pool.extend(y)
            sid = -20000 - (m['id'] * 16 + cat * 8 + k); sk_index[sid] = len(sk_rows) + 1
            stone_names[sid] = m['name'] + ('（特殊）' if cat else '（物理）'); sk_rows.append('{%d,%d,%d,%d,%d,%d,0,0,1,1,%d,%d}' % (sid, cat, tix[m['type']], m['power'], m['max_pp'], m['accuracy'], *stone_eff[key]))
for i in tail: pets[i + 1] = pets[i + 1].replace('@', ','.join(str(add_skill(s)) for s in roster[i + 1]['skills_adv']))
# 从 1.1 起按版本追加，先生成旧技能石和能力强化，旧表下标不随扩充改变。
BATCHES = [
    [4373, 4574, 4535, 4757, 4758, 4448, 4427, 4955, 4403, 4508, 4462, 4948, 3858, 3834, 4424, 4337, 3654, 3751, 3572, 4085],  # 1.1.0
    [4498, 3697, 4627, 3033, 4657, 4525, 3670, 4001, 3806, 3964, 4105, 3156, 4002, 4671, 3396, 3791, 4521, 4505, 4215, 3529,
     4208, 4408, 4814, 4632, 4353, 4912, 4553, 3816, 4693, 4511, 4956, 4829, 3434, 4524, 4925, 4332, 3716, 4748, 4680, 4658,
     4750, 3575, 4445, 4394, 4509, 3705, 4327, 3766, 3840, 3584, 3686, 4239, 4246, 4629, 4898, 3983, 3631, 3567, 4507, 4716,
     4589, 4635, 4834, 4345, 4871, 4376, 4663, 4620, 3627, 4372, 3880, 3554, 3383, 4974, 4646, 4430, 4709, 4932, 4682, 4887,
     4828],  # 1.2.0：2026 年 12 月 222 只强度榜里还缺的 81 只，按榜单名次
]
# 1.3.0：其余有魂印的最终形态，另加少量补充样本。真实系别、面板、技能；魂印没有手写实现，按原文拆出的条目执行（fx_ir.cpp）。按种族值从高到低。
SEEN = [18, 2727]
TAIL0 = [i for i, in d.execute("select id from pets where is_final=1 and (id in (select pet_id from pet_soulmarks) or id in (%s)) order by total desc, id" % ','.join(map(str, SEEN)))]
if N >= 120:
    have = {r['id'] for r in roster} | {i for b in BATCHES for i in b}; TAIL = [i for i in TAIL0 if i not in have]
    BATCHES.append(TAIL)
    for batch in BATCHES:
        start = len(roster)
        assert not set(batch) & {r['id'] for r in roster} and len(set(batch)) == len(batch)
        for i in batch: take({'pet_id': i, 'w': 0})
        fill()
        complete_moves(roster[start:])
        for i in tail:
            if i >= start:
                pets[i] = pets[i].replace('@', ','.join(str(add_skill(s)) for s in roster[i]['skills_adv']))
shenliu.add_pet(globals())
out.append(f'constexpr int CUSTOM0={sk_index[-101]};')
out.append('int16_t ARGP[]={' + ','.join(map(str, pool)) + '};')
out.append('EffUse EFFU[]={' + ','.join(eff_rows) + '};')
out.append(f'constexpr int NSKILL={len(sk_rows)+1};')
out.append('SkillDef SKD[NSKILL]={{},\n' + ',\n'.join(sk_rows) + '};')
out.append(f'constexpr int NPET={len(pets)};')
out.append('const PetDef PETD[NPET]={\n' + ',\n'.join(pets) + '};')
g = R / 'engine/gen'; g.mkdir(parents=True, exist_ok=True)
(g / 'data.inc').write_text('\n'.join(out) + '\n')
names = {-1: '占位·先制攻击', -2: '占位·免控免弱', -3: '占位·强化恢复', -4: '占位·高威力', -5: '占位·第五技能'} | {-101 - k: f'自定义{k + 1}' for k in range(8)}
for k in sk_index:
    if k <= -20000: names[k] = stone_names[k]
    if k > 0: names[k] = NAMES.get(k) or d.execute('select name from skills where id=?', (k,)).fetchone()[0]
for r in roster[1:]:
    if N >= 120 and r['id'] in TAIL: r['tail'] = 1
(g / 'roster.json').write_text(json.dumps({'pets': roster, 'skills': {str(k): v for k, v in sk_index.items()}, 'skill_names': {str(k): v for k, v in names.items()}, 'stones': stones, 'types': [None] + [[t['id'], t['name']] for t in types]}, ensure_ascii=False, indent=0))
# 魂印、技能效果原文拆成的条目
ST = {n: i for i, n in enumerate('麻痹 中毒 烧伤 _3 寄生 冻伤 害怕 疲惫 睡眠 石化 混乱 衰弱 山神守护 易燃 狂暴 冰封 流血 _17 _18 瘫痪 失明 异常免疫 焚烬 诅咒 烈焰诅咒 致命诅咒 虚弱诅咒 感染 束缚 失神 沉默 臣服 凝滞 星赐 星哲 超频 沸涌 砥砺 星赎 神游 空定 狂信 雷解 渐冻 魇昧'.split())}
P, rows, NSM, sms, eus, smir = IR.Parser(ST), [], 2400, {}, [], {}
clip = lambda r: [max(-32000, min(32000, int(x))) for x in r]
for i, t in d.execute('select id,desc from soulmarks order by id'):
    if not 0 < i < NSM or not t: continue
    q = [clip(r) for r in IR.pack(P(t)[0])][:64]
    if q: sms[i] = (len(rows), len(q)); smir[i] = q; rows += q
cache = {}
for off, e, t in eff_text:
    if t not in cache:
        r, bad, _ = P(t, 'USE_ANY'); cache[t] = [clip(x) for x in IR.pack(r)] if r and not bad else []      # 技能效果只有整句都看懂才用
    if cache[t]: eus.append((off, e, len(rows), len(cache[t]))); rows += cache[t]
shenliu.add_ir(globals())
assert len(rows) < 32000, len(rows)
o = ['// 由 tools/gen_engine_data.py 生成，勿手改', f'constexpr int IRW={IR.W};', 'const i16 IRROW[][IRW]={' + ',\n'.join('{' + ','.join(map(str, r)) + '}' for r in rows) + '};']
o.append('const struct SmIr { std::pair<int,int> v[NSM]{}; SmIr() { static const int T[][3]={' + ','.join('{%d,%d,%d}' % (k, *v) for k, v in sms.items()) + '}; for (const auto& t : T) v[t[0]] = {t[1], t[2]}; } const std::pair<int,int>& operator[](int i) const { return v[i]; } } SMIR;')
o.append('const struct { i32 off; i16 eid; i32 lo, n; } EUIR[]={' + ','.join('{%d,%d,%d,%d}' % x for x in eus) + '};')
o.append('enum IrCond {' + ','.join(f'C_{k}={v}' for k, v in IR.C.items() if k != 'UNKNOWN') + '};')
o.append('enum IrAct {' + ','.join(f'A_{k}={v}' for k, v in IR.A.items() if v < IR.MOD0) + '};')
o.append('enum IrMod {' + ','.join(f'M_{k}={v - IR.MOD0}' for k, v in IR.A.items() if IR.MOD0 <= v < 127) + '};')
(g / 'ir.inc').write_text('\n'.join(o) + '\n')
(g / 'ir.json').write_text(json.dumps(smir, separators=(',', ':')) + '\n')
print('魂印条目', len(sms), '技能效果条目', len(eus), '行', len(rows))
bad = [x for x in pool if not -32768 <= x <= 32767]
print('可学技能', len({s for r in roster[1:] for k in ('learn', 'fifths', 'learn_adv', 'fifths_adv') for s in r[k]}), '技能石', len(stones)); print('精灵', len(pets), '技能', len(sk_rows), '效果使用', len(eff_rows), '参数', len(pool), '超界参数', bad[:5])
