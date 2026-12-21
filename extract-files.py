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
    camera_ndk = "vendor/lib64/libcamera2ndk_vendor_mist.so"

    def process_pinned_file(self, file, file_path, restored):
        result = super().process_pinned_file(file, file_path, restored)
        # Let a stale backup fall through to the source, which must match.
        if (not restored and result != PinnedFileProcessResult.MATCH
                and file.dst in (self.camera_ndk, "vendor/lib64/libQTEEConnector_listener.so")):
            raise ValueError(f"Expected the pinned blob for {file.dst}")
        return result

    def process_kanged_file(self, file, file_path):
        # Keep the camera instruction replacements tied to the pinned binary.
        if file.dst == self.camera_ndk:
            self.process_pinned_file(file, file_path, restored=False)
            return
        super().process_kanged_file(file, file_path)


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
