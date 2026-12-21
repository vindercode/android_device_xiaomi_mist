#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

from pathlib import Path
from xml.etree import ElementTree as ET


# assemble_vintf merges these fragments on Lineage. The stock dump retains
# each file separately, including its original input path in the header.
vintf_fragments = {
    "vendor/etc/vintf/manifest/android.hardware.ir-service.example.xml": (
        "android.hardware.ir",
        "hardware/interfaces/ir/aidl/default/android.hardware.ir-service.example.xml",
    ),
    "vendor/etc/vintf/manifest/android.hardware.sensors-multihal.xml": (
        "android.hardware.sensors",
        "hardware/interfaces/sensors/aidl/multihal/android.hardware.sensors-multihal.xml",
    ),
    "vendor/etc/vintf/manifest/android.hardware.thermal-service.qti.xml": (
        "android.hardware.thermal",
        "vendor/qcom/opensource/thermal-hal/android.hardware.thermal-service.qti.xml",
    ),
    "vendor/etc/vintf/manifest/android.hardware.usb-service.qti.xml": (
        "android.hardware.usb",
        "vendor/qcom/opensource/usb/hal/android.hardware.usb-service.qti.xml",
    ),
    "vendor/etc/vintf/manifest/android.hardware.usb.gadget-service.qti.xml": (
        "android.hardware.usb.gadget",
        "vendor/qcom/opensource/usb/hal/android.hardware.usb.gadget-service.qti.xml",
    ),
    "vendor/etc/vintf/manifest/android.hardware.wifi-service.xml": (
        "android.hardware.wifi",
        "hardware/interfaces/wifi/aidl/default/android.hardware.wifi-service.xml",
    ),
    "vendor/etc/vintf/manifest/bluetooth_audio.xml": (
        "android.hardware.bluetooth.audio",
        "vendor/qcom/proprietary/bluetooth/bluetooth_audio/aidl/1.0/default/bluetooth_audio.xml",
    ),
    "vendor/etc/vintf/manifest/memtrack_qti.xml": (
        "android.hardware.memtrack",
        "device/qcom/vendor-common/memtrack/memtrack_qti.xml",
    ),
    "vendor/etc/vintf/manifest/power.xml": (
        "android.hardware.power",
        "vendor/qcom/opensource/power/power.xml",
    ),
    "vendor/etc/vintf/manifest/vendor.qti.diag.hal.service.xml": (
        "vendor.qti.diaghal",
        "vendor/qcom/proprietary/diag-router/vendor.qti.diag.hal.service.xml",
    ),
    "vendor/etc/vintf/manifest/vendor.qti.hardware.vibrator.service.xml": (
        "android.hardware.vibrator",
        "vendor/qcom/opensource/vibrator/aidl/vendor.qti.hardware.vibrator.service.xml",
    ),
    "odm/etc/vintf/manifest_hcesim_dsds.xml": (
        None,
        "vendor/tms/vnd/config/hw/manifest_hcesim_dsds.xml",
    ),
}


def extract_vintf_fragment(_context, file, file_path, *, tmp_dir=None):
    path = Path(file_path)
    name, original = vintf_fragments[file.dst]
    content = path.read_text()
    header = f"<!--\n    Input:\n        {original}\n-->\n"
    if content.startswith(header):
        return
    if f"vendor/xiaomi/mist/proprietary/{file.dst}\n" not in content:
        raise ValueError(f"Missing VINTF input for {file.dst}")

    merged = ET.fromstring(content)
    fragment = ET.Element("manifest", version="8.0", type="device")
    # The DSDS fragment is the only input to the ODM manifest.
    for hal in merged.findall("hal"):
        if name is None or hal.findtext("name") == name:
            fragment.append(hal)
    expected = 22 if name is None else 1
    if len(fragment) != expected:
        raise ValueError(f"Unexpected HAL count for {file.dst}: {len(fragment)}")
    ET.indent(fragment, space="    ")
    path.write_text(header + ET.tostring(fragment, encoding="unicode") + "\n")
