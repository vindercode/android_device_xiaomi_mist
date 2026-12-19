#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Resolve external module symbol versions from this invocation's providers."""
from pathlib import Path
import subprocess
import sys


def main():
    bazel_bin, requests, output = map(Path, sys.argv[1:])
    providers = {}
    rows = []
    for line in requests.read_text().splitlines():
        symbol, provider, export_type = line.split()
        if provider not in providers:
            path = bazel_bin / f"mist_{provider}/{provider}/{provider}.ko"
            listing = subprocess.check_output(["modprobe", "--show-exports", path], text=True)
            providers[provider] = {name: crc for crc, name in map(str.split, listing.splitlines())}
        if symbol not in providers[provider]:
            raise SystemExit(f"Missing export {symbol} in {provider}.ko")
        rows.append(f"{providers[provider][symbol]}\t{symbol}\t{provider}\t{export_type}\t\n")
    data = "".join(rows).encode()
    if not output.exists() or output.read_bytes() != data:
        temp = output.with_suffix(".tmp")
        temp.write_bytes(data)
        temp.replace(output)


if __name__ == "__main__":
    main()
