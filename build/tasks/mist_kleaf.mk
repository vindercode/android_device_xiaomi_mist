# SPDX-License-Identifier: Apache-2.0
ifeq ($(TARGET_DEVICE),mist)
ifeq ($(MIST_KERNEL_VARIANT),inline)

_mist_kleaf_manifest := $(MIST_INLINE_ROOT)/SHA256SUMS
_mist_kleaf_dtb := $(MIST_KERNEL_INPUTS)/dtbs/source.dtb
_mist_kleaf_outputs := $(TARGET_PREBUILT_KERNEL) $(BOARD_PREBUILT_DTBOIMAGE) \
    $(_mist_kleaf_dtb) $(BOARD_VENDOR_RAMDISK_KERNEL_MODULES) \
    $(BOARD_VENDOR_KERNEL_MODULES) $(BOARD_SYSTEM_KERNEL_MODULES)

_mist_kleaf_workspace := $(MIST_INLINE_ROOT)/workspace.ready
_mist_kleaf_source_groups := common msm-kernel other
_mist_kleaf_sources := $(foreach group,$(_mist_kleaf_source_groups),$(MIST_INLINE_ROOT)/$(group).source-stamp)

ifeq ($(strip $(MIST_KLEAF_SOURCE)),)
_mist_kleaf_setup := $(MIST_KLEAF_CHECKOUT)/mist-manifest-files/prepare-kleaf.sh
_mist_kleaf_sync_files := $(wildcard $(_mist_kleaf_setup) \
    $(MIST_KLEAF_CHECKOUT)/mist-manifest-files/kernel/default.xml)
ifneq ($(wildcard $(_mist_kleaf_setup)),)
_mist_kleaf_sync_files += $(shell /bin/bash $(_mist_kleaf_setup) "$(MIST_KLEAF_CHECKOUT)" --git-deps)
endif
endif

$(_mist_kleaf_workspace): PRIVATE_ROOT := $(abspath $(MIST_INLINE_ROOT))
$(_mist_kleaf_workspace): PRIVATE_SEED := $(if $(MIST_KLEAF_SOURCE),$(abspath $(MIST_KLEAF_SOURCE)))
$(_mist_kleaf_workspace): PRIVATE_CHECKOUT := $(abspath $(MIST_KLEAF_CHECKOUT))
$(_mist_kleaf_workspace): $(MIST_INLINE_DIR)/prepare.sh $(_mist_kleaf_sync_files)
	/bin/bash "$(abspath $(MIST_INLINE_DIR)/prepare.sh)" "$(PRIVATE_ROOT)" "$(PRIVATE_SEED)" "$@" "$(PRIVATE_CHECKOUT)"

# Separate deps log records keep each source group within Ninja's size limit.
define mist-kleaf-source-rule
$(MIST_INLINE_ROOT)/$(1).source-stamp: .KATI_DEPFILE := $(MIST_INLINE_ROOT)/$(1).source-stamp.d
$(MIST_INLINE_ROOT)/$(1).source-stamp: $(_mist_kleaf_workspace) $(MIST_INLINE_DIR)/source-deps.py
	python3 -B $(abspath $(MIST_INLINE_DIR)/source-deps.py) "$(abspath $(MIST_INLINE_ROOT))/workspace" "$(1)" "$$@"
endef
$(foreach group,$(_mist_kleaf_source_groups),$(eval $(call mist-kleaf-source-rule,$(group))))

# Restat preserves downstream files when the newly built bytes match.
$(_mist_kleaf_manifest): .KATI_IMPLICIT_OUTPUTS := $(_mist_kleaf_outputs)
.KATI_RESTAT: $(_mist_kleaf_manifest) $(_mist_kleaf_outputs)
$(_mist_kleaf_manifest): PRIVATE_ROOT := $(abspath $(MIST_INLINE_ROOT))
$(_mist_kleaf_manifest): PRIVATE_SCRIPT := $(abspath $(MIST_INLINE_DIR)/build.sh)
$(_mist_kleaf_manifest): $(_mist_kleaf_sources) $(wildcard $(MIST_INLINE_DIR)/*.sh $(MIST_INLINE_DIR)/*.py $(MIST_INLINE_LAYOUT)/*/* $(MIST_INLINE_LAYOUT)/*.exports)
	@echo "Building Mist kernel, device trees and modules with Kleaf"
	/bin/bash "$(PRIVATE_SCRIPT)" "$(PRIVATE_ROOT)"

$(PRODUCT_OUT)/dtb.img: $(_mist_kleaf_dtb)
	@mkdir -p $(dir $@)
	cp -f $< $@

endif
endif
