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

## Extracting vendor files

Run `./extract-files.py /path/to/lineage-mist.zip` from this directory.
The ZIP supplies the installed files and the two AVB descriptors from
`vbmeta.img`. The six CamX striping libraries are extracted locally.

LineageOS signs five apps with its platform key. To recover the original
APK containers on a clean checkout, run both commands after extraction.
Use the unpacked filesystems of the Global Mist releases named in
`proprietary-files.txt`.

```sh
./extract-files.py --no-cleanup --section 'Platform-signed applications' /path/to/HyperOS4/filesystems
./extract-files.py --no-cleanup --section '*HyperOS 3 call audio bridge*' /path/to/HyperOS3/filesystems
```

Subsequent extractions retain the pinned originals.
