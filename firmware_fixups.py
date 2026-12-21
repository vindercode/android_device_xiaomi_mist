#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

from pathlib import Path

import avbtool


def keep_firmware_descriptors(_context, _file, file_path, *, tmp_dir=None):
    """Keep the two stock hashes for firmware outside the Lineage OTA."""
    path = Path(file_path)
    data = path.read_bytes()
    size = avbtool.AvbVBMetaHeader.SIZE
    header = avbtool.AvbVBMetaHeader(data[:size])
    start = size + header.authentication_data_block_size + header.descriptors_offset
    descriptors = avbtool.parse_descriptors(data[start:start + header.descriptors_size])
    names = ("countrycode", "pvmfw")
    hashes = [
        d for d in descriptors
        if isinstance(d, avbtool.AvbHashDescriptor) and d.partition_name in names
    ]
    if sorted(d.partition_name for d in hashes) != list(names):
        raise ValueError("Expected one countrycode and one pvmfw hash in Mist vbmeta")

    payload = b"".join(d.encode() for d in sorted(hashes, key=lambda d: d.partition_name))
    out = avbtool.AvbVBMetaHeader()
    out.descriptors_size = len(payload)
    out.public_key_offset = out.public_key_metadata_offset = len(payload)
    out.auxiliary_data_block_size = avbtool.round_to_multiple(len(payload), 64)
    path.write_bytes(out.encode() + payload.ljust(out.auxiliary_data_block_size, b"\0"))
