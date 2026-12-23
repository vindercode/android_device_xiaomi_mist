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
from extract_utils.utils import file_path_sha1

from blob_fixups import blob_fixups, platform_apps
from firmware_fixups import FIRMWARE_SIZES, trim_slot_padding, verify_firmware


def odm_xml_parser(library, partition):
    return f"{library}_odm" if partition == "odm" else library


class MistModule(ExtractUtilsModule):
    camera_ndk = "vendor/lib64/libcamera2ndk_vendor_mist.so"

    strict_pins = (
        camera_ndk,
        "vendor/lib64/libQTEEConnector_listener.so",
        *platform_apps,
        *FIRMWARE_SIZES,
    )

    def write_makefiles(self, legacy, extract_factory):
        verify_firmware(self.vendor_path, self.radio.file_list.all_files)
        super().write_makefiles(legacy, extract_factory)

    def process_pinned_file(self, file, file_path, restored):
        if not restored and file.dst in FIRMWARE_SIZES:
            trim_slot_padding(file, file_path)

        # OTA platform signatures differ from stock. Require the same pinned
        # build input after removing the signing metadata in either case.
        if not restored and file.dst in platform_apps:
            if not file.fixup_hash:
                raise ValueError(f"Missing platform APK fixup hash for {file.dst}")
            if file_path_sha1(file_path) not in (file.hash, file.fixup_hash):
                self.fixup_module_file(file, file_path)

        result = super().process_pinned_file(file, file_path, restored)
        # Let a stale backup fall through to the source, which must match.
        if (not restored and result != PinnedFileProcessResult.MATCH
                and file.dst in self.strict_pins):
            raise ValueError(f"Expected the pinned blob for {file.dst}")
        return result

    def process_kanged_file(self, file, file_path):
        if file.dst in self.strict_pins:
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

module.radio = module.add_firmware_proprietary_file()

# Extract only the descriptors. Never add the stock vbmeta partition to the OTA.
module.proprietary_files.append(
    ProprietaryFile(
        module.proprietary_file_path("proprietary-vbmeta.txt"),
        vendor_rel_sub_path="firmware",
        kind=ProprietaryFileType.FIRMWARE,
    )
)

if __name__ == "__main__":
    ExtractUtils.device(module).run()
