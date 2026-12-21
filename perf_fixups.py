#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

import re
from pathlib import Path
from struct import unpack_from


def strip_unavailable_perf_resources(_context, _file, file_path, *, tmp_dir=None):
    # The low 14 bits select the cluster or core within a resource.
    unavailable = {
        0x40C68000,  # sched_load_boost
        0x40CA8000,  # sched_prefer_spread
        0x4143C000,  # hispeed_freq
        0x41440000,  # hispeed_load
        0x42C10000,  # storage clock scaling
    }

    def filter_resources(match):
        if match[1] is None:
            return match[0]
        tokens = match[1].split(",")
        trailing_comma = len(tokens) > 1 and not tokens[-1].strip()
        trailing_space = tokens.pop() if trailing_comma else ""
        if len(tokens) % 2:
            raise ValueError(f"Unpaired Perf HAL resource in {file_path}")
        pairs = list(zip(tokens[::2], tokens[1::2]))
        kept = [
            (opcode, value) for opcode, value in pairs
            if (int(opcode.strip(), 0) & ~0x3FFF) not in unavailable
        ]
        if len(kept) == len(pairs):
            return match[0]
        if not kept:
            raise ValueError(f"All resources in a Perf HAL hint were removed in {file_path}")
        resources = ",".join(token for pair in kept for token in pair).lstrip()
        if trailing_comma:
            resources += "," + trailing_space
        return f'Resources="{resources}"'

    path = Path(file_path)
    config = path.read_text()
    updated = re.sub(r'<!--.*?-->|\bResources="([^"]*)"', filter_resources, config, flags=re.S)
    if updated != config:
        path.write_text(updated)


def strip_fingerprint_storage_boost(_context, file, file_path, *, tmp_dir=None):
    # Each stock caller passes 14 words, with the unsupported storage boost last.
    # Keep the existing six CPU/scheduler pairs and shorten only the list count.
    layouts = {
        "android.hardware.biometrics.fingerprint-service.odm":
            (0x18020, 0xAEFC, "82890610e0031f2a01648052", "00013fd6c1ffffd0"),
        "fingerprint.goodix_fod.so":
            (0xC100, 0x52AC, "1f2003d5e2720310607243b9", "00013fd6e403002a"),
        "fingerprint.jiiov.so":
            (0xC100, 0x7094, "1f2003d5a2830210602a45b9", "00013fd6e403002a"),
    }
    data_offset, count_offset, before, after = layouts[file.basename]
    count_14 = bytes.fromhex("c3018052")  # mov w3, #14
    count_12 = bytes.fromhex("83018052")  # mov w3, #12
    path = Path(file_path)
    image = path.read_bytes()
    expected_data = (0x42C10000, 1)
    if (unpack_from("<2I", image, data_offset + 48) != expected_data
            or image[count_offset - 12:count_offset] != bytes.fromhex(before)
            or image[count_offset + 4:count_offset + 12] != bytes.fromhex(after)):
        raise ValueError(f"Unexpected fingerprint PerfLock layout in {file.basename}")
    count = image[count_offset:count_offset + 4]
    if count == count_12:
        return
    if count != count_14:
        raise ValueError(f"Unexpected fingerprint PerfLock count in {file.basename}")
    path.write_bytes(image[:count_offset] + count_12 + image[count_offset + 4:])
