#!/usr/bin/env python3
"""把官方客户端配置（SeerAPI/config-sources 的 unity/ 与 html5/）整理成对战引擎用的数据。

输出：data/seer.db（SQLite）和 data/*.jsonl、data/meta/*.json。可反复运行，每次全量重建。
用法：python3 -I tools/build_db.py [--src refs/SeerAPI__config-sources] [--patch refs/SeerAPI__patch-sources]

效果参数切片与文本代入规则参考 SeerAPI/solaris（MIT）。
"""
import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from string import Formatter

ROOT = Path(__file__).resolve().parent.parent
CATEGORY = {1: "物理", 2: "特殊", 4: "属性"}
STATS = ["攻击", "防御", "特攻", "特防", "速度", "命中"]
HIDE = ["CritAtkFirst", "CritAtkSecond", "CritSelfHalfHp", "CritFoeHalfHp", "DmgBindLv", "DmgBindHpDv", "PwrBindDv",
        "PwrDouble"]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def aslist(x):
    if x is None or x == "":
        return []
    return x if isinstance(x, list) else [x]


def ints(x):
    if isinstance(x, str):
        return [int(float(t)) for t in re.split(r"[\s,;]+", x.strip()) if re.fullmatch(r"-?\d+(\.\d+)?", t)]
    return [int(v) for v in aslist(x)]


