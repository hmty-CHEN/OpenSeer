"""主线热更新入口。CLI 不加载引擎，单次提交全部生效或全部拒绝。"""
import argparse
import copy
import fcntl
import json
import math
import os
from pathlib import Path
import tempfile

DEFAULT = json.loads(Path(__file__).with_name("config.json").read_text())
FIXED = {"ppo.envs", "ppo.late.from", "draft.d", "draft.layers", "draft.heads", "league.ready",
         "eval.seed", "eval.pairs", "eval.fresh", "eval.future", "eval.draft"}


def leaves(d, prefix=""):
    for key, v in d.items():
        name = prefix + key
        if isinstance(v, dict):
            yield from leaves(v, name + ".")
        else:
            yield name, v


FIELDS = {k: v for k, v in leaves(DEFAULT)
          if k.split(".")[0] in ("rare", "evolve", "ppo", "draft", "league", "eval", "performance") and k not in FIXED}
FIELDS.update({"ppo.now.floor": 0., "ppo.now.entropy": 0., "ppo.now.lr_max": 0.})


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def config(changes, base=DEFAULT):
    check(type(changes) is dict, "需要 JSON 对象")
    cfg = copy.deepcopy(base)
    for k, v in changes.items():
        check(k in FIELDS, f"不支持热改 {k}")
        old = FIELDS[k]
        if k.startswith("performance."):
            check(type(v) is int and 0 <= v <= (256 if k.endswith(".reserve") else 1), f"{k} 数值越界")
        elif type(old) is int:
            check(type(v) is int and 0 < v <= 10**12, f"{k} 需要正整数")
        else:
            if isinstance(old, list):
                check(type(v) is list and len(v) == len(old), f"{k} 长度错误")
            for x in v if type(old) is list else [v]:
                check(type(x) in (float, int) and 0 <= x <= 1e6 and math.isfinite(x), f"{k} 数值越界")
        *parents, field = k.split(".")
        dest = cfg
        for p in parents:
            dest = dest.setdefault(p, {})
        dest[field] = v
    p, d, s = cfg["ppo"], cfg["draft"], cfg["league"]
    check(max(cfg["rare"], p["lam"], d["lam"], d["open"], *d["share"], p["settled"]["keep"]) <= 1
          and p["settled"]["edge"] < .5, "概率越界")
    check(max(*p["betas"], p["average"], d["average"], p["late"]["average"]) < 1, "平滑系数必须小于 1")
    for a in (p, d):
        check(0 < a["kl_target"] < a.get("kl_stop", a["kl_rollback"]) <= a["kl_rollback"], "KL 阈值顺序错误")
        check(0 < a["lr_min"] <= a["lr_max"] <= 1 and 0 < a["lr"] <= 1 and 0 < a["clip"] <= 1, "学习率或裁剪越界")
    for cap in (p["late"]["lr_max"], p["lr_late"], p.get("now", {}).get("lr_max", p["lr_max"])):
        check(p["lr_min"] <= cap <= 1, "学习率上限越界")
    check(p["eps"] > 0 and p["grad_clip"] > 0 and cfg["eval"]["sharp"] > 0, "eps、梯度裁剪和温度必须为正")
    check(s["limit"] >= 3, "联赛至少留 3 份")
    for name in ("bootstrap", "warm", "league"):
        check(abs(sum(s[name].values()) - 1) < 1e-9, f"league.{name} 比例和应为 1")
    for k, hi in {"ppo.steps": 512, "ppo.minibatch": 65536, "ppo.epochs": 32, "draft.epochs": 32,
                  "draft.least": 65536, "draft.batch": 65536, "eval.seeds": 64, "eval.resamples": 50000,
                  "league.limit": 64}.items():
        check(changes.get(k, 0) <= hi, f"{k} 超过 {hi}")
    return cfg


def write(path, obj):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


class Settings:
    def __init__(self, path, args):
        from .data import C

        self.path, self.last, self.values = path / "hot.json", None, {}
        self.base = copy.deepcopy(C)
        self.base["ppo"].update(steps=args.steps, minibatch=args.batch)

    def poll(self):
        try:
            raw = self.path.read_bytes()
            if raw == self.last:
                return None
            self.last = raw
            new = json.loads(raw)
            config(new, self.base)
            return new
        except FileNotFoundError:
            self.last = None  # 删除文件不撤销已生效的设置，清空请写 {}
        except (ValueError, OSError, RecursionError) as e:
            print(f"[hot] 已拒绝，保留上次设置 {str(e)[:200]}", flush=True)

    def apply(self, run, values, restoring=False):
        from .data import C, P
        from .ppo import plan
        cfg = config(values, self.base)
        prev = self.values
        changed = lambda k: prev.get(k) != values.get(k) and not restoring
        for key, attr in (("league.snapshot", "next_snap"), ("eval.every", "next_eval"), ("evolve", "next_evolve")):
            if changed(key):
                setattr(run, attr, run.steps + dict(leaves(cfg))[key])
        for key in ("ppo", "draft", "league", "eval", "performance"):
            C[key].clear()
            C[key].update(cfg[key])
        C.update(rare=cfg["rare"], evolve=cfg["evolve"])
        a, d = run.agent, run.drafter
        run.a.steps, run.a.batch = P["steps"], P["minibatch"]
        a.batch, a.micro = run.a.batch, min(run.a.batch, 2048)
        a.top = plan(run.steps)["top"]
        for g in a.opt.param_groups:
            g.update(betas=tuple(P["betas"]), eps=P["eps"], weight_decay=P["decay"])
        a.lr = P["lr"] if changed("ppo.lr") else a.lr
        d.opt.param_groups[1]["scale"] = C["draft"]["vocab"]
        d.lr = C["draft"]["lr"] if changed("draft.lr") else d.lr
        run.lean()
        self.values = values

    def report(self, run):
        from .ppo import plan
        info = dict(steps=run.steps, overrides=self.values, plan=plan(run.steps), lr=run.agent.lr, draft_lr=run.drafter.lr)
        write(run.path / "hot-applied.json", info)
        run.event("hot", **{k:v for k,v in info.items() if k != "steps"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("set", "reset", "show", "engine"))
    parser.add_argument("run", type=Path)
    parser.add_argument("items", nargs="*")
    a = parser.parse_args()
    root = a.run.resolve()
    check(root.is_dir(), "运行目录不存在")
    with (root.parent / f".{root.name}.hot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if a.action == "engine":
            from .switch import stage
            check(len(a.items) == 1, "请给出一个已编译的 engine 目录")
            return stage(root, Path(a.items[0]).resolve())
        path = root / "hot.json"
        applied = root / "hot-applied.json"
        last = json.loads(applied.read_bytes()) if applied.exists() else {}
        values = {} if a.action == "reset" and not a.items else (
            json.loads(path.read_bytes()) if path.exists() else last.get("overrides", {}))
        if a.action == "show":
            print(json.dumps(dict(requested=values, applied=last, supported=sorted(FIELDS)), ensure_ascii=False, indent=2))
            return
        if a.action == "set":
            check(a.items, "请给出 key=value")
            for pair in a.items:
                key, raw = pair.split("=", 1)
                values[key] = json.loads(raw)
        else:
            for k in a.items:
                values.pop(k)
        config(values)
        write(path, values)
        print("已提交，下一批前读取", values)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
