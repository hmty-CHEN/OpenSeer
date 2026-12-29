#!/usr/bin/env bash
# 构建引擎动态库。用法：build.sh [release|asan]（默认 release）。产物 build/libseer.so、build/libseer_asan.so
# SEER_MARCH=x86-64-v3 编出能换机器用的通用版（默认按本机 CPU 编译，换机器可能跑不起来）。
# 改了任何头文件（含 src/*.inc）都会全部重编。多人同时改时：SEER_BUILD=名字 输出到 build/名字/ 下；SEER_SKIP='fx_x fx_y' 跳过别人还没写完的源文件。
set -euo pipefail
cd "$(dirname "$0")"
mode=${1:-release}; base=build${SEER_BUILD:+/$SEER_BUILD}; dir=$base/$mode; mkdir -p "$dir"
common="-std=c++20 -fPIC -fvisibility=hidden -Wall -Wextra -fno-math-errno"
if [ "$mode" = asan ]; then flags="$common -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined"; out=$base/libseer_asan.so
else flags="$common -O3 -march=${SEER_MARCH:-native} -DNDEBUG"; out=$base/libseer.so; fi
[[ -f gen/data.inc && -f gen/ir.inc && -f gen/gear.json ]] || { echo "请先在项目根目录运行 tools/prepare.sh" >&2; exit 1; }
force=0; [ "$(cat "$dir/.flags" 2>/dev/null || true)" = "$flags" ] || { force=1; echo "$flags" > "$dir/.flags"; }   # 编译参数变了就全部重编
jobs=${JOBS:-4}; [[ $jobs =~ ^[1-9][0-9]*$ ]] || exit 2
pids=(); objs=(); hdr=$(ls -t src/*.h src/*.inc | head -n 1)
for f in src/*.cpp; do
  case " ${SEER_SKIP:-} " in *" $(basename "$f" .cpp) "*) continue;; esac
  o=$dir/$(basename "$f" .cpp).o; objs+=("$o")
  if [ $force = 1 ] || [ ! -f "$o" ] || [ "$f" -nt "$o" ] || [ "$hdr" -nt "$o" ] || { [ "$f" = src/core.cpp ] && [ gen/data.inc -nt "$o" ]; } || { [ "$f" = src/fx_ir.cpp ] && [ gen/ir.inc -nt "$o" ]; }; then g++ $flags -c "$f" -o "$o" & pids+=($!); if (( ${#pids[@]} >= jobs )); then wait "${pids[0]}"; pids=("${pids[@]:1}"); fi; fi
done
for p in ${pids[@]+"${pids[@]}"}; do wait "$p"; done
g++ $flags -shared -pthread "${objs[@]}" -o "$out.tmp"
mv "$out.tmp" "$out"; echo "$out"
