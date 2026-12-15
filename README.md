# Redmi Note 17 5G (mist)

LineageOS 24.0 device configuration for the SM4450 Global model. The primary
firmware is the verified HyperOS 4 full OTA
`17OS4.0.261119.210009701.QCPEGL.S`.

Extract the OTA's logical filesystems and stage the pinned QTEEConnector
listener below, then pass the stock dump to `device/xiaomi/mist/extract-files.py`.
Then extract the pinned call-audio bridge from the HyperOS 3 dump:
```sh
device/xiaomi/mist/extract-files.py --no-cleanup --skip-firmware \
    --section 'HyperOS 3 call audio bridge' /path/to/HyperOS3/filesystems
```
The bridge is the only HyperOS 3 input in this batch. It uses the Qualcomm
radio audio interface declared by Mist's HyperOS 4 modem configuration.
The camera plug-ins, remote filesystem service, audio calibration and IMS
APK come from HyperOS 4.

The display and fingerprint integration and the original IMS adaptation
come from the Mist LineageOS 23.2 device tree at
`43a9a7c5818154903667384b725fc2cfcd67f8f3`. Extraction applies the IMS
adaptation to the verified HyperOS 4 APK and checks all four call sites.

Follow the kernel repository's instructions to stage the stock kernel and
matching module set before building.

The listener comes from the working Mist 23.2 vendor tree. Stage it once from
the root of the LineageOS checkout. The extractor preserves and checks this
pinned file on subsequent extractions.

```sh
(
    set -e
    listener=vendor/xiaomi/mist/proprietary/vendor/lib64/libQTEEConnector_listener.so
    download=$(mktemp)
    trap 'rm "$download"' EXIT
    git -C /path/to/mist-vendor-23.2 show \
        c015fb683b2ceceb766510e652e3ce6b64beb7dc:proprietary/vendor/lib64/libQTEEConnector_listener.so > "$download"
    printf '%s  %s\n' b16125eb5786280a1572216b62ef5f3c984564df9dcb43bf19d9ff85ac356385 "$download" | sha256sum -c -
    install -D -m 0644 "$download" "$listener"
)
```

Recovery carries forward the touch, USB, sideload, and `RGBX_8888`
configuration from the LineageOS 23.2 mist recovery tree at
`43a9a7c5818154903667384b725fc2cfcd67f8f3`.
