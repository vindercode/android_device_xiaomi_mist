# SPDX-License-Identifier: Apache-2.0
MIST_INLINE_DIR := $(DEVICE_PATH)/kleaf
MIST_INLINE_LAYOUT := $(MIST_INLINE_DIR)/layout
MIST_INLINE_ROOT := $(OUT_DIR)/mist-inline-kleaf
MIST_KERNEL_INPUTS := $(MIST_INLINE_ROOT)/inputs
# Repo sync checks out the kernel sources separately from the editable
# Kleaf build workspace. Keep the explicit seed option for local bring-up.
MIST_KLEAF_CHECKOUT ?= kernel/xiaomi/mist-kleaf
-include $(OUT_DIR)/mist-inline-kleaf-source.mk

BOARD_VENDOR_RAMDISK_KERNEL_MODULES := $(addprefix $(MIST_KERNEL_INPUTS)/modules/vendor_boot/,$(strip $(file <$(MIST_INLINE_LAYOUT)/vendor_boot/modules.list)))
BOARD_VENDOR_RAMDISK_KERNEL_MODULES_LOAD := $(strip $(file <$(MIST_INLINE_LAYOUT)/vendor_boot/modules.load))
BOARD_VENDOR_RAMDISK_RECOVERY_KERNEL_MODULES_LOAD := $(strip $(file <$(MIST_INLINE_LAYOUT)/vendor_boot/modules.load.recovery))
BOARD_VENDOR_RAMDISK_KERNEL_MODULES_BLOCKLIST_FILE := $(MIST_INLINE_LAYOUT)/vendor_boot/modules.blocklist
BOARD_VENDOR_KERNEL_MODULES := $(addprefix $(MIST_KERNEL_INPUTS)/modules/vendor_dlkm/,$(strip $(file <$(MIST_INLINE_LAYOUT)/vendor_dlkm/modules.list)))
BOARD_VENDOR_KERNEL_MODULES_LOAD := $(filter-out cnss2.ko,$(strip $(file <$(MIST_INLINE_LAYOUT)/vendor_dlkm/modules.load)))
BOARD_VENDOR_KERNEL_MODULES_BLOCKLIST_FILE := $(MIST_INLINE_LAYOUT)/vendor_dlkm/modules.blocklist
BOARD_SYSTEM_KERNEL_MODULES := $(addprefix $(MIST_KERNEL_INPUTS)/modules/system_dlkm/,$(strip $(file <$(MIST_INLINE_LAYOUT)/system_dlkm/modules.list)))
BOARD_SYSTEM_KERNEL_MODULES_LOAD := $(strip $(file <$(MIST_INLINE_LAYOUT)/system_dlkm/modules.load))

# Use an explicit rule because Make's prebuilt DTB directory glob runs
# before Kleaf has generated any files.
BOARD_PREBUILT_DTBIMAGE_DIR :=
