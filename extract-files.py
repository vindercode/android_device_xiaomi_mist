#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0

import re
import shutil
import sys
from pathlib import Path
from struct import unpack_from
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).absolute().parents[3] / "tools/extract-utils"))

from extract_utils.fixups_blob import blob_fixup
from extract_utils.fixups_lib import lib_fixups
from extract_utils.main import ExtractUtils, ExtractUtilsModule
from extract_utils.module import PinnedFileProcessResult

from ims_compat import patch_ims_apk


def odm_xml_parser(library, partition):
    return f"{library}_odm" if partition == "odm" else library


def private_library_dependencies(*libraries):
    fixup = blob_fixup()
    for library in libraries:
        fixup.replace_needed(f"{library}.so", f"{library}_mist.so")
    return fixup


# Keep the stock and platform versions at separate vendor install paths.
# Retarget ELF dependencies, init service paths, and dynamically loaded effects.
def fix_ims_apk(_context, _file, file_path, *, tmp_dir=None):
    patch_ims_apk(Path(file_path))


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


blob_fixups = {
    tuple(vintf_fragments): blob_fixup().call(
        extract_vintf_fragment, need_tmp_dir=False,
    ),
    (
        "vendor/bin/hw/android.hardware.biometrics.fingerprint-service.odm",
        "vendor/lib64/hw/fingerprint.goodix_fod.so",
        "vendor/lib64/hw/fingerprint.jiiov.so",
    ): blob_fixup().call(strip_fingerprint_storage_boost, need_tmp_dir=False),
    # Lineage's 4 s / 8 s debounce timers must fit in the retained lux history.
    "product/etc/displayconfig/display_id_4630947209283464321.xml": blob_fixup().regex_replace(
        r"<ambientLightHorizonLong>3000</ambientLightHorizonLong>",
        "<ambientLightHorizonLong>10000</ambientLightHorizonLong>",
    ),
    "system_ext/priv-app/ims/ims.apk": blob_fixup().call(fix_ims_apk, need_tmp_dir=False),
    "vendor/etc/perf/perfboostsconfig.xml": blob_fixup().call(
        strip_unavailable_perf_resources, need_tmp_dir=False,
    ),
    "vendor/etc/powerhint.xml": blob_fixup().call(
        strip_unavailable_perf_resources, need_tmp_dir=False,
    ),
    # Mist's kernel publishes the CPU hotplug event under kernel_kobj.
    "vendor/etc/perf/commonsysnodesconfigs.xml": blob_fixup().regex_replace(
        r"(Idx=\"0x3\" Node=\")/sys/module/msm_performance/events/cpu_hotplug",
        r"\g<1>/sys/kernel/msm_performance/events/cpu_hotplug",
    ),
    # These perflock resources have no matching node on Mist's source kernel.
    "vendor/etc/perf/targetresourceconfigs.xml": blob_fixup().regex_replace(
        r'(<Config MajorValue="0x3" MinorValue="0x1A"|'
        r'<Config MajorValue="0x5" MinorValue="(?:0xF|0x10)")'
        r' Node="/sys/devices/system/cpu/[^"]+/walt/[^"]+" />',
        r'\g<1> Supported="no" />',
    ).regex_replace(
        r'(?m)^(        <Config MajorValue="0xB" MinorValue="0x3" Supported="no" />)$'
        r'(?!\n        <Config MajorValue="0xB" MinorValue="0x4" )',
        r'\g<1>\n        <Config MajorValue="0xB" MinorValue="0x4" Supported="no" />',
    ),
    # The optional MIUI camera VM tuning script has no Lineage init domain.
    "vendor/etc/init/vendor.qti.camera.provider-service_64.rc": blob_fixup().regex_replace(
        r"(?m)^on property:vendor\.camera\.vm\.status=\*\n"
        r"    exec u:r:vendor_qti_init_shell:s0 -- /vendor/bin/init\.qti\.cam\.perfopt\.sh\n",
        "",
    ),
    "vendor/lib64/hw/anc.hal.so": private_library_dependencies("libdmabufheap"),
    # The vendor LLNDK stub exports these names without LIBNATIVEWINDOW versions.
    "vendor/lib64/libMiPhotoFilter.so": blob_fixup()
    .clear_symbol_version("AHardwareBuffer_allocate")
    .clear_symbol_version("AHardwareBuffer_describe")
    .clear_symbol_version("AHardwareBuffer_isSupported")
    .clear_symbol_version("AHardwareBuffer_lockPlanes")
    .clear_symbol_version("AHardwareBuffer_release")
    .clear_symbol_version("AHardwareBuffer_unlock"),
    "vendor/lib64/libarcsoft_beautyshot.so": blob_fixup()
    .clear_symbol_version("AHardwareBuffer_allocate")
    .clear_symbol_version("AHardwareBuffer_describe")
    .clear_symbol_version("AHardwareBuffer_lock")
    .clear_symbol_version("AHardwareBuffer_release")
    .clear_symbol_version("AHardwareBuffer_unlock"),
    # These stock callers use the 776-byte XMLDocument layout. The platform
    # constructor writes 880 bytes, corrupting the display parser's stack.
    (
        "vendor/bin/hw/audiohalservice.qti",
        "vendor/lib64/hw/libaudioeffecthal.qti.so",
        "vendor/lib64/libaudiocloudctrl.so",
        "vendor/lib64/liblearningmodule.so",
        "vendor/lib64/libsnapdragoncolor-manager.so",
    ): private_library_dependencies("libtinyxml2"),
    "vendor/lib64/libdpps.so": private_library_dependencies(
        "android.frameworks.sensorservice-V1-ndk",
        "libtinyxml2",
    ),
    (
        "vendor/lib64/libmifpext_fod.so",
        "vendor/lib64/libsensorndkbridge_mist.so",
    ): private_library_dependencies("android.frameworks.sensorservice-V1-ndk"),
    "odm/bin/hw/vendor.xiaomi.sensor.citsensorservice.aidl": private_library_dependencies(
        "libtinyxml2",
        "android.frameworks.sensorservice-V1-ndk",
        "android.hardware.graphics.allocator-V2-ndk",
        "android.hardware.graphics.common-V5-ndk",
        "libui",
        "vendor.qti.hardware.display.config-V1-ndk",
    ),
    "vendor/lib64/libCB.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "libgralloctypes",
    ),
    "vendor/lib64/sensors.ssc.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
    ),
    "vendor/lib64/libqtigefar.so": private_library_dependencies(
        "android.hardware.audio.core-V1-ndk",
        "android.media.audio.common.types-V2-ndk",
    ),
    "vendor/lib64/android.hardware.audio.common-V2-ndk_mist.so": private_library_dependencies(
        "android.media.audio.common.types-V2-ndk",
    ),
    "vendor/lib64/android.hardware.audio.core-V1-ndk_mist.so": private_library_dependencies(
        "android.hardware.audio.common-V2-ndk",
        "android.hardware.audio.core.sounddose-V1-ndk",
        "android.hardware.audio.effect-V1-ndk",
        "android.media.audio.common.types-V2-ndk",
    ),
    "vendor/lib64/android.hardware.audio.effect-V1-ndk_mist.so": private_library_dependencies(
        "android.hardware.audio.common-V2-ndk",
        "android.media.audio.common.types-V2-ndk",
    ),
    "vendor/lib64/hw/libaudiocorehal.qti.so": private_library_dependencies(
        "android.hardware.audio.core.sounddose-V1-ndk",
        "libaudioserviceexampleimpl",
    ),
    "vendor/lib64/libaudioserviceexampleimpl_mist.so": private_library_dependencies(
        "android.hardware.bluetooth.audio-impl",
        "libaudio_aidl_conversion_common_ndk",
        "libaudioutils",
        "libbluetooth_audio_session_aidl",
    ),
    "vendor/lib64/vendor.qti.hardware.camera.postproc@1.0-service-impl.so": private_library_dependencies(
        "android.hardware.camera.common-V2-ndk",
        "android.hardware.camera.device-V1-ndk",
        "android.hardware.graphics.allocator-V2-ndk",
        "libgralloctypes",
        "libui",
    ),
    "vendor/lib64/android.hardware.camera.provider-V1-ndk_mist.so": private_library_dependencies(
        "android.hardware.camera.device-V1-ndk",
    ),
    (
        "vendor/bin/hw/vendor.qti.camera.provider-service_64",
        "vendor/lib64/camx.device-impl.so",
        "vendor/lib64/camx.provider-impl.so",
    ): private_library_dependencies(
        "libtinyxml2",
        "android.hardware.camera.device-V1-ndk",
        "android.hardware.camera.provider-V1-ndk",
        "libgralloctypes",
        "libui",
    ),
    "vendor/lib64/hw/libqtigatekeeper.so": private_library_dependencies(
        "android.hardware.gatekeeper-V1-ndk",
    ),
    "vendor/lib64/libops.so": private_library_dependencies(
        "vendor.qti.hardware.display.config-V7-ndk",
    ),
    "vendor/lib64/hw/vulkan.adreno.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
    ),
    "vendor/bin/hw/vendor.qti.hardware.display.composer-service": private_library_dependencies(
        "libtinyxml2",
        "android.hardware.graphics.allocator-V2-ndk",
        "android.hardware.graphics.composer3-V3-ndk",
        "libgralloctypes",
        "libui",
        "vendor.qti.hardware.display.composer3-V1-ndk",
        "vendor.qti.hardware.display.config-V7-ndk",
        "vendor.qti.hardware.display.demura-V1-ndk",
    ),
    (
        "vendor/bin/hw/vendor.qti.hardware.display.allocator-service",
        "vendor/lib64/egl/eglSubDriverAndroid.so",
        "vendor/lib64/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so",
        "vendor/lib64/hw/com.qti.chi.override.so",
        "vendor/lib64/hw/mapper.qti.so",
        "vendor/lib64/libgrallocutils.so",
        "vendor/lib64/libmapperutils.so",
    ): private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "libgralloctypes",
    ),
    "vendor/lib64/libui_mist.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "android.hardware.graphics.common-V5-ndk",
        "libgralloctypes",
    ),
    (
        "vendor/lib64/android.hardware.camera.device-V1-ndk_mist.so",
        "vendor/lib64/android.hardware.graphics.allocator-V2-ndk_mist.so",
        "vendor/lib64/android.hardware.graphics.composer3-V3-ndk_mist.so",
        "vendor/lib64/libgralloctypes_mist.so",
        "vendor/lib64/libqcodec2_core.so",
    ): private_library_dependencies("android.hardware.graphics.common-V5-ndk"),
    "vendor/lib64/camera/components/com.qti.node.dewarp.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "libgralloctypes",
        "libui",
    ),
    "vendor/lib64/libcamximageformatutils.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "libgralloctypes",
        "vendor.qti.hardware.display.config-V2-ndk",
    ).add_needed("libcamxexternalformatutils.so"),
    "vendor/lib64/libqcodec2_utils.so": private_library_dependencies(
        "android.hardware.graphics.allocator-V2-ndk",
        "vendor.qti.hardware.display.config-V5-ndk",
    ),
    "vendor/lib64/vendor.qti.hardware.display.composer3-V1-ndk_mist.so": private_library_dependencies(
        "android.hardware.graphics.composer3-V3-ndk",
    ),
    (
        "vendor/lib64/android.hardware.audio.core.sounddose-V1-ndk_mist.so",
        "vendor/lib64/hw/libsoundtriggerhal.qti.so",
    ): private_library_dependencies("android.media.audio.common.types-V2-ndk"),
    "vendor/lib64/soundfx/libbundleaidl_mist.so": private_library_dependencies(
        "libaudio_aidl_conversion_common_ndk",
    ),
    (
        "vendor/lib64/hw/android.hardware.bluetooth.audio_sw.so",
        "vendor/lib64/hw/libaudiocorehal.default.so",
    ): private_library_dependencies("libaudioserviceexampleimpl"),
    "vendor/lib64/hw/android.hardware.bluetooth.audio@2.0-impl_mist.so": private_library_dependencies(
        "libbluetooth_audio_session",
    ),
    (
        "vendor/lib64/android.hardware.bluetooth.audio-impl_mist.so",
        "vendor/lib64/libbluetooth_audio_session_mist.so",
    ): private_library_dependencies("libbluetooth_audio_session_aidl"),
    "vendor/lib64/libmiface.so": private_library_dependencies(
        "libcamera2ndk_vendor",
        "libui",
    ),
    (
        "vendor/lib64/libgralloc.qti.so",
        "vendor/lib64/libgralloccore.so",
        "vendor/lib64/libqdMetaData.so",
        "vendor/lib64/libqdutils.so",
    ): private_library_dependencies("libgralloctypes"),
    "vendor/lib64/libgui_mist.so": private_library_dependencies(
        "android.hardware.graphics.common-V5-ndk",
        "libgralloctypes",
        "libui",
    ),
    (
        "vendor/bin/displayfeature",
        "vendor/lib64/libdisplayfeature.so",
        "vendor/lib64/libdisplayfeatureservice.so",
    ): private_library_dependencies("libgui"),
    "vendor/lib64/hw/displayfeature.default.so": private_library_dependencies(
        "libtinyxml2",
        "libgui",
        "vendor.qti.hardware.display.color-V1-ndk",
        "vendor.qti.hardware.display.postproc-V1-ndk",
    ),
    "vendor/bin/slim_daemon": private_library_dependencies(
        "libsensorndkbridge",
    ),
    (
        "vendor/lib64/camera/components/com.qti.node.arcskinbeautifier.so",
        "vendor/lib64/camera/components/com.qti.node.mirror.so",
        "vendor/lib64/libgpu_tonemapper.so",
    ): private_library_dependencies("libui"),
    "vendor/bin/ppd": private_library_dependencies(
        "vendor.qti.hardware.display.color-V1-ndk",
    ),
    "vendor/bin/hw/vendor.qti.hardware.display.color-service": private_library_dependencies(
        "vendor.qti.hardware.display.color-V1-ndk",
        "vendor.qti.hardware.display.postproc-V1-ndk",
    ),
    "vendor/lib64/libqti-perfd.so": private_library_dependencies(
        "vendor.qti.hardware.display.config-V5-ndk",
    ),
    (
        "vendor/bin/hw/vendor.qti.hardware.display.demura-service",
        "vendor/lib64/libfilefinder.so",
    ): private_library_dependencies("vendor.qti.hardware.display.demura-V1-ndk"),
    "vendor/etc/init/android.hardware.sensors-service-multihal.rc": blob_fixup().regex_replace(
        re.escape("/vendor/bin/hw/android.hardware.sensors-service.multihal") + r"(?=\s|$)",
        "/vendor/bin/hw/android.hardware.sensors-service.multihal_mist",
    ),
    "vendor/etc/init/android.hardware.thermal-service.qti.rc": blob_fixup().regex_replace(
        re.escape("/vendor/bin/hw/android.hardware.thermal-service.qti") + r"(?=\s|$)",
        "/vendor/bin/hw/android.hardware.thermal-service.qti_mist",
    ),
    "vendor/etc/init/android.hardware.usb-service.qti.rc": blob_fixup().regex_replace(
        re.escape("/vendor/bin/hw/android.hardware.usb-service.qti") + r"(?=\s|$)",
        "/vendor/bin/hw/android.hardware.usb-service.qti_mist",
    ),
    "vendor/etc/init/android.hardware.wifi-service.rc": blob_fixup().regex_replace(
        re.escape("/vendor/bin/hw/android.hardware.wifi-service") + r"(?=\s|$)",
        "/vendor/bin/hw/android.hardware.wifi-service_mist",
    ),
    # Use the device model without invoking the stock USB shell domain.
    "vendor/etc/init/hw/init.qcom.usb.rc": blob_fixup().regex_replace(
        r"(?m)^    exec u:r:vendor_qti_init_shell:s0(?: - system usb)? -- /vendor/bin/init\.qcom\.usb\.sh$",
        "    setprop vendor.usb.product_string ${ro.product.model}",
    ),
    # The transient LED trigger creates the controls opened once by the vibrator HAL.
    "vendor/etc/init/vendor.qti.hardware.vibrator.service.rc": blob_fixup().regex_replace(
        r'(?m)^on late-init\n    write /sys/class/leds/vibrator/trigger "transient"$',
        """on post-fs-data
    wait /sys/class/leds/vibrator/trigger 5
    write /sys/class/leds/vibrator/trigger transient
    chown system system /sys/class/leds/vibrator/trigger
    chown system system /sys/class/leds/vibrator/activate
    chown system system /sys/class/leds/vibrator/brightness
    chown system system /sys/class/leds/vibrator/duration
    chown system system /sys/class/leds/vibrator/state""",
    ),
    # Make the stock service UIDs explicit for Android's init verifier.
    "vendor/etc/init/qms.rc": blob_fixup().regex_replace(
        r"(?m)^(service vendor\.qms /vendor/bin/qms)$(?!\n    user root$)",
        r"\1\n    user root",
    ),
    "vendor/etc/init/fingerprint-odm.rc": blob_fixup().regex_replace(
        re.escape("android.hardware.biometrics.fingerprint.IFingerprint/virtual"),
        "android.hardware.biometrics.fingerprint.IFingerprint/default",
    ),
    # Stock creates this directory in the separate ipacm-diag service.
    "vendor/etc/init/ipacm.rc": blob_fixup().regex_replace(
        r"(?m)^on post-fs-data$(?!\n    mkdir /data/vendor/ipa 0770 radio radio$)",
        "on post-fs-data\n    mkdir /data/vendor/ipa 0770 radio radio",
    ),
    "vendor/etc/init/init.mi_thermald.rc": blob_fixup().regex_replace(
        r"chmod 0666 /sys/class/thermal/thermal_message/temp_state",
        "chmod 0664 /sys/class/thermal/thermal_message/temp_state",
    ),
    "vendor/etc/init/vendor.dpmd.rc": blob_fixup().regex_replace(
        r"(?m)^(service vendor\.dpmd /vendor/bin/vendor\.dpmd\n    class late_start)$(?!\n    user root$)",
        r"\1\n    user root",
    ),
    "odm/etc/init/vendor.xiaomi.hw.touchfeature-service.rc": blob_fixup().regex_replace(
        r"(?m)^(service touch-kmsg-init-sh [^\n]+\n    class main)$(?!\n    user root$)",
        r"\1\n    user root",
    ),
    "vendor/etc/init/vendor.xiaomi.hardware.displayfeature_aidl-service.rc": blob_fixup().regex_replace(
        r"(?m)^(service svi_on [^\n]+\n    class main)$(?!\n    user root$)",
        r"\1\n    user root",
    ),
    # Both interfaces use the platform template plus their respective stock overlays.
    (
        "vendor/etc/wifi/p2p_supplicant_overlay.conf",
        "vendor/etc/wifi/wpa_supplicant_overlay.conf",
    ): blob_fixup().add_line_if_missing("bss_no_flush_when_down=1"),
    (
        "vendor/etc/audio/sku_parrot/audio_effects_config.xml",
        "vendor/etc/audio/sku_parrot/audio_effects_config_stub.xml",
        "vendor/etc/audio/sku_parrotlite/audio_effects_config.xml",
        "vendor/etc/audio/sku_parrotlite/audio_effects_config_stub.xml",
        "vendor/etc/audio/sku_ravelin/audio_effects_config.xml",
        "vendor/etc/audio/sku_ravelin/audio_effects_config_stub.xml",
    ): blob_fixup().regex_replace(
        r'path="('
        + "|".join((
            "libbundleaidl",
            "libdownmixaidl",
            "libdynamicsprocessingaidl",
            "libloudnessenhanceraidl",
            "libreverbaidl",
            "libvisualizeraidl",
        ))
        + r')\.so"',
        r'path="\1_mist.so"',
    ),
}


class MistModule(ExtractUtilsModule):
    def process_pinned_file(self, file, file_path, restored):
        result = super().process_pinned_file(file, file_path, restored)
        # Allow a stale backup to fall through to the source. Never install a
        # different listener just because extract-utils only warned about it.
        if (not restored and file.dst == "vendor/lib64/libQTEEConnector_listener.so"
                and result != PinnedFileProcessResult.MATCH):
            raise ValueError("Expected the pinned Sky India QTEE listener")
        return result

    def write_makefiles(self, legacy, extract_factory):
        super().write_makefiles(legacy, extract_factory)
        # extract-utils cleans the vendor tree, including the header plugin.
        soong = Path(self.vendor_path) / "soong"
        soong.mkdir(exist_ok=True)
        for name in ("Android.bp", "kernel_headers.go"):
            shutil.copyfile(Path(__file__).parent / "soong" / f"{name}.in", soong / name)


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

if __name__ == "__main__":
    ExtractUtils.device(module).run()
