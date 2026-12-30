"""固定形状推理。双方、历史版本在同一条 CUDA 流里消费同一份观测，每步只同步一次动作。

历史对手坐固定席位：席位的网络、编译结果和 CUDA 图建好后不再销毁，换对手只覆盖权重。
（曾经随对手换出销毁推理图，编译结果共用的常量被一并释放，导致非法内存访问。）
"""

import torch

from .net import LATER
from .ppo import forward, network, select
from .throttle import pace

torch._dynamo.config.recompile_limit = 32
SIZES = (32, 96, 256)
SEATS = 6


class Inference:
    def __init__(self):
        self.defaults = None
        self.graphs, self.static, self.pool = {}, None, None
        self.seats, self.tick = [], 0  # 每席：名字、网络、最近使用时刻

    def seat(self, name, league):
        """返回坐着 name 的席位号；没有就占用最久没用的席位，本步都在用时才加席。"""
        k = next((i for i, s in enumerate(self.seats) if s["name"] == name), None)
        if k is None:
            k = min(range(len(self.seats)), key=lambda i: self.seats[i]["used"], default=None)
            if len(self.seats) < SEATS or self.seats[k]["used"] == self.tick:
                with torch.random.fork_rng(devices=[]):
                    net = network(league.dev).requires_grad_(False).eval()
                if self.defaults is None:
                    # 仅用新建网络的初值填补旧快照。复用席位时 net 上可能还留着上一位的推算层。
                    self.defaults = {k: v.detach().to("cpu", copy=True) for k, v in net.state_dict().items()
                                     if k.split(".")[0] in LATER}
                self.seats.append(dict(net=net))
                k = len(self.seats) - 1
            self.seats[k]["net"].load_state_dict({**self.defaults, **league.data["snapshots"][name]})  # 原地覆盖，地址不变
            self.seats[k]["name"] = name
        self.seats[k]["used"] = self.tick
        return k

    def call(self, name, net, index=None):
        if name not in self.graphs:
            fast = torch.compile(net, dynamic=False)  # 各席结构相同，编译结果共用，只有新形状才重编

            def run():
                return forward(fast, self.static if index is None else {k: t.index_select(0, index) for k, t in self.static.items()})

            stream = torch.cuda.Stream()
            stream.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(stream):
                run(), run()
            torch.cuda.current_stream().wait_stream(stream)
            graph = torch.cuda.CUDAGraph()
            self.pool = self.pool or torch.cuda.graph_pool_handle()  # 逐个回放、结果随即取走，中间显存可以共用
            with torch.cuda.graph(graph, pool=self.pool, stream=stream):
                out = run()
            self.graphs[name] = graph, index, out, fast
        graph, buffer, out, _ = self.graphs[name]
        if index is not None:
            buffer.copy_(index)
        graph.replay()
        return out

    def apply(self, x, learner, league, groups):
        if not x["mask"].is_cuda:
            lp, v = forward(learner.net, x)
            full = lp.clone()
            for name, j in groups.items():
                full[j] = forward(league.resolve(name), select(x, torch.as_tensor(j)))[0]
        else:
            self.tick += 1
            if self.static is None:
                self.static = {k: torch.empty_like(t) for k, t in x.items()}
            for k, t in x.items():
                self.static[k].copy_(t)
            lp, v = (t.clone() for t in self.call("learner", learner.net))
            full = lp.clone()
            # 先保留本步仍要出场的对手，避免字典顺序导致刚换出的模型又被换回。
            for seat in self.seats:
                if seat["name"] in groups:
                    seat["used"] = self.tick
            # 只做一次固定内存分配和 H2D 传输。分组次序与原始索引不变。
            if groups:
                flat = [i for rows in groups.values() for i in rows]
                indices = torch.tensor(flat, dtype=torch.long, pin_memory=True).to(lp.device, non_blocking=True)
                chunks = indices.split([len(rows) for rows in groups.values()])
            else:
                chunks = ()
            for name, rows in zip(groups, chunks, strict=True):
                k = self.seat(name, league)
                for block in rows.split(SIZES[-1]):
                    n = len(block)
                    size = next(s for s in SIZES if s >= n)
                    out = self.call((k, size), self.seats[k]["net"], torch.nn.functional.pad(block, (0, size - n)))[0]
                    full.index_copy_(0, block, out[:n])
        a = (full - torch.empty_like(full).exponential_().log()).argmax(1)
        pace()
        return lp, v, a
