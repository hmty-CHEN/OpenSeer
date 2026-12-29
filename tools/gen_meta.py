"""从 Unity 配置提取模拟器用到的装备、称号、刻印和竞技限制。"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNITY = ROOT / "refs/SeerAPI__config-sources/unity"


def read(name):
    return json.loads((UNITY / (name + ".json")).read_text(encoding="utf-8"))


def write(name, **fields):
    target = ROOT / "data/meta" / (name + ".json")
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(fields, ensure_ascii=False), encoding="utf-8")


def main():
    pools = [dict(type=p["type"], quantity=p["quantity"], pets=[dict(id=k) for k in p["name"]])
             for p in read("pvpBan")["data"]]
    write("pvp_pools", competitive=pools)
    equip = defaultdict(list)
    for e in read("equip")["equips"]["equip"]:
        equip[e["suit_id"]].append(e)
    suits = [dict(suit_id=s["id"], name=s["name"], required_parts=s["cloths"],
                  effects=[e["desc"] for e in equip[s["id"]] if e["desc"]])
             for s in read("suit")["root"]["item"] if s["id"] in equip and s["id"]]
    write("suits_equips", suits=suits, standalone_equips=equip[0])
    rules = (r for group in read("achievements")["achievement_rules"]["type"]
             for b in group["branches"] for c in b["branch"] for r in c["rule"])
    write("titles", titles=[dict(title=r["title"], effect=r["abtext"], spe_name_bonus=r["spe_name_bonus"])
                            for r in rules if r["ability_title"]])
    marks = read("mintmark")["mint_marks"]
    names = {m["id"]: m["class_name"] for m in marks["mintmark_class"]}
    write("mintmarks", panel=[{"name": m["des"], "class": names.get(m["mintmark_class"]),
                               "monster_id": m["monster_id"], "max": m["max_attri_value"],
                               "extra": m["extra_attri_value"]} for m in marks["mint_mark"] if m["type"] == 3])


if __name__ == "__main__":
    main()
