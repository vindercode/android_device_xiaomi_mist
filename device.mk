#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

LOCAL_PATH := device/xiaomi/mist

$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/launch_with_vendor_ramdisk.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/vabc_features.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/generic_ramdisk.mk)
$(call inherit-product, hardware/qcom-caf/common/common.mk)

PRODUCT_MAX_PAGE_SIZE_SUPPORTED := 4096
PRODUCT_SHIPPING_API_LEVEL := 36
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_VIRTUAL_AB_COMPRESSION_METHOD := lz4

# Audio
PRODUCT_PACKAGES += \
    audio.bluetooth.default \
    audio.r_submix.default \
    audio.usb.default \
    mist_audio_effects_config \
    mist_audio_effects_stub_config \
    mist_mixer_paths_ravelin_qrd \
    mist_pal_resource_config \
    qtiaudiohalvendorextn

PRODUCT_SYSTEM_EXT_PROPERTIES += ro.audio.ihaladaptervendorextension_enabled=true
PRODUCT_VENDOR_PROPERTIES += ro.boot.product.vendor.sku?=ravelin

# Boot control
PRODUCT_SOONG_NAMESPACES += hardware/qcom-caf/bootctrl

PRODUCT_PACKAGES += \
    android.hardware.boot-service.qti \
    android.hardware.boot-service.qti.recovery

# Diagnostics
ifneq (,$(filter eng userdebug,$(TARGET_BUILD_VARIANT)))
PRODUCT_COPY_FILES += \
    $(foreach cfg,audio charger sensor, \
        vendor/xiaomi/mist/proprietary/vendor/etc/$(cfg)_diag.cfg:$(TARGET_COPY_OUT_VENDOR)/etc/$(cfg)_diag.cfg) \
    $(LOCAL_PATH)/init/init.mist-diag.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.mist-diag.rc
endif

# Display
PRODUCT_PACKAGES += mist_display_param_init

PRODUCT_COPY_FILES += $(LOCAL_PATH)/configs/display/DF_Param.defaults.xml:$(TARGET_COPY_OUT_VENDOR)/etc/DF_Param.defaults.xml

PRODUCT_SYSTEM_PROPERTIES += \
    ro.surface_flinger.set_idle_timer_ms=1100 \
    ro.surface_flinger.set_touch_timer_ms=200 \
    ro.surface_flinger.use_content_detection_for_refresh_rate=true

# Fastboot
PRODUCT_PACKAGES += \
    android.hardware.fastboot-service.example_recovery \
    fastbootd

PRODUCT_SYSTEM_PROPERTIES += ro.fastbootd.available=true

# Features
MIST_FEATURES := \
    android.hardware.biometrics.face \
    android.hardware.bluetooth \
    android.hardware.bluetooth_le \
    android.hardware.camera.flash-autofocus \
    android.hardware.camera.front \
    android.hardware.camera.full \
    android.hardware.camera.raw \
    android.hardware.consumerir \
    android.hardware.fingerprint \
    android.hardware.location.gps \
    android.hardware.nfc \
    android.hardware.nfc.hce \
    android.hardware.nfc.hcef \
    android.hardware.nfc.uicc \
    android.hardware.se.omapi.uicc \
    android.hardware.sensor.accelerometer \
    android.hardware.sensor.compass \
    android.hardware.sensor.light \
    android.hardware.sensor.proximity \
    android.hardware.sensor.stepcounter \
    android.hardware.sensor.stepdetector \
    android.hardware.telephony.gsm \
    android.hardware.telephony.ims \
    android.hardware.touchscreen.multitouch.jazzhand \
    android.hardware.usb.accessory \
    android.hardware.usb.host \
    android.hardware.wifi \
    android.hardware.wifi.direct \
    android.hardware.wifi.passpoint

PRODUCT_COPY_FILES += $(foreach feature,$(MIST_FEATURES), \
    frameworks/native/data/etc/$(feature).xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/$(feature).xml)

# Fingerprint
PRODUCT_PACKAGES += mist-fingerprint-lifecycle

PRODUCT_SYSTEM_SERVER_JARS_EXTRA += system_ext:mist-fingerprint-lifecycle

# Firmware
PRODUCT_PACKAGES += \
    vendor_bt_firmware_mountpoint \
    vendor_dsp_mountpoint \
    vendor_firmware_mnt_mountpoint

# Graphics
TARGET_USES_VULKAN := true

PRODUCT_SYSTEM_PROPERTIES += ro.opengles.version=196610

# Health
PRODUCT_PACKAGES += \
    android.hardware.health-service.qti \
    android.hardware.health-service.qti_recovery \
    vendor.lineage.health-service.default

$(call soong_config_set,lineage_health,charging_control_charging_path,/sys/class/qcom-battery/input_suspend)
$(call soong_config_set,lineage_health,charging_control_charging_enabled,0)
$(call soong_config_set,lineage_health,charging_control_charging_disabled,1)
$(call soong_config_set_bool,lineage_health,charging_control_supports_bypass,false)

# Init
PRODUCT_PACKAGES += mist-load-modules

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/init/charger_fw_fstab.qti:$(TARGET_COPY_OUT_VENDOR)/etc/charger_fw_fstab.qti \
    $(LOCAL_PATH)/init/fstab.qcom:$(TARGET_COPY_OUT_VENDOR)/etc/fstab.qcom \
    $(LOCAL_PATH)/init/fstab.qcom:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.qcom \
    $(LOCAL_PATH)/init/init.qcom.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.qcom.rc \
    $(LOCAL_PATH)/init/ueventd.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc

