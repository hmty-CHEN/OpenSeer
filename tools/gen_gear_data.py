#!/usr/bin/env python3
"""由 data/meta/{suits_equips,titles,mintmarks,nature}.json 生成引擎用的装备面板数据 engine/gen/gear.json。
用法：python3 -I tools/gen_gear_data.py。六维顺序统一为 体力 攻击 防御 特攻 特防 速度。"""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parent.parent; M = R / 'data' / 'meta'; J = lambda n: json.loads((M / n).read_text())
IX = {'体力': [0], '攻击': [1], '物攻': [1], '防御': [2], '特攻': [3], '特防': [4], '速度': [5], '双攻': [1, 3], '双防': [2, 4], '全属性': [0, 1, 2, 3, 4, 5], '其他能力': [1, 2, 3, 4, 5]}
K = '|'.join(sorted(IX, key=len, reverse=True)); PAT = re.compile(rf'((?:(?:{K})[、，,]?)+)\+(\d+)(%?)')
OFF = re.compile('对战无效|仅限赛尔与BOSS|无效！')


def stats(text):
    """描述开头的面板加成 → (固定六维, 百分比六维)。只看第一个分号/句号之前的部分，后面是战斗内效果。"""
    fix, pct = [0] * 6, [0] * 6
    if OFF.search(text): return fix, pct
    for names, n, p in PAT.findall(re.split('[；;。]|己方在场精灵|自身造成|造成的攻击', text)[0]):
        for w in re.findall(K, names):
            for i in IX[w]: (pct if p else fix)[i] += int(n)
    return fix, pct


eq = J('suits_equips.json'); suits, visors, titles, marks = {}, {}, {}, {}
for s in eq['suits']:
    f, p = stats(max(s['effects'], key=len) if s['effects'] else ''); note = re.search('(谱尼|奇牙|哈克萨斯|六界御神)', s['effects'][0] if s['effects'] else '')
    suits[s['suit_id']] = {'name': s['name'], 'fix': f, 'pct': p, 'visor': len(s['required_parts']) <= 4, 'only': note.group(1) if note else ''}
for e in eq['standalone_equips']:
    d = [r['desc'] for r in e['rank'] if r['desc']] or [e['desc'] or '']; f, p = stats(d[-1])
    if any(f) or any(p): visors[e['name']] = {'fix': f, 'pct': p}
for t in J('titles.json')['titles']: titles[t['title']] = {'id': 512 + t['spe_name_bonus'], 'fix': stats(t['effect'])[0]}
roster = {p['id'] for p in json.loads((R / 'engine' / 'gen' / 'roster.json').read_text())['pets'][1:121]}  # 固定首版 120 只的专属刻印范围，保持训练配置一致
for m in J('mintmarks.json')['panel']:
    v = m.get('max') or []; x = m.get('extra') or [0] * 6
    if len(v) != 6: continue
    v = [a + b for a, b in zip(v, x)]; own = [i for i in m['monster_id'] or [] if i in roster]
    if (m['monster_id'] and not own) or (not m['monster_id'] and sum(v) < 190): continue
    a, d, sa, sd, sp, hp = v; old = marks.get(m['name']); r = {'stat': [hp, a, d, sa, sd, sp], 'class': m['class'] or '', 'pets': own}
    if not old or sum(old['stat']) < sum(r['stat']): marks[m['name']] = r
out = {'suits': suits, 'visors': visors, 'titles': titles, 'marks': marks}
CHECK = {447: ([60, 0, 0, 0, 0, 60], 0), 462: ([0, 60, 0, 60, 0, 80], 0), 446: ([65] * 6, 0), 429: ([105, 0, 55, 0, 55, 55], 0), 435: ([0, 75, 0, 75, 0, 65], 0), 476: ([100, 80, 80, 80, 80, 80], 0), 425: ([0, 60, 0, 60, 0, 0], 0), 479: ([0, 60, 60, 60, 60, 60], 0),
         391: (0, [0, 0, 0, 0, 0, 11]), 404: (0, 0), 387: (0, [0, 10, 0, 10, 0, 0]), 427: (0, [10, 0, 0, 0, 0, 10]), 428: (0, [8] * 6), 421: (0, [8] * 6), 437: (0, [8] * 6), 442: (0, [8] * 6), 236: (0, 0), 448: (0, 0)}
for i, (f, p) in CHECK.items(): assert (suits[i]['fix'], suits[i]['pct']) == (f or [0] * 6, p or [0] * 6), (i, suits[i])
assert titles['神话']['fix'] == [100, 0, 25, 0, 25, 0] and visors['漫游者-AH']['fix'] == [40, 30, 0, 30, 0, 0] and titles['星光之旅']['fix'] == [40, 30, 30, 30, 30, 25]
(R / 'engine' / 'gen' / 'gear.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
print('套装', len(suits), '目镜/腰带', len(visors), '称号', len(titles), '刻印', len(marks))
