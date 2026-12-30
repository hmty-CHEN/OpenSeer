"""换引擎续训：把旧运行目录的完整检查点搬到新引擎，写进一个新目录，旧目录只读不动。

    SEER_ROOT=<新目录>/engine python -m training.migrate runs/previous runs/migrated

做法：精灵和技能按游戏编号对齐（不靠下标），魂印、效果、装备本来就以编号为下标；旧行原样搬，新行取已训练行的均值加少量噪声。
图鉴类张量（面板、技能静态量、克制表）一律用新引擎重算。优化器动量、滑动平均、历史对手、半程版本同样处理。
队伍库升级到新名单；没打完的旧对局不带过来，从新开局。搬完用旧引擎的真实局面核对：旧网络与新网络输出必须一致。
"""

import argparse
import copy
import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch

from .data import BASE, C, ENGINE, INDEX, L, digest, require, se
from .draft import Draft, VOCAB
from .net import GROWN, Net

HERE = Path(__file__).resolve().parent
BY_ID = {"pet.weight": "pet", "skill.weight": "skill"}  # 其余词表的下标就是游戏编号
DEX = ("static", "stype", "panel", "dex", "moves5", "chart", "parts", "args", "clauses", "amounts")  # 由引擎静态表算出


class Map:
    """旧张量 → 新张量。"""

    def __init__(self, old, fresh):
        new = dict(pet=se.pet_table()[:, 0], skill=se.skill_table()[:, 0])
        self.fresh, self.rows = fresh, {}
        for k, ids in new.items():
            at = {int(x): i for i, x in enumerate(ids)}
            require(len(at) == len(ids), f"{k} 编号重复")
            miss = [int(x) for x in old[k][:, 0] if int(x) not in at]
            require(not miss, f"新引擎缺少旧的 {k}：{miss[:5]}")
            self.rows[k] = torch.tensor([0, *(at[int(x)] + 1 for x in old[k][:, 0])])  # 第 0 行是“未知”
        self.lost = []

    def index(self, name, n):
        k = BY_ID.get(name)
        return self.rows[k] if k else torch.arange(n)

    def tensor(self, name, x, fill, zero=False):
        """x 为旧值。形状没变就原样搬，否则按行对齐，空行用 fill(已搬的行) 填。zero：优化器状态，新动作的行填零。"""
        want = self.fresh[name].shape
        if name == "global_in.weight" and x.shape[1] != want[1]:          # 1.3.0：全局量末尾多 6 项、掩码多 2 项，插零列
            g, a = 56, 16
            require(want[1] - x.shape[1] == L.OG - g + L.N_ACT - a and x.shape[1] == g + a + 32, "global_in 结构不同")
            y = torch.zeros(want, dtype=x.dtype)
            y[:, :g], y[:, L.OG : L.OG + a], y[:, L.OG + L.N_ACT :] = x[:, :g], x[:, g : g + a], x[:, g + a :]
            return y
        if name in ("special.weight", "special.bias") and len(x) == 5 and want[0] == 7:  # 普通体力照抄雷诺、普通活力照抄修，接着学
            return torch.cat([x, torch.zeros_like(x[:2]) if zero else x[[2, 1]]])
        if name in GROWN and x.shape == (want[0], want[1] - GROWN[name]):
            return torch.nn.functional.pad(x, (0, GROWN[name]))
        if x.ndim == 0:
            require(x.shape == want, f"{name} 标量形状不同")
            return x.clone()
        at = self.index(name, len(x))
        if x.shape == want and torch.equal(at, torch.arange(len(x))):
            return x.clone()
        require(x.shape[1:] == want[1:] and len(at) == len(x), f"{name} 结构不同，不能按行搬")
        y = torch.zeros(want, dtype=x.dtype)
        y[at] = x
        rest = torch.ones(want[0], dtype=bool)
        rest[at] = False
        y[rest] = fill(x, int(rest.sum()))
        return y

    def observations(self, x):
        """观测中的词表下标从 0 开始，-1 表示未知。"""
        q = {k: v.clone() for k, v in x.items()}
        for name, kind, col in (("pet_id", "pet", 0), ("cand", "pet", None), ("sk_id", "skill", None),
                                ("ev_id", "pet", 0), ("ev_id", "skill", 1), ("ev_id", "pet", 2)):
            y = q[name] if col is None else q[name][..., col]
            require(y.min() >= -1 and y.max() < len(self.rows[kind]) - 1, f"{name} 下标越界")
            y.copy_(self.rows[kind][y.long() + 1] - 1)
        return q

    def draft_opt(self, opt, net):
        if not opt:
            return None
        new = copy.deepcopy(opt)
        for group, slow in zip(new["param_groups"], (False, True), strict=True):
            names = [name for name, _ in net.named_parameters() if (name.split(".")[0] in VOCAB) == slow]
            for i, name in zip(group["params"], names, strict=True):
                for key, x in new["state"].get(i, {}).items():
                    if key != "step":
                        new["state"][i][key] = self.tensor(name, x, lambda t, n: t.new_zeros(n, *t.shape[1:]), True)
        return new

    def model(self, state, trained):
        """trained：各词表里真正学过的旧行。"""
        out, g = {}, torch.Generator().manual_seed(12)
        for name, now in self.fresh.items():
            if name in DEX or name not in state:
                require(name in DEX or name.startswith(("kit.", "swap.", "belief.", "compose.", "foe_res.", "skill_res.", "clause", "when.", "what.", "cond.", "amounts", "sort.", "beyond.")), f"旧检查点缺少 {name}")
                out[name] = now.clone()
                continue
            rows = trained.get(name)

            def fill(x, n):
                m = x[rows] if rows is not None and rows.any() else x[1:]
                return m.mean(0) + 0.1 * m.std(0, unbiased=False) * torch.randn(n, *x.shape[1:], generator=g)

            out[name] = self.tensor(name, state[name], fill)
            require(torch.isfinite(out[name]).all().item(), f"{name} 非有限")
        require(set(state) <= set(out), f"旧检查点有多余的 {set(state) - set(out)}")
        return out


