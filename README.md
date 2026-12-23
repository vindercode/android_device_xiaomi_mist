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
| `vendor/xiaomi/mist` | [Vendor](https://github.com/vindercode/android_vendor_xiaomi_mist/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750` | [Kernel](https://github.com/vindercode/android_kernel_xiaomi_sm8750/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750-modules` | [Modules](https://github.com/vindercode/android_kernel_xiaomi_sm8750-modules/tree/lineage-24.0) |
| `kernel/xiaomi/sm8750-devicetrees` | [Devicetrees](https://github.com/vindercode/android_kernel_xiaomi_sm8750-devicetrees/tree/lineage-24.0) |

The kernel builds inline. The Qualcomm repositories in `lineage.dependencies`
identify the LineageOS bases. Select the three Mist forks above to include the
board configuration, modules and device trees.

## Firmware

This configuration targets **Global mist** with firmware from
`17OS4.0.261119.210009701.QCPEGL.S`. It includes the modem, bootloaders
and other A/B images listed in `proprietary-firmware.txt`. Use the complete
matching set. Mixing releases or regions is unsupported.

The extractor checks the pinned images before generating the radio rules.
The stock `vbmeta.img` is used only to recover the countrycode and pvmfw
hash descriptors. LineageOS generates its own vbmeta partition.

## Vendor files

A complete vendor checkout contains 1,964 files under `proprietary/`
and 23 images under `radio/`. In a checkout with the firmware tracked
by Git LFS, run `git lfs pull` and `git lfs fsck` from `vendor/xiaomi/mist`
before using the images.

To populate a partial checkout or regenerate the files, use one of the
sources below. Run the extraction commands from `device/xiaomi/mist`.
Extraction replaces local vendor files.

### From a matching LineageOS installation

Use a root-capable development build with the specified Global firmware.
Run `./extract-files.py` with one authorized device connected. Return ADB
to its normal mode with `adb unroot` after extraction.

To reproduce executable bits, use the common extract-utils change
`I11a2885f80e858d8ee51095bce2f76007f095b24` for regular ADB pulls
(`adb pull -a`). Until the change is available upstream, use a ZIP or
an unpacked stock dump for a reproducible checkout.

### From a LineageOS ZIP

Run `./extract-files.py /path/to/lineage-mist.zip` for an OTA that
includes the pinned firmware. For older builds such as `1797888552`,
first place the 23 matching stock images under the vendor radio directory.
Set `images` to the unpacked Global HyperOS 4 OTA image directory.

```sh
radio=../../../vendor/xiaomi/mist/radio
mkdir -p "$radio"
sed -n 's/;AB|.*//p' proprietary-firmware.txt | while read -r image; do
    cp -n "$images/$image" "$radio/$image"
done
./extract-files.py /path/to/lineage-mist.zip
```

### From stock images

For a fresh stock extraction, set `sky`, `hyper3` and `hyper4` to the
unpacked release directories named in `proprietary-files.txt`. Place the
23 firmware images and `vbmeta.img` beside the HyperOS 4 partition
directories. Seed the two pinned exceptions before extraction.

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
