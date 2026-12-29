#!/usr/bin/env python3
"""场景测试运行器：收集 tests/test_*.py 里的 test_* 函数逐个执行。用法：run.py [文件名片段…]。SEER_LIB=build/libseer_asan.so 可换库。"""
import importlib.util, pathlib, sys, time, traceback
D = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(D.parent / 'python'), str(D)]
ok = bad = 0; t0 = time.time()
for f in sorted(D.glob('test_*.py')):
    if len(sys.argv) > 1 and not any(a in f.name for a in sys.argv[1:]): continue
    sp = importlib.util.spec_from_file_location(f.stem, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    for n, fn in list(vars(m).items()):
        if not n.startswith('test_') or not callable(fn): continue
        try: fn(); ok += 1
        except Exception: bad += 1; print(f'✗ {f.name}::{n}'); traceback.print_exc(limit=-2)
print(f'通过 {ok}，失败 {bad}，{time.time() - t0:.1f} 秒'); sys.exit(bad > 0)
