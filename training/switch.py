"""只在托管启动器内切换。引擎和检查点作为一整个目录交换，旧版本留在旁边。"""
import ctypes
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .hot import check, write


def child(dst, *args):
    env = dict(os.environ, SEER_ROOT=str(dst / "engine"), PYTHONDONTWRITEBYTECODE="1")
    for k in ("WORLD_SIZE", "RANK", "LOCAL_RANK", "SEER_PER_CARD", "SEER_LIB", "PYTHONPATH", "SEER_CORES"):
        env.pop(k, None)
    subprocess.run([sys.executable, "-u", *args], env=env, check=True)


def stage(root, engine):
    check(not any((root / f"engine.{k}").exists() for k in ("request", "ready", "pending")), "已有引擎请求")
    check(engine != (root / "engine").resolve(), "请给出独立的新引擎目录")
    check((root / "latest.pt").is_file(), "请在第一次存盘后提交")
    dst = Path(tempfile.mkdtemp(prefix=f"{root.name}.swap-", dir=root.parent))
    try:
        snap = dst / "engine"
        (snap / "build").mkdir(parents=True)
        for k in ("VERSION", "build/libseer.so"):
            shutil.copyfile(engine / k, snap / k)
        for k in ("python", "gen"):
            shutil.copytree(engine / k, snap / k, ignore=shutil.ignore_patterns("__pycache__"))
        pool = Path("data/meta/pvp_pools.json")
        (dst / pool).parent.mkdir(parents=True)
        shutil.copyfile(engine.parent / pool if (engine.parent / pool).exists() else root / pool, dst / pool)
        child(dst, "-c", """from training.data import C, ENGINE, ROOT, require
from training.net import Net
from training.squads import IDS
from training.draft import Draft
require(ENGINE['version'] == (ROOT / 'VERSION').read_text().strip(), '引擎版本不匹配')
Draft(Net(**C['net']))
print('新引擎预检通过', ENGINE, len(IDS))""")
        write(root / "engine.request", dst.name)
    except BaseException:
        shutil.rmtree(dst)
        raise
    print("切换已排队，托管训练将在批次边界存盘", dst)


def exchange(a, b):
    # Linux renameat2(RENAME_EXCHANGE)。文件系统不支持就放弃，不拆成两次 rename。
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(-100, os.fsencode(a), -100, os.fsencode(b), 2):
        raise OSError(ctypes.get_errno(), "无法原子交换引擎目录")
    if (b / "STOP").exists():
        (a / "STOP").touch()


def switch(root, rollback):
    marker = root / ("engine.pending" if rollback else "engine.ready")
    if not marker.exists() or (root / "STOP").exists():
        return
    with (root / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        name = json.loads(marker.read_text())
        check(name.startswith(root.name + ".swap-") and Path(name).name == name, "切换目录无效")
        dst = root.parent / name
        check(not dst.is_symlink() and dst.is_dir(), "找不到切换目录")
        if rollback:
            check((dst / "latest.pt").is_file(), "旧检查点不存在")
            exchange(root, dst)
            print("[engine] 新版首批失败，恢复旧版。失败现场", dst)
            return
        marker.rename(root / "engine.last")
        try:
            reserve = float(os.environ.get("SEER_SPARE_GB", 3)) * 2**30
            check(shutil.disk_usage(root).free > reserve + 4 * 2**30, "空间不足，旧引擎继续训练")
            child(dst, "-m", "training.migrate", str(root), str(dst), "--hot")
            for k in ("pid", "console.log", "monitor.log", "matchups.log", "watch.log", "run.lock"):
                if (root / k).is_file():
                    os.link(root / k, dst / k)
            for k in ("hot.json", "hot-applied.json", "status.json", "status.js", "cores", "quick-eval"):
                if (root / k).is_file():
                    shutil.copyfile(root / k, dst / k)
            write(dst / "engine.pending", name)
            if (root / "STOP").exists():
                print("[engine] 收到 STOP，保留旧版")
                return
            exchange(root, dst)
            print("[engine] 已切换，旧版归档", dst)
        except Exception as e:
            print("[engine] 迁移失败，继续使用原目录", e, dst, flush=True)
            write(root / "engine.failed", dict(reason=str(e), candidate=name))


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with (root.parent / f".{root.name}.hot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        switch(root, "--rollback" in sys.argv)
