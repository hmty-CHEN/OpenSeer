"""多卡并行。每张卡有一个学习进程（同卡第一个）和若干只打对局的进程，SEER_PER_CARD 是每卡进程数。

- 各进程各打各的对局；样本用显存共享交给同卡的学习进程，不经过内存。
- 各卡学习进程之间梯度取平均；同卡其他进程直接用学习进程那份参数（同一块显存），不用同步。
- 对手战绩、队伍评分每批按进程号排序，只记一次，再把结果同步给所有进程。
SEER_PIPE=1 时每卡第一个进程只管学习、不打对局，其余进程边学边打下一批，见 run.py 的 stream。
单进程时（没有 WORLD_SIZE）全部直通，行为与原来一致。启动见 training/launch.sh。
"""

import datetime
import os

import torch
import torch.distributed as td
from torch.multiprocessing.reductions import reduce_tensor

RANK, WORLD, LOCAL = (int(os.environ.get(k, d)) for k, d in (("RANK", 0), ("WORLD_SIZE", 1), ("LOCAL_RANK", 0)))
PER = int(os.environ.get("SEER_PER_CARD", 1))
CARDS, CARD = WORLD // PER, LOCAL // PER
MAIN, LEAD = RANK == 0, RANK % PER == 0
PIPE = PER > 1 and os.environ.get("SEER_PIPE") == "1"
ACTS = not (PIPE and LEAD)  # 这个进程打不打对局
ACTORS = [r for r in range(WORLD) if not PIPE or r % PER]  # 打对局的进程，按进程号排
SEAT = ACTORS.index(RANK) if ACTS else 0  # 在上面排第几，检查点按这个顺序存取
CLERK = (CARDS - 1) * PER  # 流水线里在学习空档记账的进程，放最后一张卡，和写盘的 0 号分开
if PIPE and LEAD:  # 学习进程每批都有空等，让同卡采样的显卡任务先跑（MPS 的优先级，1 比默认低一档），要在用显卡之前设
    os.environ.setdefault("CUDA_MPS_CLIENT_PRIORITY", "1")
_leads = _wire = _card = None  # 学习进程之间（数字）、学习进程之间（梯度）、同卡之间


def start():
    global _leads, _wire, _card
    if WORLD == 1:
        return
    if torch.cuda.is_available():
        torch.cuda.set_device(CARD)
    if cores := os.environ.get("SEER_CORES"):  # 每个进程一段处理器核心，互不抢缓存。形如 0-3,96-99;4-7,100-103;…
        span = lambda s: range(int(s.split("-")[0]), int(s.split("-")[-1]) + 1)
        os.sched_setaffinity(0, {c for s in cores.split(";")[LOCAL].split(",") for c in span(s)})
    wait = datetime.timedelta(minutes=20)
    td.init_process_group("gloo", timeout=wait)
    leads = list(range(0, WORLD, PER))
    _leads = td.new_group(leads, backend="gloo", timeout=wait)
    if CARDS > 1:
        _wire = td.new_group(leads, backend="nccl", timeout=wait)
    for first in leads:
        g = td.new_group(list(range(first, first + PER)), backend="gloo", timeout=wait)
        if first == RANK - RANK % PER:
            _card = g


def reduce(values, how="sum", leads=False):
    """一组数字求和、求最小或最大。leads=True 只在各卡学习进程之间。"""
    if WORLD == 1 or (leads and CARDS == 1):
        return list(values)
    t = torch.tensor([float(v) for v in values], dtype=torch.float64)
    td.all_reduce(t, op=dict(sum=td.ReduceOp.SUM, min=td.ReduceOp.MIN, max=td.ReduceOp.MAX)[how], group=_leads if leads else None)
    return t.tolist()


def mean(values):
    """各卡学习进程的平均。"""
    return [v / CARDS for v in reduce(values, leads=True)]


def gather(x):
    """收齐所有进程的对象，按进程号排好，人人都拿到同一份。"""
    if WORLD == 1:
        return [x]
    out = [None] * WORLD
    td.all_gather_object(out, x)
    return out


def gather_main(x):
    """仅主进程需要完整检查点，其他进程不接收也不反序列化。"""
    if WORLD == 1:
        return [x]
    out = [None] * WORLD if MAIN else None
    td.gather_object(x, out, dst=0)
    return out


