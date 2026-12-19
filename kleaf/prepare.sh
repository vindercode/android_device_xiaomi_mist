#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
# Use the same host utilities as the Kleaf build under Android Ninja.
export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
output=$1
seed=$2
stamp=$3
checkout=$4
workspace="$output/workspace"
mkdir -p "$output"
exec 9>"$output/build.lock"
flock 9

if [[ -n "$seed" ]]; then
    if [[ ! -d "$workspace" ]]; then
        if [[ ! -x "$seed/tools/bazel" || ! -r "$seed/msm-kernel/BUILD.bazel" ]]; then
            echo "MIST_KLEAF_SOURCE does not point to an assembled Kleaf workspace: $seed" >&2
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
    fi
    printf '%s\n' manual > "$stamp"
    exit 0
fi

setup="$checkout/mist-manifest-files/prepare-kleaf.sh"
manifest="$checkout/mist-manifest-files/kernel/default.xml"
if [[ ! -x "$setup" || ! -r "$manifest" ]]; then
    echo "Run repo sync with the Mist manifest to fetch the kernel checkout at $checkout." >&2
    exit 1
fi

# Include the resolved branch tips so a sync can invalidate the cached seed.
revisions=$("$setup" "$checkout" --revisions)
fingerprint=$({ sha256sum < "$manifest"; sha256sum < "$setup"; printf '%s\n' "$revisions"; } | sha256sum | cut -d ' ' -f1)
if [[ -d "$workspace" && -r "$stamp" && "$(<"$stamp")" == "$fingerprint" ]]; then
    touch "$stamp"
    exit 0
fi

staging=$(mktemp -d "$output/source.XXXXXXXX")
trap 'rm -rf -- "$staging"' EXIT
"$setup" "$checkout" "$staging/workspace"
if [[ "$(<"$staging/workspace/source-revisions.tsv")" != "$revisions" ]]; then
    echo "The synced kernel revisions changed during workspace preparation. Retry the build." >&2
    exit 1
fi
previous=
if [[ -d "$workspace" ]]; then
    previous=$(mktemp -d "$output/previous-workspace.XXXXXXXX")
    mv -T "$workspace" "$previous/workspace"
fi
if ! mv -T "$staging/workspace" "$workspace"; then
    if [[ -n "$previous" ]]; then mv -T "$previous/workspace" "$workspace"; fi
    exit 1
fi
printf '%s\n' "$fingerprint" > "$staging/workspace.ready"
mv -T "$staging/workspace.ready" "$stamp"
