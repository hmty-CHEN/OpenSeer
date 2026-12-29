"""效果参数里的“种类”（异常、幕的颜色、系别、二选一、第几只）走分类输入；初始为 0，不影响旧网络。"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from training.data import C, L
from training.net import SORT, Net

torch.manual_seed(1)
net = Net(**C["net"]).eval()
assert not net.sort.weight.any() and not net.beyond.weight.any()
width = len(SORT) and 17


def enc(eid, *a):
    f = torch.zeros(1, 2, 1, width)
    f[..., 0] = 1
    for j, v in enumerate(a):
        f[..., 8 + j] = v / 100
    return net.effects(dict(fx=f, fx_id=torch.full((1, 2, 1), eid)), torch.eye(6)[None, None, :, :3].expand(1, 2, 6, 3) * 0 + torch.tensor([0, 0, 1.0]))


def kinds(eid, *a):
    """打开分类输入之后，输出改变了多少（同样的数值输入相减，只剩分类向量的作用）"""
    base = enc(eid, *a)
    net.sort.weight.data[1:].normal_()
    out = enc(eid, *a) - base
    net.sort.weight.data.zero_()
    return out


with torch.no_grad():
    assert all(len(v) <= 2 for v in SORT.values())
    for k, v in SORT.items():
        a = [0] * 7
        for j, kind in v:
            a[j] = 5 if kind == 4 else 1
        assert kinds(int(k), *a).abs().max() > 0, k  # 每一条登记过的都真的读到了分类向量
    assert kinds(5521, -1, -1, -1).abs().max() == 0  # “不知道”是 0 号，恒为 0
    free = next(i for i in range(1, L.N_EFFECT) if str(i) not in SORT)
    assert kinds(free, 3, 3).abs().max() == 0  # 没登记的不受影响
    assert kinds(4222, 0).abs().max() == 0  # 位掩码：一只都没有时为 0
    low, high = enc(4512, 480), enc(4512, 480)
    assert torch.equal(low, high) and torch.equal(enc(4512, 900), enc(4512, 2500))  # 旧读数：超过 500 分不出来
    net.beyond.weight.data.normal_()
    assert not torch.equal(enc(4512, 900), enc(4512, 2500)) and torch.equal(enc(4512, 480), low)  # 新通路分得出，500 以内照旧
print("效果种类编码测试通过，登记", len(SORT), "条")
