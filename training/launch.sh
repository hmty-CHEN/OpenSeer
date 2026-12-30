#!/usr/bin/env bash
# 单机训练。GPUS=0 走 CPU，GPUS=1 默认单进程，其他组合交给 torchrun。
set -euo pipefail
cd "$(dirname "$0")/.."
py=${PYTHON:-python3}
g=${GPUS:-1}
export SEER_PER_CARD=${SEER_PER_CARD:-1}
export SEER_PIPE=${SEER_PIPE:-0}
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
unset SEER_LIB SEER_ROOT
if ! [[ $g =~ ^(0|[1-9][0-9]*)$ && $SEER_PER_CARD =~ ^[1-9][0-9]*$ ]]; then
    echo 'GPUS 须为非负整数，SEER_PER_CARD 须为正整数' >&2
    exit 2
fi
if ((g == 0 && SEER_PER_CARD != 1)); then echo 'CPU 模式只支持单进程' >&2; exit 2; fi
if [[ $SEER_PIPE != 0 && $SEER_PIPE != 1 ]] || ((SEER_PIPE && (g == 0 || SEER_PER_CARD < 2))); then
    echo 'SEER_PIPE=1 需要 CUDA 且每卡至少两个进程' >&2
    exit 2
fi
if [[ " $* " == *" --device"* ]]; then echo '请用 GPUS 选择设备' >&2; exit 2; fi
n=$((g * SEER_PER_CARD))
args=("$py" -u)
if ((n > 1)); then
    args+=(-m torch.distributed.run --standalone --nnodes=1 --nproc-per-node="$n")
fi
device=cuda
if ((g == 0)); then device=cpu; fi
args+=(-m training.run --device "$device" "$@")
if [[ ${DRY_RUN:-0} == 1 ]]; then
    printf 'SEER_PER_CARD=%s SEER_PIPE=%s SEER_MANAGED=%s ' "$SEER_PER_CARD" "$SEER_PIPE" "${SEER_MANAGED:-0}"
    printf '%q ' "${args[@]}"
    printf '\n'
    exit 0
fi
if ((g > 0)); then
    "$py" - "$g" <<'PY'
import sys
import torch
n = int(sys.argv[1])
if torch.cuda.device_count() < n:
    sys.exit(f"需要 {n} 张 CUDA 卡，当前可见 {torch.cuda.device_count()} 张")
if n > 1 and not torch.distributed.is_nccl_available():
    sys.exit("多卡需要带 NCCL 的 PyTorch")
PY
fi
if [[ ${SEER_MANAGED:-0} != 1 ]]; then
    exec "${args[@]}"
fi

# 托管运行把引擎固定在运行目录，批次边界提交切换后再启动训练。
out=
resume=()
for ((i = 1; i <= $#; i++)); do
    case "${!i}" in
        --out) ((i += 1)); out=${!i:-} ;;
        --out=*) out=${!i#--out=} ;;
    esac
done
[[ -n $out ]] || { echo '托管运行需要 --out' >&2; exit 2; }
out=$(realpath -m -- "$out")
mkdir -p "$out"
if [[ ! -d $out/engine ]]; then
    [[ ! -e $out/latest.pt ]] || { echo '已有检查点须提供匹配的引擎快照' >&2; exit 2; }
    stage=$(mktemp -d "$out/.engine.XXXXXXXX")
    mkdir "$stage/build"
    cp engine/VERSION "$stage/"
    cp engine/build/libseer.so "$stage/build/"
    cp -a engine/python engine/gen "$stage/"
    mkdir -p "$out/data/meta"
    cp data/meta/pvp_pools.json "$out/data/meta/"
    mv -T "$stage" "$out/engine"
fi
export SEER_ROOT="$out/engine"
while :; do
    if [[ -e $out/engine.ready && ! -e $out/STOP ]]; then
        "$py" -m training.switch "$out"
        resume=(--resume)
    fi
    if "${args[@]}" "${resume[@]}"; then
        [[ -e $out/engine.ready && ! -e $out/STOP ]] || exit 0
    else
        if [[ -e $out/engine.pending && ! -e $out/STOP ]]; then
            "$py" -m training.switch "$out" --rollback
        fi
        exit 1
    fi
done