def dumps(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


class Effects:
    """技能效果模板：切参数、代入文本。"""

    def __init__(self, info, combos, patch):
        root = info["root"]
        self.combos = combos
        self.enum = {p["id"]: (p.get("params") or "").split("|") if p.get("params") else None for p in root["param_type"]}
        self.map = {e["id"]: e for e in root["effect"]}
        for e in patch:
            self.map.setdefault(e["id"], e)
        self.bad = Counter()

    def stat_change(self, vals, pid):
        out = []
        for name, v in zip(STATS, vals):
            if v:
                out.append(name if pid == 16 else f"{name}-{abs(v)}" if pid == 24 else f"{name}{v:+d}")
        return ("、" if pid == 16 else "，").join(out)

    def render(self, eid, args):
        e = self.map.get(eid)
        if not e:
            return None
        show = [str(a) for a in args]
        par = e.get("param") or []
        for i in range(0, len(par) - 2, 3):
            pid, pos = par[i], par[i + 1]
            if pos >= len(args):
                continue
            if pid in (0, 16, 24) and len(args) >= pos + 6 and len(args) >= 6:
                show[pos:pos + 6] = [self.stat_change(args[pos:pos + 6], pid)] + [""] * 5
            elif pid == 14:
                show[pos] = f"{args[pos]:+d}"
            elif pid == 22:
                show[pos] = self.combos.get(args[pos], str(args[pos]))
            elif self.enum.get(pid):
                enum = self.enum[pid]
                if 0 <= args[pos] < len(enum):
                    show[pos] = enum[args[pos]]
        if eid in (21, 31, 41, 42) and len(args) >= 2:
            show[0] = str(args[0]) if args[0] == args[1] else f"{args[0]}~{args[1]}"
        if eid == 174 and len(args) >= 5:
            show[1] = "和".join(STATS[a] for a in args[1:3] if 0 <= a < 6)
        out = []
        for lit, field, _, _ in Formatter().parse(e.get("info") or ""):
            out.append(lit)
            if field is not None:
                out.append(show[int(field)] if field.isdigit() and int(field) < len(show) else "{" + field + "}")
        return "".join(out)

    def split(self, ids, args, owner):
        ids = [i for i in ids if i]
        res, p = [], 0
        for k, i in enumerate(ids):
            e = self.map.get(i)
            if e is None:
                self.bad["未知效果编号"] += 1
                res.append((i, args[p:], None))
                break
            n = e["args_num"]
            part = args[p:p + n] if k < len(ids) - 1 else args[p:]
            if len(part) < n:
                self.bad["参数不足"] += 1
            elif len(part) > n:
                self.bad["末尾多余参数"] += 1
            p += n
            res.append((i, part, self.render(i, part)))
        return res


def dual(m1, m2):
    """一侧双属性时的合并：都为 2 → 4；有一个为 0 → 和/4；否则取平均。"""
    if m1 == 2 and m2 == 2:
        return 4.0
    if m1 == 0 or m2 == 0:
        return (m1 + m2) / 4
    return (m1 + m2) / 2


def multiplier(chart, atk, dfd):
    """双打双先拆守方：攻方双属性分别打守方每个单属性，再取平均（顺序反了结果会不同）。"""
    rows = [chart[atk[0]][d] if len(atk) == 1 else dual(chart[atk[0]][d], chart[atk[1]][d]) for d in dfd]
    if len(rows) == 1:
        return rows[0]
    return dual(*rows) if len(atk) == 1 else (rows[0] + rows[1]) / 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=str(ROOT / "refs/SeerAPI__config-sources"))
    ap.add_argument("--patch", default=str(ROOT / "refs/SeerAPI__patch-sources"))
    ap.add_argument("--out", default=str(ROOT / "data"))
    a = ap.parse_args()
    U, H, P, out = Path(a.src) / "unity", Path(a.src) / "html5/xml", Path(a.patch) / "patches", Path(a.out)
    (out / "meta").mkdir(parents=True, exist_ok=True)
    u = lambda n: load(U / f"{n}.json")

    # ---- 属性 ----
    st = u("skillType")["root"]["item"]
    combos = {t["id"]: t["cn"] for t in st}
    parts = {t["id"]: ints(t["att"]) if t["is_dou"] else [t["id"]] for t in st}
    en2id = {t["en"][0]: t["id"] for t in st if not t["is_dou"]}
    chart = defaultdict(lambda: defaultdict(lambda: 1.0))
    for r in u("typesRelation")["root"]["relation"]:
        for o in r["opponent"]:
            if r["type"] in en2id and o["type"] in en2id:
                chart[en2id[r["type"]]][en2id[o["type"]]] = float(o["multiple"])

    # ---- 技能 ----
    fx = Effects(u("effectInfo"), combos, load(P / "effect_info.json")["content"])
    moves = {m["id"]: m for m in u("moves")["root"]["moves"]["move"] if isinstance(m, dict)}
    for m in load(P / "moves.json")["content"]:
        moves.setdefault(m["id"], m)
    h5 = load(H / "moves.json")
    while isinstance(h5, dict):
        h5 = next(v for v in h5.values() if isinstance(v, (list, dict)))
    h5moves = {m["ID"]: m for m in h5}
    skills, skill_fx = [], []
    for i, m in sorted(moves.items()):
        hx = h5moves.get(i, {})
        hidden = {k: hx[k] for k in HIDE if hx.get(k)}
        rows = fx.split(ints(m["side_effect"]), ints(m["side_effect_arg"]), i)
        friend = fx.split(ints(m.get("friend_side_effect")), ints(m.get("friend_side_effect_arg")), i)
        for k, (e, args, text) in enumerate(rows):
            skill_fx.append((i, k, e, dumps(args), text, 0))
        for k, (e, args, text) in enumerate(friend):
            skill_fx.append((i, 100 + k, e, dumps(args), text, 1))
        skills.append(dict(id=i, name=m["name"].strip(), category=CATEGORY.get(m["category"], str(m["category"])),
                           type_id=m["type"], type=combos.get(m["type"]), power=m["power"], pp=m["max_pp"],
                           accuracy=m["accuracy"], must_hit=int(m["must_hit"]), priority=m["priority"],
                           crit_16=0 if m["category"] == 4 else (1 if m.get("crit_rate") is None else m["crit_rate"]), hits=m["atk_num"] or 1,
                           hidden=hidden or None, exclusive_pet=m.get("mon_id") or None,
                           effects=[dict(id=e, args=x, text=t) for e, x, t in rows],
                           friend_effects=[dict(id=e, args=x, text=t) for e, x, t in friend] or None,
                           desc="；".join(t for _, _, t in rows if t)))
    skill_by = {s["id"]: s for s in skills}

    # ---- 精灵 ----
    h5p = load(H / "monsters.json")["Monsters"]["Monster"]
    h5pets = {m["ID"]: m for m in h5p}
    book = {m["id"] for m in u("petbook")["root"]["monster"]}
    raw = {m["id"]: m for m in u("monsters")["monsters"]["monster"]}
    act = {}
    for k in ("sp_moves", "show_moves"):
        for r in u("spHideMoves")["config"][k]:
            act[(r["monster"], r["moves"])] = dict(item=r["itemname"], item_id=r["item"], movetype=r["movetype"])
    adv = {}
    for name in ("petAdvance", "awakenDetail"):
        for t in u(name)["root"]["task"]:
            d = t.get("advances") or {}
            if not d.get("monster_id"):
                continue
            race = (d.get("race") or {}).get("new_race") or []
            adv[d["monster_id"]] = dict(source=name, id=t["id"], desc=t.get("desc"), new_race_hp_first=race,
                                        old_race_hp_first=(d.get("race") or {}).get("old_race") or [],
                                        skills=aslist((d.get("sp_move") or {}).get("sp_moves")),
                                        fifth=(d.get("ex_move") or {}).get("extra_moves"),
                                        soulmark_effect=t.get("new_eff_id") or (d.get("adv_effect") or {}).get("id"))
    adv_skills = {pid: set(v["skills"]) | {v["fifth"]} for pid, v in adv.items()}

    # ---- 魂印 ----
    tagname = {t["id"]: t["tag"] for t in u("effectag")["data"]}
    pei = {e["effecticonid"]: e for e in u("petEffectIcon")["data"]}
    soul, pet_soul = [], []
    icons = [e for e in u("effectIcon")["root"]["effect"] if aslist(e.get("pet_id"))]
    came_from = {e["to"]: e["id"] for e in icons if e.get("to")}
    for e in icons:
        p = pei.get(e["id"])
        tips = e.get("tips") or ""
        boss = (0 if "boss无效" in tips.lower() else 1 if "boss有效" in tips.lower() else
                p["affectedBoss"] if p else None)
        soul.append(dict(id=e["id"], effect_id=e["effect_id"] or None, args=ints(e.get("args")), desc=tips,
                         desc_structured=re.sub(r"</?(?:color|b|indent|sprite)[^>]*>", "",
                                                p["Desc"]).replace("\r\n", "\n") if p else None,
                         tags=[tagname.get(k + 1, str(k)) for k in aslist(e.get("kind"))],
                         pets=aslist(e["pet_id"]), come=e.get("come") or None, is_adv=int(bool(e.get("is_adv"))),
                         intensify=int(bool(e.get("intensify"))), upgraded_to=e.get("to") or None,
                         upgraded_from=came_from.get(e["id"]), boss_effective=boss,
                         limited_type=e.get("limited_type"), analyze=e.get("analyze") or None))
        for pid in aslist(e["pet_id"]):
            pet_soul.append((pid, e["id"]))
    souls_of = defaultdict(list)
    for pid, sid in pet_soul:
        souls_of[pid].append(sid)

    last_of = {}
    for i, m in raw.items():
        if i <= 5001 or i == 13311:
            last_of[m["pet_class"] or -i] = max(i, last_of.get(m["pet_class"] or -i, 0))
    pets, pet_sk, missing = [], [], Counter()
    for i, m in sorted(raw.items()):
        if (i > 5001 and i != 13311) or not (m["hp"] or m.get("learnable_moves")):  # 种族值全 0 的是可自定义种族值的精灵
            continue
        hx, seen, rows = h5pets.get(i, {}), set(), []

        def add(lst, slot):
            for s in lst or []:
                sid = s["id"]
                if sid in seen:
                    continue
                seen.add(sid)
                if sid not in skill_by:
                    missing["精灵引用了不存在的技能"] += 1
                    continue
                kind = slot
                if slot.endswith("特训") and sid in adv_skills.get(i, ()):
                    kind = slot.replace("特训", "进阶")
                rows.append(dict(skill_id=sid, name=skill_by[sid]["name"], slot=kind, learn_lv=s.get("learning_lv"),
                                 recommended=int(bool(s.get("rec"))), tag=s.get("tag"), unlock=act.get((i, sid))))
        lm = m.get("learnable_moves") or m.get("move") or {}
        add(lm.get("move"), "普通")
        add(lm.get("sp_move"), "特训")
        add(lm.get("adv_move"), "进阶")
        add((m.get("extra_moves") or {}).get("move"), "第五")
        add((m.get("sp_extra_moves") or {}).get("move"), "第五特训")
        add((m.get("show_extra_moves") or {}).get("move"), "第五特训")
        stats = dict(hp=m["hp"], atk=m["atk"], defense=m["def"], sp_atk=m["sp_atk"], sp_def=m["sp_def"], spd=m["spd"])
        ad = adv.get(i)
        pets.append(dict(id=i, name=m["def_name"].strip(), type_id=m["type"], type=combos.get(m["type"]), **stats,
                         total=sum(stats.values()), gender={1: "雄", 2: "雌"}.get(m["gender"], "无"),
                         pet_class=m["pet_class"], is_final=int(last_of.get(m["pet_class"] or -i) == i),
                         in_book=int(i in book), growth_type=hx.get("GrowthType"), can_resist=hx.get("Resist"),
                         yielding_ev=hx.get("YieldingEV"),
                         diy_race_min=hx.get("DiyRaceMin"), diy_race_max=hx.get("DiyRaceMax"), advance=ad, soulmarks=souls_of.get(i, []), skills=rows))
        for r in rows:
            pet_sk.append((i, r["skill_id"], r["slot"], r["learn_lv"], r["recommended"], r["tag"],
                           dumps(r["unlock"]) if r["unlock"] else None))

    # ---- 效果使用统计 ----
    strong = {p["id"] for p in pets if p["is_final"] and p["soulmarks"]}
    use_all, use_strong = defaultdict(set), defaultdict(set)
    learners = defaultdict(set)
    for pid, sid, *_ in pet_sk:
        learners[sid].add(pid)
    for sid, _, e, *_ in skill_fx:
        for pid in learners.get(sid, ()):
            use_all[e].add(pid)
            if pid in strong:
                use_strong[e].add(pid)
    se = {e["id"]: e for e in u("skillEffect")["data"]}
    for e in load(P / "skill_effect.json")["content"]:
        se.setdefault(e["id"], e)
    effects = []
    for i, e in sorted(fx.map.items()):
        x = se.get(i, {})
        par = e.get("param") or []
        effects.append(dict(id=i, args_num=e["args_num"], template=e.get("info"), params=[
            dict(pos=par[k + 1], enum=par[k]) for k in range(0, len(par) - 2, 3)],
            tags=[x[k] for k in ("tagA", "tagB", "tagC") if x.get(k)], condition=x.get("ifTextItalic") or None,
            boss_effective=None if not x else int(not x.get("Bosseffective")),
            used_by_pets=len(use_all[i]), used_by_final_soulmark_pets=len(use_strong[i])))

    # ---- 异常、术语、图标、性格等 ----
    desc = {d["kinddes"]: d["desc"] for d in u("effectDes")["root"]["item"]}
    custom = load(P / "battle_effects_custom.json")["content"]
    statuses = []
    for g in u("battleEffects")["battle_effects"]["battle_effect"]:
        for e in g["sub_effect"]:
            if g["type"] == 0:
                kinds = [n for k, n in (("ctrl", "控制"), ("weaken", "弱化"), ("dependent", "附属"), ("restriction", "限制"),
                                        ("derivation", "衍化")) if e.get(k)]
                statuses.append(dict(id=e["id"], name=e["name"], kinds=kinds, resist_class={0: "控制类", 1: "弱化类"}.get(
                    e.get("efftype"), "无"), desc=desc.get(e["name"]) or custom.get(str(e["id"]), {}).get("desc")))
    glossary = [dict(id=d["id"], term=d["kinddes"], desc=d["desc"], kind=d["kind"], tab=d["tab"], pets=d.get("monster") or None)
                for d in u("effectDes")["root"]["item"]]
    buffs = u("buff")["data"]
    traits = [dict(idx=x["Idx"], name=x["Desc"], star=x["StarLevel"], eid=x["Eid"], args=ints(x["Args"]), kind=x["Stat"],
                   desc=x["Intro"] or x["Des"], item_id=x["ItemId"] or None) for x in u("new_se")["NewSe"]["NewSeIdx"]]
    natures = u("nature")["root"]["nature"]
    marks = u("mintmark")["mint_marks"]["mint_mark"]

    # ---- 写出 ----
    def jl(name, rows):
        with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    jl("pets", pets), jl("skills", skills), jl("soulmarks", soul), jl("skill_effects", effects)
    jl("statuses", statuses), jl("glossary", glossary), jl("buff_icons", buffs), jl("traits", traits)
    order = sorted(chart)
    meta = lambda n, x: (out / "meta" / f"{n}.json").write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")
    ids = sorted(parts)
    matrix = [[multiplier(chart, parts[x], parts[y]) for y in ids] for x in ids]
    meta("type_chart", dict(说明="single[i][j]：单属性 i 打 j 的倍率，来自官方 typesRelation.json；combo 是按合并规则推算的双属性表",
                            ids=order, names=[combos[i] for i in order], single=[[chart[x][y] for y in order] for x in order],
                            combo_ids=ids, combo_names=[combos[i] for i in ids], combo_parts=[parts[i] for i in ids], combo=matrix))
    meta("effect_param_enums", {str(k): v for k, v in fx.enum.items()})

    db = out / "seer.db"
    tmp = out / "seer.db.tmp"
    tmp.unlink(missing_ok=True)
    c = sqlite3.connect(tmp)

    def table(name, rows, pk=None):
        cols = list(rows[0])
        c.execute(f"create table {name} ({', '.join(q + (' integer primary key' if q == pk else '') for q in map(str, cols))})")
        c.executemany(f"insert into {name} values ({','.join('?' * len(cols))})",
                      [[dumps(v) if isinstance(v, (list, dict)) else v for v in r.values()] for r in rows])
    table("pets", [{k: v for k, v in p.items() if k not in ("skills", "soulmarks")} for p in pets], "id")
    table("skills", [{k: v for k, v in s.items() if k not in ("effects", "friend_effects")} for s in skills], "id")
    table("soulmarks", soul, "id")
    table("effects", effects, "id")
    table("statuses", statuses, "id")
    table("glossary", glossary)
    table("traits", traits)
    table("natures", natures)
    table("mintmarks", marks, "id")
    table("buff_icons", [{k: x.get(k) for k in ("id", "tag", "desc", "desc_tag", "icontype", "icon")} for x in buffs])
    table("types", [dict(id=i, name=combos[i], parts=parts[i]) for i in ids], "id")
    c.execute("create table pet_skills (pet_id, skill_id, slot, learn_lv, recommended, tag, unlock)")
    c.executemany("insert into pet_skills values (?,?,?,?,?,?,?)", pet_sk)
    c.execute("create table pet_soulmarks (pet_id, soulmark_id)")
    c.executemany("insert into pet_soulmarks values (?,?)", pet_soul)
    c.execute("create table skill_effect_uses (skill_id, idx, effect_id, args, text, friend)")
    c.executemany("insert into skill_effect_uses values (?,?,?,?,?,?)", skill_fx)
    c.execute("create table type_multiplier (atk_type, def_type, mult)")
    c.executemany("insert into type_multiplier values (?,?,?)",
                  [(x, y, matrix[i][j]) for i, x in enumerate(ids) for j, y in enumerate(ids)])
    for t, k in (("pet_skills", "pet_id"), ("pet_skills", "skill_id"), ("skill_effect_uses", "skill_id"),
                 ("skill_effect_uses", "effect_id"), ("pet_soulmarks", "pet_id")):
        c.execute(f"create index {t}_{k} on {t}({k})")
    c.commit()
    c.close()
    tmp.replace(db)

    used = {r[1] for r in pet_sk}
    stats = dict(精灵=len(pets), 最终形态=sum(p["is_final"] for p in pets), 有魂印的精灵=len(souls_of), 魂印=len(soul),
                 技能总数=len(skills), 有精灵可学的技能=len(used), 技能效果模板=len(effects),
                 被可学技能用到的效果=sum(1 for e in effects if e["used_by_pets"]),
                 最终形态带魂印精灵用到的效果=sum(1 for e in effects if e["used_by_final_soulmark_pets"]),
                 异常状态=len(statuses), 术语=len(glossary), 特性特质=len(traits), 刻印=len(marks), 进阶精灵=len(adv),
                 异常计数=dict(fx.bad + missing),
                 占位符未填的可学技能=sum(1 for s in skills if s["id"] in used and re.search(r"\{\d", s["desc"])))
    meta("build_stats", stats)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
