#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check and install modules from the inline Kleaf build."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import os
import sys
import tempfile
import shutil
import struct
import subprocess as sp

workspace, output, layout = map(Path, sys.argv[1:])
work = tempfile.TemporaryDirectory(prefix="stage.", dir=output)
run = Path(work.name)
binroot = workspace / "bazel-bin"
platform = binroot / "msm-kernel/mist_perf"
common = binroot / "common/kernel_aarch64"
installed = binroot / "msm-kernel/mist_perf_modules_install"
fs = binroot / "common/kernel_aarch64_images_system_dlkm_image/system_dlkm.erofs.img"
candidate = run / "candidate"
modules = Path("inputs/modules")
names = ("vendor_boot", "vendor_dlkm", "system_dlkm")
image_inputs = {Path(f"inputs/{name}") for name in ("Image", "dtbo.img", "dtbs/source.dtb")}
declared = set(image_inputs)
for part in names:
    for name in (layout / part / "modules.list").read_text().split():
        assert Path(name).name == name and name.endswith(".ko"), name
        declared.add(modules / part / name)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def execute(*args):
    return sp.check_output(args,text=True).strip()


def versions(path, flag):
    call = sp.run(["modprobe",flag,str(path)],text=True,capture_output=True)
    if call.returncode:
        sections=execute("readelf","-SW",path)
        if flag=="--show-exports" and "__ksymtab" not in sections:
            return {}
        raise ValueError(f"{path.name} {flag}: {call.stderr}")
    return {name:crc.lower() for crc,name in map(str.split,call.stdout.splitlines())}


def source_map(paths):
    result=defaultdict(list)
    for path in sorted(paths):
        result[path.name.replace("-","_")].append(path)
    return result


assert fs.is_file(),fs
system=run/"new-system-dlkm"
if not system.exists():
    sp.run(["fsck.erofs",f"--extract={system}",fs],check=True)
system_modules=source_map(system.rglob("*.ko"))
explicit={}
for name,pkg in (("miev","mist_miev"),("lct_tp","mist_lct_tp"),
                 ("xiaomi_tp","mist_xiaomi_tp"),("ft3683g_spi","mist_ft3683g_spi"),
                 ("gt9916k_spi","mist_gt9916k_spi"),("qts","mist_touch_fixed_notifier"),
                 ("focaltech_fts","mist_touch_fixed_notifier"),("goodix_ts","mist_touch_fixed_notifier")):
    paths=sorted((binroot/pkg).rglob(name+".ko"))
    paths=[p for p in paths if "staging" not in p.parts and "unstripped" not in p.parts]
    assert paths,(name,pkg)
    paths.sort(key=lambda p:(len(p.parts),str(p)))
    explicit[name+".ko"]=paths[0]
in_tree=source_map(p for p in platform.rglob("*.ko") if "unstripped" not in p.parts)
ext=source_map(installed.glob("*.ko"))
strip = workspace / "prebuilts/clang/host/linux-x86/clang-r510928/bin/llvm-objcopy"

def pick(part,name):
    if name in explicit:
        return explicit[name]
    key=name.replace("-","_")
    # Some common CAN, kheaders and vsock modules are packaged in both
    # system_dlkm and vendor_dlkm. Use the fresh signed GKI copy intact.
    common_copies=system_modules[key]
    options=common_copies if part=="system_dlkm" else ext[key] or in_tree[key] or common_copies
    assert options,(part,name)
    assert len({sha(x) for x in options})==1,(name,options)
    return options[0]

with (run/"fresh-module-origins.tsv").open("w") as log:
    print("partition","module","path","sha256",sep="\t",file=log)
    for path in sorted(declared):
        target=candidate/path
        target.parent.mkdir(parents=True,exist_ok=True)
        if path.suffix==".ko":
            part=path.parent.name
            origin=pick(part,path.name)
            if origin.is_relative_to(system):
                shutil.copyfile(origin,target)
            else:
                sp.run([strip,"--strip-debug",origin,target],check=True)
            print(part,path.name,origin,sha(target),sep="\t",file=log)
