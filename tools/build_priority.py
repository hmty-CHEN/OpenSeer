#!/usr/bin/env python3
"""按巅峰榜单给效果和魂印排实现优先级。先跑 build_db.py。用法：python3 -I tools/build_priority.py"""
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "refs/Yozakur4__seer-pvp-ai/巅峰榜单/全段位双榜合并.csv"
num = lambda s: float((s or "0").strip().rstrip("%") or 0)

c = sqlite3.connect(ROOT / "data/seer.db")
rows = []
for r in csv.DictReader(open(SRC, encoding="utf-8-sig")):
    pid = int(r["精灵ID"])
    p = c.execute("select name,type from pets where id=?", (pid,)).fetchone()
    rows.append((r["快照日期"], pid, r["精灵名称"], p[1] if p else None, int(num(r["赛季总榜出场排名"])), int(num(r["赛季总榜禁场排名"])),
                 num(r["赛季总榜出场占比"]), num(r["赛季总榜禁场占比"]), num(r["赛季总榜出场胜率"]),
                 num(r["赛季月榜出场占比"]), num(r["赛季月榜禁场占比"]), num(r["赛季月榜出场胜率"])))
c.execute("drop table if exists pvp_usage")
c.execute("create table pvp_usage (snapshot, pet_id, name, type, pick_rank, ban_rank, pick_pct, ban_pct, win_pct,"
          " month_pick_pct, month_ban_pct, month_win_pct)")
c.executemany(f"insert into pvp_usage values ({','.join('?' * 12)})", rows)
c.commit()

weight = {r[1]: max(r[6], r[9]) + max(r[7], r[10]) for r in rows}
order = sorted(weight, key=lambda i: -weight[i])
name = {r[1]: r[2] for r in rows}
eff, sk = defaultdict(lambda: [0.0, set(), set()]), set()
for rank, pid in enumerate(order, 1):
    q = ("select distinct u.effect_id,u.skill_id from pet_skills p join skill_effect_uses u on u.skill_id=p.skill_id "
         "where p.pet_id=? and u.friend=0 and (p.recommended=1 or p.slot<>'普通')")
    seen = set()
    for e, s in c.execute(q, (pid,)):
        sk.add(s)
        eff[e][2].add(s)
        if e not in seen:
            seen.add(e)
            eff[e][0] += weight[pid]
            eff[e][1].add(pid)
tpl = {i: (t, n, tag) for i, t, n, tag in c.execute("select id,template,args_num,tags from effects")}
with open(ROOT / "data/meta/effect_priority.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["优先级", "效果编号", "加权热度", "涉及榜单精灵数", "涉及技能数", "参数个数", "标签", "效果模板", "例：精灵"])
    for n, (e, (x, ps, ss)) in enumerate(sorted(eff.items(), key=lambda t: (-t[1][0], t[0])), 1):
        t = tpl.get(e, ("", "", "[]"))
        w.writerow([n, e, round(x, 3), len(ps), len(ss), t[1], "/".join(json.loads(t[2] or "[]")), t[0],
                    "、".join(name[p] for p in sorted(ps, key=lambda i: -weight[i])[:3])])
with open(ROOT / "data/meta/soulmark_priority.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["精灵热度序", "精灵ID", "精灵", "热度", "魂印ID", "效果编号", "参数", "觉醒/进阶版", "BOSS有效", "描述"])
    for n, pid in enumerate(order, 1):
        for m in c.execute("select m.id,m.effect_id,m.args,m.is_adv,m.boss_effective,m.desc from pet_soulmarks p join soulmarks m "
                           "on m.id=p.soulmark_id where p.pet_id=? order by m.id", (pid,)):
            w.writerow([n, pid, name[pid], round(weight[pid], 3), *m])
print(f"榜单精灵 {len(rows)}（库里缺 {sum(r[3] is None for r in rows)}），推荐/专属技能 {len(sk)}，效果 {len(eff)}；"
      f"单只精灵独占的效果 {sum(len(v[1]) == 1 for v in eff.values())}")
