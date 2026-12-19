#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
unset MAKEFLAGS MFLAGS GOMAXPROCS GOMEMLIMIT PYTHONOPTIMIZE
export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
scripts=$(cd -- "$(dirname -- "$0")" && pwd)
output=$1
workspace="$output/workspace"
exec 9>"$output/build.lock"
flock 9

# Write the build output as it becomes available for a separate live tail.
exec > >(tee "$output/kleaf.log") 2>&1
cd "$workspace"
printf 'Mist Kleaf source workspace %s\n' "$workspace"
flags=(--noenable_bzlmod --color=no --curses=no --define=FACTORY_BUILD=0
       --config=stamp --debug_make_verbosity=D --verbose_failures
       --extra_git_project=common --extra_git_project=msm-kernel)
recipes=build/kernel/kleaf/mist/modules
for package in mist_miev mist_touch_fixed_notifier; do
    rsync -a --delete --checksum --exclude=workspace_status.json "$recipes/$package/" "$package/"
done
# The SPI and helper targets share the driver source in msm-kernel. Refresh
# the external package inputs on every invocation, including file removal.
for name in lct_tp xiaomi_tp ft3683g_spi gt9916k_spi; do
    package="mist_$name"
    mkdir -p "$package"
    rsync -a --delete --checksum --include='*/' --include='*.c' --include='*.h' \
        --include=Kbuild --include=Makefile --exclude='*' \
        "msm-kernel/drivers/input/touchscreen/$name/" "$package/"
    if ! cmp -s "$recipes/$name.bazel" "$package/BUILD.bazel"; then
        cp "$recipes/$name.bazel" "$package/BUILD.bazel"
    fi
done

# Build the provider first. Generate external CRC tables from actual ELF
# exports so an edit cannot silently keep a stale helper table.
./tools/bazel build "${flags[@]}" \
    //msm-kernel:mist_perf_modules_install \
    //common:kernel_aarch64_images_system_dlkm_image \
    //msm-kernel:mist_perf_images_dtbo \
    //mist_miev:miev //mist_lct_tp:lct_tp \
    //mist_touch_fixed_notifier:qts //mist_touch_fixed_notifier:focaltech_fts \
    //mist_touch_fixed_notifier:goodix_ts
python3 -B "$scripts/exports.py" bazel-bin "$scripts/layout/xiaomi_tp.exports" mist_xiaomi_tp/helpers.symvers
./tools/bazel build "${flags[@]}" //mist_xiaomi_tp:xiaomi_tp
for name in ft3683g_spi gt9916k_spi; do
    python3 -B "$scripts/exports.py" bazel-bin "$scripts/layout/$name.exports" "mist_$name/helpers.symvers"
done
./tools/bazel build "${flags[@]}" //mist_ft3683g_spi:ft3683g_spi //mist_gt9916k_spi:gt9916k_spi
python3 -uB "$scripts/stage.py" "$workspace" "$output" "$scripts/layout"