def old_tables(root):
    """在子进程里读旧引擎的静态表，免得同一进程装两份引擎。"""
    code = ("import sys,io,numpy as np;sys.path.insert(0,sys.argv[1]+'/python');import seer_env as se;b=io.BytesIO();"
            "np.savez(b,pet=se.pet_table(),skill=se.skill_table());sys.stdout.buffer.write(b.getvalue())")
    raw = subprocess.run([sys.executable, "-c", code, str(root)], check=True, capture_output=True, env={**os.environ, "SEER_ROOT": str(root)}).stdout
    import io
    return dict(np.load(io.BytesIO(raw)))


def convert(s, old, names):
    """names：旧网络的参数名（与优化器状态同序）。返回 (新检查点里的 agent, 搬其他版本用的函数)。"""
    torch.manual_seed(0)
    net = Net(**C["net"])
    fresh = net.state_dict()
    now = [n for n, _ in net.named_parameters()]
    m, opt = Map(old, fresh), s["agent"]["opt"]
    require(len(opt["state"]) == len(names) and all(opt["state"][i]["exp_avg"].shape == s["agent"]["model"][n].shape for i, n in enumerate(names)), "优化器状态与参数对不上")
    trained = {n: opt["state"][i]["exp_avg_sq"].flatten(1).sum(1) > 0 for i, n in enumerate(names) if n.endswith(".weight") and n.count(".") == 1
               and len(s["agent"]["model"][n]) != len(fresh[n])}
    move = lambda state: m.model(state, trained)
    state, at = {}, {n: i for i, n in enumerate(names)}
    for j, n in enumerate(now):
        if n not in at:
            continue  # 新增的层：优化器从零开始
        v = opt["state"][at[n]]
        rows = trained.get(n)
        state[j] = dict(
            step=v["step"].clone(), exp_avg=m.tensor(n, v["exp_avg"], lambda x, k: torch.zeros(k, *x.shape[1:]), True),
            exp_avg_sq=m.tensor(n, v["exp_avg_sq"], lambda x, k: (x[rows] if rows is not None and rows.any() else x).mean(0).expand(k, *x.shape[1:])))
    group = {**copy.deepcopy(opt["param_groups"][0]), "params": list(range(len(now)))}
    return dict(model=move(s["agent"]["model"]), avg=move(s["agent"]["avg"]), opt=dict(state=state, param_groups=[group])), move, trained


