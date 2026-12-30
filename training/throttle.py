"""给显卡限速：训练每干完一小段就等显卡跑空、歇一会儿，把算力让给同一台机器上的游戏渲染。

占比写在 training/gpu_share（0.05～1，没有这个文件或写 1 就是全速），每秒重读一次，改了立刻生效，不用重启训练。
只有训练主程序会打开它（enabled）；接管程序、评测工具同样用到这些推理代码，不受影响。
"""

import time
from pathlib import Path

import torch

FILE = Path(__file__).with_name("gpu_share")
enabled = False
_share, _read, _last = 1.0, 0.0, None


def share():
    global _share, _read
    now = time.monotonic()
    if now - _read > 1:
        _read = now
        try:
            _share = min(1.0, max(0.05, float(FILE.read_text())))
        except (OSError, ValueError):  # 没有文件，或正写到一半
            _share = 1.0
    return _share


def pace():
    """在每一小段显卡工作之后调用。全速时不同步、不等待。"""
    global _last
    if not enabled:
        return
    s = share()
    if s >= 1 or not torch.cuda.is_initialized():
        _last = None
        return
    torch.cuda.synchronize()
    now = time.monotonic()
    if _last is not None:
        time.sleep(min(0.5, (now - _last) * (1 / s - 1)))  # 单次最多歇半秒，碰上存盘、换引擎这类长间隔不会跟着久等
    _last = time.monotonic()
