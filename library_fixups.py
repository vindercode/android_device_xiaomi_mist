#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

from extract_utils.fixups_blob import blob_fixup


def private_library_dependencies(*libraries):
    fixup = blob_fixup()
    for library in libraries:
        fixup.replace_needed(f"{library}.so", f"{library}_mist.so")
    return fixup


library_fixups = {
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
        "vendor/lib64/camx.provider-impl.so",
    ): private_library_dependencies(
        "libtinyxml2",
        "android.hardware.camera.device-V1-ndk",
        "android.hardware.camera.provider-V1-ndk",
        "libgralloctypes",
        "libui",
    ),
    "vendor/lib64/camx.device-impl.so": private_library_dependencies(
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
    "vendor/lib64/android.hardware.audio.core.sounddose-V1-ndk_mist.so": private_library_dependencies(
        "android.media.audio.common.types-V2-ndk",
    ),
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
    "vendor/lib64/libcamera2ndk_vendor_mist.so": blob_fixup()
    # checkAndFireSequenceCompleteLocked: defer retirement while flushing.
    .sig_replace(
        "BA FE FF 90 5A FF 28 91 BB FE FF B0 7B A7 2B 91",
        "68 A2 43 39 68 34 00 35 FA DB E9 70 3B 61 EA 30",
    )
    # onDeviceIdle: clear mFlushing and recheck before posting onReady.
    .sig_replace(
        "A8 6E 40 F9 A8 0D 00 B4 A1 FE FF B0 21 FC 28 91 "
        "A2 FE FF F0 42 0C 0A 91 C0 00 80 52 7B 70 00 94 "
        "F6 03 15 AA C0 0E 4B F8 80 04 00 B4 01 00 40 F9 1F 20 03 D5",
        "BF A2 03 39 E0 03 15 AA 12 07 00 94 A8 6E 40 F9 "
        "48 0D 00 B4 81 C0 EA 70 82 82 EB 70 C0 00 80 52 "
        "7A 70 00 94 F6 03 15 AA C0 0E 4B F8 60 04 00 B4 01 00 40 F9",
    ),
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
}
