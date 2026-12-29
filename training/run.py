"""赛尔号对战网络长训。用 training/launch.sh 启动；目录里放 STOP 文件即在批次边界存盘退出。"""

import argparse
import faulthandler
import fcntl
import json
import math
import os
import pickle
import shutil
import signal
import time
import zlib
from pathlib import Path

import numpy as np
import torch

from . import dist, throttle
from .arena import Arena
from .data import C, ENGINE, P, S, digest, require
from .draft import Drafter
from .evaluate import evaluate, versus_draft
from .league import League
from .net import EXTRA
from .ppo import Learner, network
from .squads import Squads, held_squads, holdout, holdout_future

HERE = Path(__file__).parent
SPACING = 40_000_000  # 单独保存策略文件的间隔
SPARE = float(os.environ.get("SEER_SPARE_GB", 30)) * 2**30  # 硬盘剩余低于这个数就存盘停下
ROLL = 256 * 2**20  # 对局和阵容日志写满即换新文件，只留上一份
LOGS = ("metrics.jsonl", "games.zlib", "squads.zlib")
COUNTERS = ("steps", "updates", "next_snap", "next_eval", "next_evolve", "bad", "evals", "latest", "rates", "changes")


def atomic(path, writer):
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("wb") as f:
        writer(f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def lean_state(net):
    """给推理和历史对比用的权重。只在训练时用的预测头不带，旧代码也能直接读。"""
    return {k: v for k, v in net.state_dict().items() if k.split(".")[0] not in EXTRA}


class Run:
    def __init__(self, a):
        self.a, self.path = a, a.out.resolve()
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = (self.path / "run.lock").open("a")
        if dist.MAIN:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.stop, self.before, self.began = False, 0.0, time.monotonic()
        self.ckpt = self.path / "latest.pt"
        self.sign = dict(engine=ENGINE, net=C["net"], envs=a.envs)
        self.steps = self.updates = self.bad = 0
        self.next_snap = self.next_eval = 500_000
        self.next_evolve = C["evolve"]
        self.evals, self.rates, self.latest = [], [], {}
        self.changes, self.games_all = [], 0
        require(a.resume or not self.ckpt.exists(), "目录里已有训练，请加 --resume")

        self.agent, self.league = Learner(a.device, a.batch), League(a.device)
        self.drafter = Drafter(a.device, self.agent.avg)
        state = torch.load(self.ckpt, map_location="cpu", weights_only=True) if a.resume else None
        lib = state["squads"] if state else torch.load(HERE / "data/squads-v6.pt", map_location="cpu", weights_only=True)
        self.squads = Squads.from_state(lib)
        if not state and dist.MAIN:
            shutil.copyfile(HERE / "data/squads-v6.pt", self.path / "squads-start.pt")
        self.arena = Arena(self.squads, self.league, a.envs, a.seed + 7919 * dist.RANK + (state["counters"]["steps"] if state else 0), self.drafter)
        if state:
            self.restore(state)
            self.games_all = sum(dist.gather(self.arena.games))
        e = C["eval"]
        fresh = lambda seed, n: holdout_future(seed, n, fresh=True)
        self.games, self.future, self.fresh = (
            self.fixed(name, make, e["seed"], n)
            for name, make, n in (("holdout.pkl", holdout, e["pairs"]), ("future.pkl", holdout_future, e["future"]), ("fresh.pkl", fresh, e["fresh"]))
        )
        self.book = self.fixed("draft.pkl", lambda seed, n: held_squads(seed, n, self.squads.pet_rating), e["seed"], e["draft"])
        self.lean()
        nets = self.agent.net, self.agent.avg, self.drafter.net, self.drafter.avg
        dist.spread(*nets)
        dist.alias(*nets)
        self.marks = {}  # 固定基准：base 为首次续训时保存的模型，anchor2 为可选的固定对手
        for name, file in (("base", "base.pt"), ("anchor2", "anchor2.pt")):
            if name == "base" and dist.MAIN and state and not (self.path / file).exists():
                atomic(self.path / file, lambda f: torch.save(dict(steps=self.steps, model=self.agent.avg.state_dict()), f))
            dist.wait()
            if (self.path / file).exists():
                s = torch.load(self.path / file, map_location="cpu", weights_only=True)
                self.marks[name] = s["steps"], self.frozen(s["model"])
        code = {p.name: digest(p)[:16] for p in sorted(HERE.glob("*.py"))}
        keep = self.path / "code" / f"{self.steps}-{time.strftime('%m%d-%H%M%S')}"  # 每次启动存一份当时的代码
        if dist.MAIN:
            shutil.copytree(HERE, keep, ignore=lambda d, names: [n for n in names if not n.endswith((".py", ".json", ".sh")) and n != "tests"])
        self.event("start", engine=ENGINE, config=C, code=code, target=a.target, torch=torch.__version__, world=dist.CARDS, per=dist.PER, envs=a.envs, length=a.steps, minibatch=a.batch,
                   params=sum(p.numel() for p in self.agent.net.parameters()))
        self.began = time.monotonic()
        if state:
            self.export_live()

    def fixed(self, name, make, seed, pairs):
        """评测对局只生成一次，整个训练期间不变。"""
        p = self.path / name
        if not p.exists() and dist.MAIN:
            atomic(p, lambda f: pickle.dump(make(seed, pairs), f))
        dist.wait()
        return pickle.loads(p.read_bytes())

    def elapsed(self):
        return self.before + time.monotonic() - self.began

    def restore(self, s):
        require(all(s["sign"][k] == self.sign[k] for k in ("engine", "net")), "引擎或网络结构与检查点不一致")
        self.agent.load(s["agent"])
        if "draft" in s:
            self.drafter.load(s["draft"])
        else:
            self.drafter.adopt(self.agent.avg)
        self.league.data = s["league"]
        parts = s.get("arenas") or [dict(arena=s["arena"], rng=s["rng"], gpu_rng=s["gpu_rng"])]
        if s["sign"]["envs"] == self.a.envs and len(parts) == dist.WORLD:
            mine = parts[dist.RANK]
            self.arena.load(mine["arena"])
            torch.set_rng_state(mine["rng"])
            if self.a.device == "cuda" and mine["gpu_rng"] is not None:
                torch.cuda.set_rng_state(mine["gpu_rng"])
        else:  # 卡数或并行局数变了：没打完的对局作废，从新开局，只接着计数
            torch.manual_seed(self.a.seed + 7919 * dist.RANK + s["counters"]["steps"])
            if dist.MAIN:
                old = [p["arena"] for p in parts]
                self.arena.games = sum(o["games"] for o in old)
                self.arena.pairs = {k: [sum(o["pairs"].get(k, [0, 0])[i] for o in old) for i in (0, 1)] for k in {k for o in old for k in o["pairs"]}}
        self.before = s["elapsed"]
        for k in COUNTERS:
            setattr(self, k, s["counters"].get(k, getattr(self, k)))
        for name, size in zip(LOGS, s["offsets"]) if dist.MAIN else ():
            p = self.path / name
            have = p.stat().st_size if p.exists() else 0
            require(have >= size or name != LOGS[0], f"{name} 比检查点记录的短")
            if have > size:  # 检查点之后的记录作废，另存备查
                with p.open("rb+") as f, (self.path / f"{name}.tail-{time.time_ns()}").open("xb") as out:
                    f.seek(size)
                    shutil.copyfileobj(f, out)
                    f.truncate(size)
            for old in sorted(self.path.glob(f"{name}.tail-*"))[:-1]:
                old.unlink()

    def checkpoint(self):
        parts = dist.gather(dict(arena=self.arena.state(), rng=torch.get_rng_state(), gpu_rng=torch.cuda.get_rng_state() if self.a.device == "cuda" else None))
        if dist.MAIN:
            self.save(parts)
        dist.wait()

    def save(self, parts):
        if self.ckpt.exists():
            link = self.path / "previous.link"
            link.unlink(missing_ok=True)
            os.link(self.ckpt, link)
            os.replace(link, self.path / "previous.pt")
        for p in (self.path / k for k in LOGS[1:]):
            if p.exists() and p.stat().st_size > ROLL:
                os.replace(p, p.with_suffix(".old"))
        size = [p.stat().st_size if p.exists() else 0 for p in (self.path / k for k in LOGS)]
        s = dict(
            sign=self.sign, agent=self.agent.state(), draft=self.drafter.state(), league=self.league.data, squads=self.squads.state(), arenas=parts,
            elapsed=self.elapsed(), offsets=size, counters={k: getattr(self, k) for k in COUNTERS},
        )
        atomic(self.ckpt, lambda f: torch.save(s, f))

    def segment(self, name, rows):
        """逐局记录只留 0 号卡那一份，够统计用。"""
        if rows and dist.MAIN:
            b = zlib.compress(dump(rows), 1)
            with (self.path / name).open("ab") as f:
                f.write(len(b).to_bytes(4, "little") + b)

    def event(self, kind, **kw):
        if not dist.MAIN:
            return
        raw = dump(dict(event=kind, steps=self.steps, batch=self.updates, time=time.time(), games=self.games_all, **kw))
        with (self.path / LOGS[0]).open("ab") as f:
            f.write(raw + b"\n")
        if kind != "train" or self.updates % 10 == 0:
            print(raw[:420].decode(errors="replace"), flush=True)

    def publish(self, status):
        if not dist.MAIN:
            return
        ar, d = self.arena, self.league.data
        raw = dump(dict(
            time=time.time(), pid=os.getpid(), engine=ENGINE["version"], envs=self.a.envs * dist.WORLD, minibatch=self.a.batch * dist.CARDS, world=dist.CARDS, per=dist.PER, status=status,
            steps=self.steps, updates=self.updates, target=self.a.target, games=self.games_all, illegal=ar.invalid, elapsed=self.elapsed(),
            speed=sum(self.rates) / max(1, len(self.rates)), health=self.latest, evals=[*self.evals[:-200:max(1, len(self.evals) // 200)], *self.evals[-200:]], squads=self.squads.stats(), pairs=ar.pairs,
            ladder=[*d["ladder"], dict(name="当前", elo=round(d["current"], 1))], pool=d["active"], changes=self.changes,
            device=self.a.device,
            peak_mib=round(torch.cuda.max_memory_allocated() / 2**20) if self.a.device == "cuda" else 0,
        ))
        atomic(self.path / "status.json", lambda f: f.write(raw))
        atomic(self.path / "status.js", lambda f: f.write(b"window.seerUpdate(" + raw + b");"))

    def past(self):
        """最接近一半步数的历史版本，从对手池和单独保存的策略文件里挑。用来看是否还在进步。"""
        found = {v: k for k, v in self.league.data["steps"].items()}
        found.update({int(p.stem[7:]): p for p in self.path.glob("policy-*.pt")})
        found = {k: v for k, v in found.items() if 0 < k < self.steps}
        if not found:
            return None
        k = min(found, key=lambda n: abs(math.log(2 * n / self.steps)))
        if isinstance(found[k], str):
            return k, self.league.resolve(found[k])
        return k, self.frozen(torch.load(found[k], map_location="cpu", weights_only=True)["model"])

    def past_draft(self):
        """选人网络从开始学到现在、步数居中的那个版本。"""
        began = self.drafter.began
        if began is None:
            return None
        at, old = self.league.data["steps"], self.league.data.get("drafts", {})
        found = {at[k]: v for k, v in old.items() if began < at[k] < self.steps}
        for p in self.path.glob("policy-*.pt"):
            if began < int(p.stem[7:]) < self.steps:
                found.setdefault(int(p.stem[7:]), p)
        if not found:
            return None
        k = min(found, key=lambda n: abs(2 * n - began - self.steps))
        s = found[k] if isinstance(found[k], dict) else torch.load(found[k], map_location="cpu", weights_only=True)["draft"]
        return k, self.drafter.frozen(s)

    def lean(self):
        """选人网络还不如旧规则时只管一半对局，超过后管八成。"""
        score = next((e["draft"]["score"] for e in reversed(self.evals) if e.get("draft")), 0)
        self.arena.share = C["draft"]["share"][int(score >= 0.5)]

    def frozen(self, state):
        with torch.random.fork_rng(devices=[]):
            net = network(self.a.device)
        net.load_state_dict(state)
        return net.requires_grad_(False).eval()

    def assess(self):
        self.publish("评测中")
        t = time.monotonic()
        net, now, old, past, seed = self.agent.avg, self.drafter.avg, self.past_draft(), self.past(), C["eval"]["seed"]
        drafts = dict(rule=lambda: versus_draft(net, now, None, self.book, seed))
        if old:
            drafts["half"] = lambda: dict(steps=old[0], **versus_draft(net, now, old[1], self.book, seed + 1))
        r = evaluate(net, self.games, dict(future=self.future, fresh=self.fresh), {**self.marks, **(dict(half=past) if past else {})}, drafts)
        d = r.pop("drafts")
        r["draft"] = {**d["rule"], **({"half": d["half"]} if old else {})}
        self.event("eval", seconds=time.monotonic() - t, **r)
        self.evals.append(dict(steps=self.steps, **{k: v for k, v in r.items() if k != "details"}))
        self.lean()

    def export_live(self):
        """推理快照，保留最近两份，不改变半程评测的抽样间隔。"""
        if not dist.MAIN:
            return
        target = self.path / f"live-{self.steps}.pt"
        atomic(target, lambda f: torch.save(dict(sign=self.sign, steps=self.steps,
               model=lean_state(self.agent.avg), draft=self.drafter.avg.state_dict()), f))
        files = [p for p in self.path.glob("live-*.pt") if p.stem[5:].isdigit()]
        for p in sorted(files, key=lambda p: int(p.stem[5:]))[:-2]:
            p.unlink()

    def snapshot(self):
        name = self.league.admit(self.steps, self.agent.avg, self.drafter.avg)
        self.export_live()
        last = max((int(p.stem[7:]) for p in self.path.glob("policy-*.pt")), default=-SPACING)
        if dist.MAIN and (self.steps - last >= SPACING or self.steps >= (self.a.target or math.inf)):  # 池内版本都在检查点里，单独文件只按间隔留
            atomic(self.path / f"policy-{self.steps}.pt", lambda f: torch.save(dict(sign=self.sign, steps=self.steps, model=lean_state(self.agent.avg), draft=self.drafter.avg.state_dict()), f))
            self.tidy()
        dist.wait()
        self.event("admitted", name=name, members=self.league.data["active"], elo=self.league.data["current"])

    def tidy(self):
        """策略文件滚动：留最近 5 份，以及四成步数以来按 1.1 倍间隔的若干份（半程对比要用），约 15 份封顶。"""
        at = sorted(int(p.stem[7:]) for p in self.path.glob("policy-*.pt"))
        keep, last = set(at[-5:]), 0
        for k in at:
            if k >= 0.4 * self.steps and k >= 1.1 * last:
                keep.add(k)
                last = k
        for k in set(at) - keep:
            (self.path / f"policy-{k}.pt").unlink()

    def account(self):
        """各卡这一批的胜负收齐后一起记账。"""
        parts = dist.gather((self.arena.log, self.arena.games))
        self.arena.log = []
        self.arena.book(p[0] for p in parts)
        self.games_all = sum(p[1] for p in parts)

    def halt(self):
        return dist.reduce((self.stop or (self.path / "STOP").exists(), shutil.disk_usage(self.path).free < SPARE), "max")

    def loop(self):
        def stop(*_):
            self.stop = True

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        flag = self.path / "STOP"
        if dist.MAIN:
            flag.unlink(missing_ok=True)
        dist.wait()
        if not self.evals:
            self.assess()
        status = "已暂停"
        limit = self.a.target or math.inf
        while self.steps < limit:
            halt, full = self.halt()
            if halt or full:
                status = "磁盘空间不足" if full else status
                break
            t = time.monotonic()
            rec, last, games = self.arena.collect(self.agent, self.a.steps, self.updates)
            ready_at = time.monotonic()
            self.account()
            u = time.monotonic()
            m = self.agent.update(rec, last, self.steps)
            del rec, last
            m["draft"] = self.drafter.update(self.steps)
            self.segment(LOGS[1], games)
            self.steps += m["valid"]
            self.updates += 1
            now = time.monotonic()
            m.update(collect_s=ready_at - t, wait_s=u - ready_at, learn_s=now - u, seconds=now - t)
            self.latest = m
            self.rates = [*self.rates, m["valid"] / m["seconds"]][-20:]
            self.league.prune(k for part in dist.gather({k["opp"] for k in self.arena.matches}) for k in part)
            if self.updates % 50 == 0:
                m["gap"] = dist.spread(self.agent.net, self.agent.avg, self.drafter.net, self.drafter.avg)
            self.event("train", **m)
            self.bad = self.bad + 1 if m["rollback"] else 0
            if self.bad >= 5:
                status = "连续回滚，待排查"
                break
            ready = bool(self.league.data["active"])
            if self.steps >= self.next_eval:
                self.assess()
                self.next_eval += C["eval"]["every"] if ready else 500_000
            if self.steps >= self.next_snap:
                if ready or self.evals:
                    self.snapshot()
                    self.next_snap = self.steps + S["snapshot"]
                else:
                    self.next_snap += 500_000
            if self.steps >= self.next_evolve:
                new = self.squads.evolve(np.random.default_rng([self.a.seed, self.updates]))  # 各卡用同一串随机数，队伍库才一致
                self.segment(LOGS[2], [[int(i), k, x.tolist()] for i, k, x in new])
                self.event("evolve", added=len(new))
                self.next_evolve += C["evolve"]
            if self.updates % 80 == 0:  # 约 13 分钟
                self.checkpoint()
            self.publish("训练中")
        if self.steps >= limit:
            status = "阶段完成"
            self.snapshot()
            self.assess()
        self.checkpoint()
        self.publish(status)
        self.event("end", status=status)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--target", type=int, default=0, help="有效决策步数上限，0 为不设上限")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    p.add_argument("--envs", type=int, default=P["envs"])
    p.add_argument("--batch", type=int, default=P["minibatch"], help="每张卡一次更新的样本数")
    p.add_argument("--steps", type=int, default=P["steps"], help="每批每局走几步")
    p.add_argument("--seed", type=int, default=11)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--quick-eval", action="store_true", help="仅用于测试，以每类两对阵容评测")
    a = p.parse_args()
    if a.quick_eval:
        C["eval"].update(pairs=2, future=2, fresh=2, draft=2, resamples=50)
    require(a.envs % 2 == 0, "envs 需要为偶数")
    marker = a.out / "quick-eval"
    if a.resume:
        require(marker.exists() == a.quick_eval, "续训需沿用原来的 --quick-eval 设置")
    elif a.quick_eval and dist.MAIN and not (a.out / "latest.pt").exists():
        a.out.mkdir(parents=True, exist_ok=True)
        marker.touch()
    torch.set_num_threads(1)
    faulthandler.register(signal.SIGUSR1)  # kill -USR1 打印当前执行位置，查卡住用
    require(a.device == "cuda" or dist.WORLD == 1, "CPU 只支持单进程")
    require(min(a.envs, a.steps, a.batch) > 0 and a.target >= 0, "训练参数越界")
    dist.start()
    torch.manual_seed(a.seed)
    if a.device == "cuda":
        free, total = torch.cuda.mem_get_info()
        require(torch.cuda.is_bf16_supported() and free > (8 if dist.PER == 1 else 4) * 2**30, "显存不足或不支持 BF16")
        if dist.PER == 1:  # 一卡多进程时，学习进程要合并样本，占得比别人多，不设上限
            torch.cuda.set_per_process_memory_fraction(min(0.9, (free - 1.2 * 2**30) / total))
    throttle.enabled = a.device == "cuda"
    run = Run(a)
    try:
        run.loop()
    except Exception as e:
        run.event("failure", error=f"{type(e).__name__}: {e}"[:300])
        run.publish("异常停止")
        raise
    dist.stop()


if __name__ == "__main__":
    main()