shutil.copyfile(common/"Image",candidate/"inputs/Image")
shutil.copyfile(binroot/"msm-kernel/mist_perf_images_dtbo/dtbo.img",candidate/"inputs/dtbo.img")
dtbs=sorted(platform.glob("*.dtb"))
assert len(dtbs)==11 and dtbs[7].name=="ravelin.dtb",dtbs
with (candidate/"inputs/dtbs/source.dtb").open("wb") as dtb_table:
    for path in dtbs: dtb_table.write(path.read_bytes())
image=(candidate/"inputs/dtbo.img").read_bytes()
magic,total,header,entry,count,start,pagesize,version=struct.unpack_from(">8I",image)
assert magic==0xd7b7ab1e and count>=7
for i,name in [(4,"mist-qrd-overlay.dtbo"),(6,"mist-qrd-4gb-overlay.dtbo")]:
    size,off=struct.unpack_from(">2I",image,start+i*entry)
    overlay=run/f"dtbo-{i}.dtbo"
    overlay.write_bytes(image[off:off+size])
    assert overlay.read_bytes()==(platform/name).read_bytes()
    sp.run(["fdtoverlay","-i",dtbs[7],"-o",run/f"merged-7-{i}.dtb",overlay],check=True)
certificate=common/"certs/signing_key.x509"
assert certificate.is_file()
shutil.copyfile(certificate,run/"embedded-gki-cert.x509")
assert certificate.read_bytes() in (candidate/"inputs/Image").read_bytes()

for part in names:
    folder = candidate / modules / part
    for listing in (layout / part).glob("modules.load*"):
        entries = listing.read_text().split()
        assert len(entries) == len(set(entries)) and all((folder / x).is_file() for x in entries), listing
vendors = (layout / "vendor_dlkm/modules.load").read_text().split()
assert vendors.index("bt_fm_slim.ko") < vendors.index("machine_dlkm.ko")

kernel={}
for line in (common/"vmlinux.symvers").read_text().splitlines():
    value,symbol,provider,*_=line.split()
    if provider=="vmlinux": kernel[symbol]=value.lower()
def table(path):
    return path,versions(path,"--show-exports"),versions(path,"--dump-modversions")
with ThreadPoolExecutor(max_workers=8) as pool:
    by_part={part:list(pool.map(table,sorted((candidate/modules/part).glob("*.ko")))) for part in names}
for label,parts in (("Android",names[1:]),("recovery",names[:1])):
    symbols=defaultdict(set,{name:{crc} for name,crc in kernel.items()})
    rows=[row for part in parts for row in by_part[part]]
    for _,exports,_ in rows:
        for sym,crc in exports.items(): symbols[sym].add(crc)
    errors=[]
    for path,_,imports in rows:
        for sym,crc in imports.items():
            if symbols[sym]!={crc}: errors.append((str(path.relative_to(candidate)),sym,crc,sorted(symbols[sym])))
    (run/f"{label}-abi-errors.txt").write_text("".join(repr(error)+"\n" for error in errors))
    assert not errors,(label,len(errors),errors[:8])
    print(label,sum(len(row[2]) for row in rows),"import CRCs matched.")
# The system-module verifier checks the boot Image's certificate and load
# order. Put the layout file in scratch for that check only.
system_folder = candidate / modules / "system_dlkm"
system_list = system_folder / "modules.load"
shutil.copyfile(layout / "system_dlkm/modules.load", system_list)
sp.run([sys.executable, "-B", workspace / "build/kernel/kleaf/mist/verify-mist-system-dlkm.py",
        candidate / "inputs/Image", run / "embedded-gki-cert.x509", system_folder, system_folder],
       check=True)
system_list.unlink()

actual = {path.relative_to(candidate) for path in (candidate / "inputs").rglob("*") if path.is_file()}
assert actual == declared, (actual - declared, declared - actual)
with (candidate / "SHA256SUMS").open("w") as stream:
    for relative in sorted(actual):
        print(f"{sha(candidate / relative)}  {relative}", file=stream)


def install(relative):
    built = candidate / relative
    dest = output / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and sha(built) == sha(dest):
        return
    os.replace(built, dest)


for relative in sorted(actual):
    install(relative)
install(Path("SHA256SUMS"))
shutil.copyfile(run / "fresh-module-origins.tsv", output / "module-origins.tsv")
print(f"Installed {len(actual) - len(image_inputs)} source module copies, Image, DTB and DTBO.")
