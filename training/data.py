"""引擎、配置与公共小工具。引擎目录由 SEER_ROOT 指定，长训用运行目录里的快照。"""

import hashlib
import json
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("SEER_ROOT", BASE / "engine")).resolve()
sys.path.insert(0, str(ROOT / "python"))
import seer_env as se
from seer_env import _lib as L

from .baselines import decide


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


C = json.loads((Path(__file__).parent / "config.json").read_text())
P, S = C["ppo"], C["league"]
ENGINE = dict(lib=digest(ROOT / "build/libseer.so"), version=se.__version__, sign=se.schema()["sign"])
INDEX = {int(r[0]): i for i, r in enumerate(se.pet_table())}

# 1.3.0 起多两个普通药动作（16 体力、17 活力）和 6 项全局量，都排在最后；同一份代码也能带旧引擎和旧快照跑
require((L.OG, L.OP, L.OI, L.OSK, L.NFXO, L.OFX, L.OCN, L.N_ACT) in ((62, 83, 12, 10, 24, 17, 12, 18), (56, 83, 12, 10, 24, 17, 12, 16)), "引擎观测结构变了，先核对 memory.py")
POTS = dict(pots=C["pots"]) if L.N_ACT == 18 else {}
require(Path(se.__file__).resolve().is_relative_to(ROOT), "加载了别处的引擎")

__all__ = ["POTS", "decide", "digest", "require", "se", "L", "C", "P", "S", "ENGINE", "INDEX", "BASE", "ROOT"]
