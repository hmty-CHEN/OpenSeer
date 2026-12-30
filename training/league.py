"""对手池：当前自己、近期版本、按难度抽的历史版本、少量脚本。历史版本按步数等比留存，避免全是近亲。"""

import numpy as np
import torch

from .data import S
from .ppo import network

GAIN = 6.0


class League:
    def __init__(self, dev):
        self.dev, self.nets = dev, {}
        self.data = dict(active=[], steps={}, recent={}, snapshots={}, elo={}, current=1000.0, ladder=[])

    def rotate(self, rng):
        """每批只让 3 个历史版本新开局，越难打的越常轮到。同时在场的网络少，推理才能成批。"""
        d = self.data
        old = d["active"][:-1]
        if old:
            w = np.array([(1 - (sum(d["recent"][k]) + 8) / (len(d["recent"][k]) + 16)) ** 2 for k in old])
            p = 0.85 * w / w.sum() + 0.15 / len(w)
            d["turn"] = [str(k) for k in rng.choice(old, min(3, len(old)), replace=False, p=p)]

    def choose(self, rng):
        d, names = self.data, self.data["active"]
        mix = S["bootstrap" if not names else "warm" if len(names) < 3 else "league"]
        key = rng.choice(list(mix), p=list(mix.values())).item()
        if key == "recent":
            return names[-1]
        if key == "history":
            turn = [k for k in d.get("turn", []) if k in names] or names[:-1]
            return turn[int(rng.integers(len(turn)))]
        if key == "scripts":
            return "type" if rng.random() < 0.7 else "power"
        return key

    def record(self, opp, score):
        d = self.data
        if opp in d["recent"]:
            d["recent"][opp] = (d["recent"][opp] + [score])[-512:]
            d["current"] += GAIN * (score - 1 / (1 + 10 ** ((d["elo"][opp] - d["current"]) / 400)))

    def admit(self, steps, net, draft=None):
        d, name = self.data, f"v{steps}"
        if draft is not None:
            d.setdefault("drafts", {})[name] = {k: v.detach().cpu().clone() for k, v in draft.state_dict().items()}
        d["snapshots"][name] = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        d["active"].append(name)
        d["steps"][name], d["recent"][name], d["elo"][name] = steps, [], d["current"]
        d["ladder"].append(dict(name=name, elo=round(d["current"], 1)))
        while len(d["active"]) > S["limit"]:
            at = [d["steps"][k] for k in d["active"]]
            gap = [at[i + 1] / at[i - 1] for i in range(1, len(at) - 2)]
            old = sum(a < at[-1] / 10 for a in at)  # 不到当前一成步数的只留最老一个，其余早被打穿，占着位置没用
            d["active"].pop(1 if old > 1 else 1 + int(np.argmin(gap)))
        return name

    def resolve(self, name):
        if name not in self.nets:
            with torch.random.fork_rng(devices=[]):  # 建网的随机初始化不占用训练的随机数
                net = network(self.dev)
            net.load_state_dict(self.data["snapshots"][name])
            self.nets[name] = net.requires_grad_(False).eval()
        return self.nets[name]

    def prune(self, playing):
        live = set(playing) | set(self.data["active"])
        for k in [k for k in self.data["snapshots"] if k not in live]:
            self.nets.pop(k, None)
            for t in ("snapshots", "recent", "elo", "steps"):
                self.data[t].pop(k)
            self.data.get("drafts", {}).pop(k, None)
