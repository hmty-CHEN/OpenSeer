#!/usr/bin/env bash
# 默认只使用已有本地输入。--fetch 仅在缺少指定目录时从公开上游取固定版本。
set -euo pipefail
cd "$(dirname "$0")/.."
mode=${1:-local}
[[ $mode == local || $mode == --fetch ]] || { echo "用法: $0 [--fetch]" >&2; exit 2; }
source_tree() {
    local repo=$1 commit=$2 path=refs/${1/\//__}
    if [[ ! -e $path && $mode == --fetch ]]; then
        mkdir -p refs
        local stage
        stage=$(mktemp -d refs/stage.XXXXXXXX)
        git init -q "$stage"
        git -C "$stage" fetch --no-tags --depth=1 "https://github.com/$repo.git" "$commit"
        git -C "$stage" checkout -q --detach FETCH_HEAD
        mv -T "$stage" "$path"
    fi
    if [[ ! -d "$path" ]] || [[ "$(git -C "$path" rev-parse HEAD)" != "$commit" ]]; then
        echo "需要 $repo 的 $commit 版本，路径 $path。缺少目录时可用 --fetch。" >&2
        exit 1
    fi
    git -C "$path" diff --quiet HEAD -- || { echo "上游目录有改动 $path" >&2; exit 1; }
}
source_tree SeerAPI/config-sources c7a4b0b74afe69c342004e6db39cda0afedd3b2a
source_tree SeerAPI/patch-sources c6477623288e3fb7a310a0cc8fe4b83f2f913f31
source_tree Yozakur4/seer-pvp-ai a1a55f81da8cfe057d17ce876b12851ef59fd92f
for stage in build_db build_priority gen_engine_data gen_meta gen_gear_data; do
    "${PYTHON:-python3}" -I "tools/$stage.py"
done
bash engine/build.sh
