#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Record input dependencies for one Mist kernel source group."""
import os
from pathlib import Path
import sys


def depfile_path(path):
    return str(path).replace("\\", "\\\\").replace(" ", "\\ ").replace("#", "\\#").replace("$", "$$")


def main():
    workspace, group, target = sys.argv[1:4]
    workspace, stamp = Path(workspace), Path(target)
    separate = {"common", "msm-kernel"}
    generated = {
        "out", "mist_miev", "mist_lct_tp", "mist_xiaomi_tp", "mist_ft3683g_spi",
        "mist_gt9916k_spi", "mist_touch_fixed_notifier", "mist_focaltech_i2c",
        "mist_goodix_berlin", "staging",
    }
    root = workspace if group == "other" else workspace / group
    dependencies = []
    for directory, folders, files in os.walk(root):
        path = Path(directory)
        folders[:] = sorted(set(folders) - {".git", "__pycache__"})
        if path == workspace:
            folders[:] = [name for name in folders if name not in separate | generated
                          and not name.startswith("bazel-")]
        # Directory timestamps catch additions and removals.
        dependencies.append(path)
        for name in sorted(files):
            if name == ".git" or (path == workspace and name.startswith("bazel-")):
                continue
            candidate = path / name
            if candidate.is_file():
                dependencies.append(candidate)
        dependencies.extend(path / name for name in folders if (path / name).is_symlink()
                            and (path / name).exists())
    if not dependencies:
        raise SystemExit(f"Missing Mist source directory {root}")
    # Ninja 1.9 stores three header words and one word per dependency.
    if 4 * (3 + len(dependencies)) > (1 << 19) - 1:
        raise SystemExit(f"Mist source group {group} exceeds Ninja's dependency record limit")

    depfile = stamp.with_suffix(".source-stamp.d")
    temp = depfile.with_suffix(".tmp")
    with temp.open("w") as stream:
        stream.write(depfile_path(target) + ":")
        for path in dependencies:
            stream.write(" \\\n  " + depfile_path(path))
        stream.write("\n")
    temp.replace(depfile)
    stamp.touch()


if __name__ == "__main__":
    main()