PROBE = """
import sys, torch, numpy as np
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from training.data import C
from training.league import League
from training.arena import Arena
from training.squads import Squads
from training.net import Net
from training.ppo import tensors
s = torch.load(sys.argv[2], map_location="cpu", weights_only=True)
torch.set_num_threads(4)
lib = Squads.from_state(s["squads"])
lg = League("cpu"); lg.data = s["league"]
more = ()
if (Path(sys.argv[1]) / "training/draft.py").exists():
    from training.draft import Drafter
    more = (Drafter("cpu", Net(**s["sign"]["net"])),)
a = Arena(lib, lg, s["sign"]["envs"], 3, *more)
a.load(s["arenas"][0]["arena"] if "arenas" in s else s["arena"])
x = [{k: v.copy() for k, v in h.observe()[0].items()} for h in a.halves]
x = {k: np.concatenate([p[k] for p in x])[:int(sys.argv[4])] for k in x[0]}
out = {}
with torch.no_grad():
    for k, w in dict(model=s["agent"]["model"], avg=s["agent"]["avg"], **({"slow": s["agent"]["slow"]} if "slow" in s["agent"] else {}), **{"l:" + n: v for n, v in s["league"]["snapshots"].items()}).items():
        n = Net(**s["sign"]["net"])
        n.load_state_dict(w)
        out[k] = torch.cat([torch.cat([q.reshape(len(q), -1) for q in n(tensors(x, "cpu", slice(i, i + 256)))], 1) for i in range(0, len(x["mask"]), 256)])
torch.save(dict(x={k: torch.from_numpy(v) for k, v in x.items()}, out=out, names=[k for k, _ in n.named_parameters()]), sys.argv[3])
"""


def probe(src, tmp, count):
    """旧代码、旧引擎、旧权重在检查点那一刻的真实局面上的输出。"""
    code = max((src / "code").iterdir(), key=lambda p: (int(p.name.split("-")[0]), p.name))  # 目录名是“步数-时间”；修改时间是复制来的，不能用
    home = tmp / f"{src.name}-{code.name}"  # 按来源和代码版本分开，不复用别次迁移的旧代码
    if not home.exists():
        home.mkdir(parents=True)
        shutil.copytree(code, home / "training")
        shutil.copytree(BASE / "training/data", home / "training/data")
        for k in ("docs", "runs", "data"):
            (home / k).symlink_to(BASE / k)
    out = tmp / "probe.pt"
    subprocess.run([sys.executable, "-c", PROBE, str(home), str(src / "latest.pt"), str(out), str(count)], check=True, cwd=home,
                   env={**os.environ, "SEER_ROOT": str(src / "engine"), "PYTHONPATH": ""})
    return torch.load(out, map_location="cpu", weights_only=True)


