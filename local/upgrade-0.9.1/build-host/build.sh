#!/bin/bash
# Steps of `tools/build bundle --layout android-macos --disk-sectors 124196864 --android-gib 16`,
# run one by one because its preflight asks for 75 GiB and this host has about 66 GiB free.
set -euo pipefail
Q=/root/onepluspad-2pro-v0.9.1
I=/root/onepluspad-2pro-v0.8.1-HbNOW3IP/inputs
O=$Q/output
M=$I/erhai-memory.json
SIZE=(--disk-sectors 124196864 --android-gib 16)
cd $Q/src
step() { echo "==> $(date '+%F %T') $1"; df -h / | tail -1; shift; "$@"; }
rm -rf $O/bundle-work $O/ram-installer
mkdir -p $O/bundle-work
step "XNU kernel" python3 tools/build kernel --inputs $I --output $O
step "RAM installer" python3 tools/installer-build --inputs $I --output $O/ram-installer
step "Desktop and system disk" python3 tools/build desktop --inputs $I --output $O --esp --persistent-data \
  --reset-after 0 --layout android-macos --memory-map $M "${SIZE[@]}"
step "Stage 0" python3 tools/build stage0 --inputs $I --output $O
mkdir -p $O/bundle-work/esp/EFI/UniXNU
cp $O/UniXNU.efi $O/bundle-work/esp/EFI/UniXNU/UniXNU.efi
avail=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
echo "free before packing: ${avail} GiB"
test "$avail" -ge 26
step "Install bundle" python3 tools/installer-pack --inputs $I --installer-image $O/ram-installer/installer.img \
  --disk $O/desktop/volumes/disk.img --payload $O/BOOT.BIN --stage0 $O/stage0.bin \
  --uefi-esp $O/boot-esp-persistent.img --layout android-macos "${SIZE[@]}" --memory-map $M \
  --version "$(cat VERSION)" --esp-files $O/bundle-work/esp --output $O/bundle-work/bundle
rm -rf $O/bundle-android-macos
mv $O/bundle-work/bundle $O/bundle-android-macos
rm -rf $O/bundle-work
echo "==> $(date '+%F %T') done: $O/bundle-android-macos"
df -h / | tail -1
