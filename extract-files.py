#!/usr/bin/env python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tools/extract-utils"))
sys.path.insert(0, str(root / "external/avb"))

from extract_utils.fixups_lib import lib_fixups
from extract_utils.main import ExtractUtils, ExtractUtilsModule
from extract_utils.module import PinnedFileProcessResult, ProprietaryFile, ProprietaryFileType

from blob_fixups import blob_fixups


def odm_xml_parser(library, partition):
    return f"{library}_odm" if partition == "odm" else library


class MistModule(ExtractUtilsModule):
    def process_pinned_file(self, file, file_path, restored):
        result = super().process_pinned_file(file, file_path, restored)
        # Allow a stale backup to fall through to the source. Never install a
        # different listener just because extract-utils only warned about it.
        if (not restored and file.dst == "vendor/lib64/libQTEEConnector_listener.so"
                and result != PinnedFileProcessResult.MATCH):
            raise ValueError("Expected the pinned Sky India QTEE listener")
        return result


module = MistModule(
    "mist",
    "xiaomi",
    blob_fixups=blob_fixups,
    lib_fixups={**lib_fixups, "libmiXmlParser": odm_xml_parser},
    namespace_imports=[
        "hardware/qcom-caf/wlan",
        "vendor/qcom/opensource/dataservices",
    ],
)

# Extract only the descriptors. Never add the stock vbmeta partition to the OTA.
module.proprietary_files.append(
    ProprietaryFile(
        module.proprietary_file_path("proprietary-firmware.txt"),
        vendor_rel_sub_path="firmware",
        kind=ProprietaryFileType.FIRMWARE,
    )
)

if __name__ == "__main__":
    ExtractUtils.device(module).run()
