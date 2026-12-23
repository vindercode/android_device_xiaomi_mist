# Device configuration for Redmi Note 17 5G (mist)

This tree contains the LineageOS device configuration for the Global Redmi Note 17 5G.

## Device specifications

| Feature | Specification |
| --- | --- |
| Chipset | Qualcomm Snapdragon 4 Gen 4 (SM4450) |
| Memory | 6 GB or 8 GB LPDDR4X |
| Storage | 128 GB or 256 GB UFS 2.2 |
| Display | 6.99-inch AMOLED, 2396 × 1080, up to 120 Hz |
| Battery | 7700 mAh typical, up to 45 W wired charging |
| Rear camera | 50 MP main camera |
| Front camera | 16 MP |

[Xiaomi specifications](https://www.mi.com/uk/product/redmi-note-17-5g/specs/)

## Device picture

![Redmi Note 17 5G](https://i02.appmifile.com/908_operatorx_operatorx_xm/21/08/2026/e1c03c0804173504ce4751e78dd64f77.png)

## Preparing the source trees

This is a development branch for review. Use `lineage-24.0` for all five
projects in a LineageOS 24.0 checkout.

| Checkout path | Repository |
| --- | --- |
| `device/xiaomi/mist` | [Device](https://github.com/vindercode/android_device_xiaomi_mist/tree/lineage-24.0) |
| `vendor/xiaomi/mist` | [Vendor rules and licensed inputs](https://github.com/vindercode/android_vendor_xiaomi_mist/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750` | [Kernel](https://github.com/vindercode/android_kernel_xiaomi_sm8750/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750-modules` | [Modules](https://github.com/vindercode/android_kernel_xiaomi_sm8750-modules/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750-devicetrees` | [Devicetrees](https://github.com/vindercode/android_kernel_xiaomi_sm8750-devicetrees/tree/lineage-24.0) |

The kernel builds inline. The Qualcomm repositories in `lineage.dependencies`
identify the LineageOS bases. Select the three Mist forks above to include the
board configuration, modules and device trees.

## Firmware

The current OTA configuration leaves the installed radio and bootloader
firmware in place. The Global device tests used the modem from
`OS3.0.304.0.WPUMIXM`. A compatible firmware setup on both slots is still
required. Extracting build inputs does not update those partitions.

## Extracting vendor files

The vendor repository contains generated build rules, AVB metadata and
the files listed in its license inventory. A fresh clone needs the other
proprietary inputs, including the camera libraries. Use a matching Mist
OTA or the stock sources below. The ZIP route preserves the executable
bits needed to reproduce the vendor tree.

Run `./extract-files.py /path/to/lineage-mist.zip` from this directory.
The ZIP supplies the installed files and the two AVB descriptors from
`vbmeta.img`. Keep the six CamX striping libraries local.

The extractor checks five platform apps against their pinned build
inputs after removing signing metadata. This lets the stock and LineageOS
copies produce the same files. Soong signs the apps with the platform key.

For a fresh stock extraction, set `sky`, `hyper3` and `hyper4` to the
unpacked release directories named in `proprietary-files.txt`. Put
`vbmeta.img` beside the HyperOS 4 partition directories. From this
device directory, seed the two pinned exceptions before generating
makefiles for the full set.

```sh
blobs=../../../vendor/xiaomi/mist/proprietary
listener=vendor/lib64/libQTEEConnector_listener.so
bridge=system_ext/app/QtiTelephonyService/QtiTelephonyService.apk
mkdir -p "$blobs/${listener%/*}" "$blobs/${bridge%/*}"
cp -n "$sky/$listener" "$blobs/$listener"
cp -n "$hyper3/$bridge" "$blobs/$bridge"
./extract-files.py "$hyper4"
```

Run `./setup-makefiles.py` to regenerate the rules from extracted files.
