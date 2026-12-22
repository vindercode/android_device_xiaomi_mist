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

The extractor checks five platform apps against their pinned build
inputs after removing signing metadata. This lets the stock and LineageOS
copies produce the same files. Soong signs the apps with the platform key.

For extraction from stock, use the releases listed in
`proprietary-files.txt`. Start with the Sky QTEE listener and the Mist
HyperOS 3 call audio bridge, then extract the remaining files from
HyperOS 4. Include `vbmeta.img` alongside the unpacked partitions.