MIST_STOCK_INIT_SCRIPTS := \
    android.hardware.ir-service.example \
    android.hardware.sensors-service-multihal \
    android.hardware.thermal-service.qti \
    android.hardware.usb-service.qti \
    android.hardware.usb.gadget-service.qti \
    android.hardware.wifi-service \
    memtrack_qti \
    vendor.qti.hardware.vibrator.service

PRODUCT_COPY_FILES += $(foreach script,$(MIST_STOCK_INIT_SCRIPTS), \
    vendor/xiaomi/mist/proprietary/vendor/etc/init/$(script).rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/$(script)_mist.rc)

# Media
PRODUCT_PACKAGES += libcodec2_hidl_plugin

PRODUCT_SYSTEM_PROPERTIES += debug.stagefright.c2inputsurface=-1
PRODUCT_VENDOR_PROPERTIES += media.c2.hal.selection=aidl

# Memory
PRODUCT_SYSTEM_PROPERTIES += \
    dalvik.vm.heapgrowthlimit=256m \
    dalvik.vm.heapmaxfree=8m \
    dalvik.vm.heapminfree=2m \
    dalvik.vm.heapsize=512m \
    dalvik.vm.heapstartsize=8m \
    dalvik.vm.heaptargetutilization=0.75

# NFC
PRODUCT_PACKAGES += \
    NfcNci \
    Tag

# OTA
PRODUCT_PACKAGES += \
    update_engine \
    update_engine_sideload \
    update_verifier

# Overlays
PRODUCT_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay-lineage
PRODUCT_ENFORCE_RRO_EXCLUDED_OVERLAYS += $(LOCAL_PATH)/overlay-lineage

PRODUCT_PACKAGES += \
    MistFrameworkOverlay \
    MistSettingsOverlay \
    MistSystemUIOverlay \
    MistTelephonyOverlay \
    MistWifiOverlay

# Power
PRODUCT_PACKAGES += mist-poweroff-charge

# Recovery
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/init/charger_fstab.qti:$(TARGET_COPY_OUT_RECOVERY)/root/vendor/etc/charger_fstab.qti \
    $(LOCAL_PATH)/init/init.recovery.qcom.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.qcom.rc \
    $(LOCAL_PATH)/init/task_profiles.json:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/task_profiles.json

# First-stage touch drivers request firmware before ueventd starts.
MIST_RECOVERY_TOUCH_FIRMWARE := \
    focaltech_ts_fw_sanxing.bin \
    focaltech_ts_fw_sanxing1.bin \
    focaltech_ts_fw_sanxing2.bin \
    focaltech_ts_fw_sanxing3.bin \
    focaltech_ts_fw_sanxing4.bin \
    goodix_cfg_group.bin \
    goodix_firmware.bin

PRODUCT_COPY_FILES += $(foreach firmware,$(MIST_RECOVERY_TOUCH_FIRMWARE), \
    vendor/xiaomi/mist/proprietary/vendor/firmware/$(firmware):$(TARGET_COPY_OUT_RECOVERY)/root/lib/firmware/$(firmware))

# Service managers
PRODUCT_PACKAGES += \
    hwservicemanager \
    vndservicemanager

# Telephony
PRODUCT_PACKAGES += \
    extphonelib \
    extphonelib.xml \
    ims-ext-common \
    ims_ext_common.xml \
    mist-modem-config \
    mist_ims_media_jni_symlink \
    mist_ims_surface_jni_symlink \
    qti-telephony-hidl-wrapper \
    qti-telephony-utils \
    qti_telephony_hidl_wrapper.xml \
    qti_telephony_utils.xml

PRODUCT_COPY_FILES += $(LOCAL_PATH)/configs/qti-telephony-sysconfig.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/sysconfig/qti-telephony-sysconfig.xml

PRODUCT_PRODUCT_PROPERTIES += \
    ro.vendor.radio.5g=3 \
    ro.vendor.radio.features_common=3

PRODUCT_SYSTEM_EXT_PROPERTIES += ro.telephony.sim_slots.count=2

PRODUCT_SYSTEM_PROPERTIES += \
    ro.telephony.default_network=33,33 \
    telephony.lteOnCdmaDevice=1

# USB
PRODUCT_COPY_FILES += \
    vendor/xiaomi/mist/proprietary/vendor/etc/init/hw/init.qcom.usb.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.qcom.usb.rc \
    vendor/xiaomi/mist/proprietary/vendor/etc/usb_compositions.conf:$(TARGET_COPY_OUT_ODM)/etc/usb_compositions.conf

# Wi-Fi
PRODUCT_PACKAGES += \
    firmware_wlanmdsp.otaupdate_symlink \
    hostapd \
    libwifi-hal-ctrl \
    mist_cnss_board_data \
    mist_cnss_regdb \
    mist_wlan_adrastea_config \
    wpa_supplicant \
    wpa_supplicant.conf

PRODUCT_COPY_FILES += \
    external/wireless-regdb/regulatory.db.p7s:$(TARGET_COPY_OUT_VENDOR)/firmware/regulatory.db.p7s \
    external/wireless-regdb/regulatory.db:$(TARGET_COPY_OUT_VENDOR)/firmware/regulatory.db

$(call inherit-product, vendor/xiaomi/mist/mist-vendor.mk)
