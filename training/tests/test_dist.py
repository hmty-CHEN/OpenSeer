"""用 CPU 和 Gloo 检查单机多进程分组与同步。仅在回环接口通信，不测试 CUDA IPC。"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
import torch.distributed as td
import torch.multiprocessing as mp


def worker(rank, store):
    os.environ.update(RANK=str(rank), LOCAL_RANK=str(rank), WORLD_SIZE="4", LOCAL_WORLD_SIZE="4",
                      SEER_PER_CARD="2", GLOO_SOCKET_IFNAME="lo")
    os.environ.pop("SEER_CORES", None)
    from training import dist

    init, group = td.init_process_group, td.new_group

    def init_local(backend, **kw):
        init(backend, init_method=store, rank=rank, world_size=4, **kw)

    def gloo(ranks, backend, **kw):
        return group(ranks, backend="gloo", **kw)

    with patch.object(torch.cuda, "is_available", return_value=True), \
         patch.object(torch.cuda, "set_device") as set_device, patch.object(td, "init_process_group", init_local), \
         patch.object(td, "new_group", gloo), patch.object(torch.cuda, "synchronize"):
        dist.start()
        try:
            set_device.assert_called_once_with(rank // 2)
            assert dist.CARDS == 2 and dist.LEAD == (rank % 2 == 0)
            assert dist.gather(rank) == [0, 1, 2, 3]
            assert dist.gather_main(rank) == ([0, 1, 2, 3] if rank == 0 else None)
            assert dist.score_batch(rank, lambda rows: (rank, tuple(rows))) == (1, (0, 1, 2, 3))
            assert dist.reduce([rank]) == [6.0]
            rows = dist.hand({"index": rank})
            if dist.LEAD:
                assert [r["index"] for r in rows] == [rank, rank + 1]
                assert dist.mean([rank]) == [1.0]
                net = torch.nn.Linear(1, 1)
                net.weight.data.fill_(rank)
                net.bias.data.zero_()
                assert dist.spread(net) == 2.0 and net.weight.item() == 0.0
                net.weight.grad = torch.full_like(net.weight, rank + 1.0)
                if rank == 0:
                    net.bias.grad = torch.full_like(net.bias, 4.)
                dist.average(net)
                assert net.weight.grad.item() == 2.0 and net.bias.grad.item() == 2.0
            else:
                assert rows is None
            assert dist.tell(rank) == rank - rank % 2
            dist.wait()
        finally:
            dist.stop()


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        mp.spawn(worker, args=(Path(work, "store").as_uri(),), nprocs=4)
    print("两组各两个进程的分组、汇总、参数广播、梯度平均和组内同步通过")
