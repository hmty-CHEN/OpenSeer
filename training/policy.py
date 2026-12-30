"""导出纯参数 NPZ，或在本地重建的模拟器中进行配对评估。"""
import argparse
from pathlib import Path

import numpy as np
import torch

from .data import C, ENGINE, require
from .draft import Draft
from .evaluate import interval, match
from .net import EXTRA, GROWN
from .ppo import network
from .squads import holdout


def models():
    battle = network("cpu").eval()
    return {"model": battle, "draft": Draft(battle).eval()}


def public_parameters(nets):
    for group, net in nets.items():
        for name, tensor in net.named_parameters():
            if group == "model" and name.split(".")[0] in EXTRA:
                continue
            yield group, name, tensor


def export(source, output):
    state = torch.load(source, map_location="cpu", weights_only=True)
    require(state["sign"]["engine"]["version"] == ENGINE["version"]
            and state["sign"]["engine"]["sign"] == ENGINE["sign"]
            and state["sign"]["net"] == C["net"], "模型与当前引擎或网络结构不一致")
    nets = models()
    for group, net in nets.items():
        for name, tensor in net.named_buffers():
            if name in state[group]:
                require(torch.equal(tensor, state[group][name]), f"静态表不一致 {name}")
    arrays = {}
    for group, name, expected in public_parameters(nets):
        value = state[group][name]
        require(value.shape == expected.shape and value.dtype == torch.float32
                and torch.isfinite(value).all().item(), f"参数异常 {name}")
        arrays[f"{group}.{name}"] = value.detach().numpy().copy()
    with output.open("xb") as f:
        np.savez(f, **arrays)
    print(f"{len(arrays)} 个数组，共 {sum(a.size for a in arrays.values()):,} 个参数")


@torch.no_grad()
def load(path, device="cpu"):
    nets = models()
    with np.load(path, allow_pickle=False) as data:
        keys = [f"{g}.{k}" for g, k, _ in public_parameters(nets)]
        require(sorted(data.files) == sorted(keys), "权重字段不匹配")
        for group, name, tensor in public_parameters(nets):
            a = data[f"{group}.{name}"]
            if group == "model" and name in GROWN and a.shape == (tensor.shape[0], tensor.shape[1] - GROWN[name]):
                a = np.pad(a, ((0, 0), (0, GROWN[name])))
            require(a.shape == tuple(tensor.shape) and a.dtype == np.float32
                    and np.isfinite(a).all(), f"参数异常 {name}")
            tensor.copy_(torch.from_numpy(a))
    return tuple(n.to(device).requires_grad_(False) for n in nets.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    save = commands.add_parser("export", help="从本地 policy 或 live 快照导出")
    save.add_argument("source", type=Path)
    save.add_argument("output", type=Path)
    test = commands.add_parser("eval", help="与规则策略对战")
    test.add_argument("weights", type=Path)
    test.add_argument("--pairs", type=int, default=4, help="每类背包的配对数")
    test.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    test.add_argument("--opponent", default="type", choices=["type", "power", "random"])
    a = parser.parse_args()
    if a.command == "export":
        export(a.source, a.output)
        return
    require(a.pairs > 0, "每类至少需要一对")
    torch.set_num_threads(4)
    battle, _ = load(a.weights, a.device)
    seed = C["eval"]["seed"]
    result = match(battle, a.opponent, holdout(seed, a.pairs), seed)
    scores = result["blocks"]
    low, high = interval(scores)
    print(f"对手 {a.opponent}，胜平负 {result['wdl'].tolist()}，得分率 {scores.mean():.2%}，"
          f"按配对重采样的 95% 区间 [{low:.2%}, {high:.2%}]")


if __name__ == "__main__":
    main()
