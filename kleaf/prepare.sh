#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
# Use the same host utilities as the Kleaf build under Android Ninja.
export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
output=$1
seed=$2
stamp=$3
workspace="$output/workspace"
mkdir -p "$output"
exec 9>"$output/build.lock"
flock 9

if [[ ! -d "$workspace" ]]; then
    if [[ -z "$seed" || ! -x "$seed/tools/bazel" || ! -r "$seed/msm-kernel/BUILD.bazel" ]]; then
        echo "Set MIST_KLEAF_SOURCE to the assembled Mist kernel source workspace." >&2
        exit 1
    fi
    staging=$(mktemp -d "$output/source.XXXXXXXX")
    trap 'rm -rf -- "$staging"' EXIT
    # Toolchain sysroots contain required object files such as Scrt1.o.
    rsync -a --exclude='/out/' --exclude='/bazel-*' --exclude='.git' \
        --include='/prebuilts/***' \
        --exclude='*.ko' --exclude='*.o' --exclude='*.cmd' --exclude='__pycache__/' \
        "$seed/" "$staging/"
    mv -T "$staging" "$workspace"
    trap - EXIT
fi

touch "$stamp"
