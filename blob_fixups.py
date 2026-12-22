#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

import re
from pathlib import Path

from extract_utils.fixups_blob import blob_fixup

from firmware_fixups import keep_firmware_descriptors
from ims_compat import prepare_platform_apk
from library_fixups import library_fixups
from perf_fixups import strip_fingerprint_storage_boost, strip_unavailable_perf_resources
from vintf_fixups import extract_vintf_fragment, vintf_fragments


ims_apk = "system_ext/priv-app/ims/ims.apk"
platform_apps = (
    "system_ext/app/ImsDataChannelService/ImsDataChannelService.apk",
    "system_ext/app/QtiTelephonyService/QtiTelephonyService.apk",
    "system_ext/priv-app/QtiTelephony/QtiTelephony.apk",
    "system_ext/priv-app/qcrilmsgtunnel/qcrilmsgtunnel.apk",
    "vendor/app/CACertService/CACertService.apk",
)


def fix_platform_apk(_context, file, file_path, *, tmp_dir=None):
    prepare_platform_apk(Path(file_path), adapt_ims=file.dst == ims_apk)


def audio_effects_fixup():
    return blob_fixup().regex_replace(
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
    )


blob_fixups = {
    "vbmeta.img": blob_fixup().call(keep_firmware_descriptors, need_tmp_dir=False),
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
    (ims_apk, *platform_apps): blob_fixup().call(fix_platform_apk, need_tmp_dir=False),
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
    **library_fixups,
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
        "vendor/etc/audio/sku_ravelin/audio_effects_config_stub.xml",
    ): audio_effects_fixup(),
    # The Ravelin AIDL factory has no hw_acc type or AudioSphere implementation.
    "vendor/etc/audio/sku_ravelin/audio_effects_config.xml": audio_effects_fixup().regex_replace(
        r'(?m)^[ \t]*<library name="audiosphere" path="libasphere\.so"/>\r?\n',
        "",
    ).regex_replace(
        r'(?m)^[ \t]*<effect name="audiosphere" library="audiosphere" '
        r'uuid="184e62ab-2d19-4364-9d1b-c0a40733866c"/>\r?\n',
        "",
    ).regex_replace(
        r'(?m)^[ \t]*<effect name="hw_acc" library="offload_bundle" '
        r'uuid="7d1580bd-297f-4683-9239-e475b6d1d69f"/>\r?\n',
        "",
    ),
}