@torch.no_grad()
def compare(p, states):
    """同一批局面喂给搬好的网络，返回与旧输出的最大差。精灵、技能下标先按编号换成新的。"""
    net, worst, q = Net(**C["net"]), {}, dict(p["x"])
    n0, n1 = q["mask"].shape[1], L.N_ACT
    if n0 != n1:                                                          # 旧局面里没有普通药：补零列、补不可选的动作
        q["g"] = torch.cat([q["g"], q["g"].new_zeros(len(q["g"]), L.OG - q["g"].shape[1])], 1)
        q["mask"] = torch.cat([q["mask"], q["mask"].new_zeros(len(q["mask"]), n1 - n0)], 1)
    for k, w in states.items():
        net.load_state_dict(w)
        out = torch.cat([torch.cat([q.reshape(len(q), -1) for q in net({a: b[i:i + 256] for a, b in q.items()})], 1) for i in range(0, len(q["mask"]), 256)])
        out = torch.cat([out[:, :n0], out[:, n1:]], 1)
        a, b = out.clamp_min(-1e6), p["out"][k].clamp_min(-1e6)
        worst[k] = float((a - b).abs().max())
    return worst


def main():
    a = argparse.ArgumentParser()
    a.add_argument("src", type=Path)
    a.add_argument("dst", type=Path)
    a.add_argument("--tmp", type=Path)
    a.add_argument("--hot", action="store_true")
    a.add_argument("--rules-only", action="store_true", help="只改规则，保留队伍库和选人优化器，要求静态表一致")
    a = a.parse_args()
    from .league import League
    from .arena import Arena
    from .draft import Drafter
    from .squads import Squads, fill_res, PIDX, NP

    refit = lambda games: [{**g, "sides": [{**x, "team": fill_res(x["team"])} for x in g["sides"]]} for g in games]
    src, dst = a.src.resolve(), a.dst.resolve()
    require(not (dst / "latest.pt").exists(), "目标目录里已有检查点")
    dst.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(8)
    s = torch.load(src / "latest.pt", map_location="cpu", weights_only=True)
    require(s["sign"]["net"] == C["net"] and s["sign"]["engine"]["lib"] == digest(src / "engine/build/libseer.so"), "检查点与旧引擎快照不匹配")
    if "arenas" in s:  # 多卡存的盘：各进程的对局数加起来，当作一份
        parts = s.pop("arenas")
        every = [p["arena"] for p in parts]
        pairs = {k: [sum(a["pairs"].get(k, [0, 0])[i] for a in every) for i in (0, 1)] for k in {k for a in every for k in a["pairs"]}}
        s.update(arena={**every[0], "games": sum(a["games"] for a in every), "pairs": pairs}, rng=parts[0]["rng"], gpu_rng=parts[0]["gpu_rng"])
    old = old_tables(src / "engine")
    if a.rules_only:
        require(s["sign"]["engine"]["sign"] == ENGINE["sign"] and np.array_equal(old["pet"], se.pet_table())
                and np.array_equal(old["skill"], se.skill_table()), "静态表或结构已变，不能按纯规则迁移")
    with tempfile.TemporaryDirectory(dir=a.tmp or dst) as tmp:
        p = probe(src, Path(tmp), 64 if a.hot else 1024)
    mapping = Map(old, {})
    p["x"] = mapping.observations(p["x"])
    agent, move, trained = convert(s, old, p["names"])
    if "slow" in s["agent"]:
        agent["slow"] = move(s["agent"]["slow"])
    league = copy.deepcopy(s["league"])
    league["snapshots"] = {k: move(v) for k, v in league["snapshots"].items()}
    worst = compare(p, dict(model=agent["model"], avg=agent["avg"], **({"slow": agent["slow"]} if "slow" in agent else {}), **{"l:" + k: v for k, v in league["snapshots"].items()}))
    print("新旧输出最大差", {k: f"{v:.1e}" for k, v in worst.items()}, flush=True)
    require(all(v < 2e-3 for v in worst.values()), "搬过去的网络输出不一致")

    draft_net = Draft(Net(**C["net"]))
    pickers = Map(old, draft_net.state_dict())
    pick = lambda w: pickers.model(w, {})
    draft = s.get("draft")
    if draft:
        draft = dict(model=pick(draft["model"]), avg=pick(draft["avg"]), opt=pickers.draft_opt(draft["opt"], draft_net) if a.hot else (draft["opt"] if a.rules_only else None),
                     bag=[], began=draft["began"], updates=draft["updates"])
        league["drafts"] = {k: pick(v) for k, v in league.get("drafts", {}).items()}

    if a.hot:
        lib = Squads.refresh(s["squads"])
    else:
        lib = Squads.from_state(s["squads"]) if a.rules_only else Squads.carry(s["squads"])
    torch.save(lib.state(), dst / "squads-start.pt")
    lg = League("cpu")
    lg.data = league
    drafter = Drafter("cpu", Net(**C["net"]))
    if draft:
        drafter.load(draft)
    arena = Arena(lib, lg, s["sign"]["envs"], 13, drafter)
    for k in ("number", "games", "pairs"):
        setattr(arena, k, getattr(arena, k) + s["arena"][k] if k == "number" else s["arena"][k])
    c = s["counters"]
    c.update(latest={}, bad=0, changes=[*c["changes"], dict(steps=c["steps"], engine=ENGINE["version"], note=f"从 {src.name} 换引擎续训")], next_eval=c["steps"])
    sign = dict(engine=ENGINE, net=C["net"], envs=s["sign"]["envs"])
    offsets = [0] * len(s["offsets"])
    if a.hot:
        shutil.copyfile(src / "metrics.jsonl", dst / "metrics.jsonl")
        offsets[0] = (dst / "metrics.jsonl").stat().st_size
    torch.save(dict(sign=sign, agent=agent, hot=s.get("hot", {}), league=league, squads=lib.state(), arena=arena.state(), rng=s["rng"], gpu_rng=s["gpu_rng"], **({"draft": draft} if draft else {}),
                    elapsed=s["elapsed"], offsets=offsets, counters=c), dst / "latest.part")
    for f in src.glob("policy-*.pt"):
        q = torch.load(f, map_location="cpu", weights_only=True)
        torch.save(dict(sign=sign, steps=q["steps"], model=move(q["model"]), **({"draft": pick(q["draft"])} if "draft" in q else {})), dst / f.name)
    for f in ("base.pt", "anchor2.pt"):  # 固定基准一起搬，前后分数可比
        if (src / f).exists():
            q = torch.load(src / f, map_location="cpu", weights_only=True)
            if "draft" in q:
                q["draft"] = pick(q["draft"])
            torch.save(dict(q, sign=sign, model=move(q["model"])), dst / f)
    for k in ("holdout.pkl", "future.pkl", "fresh.pkl"):  # 评测对局沿用，前后分数可比；只把抗性补满（1.2.2 起是 6 项加全抗）
        if (src / k).exists():
            (dst / k).write_bytes(pickle.dumps(refit(pickle.loads((src / k).read_bytes()))))
    if (src / "draft.pkl").exists():
        book = pickle.loads((src / "draft.pkl").read_bytes())
        rating = np.zeros(NP, dtype=book["pet_rating"].dtype)
        rating[PIDX[np.asarray(s["squads"]["pet_ids"])]] = book["pet_rating"]
        book["pet_rating"] = rating
        (dst / "draft.pkl").write_bytes(pickle.dumps({**book, "specs": fill_res(book["specs"])}))
    if draft:
        torch.save(dict(sign=sign, steps=c["steps"], model=agent["avg"], draft=draft["avg"]), dst / "policy.part")
        os.replace(dst / "policy.part", dst / f"policy-{c['steps']}.pt")
    note = dict(src=str(src), steps=c["steps"], rules_only=a.rules_only, old=s["sign"]["engine"], new=ENGINE, checkpoint=digest(src / "latest.pt"), worst=worst,
                trained={k: int(v.sum()) for k, v in trained.items()}, added={k: len(agent["model"][k]) - len(s["agent"]["model"][k]) for k in trained})
    (dst / "migrated.json").write_text(json.dumps(note, ensure_ascii=False, indent=1))
    os.replace(dst / "latest.part", dst / "latest.pt")
    print(json.dumps({k: note[k] for k in ("steps", "trained", "added")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
