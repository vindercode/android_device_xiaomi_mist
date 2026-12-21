#!/vendor/bin/sh
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-FileCopyrightText: VinderCode
# SPDX-License-Identifier: Apache-2.0
#

charger=/sys/class/qcom-battery

read -r online < /sys/class/power_supply/usb/online || exit 1
[ "$online" = 1 ] || exit 0

read -r shipping_mode < "$charger/shipmode_count_reset" || exit 1
[ "$shipping_mode" = 0 ] || exit 0

# ABL consumes this request on the next boot.
printf '1\n' > "$charger/charger_partition_poweroffmode" || exit 1
read -r poweroffmode < "$charger/charger_partition_poweroffmode" || exit 1
[ "$poweroffmode" = 1 ]
