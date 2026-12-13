#!/bin/bash
# Phase 2 of build2.sh again, as root: phase 1 (UID 57631) finished every linker step and the
# first phase 2 built the system disk, then a GitHub fetch timed out in the boot step.
set -euo pipefail
umask 077
Q=/root/onepluspad-2pro-v0.9.1
P=/root/onepluspad-2pro-v0.8.1-HbNOW3IP
I=$P/inputs; O=$Q/output; M=$I/erhai-memory.json
SIZE="--disk-sectors 124196864 --android-gib 16"
DESKTOP="tools/build desktop --inputs $I --output $O --esp --persistent-data --reset-after 0 --layout android-macos --memory-map $M $SIZE"
test "$(id -u)" = 0
test -z "$(find "$Q/src" "$O" "$I" -xdev \( -uid 57631 -o -gid 57631 \) -print -quit)"
cd "$Q/src"
test "$(git rev-parse HEAD)" = aa23e8882080121b10217f15e56ccbdbbdb60450
step() { echo "==> $(date '+%F %T') $1"; df -h / | tail -1; shift; "$@"; }
step "phase 2: desktop as root" python3 $DESKTOP
step "Stage 0" python3 tools/build stage0 --inputs $I --output $O
rm -rf $O/bundle-work; mkdir -p $O/bundle-work/esp/EFI/UniXNU
cp $O/UniXNU.efi $O/bundle-work/esp/EFI/UniXNU/UniXNU.efi
avail=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
echo "free before packing: ${avail} GiB"
test "$avail" -ge 26
step "Install bundle" python3 tools/installer-pack --inputs $I --installer-image $O/ram-installer/installer.img \
  --disk $O/desktop/volumes/disk.img --payload $O/BOOT.BIN --stage0 $O/stage0.bin \
  --uefi-esp $O/boot-esp-persistent.img --layout android-macos $SIZE --memory-map $M \
  --version "$(cat VERSION)" --esp-files $O/bundle-work/esp --output $O/bundle-work/bundle
rm -rf $O/bundle-android-macos
mv $O/bundle-work/bundle $O/bundle-android-macos
rm -rf $O/bundle-work
echo "==> $(date '+%F %T') done: $O/bundle-android-macos"
df -h / | tail -1
