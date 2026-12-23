#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

from hashlib import sha256
from pathlib import Path

import avbtool

from extract_utils.file import FileArgs
from extract_utils.utils import file_path_sha1


def keep_firmware_descriptors(_context, _file, file_path, *, tmp_dir=None):
    """Keep the two stock hashes for the signed countrycode and pvmfw images."""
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


# Global mist full OTA image length and physical slot size in bytes.
FIRMWARE_SIZES = {
    "abl.img": (270336, 8388608),
    "aop.img": (233472, 524288),
    "aop_config.img": (12288, 524288),
    "bluetooth.img": (897024, 5242880),
    "countrycode.img": (1048576, 1048576),
    "cpucp.img": (114688, 1048576),
    "devcfg.img": (49152, 131072),
    "dsp.img": (67108864, 67108864),
    "featenabler.img": (102400, 131072),
    "hyp.img": (1388544, 8388608),
    "imagefv.img": (1056768, 50331648),
    "keymaster.img": (442368, 10485760),
    "modem.img": (311799808, 367001600),
    "multiimgoem.img": (12288, 32768),
    "pvmfw.img": (1048576, 1048576),
    "qupfw.img": (57344, 81920),
    "shrm.img": (61440, 131072),
    "tz.img": (3997696, 4194304),
    "uefi.img": (3739648, 5242880),
    "uefisecapp.img": (200704, 2097152),
    "xbl.img": (1175552, 8388608),
    "xbl_config.img": (200704, 524288),
    "xbl_ramdump.img": (802816, 2097152),
}


def trim_slot_padding(file, file_path):
    """ADB supplies entire block devices, including unused space after the image."""
    size, slot_size = FIRMWARE_SIZES[file.dst]
    path = Path(file_path)
    length = path.stat().st_size
    if length == size:
        return
    if length != slot_size or not path.is_file() or path.is_symlink():
        raise ValueError(f"Unexpected slot size for {file.dst}")

    with path.open("r+b") as image:
        image.seek(size)
        for chunk in iter(lambda: image.read(1024 * 1024), b""):
            if chunk.strip(b"\0"):
                raise ValueError(f"Nonzero data beyond the OTA image in {file.dst}")
        image.truncate(size)


def verify_firmware(vendor_path, files):
    """Check the inputs before extract-utils writes new radio checksums."""
    vendor = Path(vendor_path)
    if {file.dst for file in files} != FIRMWARE_SIZES.keys():
        raise ValueError("Unexpected Mist radio partition list")
    for file in files:
        image = vendor / "radio" / file.dst
        if (
            FileArgs.AB not in file.args
            or image.stat().st_size != FIRMWARE_SIZES[file.dst][0]
            or file_path_sha1(image) != file.hash
        ):
            raise ValueError(f"Expected pinned Global firmware for {file.dst}")

    descriptors = vendor / "firmware/vbmeta.img"
    expected = "27a90311b3f05d9e83861eb829f3e69135b6562c9d9b88cf74d71aa5ac93bf68"
    if sha256(descriptors.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected countrycode or pvmfw descriptors")