def score_batch(local, score):
    """学习使用 _card/_leads/_wire 子组时，WORLD 只做 CPU 记账，按 rank 顺序。
    有采样进程时让 1 号进程算分，避免学习进程争用 Python 解释器。"""
    if WORLD == 1:
        return score([local])
    owner = 1 if PER > 1 else 0
    rows = [None] * WORLD if RANK == owner else None
    td.gather_object(local, rows, dst=owner)
    box = [score(rows) if RANK == owner else None]
    td.broadcast_object_list(box, src=owner)
    return box[0]


def collect_at(x, dst):
    """把对象收到一个进程，按进程号排好，其余进程拿到 None。"""
    out = [None] * WORLD if RANK == dst else None
    td.gather_object(x, out, dst=dst)
    return out


def announce(x, src):
    """一个进程的对象发给所有进程。"""
    box = [x]
    td.broadcast_object_list(box, src=src)
    return box[0]


def wait():
    if WORLD > 1:
        td.barrier()


def _drain():
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def _pack(x):
    if torch.is_tensor(x) and x.is_cuda:
        return ("cuda", reduce_tensor(x))
    return {k: _pack(v) for k, v in x.items()} if isinstance(x, dict) else [_pack(v) for v in x] if isinstance(x, list) else x


def _open(x):
    if isinstance(x, tuple) and x and x[0] == "cuda":
        f, a = x[1]
        return f(*a)
    return {k: _open(v) for k, v in x.items()} if isinstance(x, dict) else [_open(v) for v in x] if isinstance(x, list) else x


def hand(x):
    """同卡各进程把东西交给学习进程，学习进程拿到列表，其余拿到 None。显存里的张量只交句柄；交出去的一方要留着原件直到 tell 返回。"""
    if PER == 1:
        return [x]
    if not LEAD:
        _drain()
    out = [None] * PER if LEAD else None
    td.gather_object(None if LEAD else _pack(x), out, dst=RANK - RANK % PER, group=_card)
    return [*([] if PIPE else [x]), *(_open(y) for y in out[1:])] if LEAD else None


def tell(x=None):
    """学习进程干完后把结果告诉同卡其他进程，也表示交来的显存用完了、参数已更新好。"""
    if PER == 1:
        return x
    if LEAD:
        _drain()
    box = [x]
    td.broadcast_object_list(box, src=RANK - RANK % PER, group=_card)
    return box[0]


@torch.no_grad()
def alias(*nets):
    """同卡其他进程改用学习进程那份参数。要在建推理图之前做。"""
    if PER == 1:
        return
    ts = [t for n in nets for t in (*n.parameters(), *n.buffers())]
    box = [_pack([t.detach() for t in ts]) if LEAD else None]
    td.broadcast_object_list(box, src=RANK - RANK % PER, group=_card)
    if not LEAD:
        for t, s in zip(ts, _open(box[0]), strict=True):
            t.data = s
    torch.cuda.empty_cache()
    wait()


@torch.no_grad()
def average(net):
    """各卡梯度取平均。没有梯度的参数按零算，保证各卡张量个数一致。"""
    if CARDS == 1:
        return
    ps = [p for p in net.parameters() if p.requires_grad]
    for p in ps:
        if p.grad is None:
            p.grad = torch.zeros_like(p)
    gs = [p.grad for p in ps]
    flat = torch.cat([g.flatten() for g in gs]).bfloat16()  # 半精度传输，时间减半；舍入误差约千分之四，远小于梯度噪声。各卡收到的和相同，参数不会走散
    td.all_reduce(flat, group=_wire)
    flat = flat.float() / CARDS
    torch._foreach_copy_(gs, [v.view_as(g) for v, g in zip(flat.split([g.numel() for g in gs]), gs, strict=True)])


@torch.no_grad()
def spread(*nets):
    """以 0 号卡为准对齐参数，返回对齐前的最大差（正常应为 0）。"""
    if CARDS == 1 or not LEAD:
        return 0.0
    ts = [p for n in nets for p in n.parameters()]
    flat = torch.cat([t.flatten() for t in ts])
    mine = flat.clone()
    td.broadcast(flat, 0, group=_wire)
    gap = (flat - mine).abs().max()
    td.all_reduce(gap, op=td.ReduceOp.MAX, group=_wire)
    torch._foreach_copy_(ts, [v.view_as(t) for v, t in zip(flat.split([t.numel() for t in ts]), ts, strict=True)])
    return gap.item()


def stop():
    if WORLD > 1 and td.is_initialized():
        td.destroy_process_group()
