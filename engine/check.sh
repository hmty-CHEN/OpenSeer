#!/usr/bin/env bash
# 一键验证：编译、全部场景测试、随机压测（竞技/狂野、普通/觉醒）。用法：check.sh [asan]，加 asan 再跑一遍内存检查版。
# 沿用 build.sh 的 SEER_BUILD、SEER_SKIP。
set -euo pipefail
cd "$(dirname "$0")"; d=build${SEER_BUILD:+/$SEER_BUILD}; py=${PYTHON:-.venv/bin/python}; [ -x "$py" ] || py=python3
nice ./build.sh; export SEER_LIB=$d/libseer.so
nice $py tests/run.py | tail -n 15
for a in "--seed 1 --mode 竞技" "--seed 2 --mode 竞技 --awakened" "--seed 3 --awakened"; do echo "压测 $a"; nice $py tests/fuzz.py $a --steps ${STEPS:-400} | tail -n 12; done
if [ "${1:-}" = asan ]; then
  nice ./build.sh asan; export SEER_LIB=$d/libseer_asan.so ASAN_OPTIONS=detect_leaks=0 LD_PRELOAD="$(g++ -print-file-name=libasan.so) $(g++ -print-file-name=libstdc++.so)"
  nice $py tests/run.py | tail -n 15; nice $py tests/fuzz.py --awakened --steps 120 --seed 4 | tail -n 12
fi
