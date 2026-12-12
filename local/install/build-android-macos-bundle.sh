#!/bin/bash
# Repack the v0.8.1 bundle for --layout android-macos (512 GB, 16 GiB userdata), reusing the verified system disk.
set -euo pipefail
umask 077
p=/root/onepluspad-2pro-v0.8.1-HbNOW3IP
r="$1"
L=android-macos
test ! -e "$r/started.at"
echo $$ > "$r/build.pid"
date -Iseconds > "$r/started.at"
trap 'rc=$?; date -Iseconds > "$r/finished.at"; printf "%s\n" "$rc" > "$r/exit.tmp"; mv "$r/exit.tmp" "$r/exit.code"' EXIT
exec 9>"$p/logs/bundle.lock"; flock -n 9
cd "$p/src"
test "$(git rev-parse HEAD)" = 38402cfe6c13f6b12df8ea68de5b5f62a873fa26
test -z "$(git status --porcelain)"
test "$(cat VERSION)" = 0.8.1
out="$p/output"
disk="$out/desktop/volumes/disk.img"
echo "==> desktop for $L (system disk reused when its size matches)"
/usr/bin/python3 tools/build desktop --inputs "$p/inputs" --output "$out" --esp --persistent-data --reset-after 0 \
  --layout "$L" --memory-map "$p/inputs/erhai-memory.json" --disk-sectors 124196864 --android-gib 16
test "$(stat -c %s "$disk")" = 475611004928
test -s "$out/BOOT.BIN" && test -s "$out/boot-esp-persistent.img" && test -s "$out/UniXNU.efi"
echo "==> stage0 (must be byte-identical to the verified one)"
sha256sum -c "$p/logs/stage0.sha256" "$p/logs/ram-installer.sha256"
cp -p "$out/stage0.bin" "$r/pre-stage0.bin"
/usr/bin/python3 tools/build stage0 --inputs "$p/inputs" --output "$out"
cmp "$out/stage0.bin" "$r/pre-stage0.bin"
work="$out/bundle-work-$L"
test ! -e "$work" && test ! -e "$out/bundle-$L"
mkdir -p "$work/esp/EFI/UniXNU"
cp "$out/UniXNU.efi" "$work/esp/EFI/UniXNU/UniXNU.efi"
free=$(df -B1 --output=avail "$p" | tail -n 1 | tr -d ' ')
need=$(( $(stat -c %b "$disk")*512 + 4294967296 ))
echo "FREE_BYTES=$free UPPER_ESTIMATE_WITH_SAFETY=$need"
test "$free" -gt "$need"
echo "==> installer-pack $L"
/usr/bin/python3 tools/installer-pack --inputs "$p/inputs" --installer-image "$out/ram-installer/installer.img" \
  --disk "$disk" --payload "$out/BOOT.BIN" --stage0 "$out/stage0.bin" --uefi-esp "$out/boot-esp-persistent.img" \
  --layout "$L" --disk-sectors 124196864 --android-gib 16 --memory-map "$p/inputs/erhai-memory.json" \
  --version 0.8.1 --esp-files "$work/esp" --output "$work/bundle"
echo "==> verify bundle"
python3 -B - "$p" "$work/bundle" "$L" <<'PY'
import json,sys,hashlib,pathlib
sys.path[:0]=['tools/installer','tools']
from installer.main import Installer,memory_identity
from layout import macos_bytes,disk_capacity_mib
p=pathlib.Path(sys.argv[1]); folder=pathlib.Path(sys.argv[2]); L=sys.argv[3]
assert folder.is_dir() and not folder.is_symlink()
manifest=folder/'install.json'
obj=json.loads(manifest.read_text())
assert obj['format']==2 and obj['version']=='0.8.1' and obj['layout']==L
sizes=dict(disk_sectors=124196864,android_gib=16)
assert obj['disk_bytes']==453578*2**20==disk_capacity_mib(L,**sizes)*2**20
assert obj['store_bytes']==macos_bytes(L,**sizes)
file=p/'inputs/erhai-memory.json'
assert hashlib.sha256(file.read_bytes()).hexdigest()=='b900e759e84deb668cfd6ae12780f223f96ac92d41cc1fc830efb12788081017'
assert obj['memory_sha256']==memory_identity(json.loads(file.read_text()))=='0da92c1d0daa0a8189e7aec4ac0aaef19801f34d391dd3731cda5d6b8944ac72'
roles=obj['files']
assert {'installer','disk','disk_header','stage0','esp','payload','uefi_esp','uni_xnu_efi','unixnu_toml','version'}<=set(roles)
for f,rec in roles.items():
    path=folder/rec['name']
    assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(folder.resolve())
one=Installer.__new__(Installer)
one.bundle=folder; one.manifest=obj; one.verified=set()
one.validate_bundle(); one.verify_files(roles)
assert set(one.verified)==set(roles)
for role in sorted(roles):
    print('OK',role,roles[role]['bytes'],roles[role]['sha256'])
version=json.loads(one.file('version').read_text())
assert all(obj[k]==v for k,v in version.items())
print('INSTALL_JSON_SHA256',hashlib.sha256(manifest.read_bytes()).hexdigest())
print('ALL_BUNDLE_CHECKS_PASSED')
PY
mv -T -n "$work/bundle" "$out/bundle-$L"
rm -rf -- "$work"
du -sb "$out/bundle-$L"; df -h "$p" | tail -1
echo "Private bundle: contains Apple files. Do not publish it."
