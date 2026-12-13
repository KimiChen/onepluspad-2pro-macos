#!/bin/bash
# Phase 1: the steps that need the Apple linker (Darling, user builder = UID 57631) run as UID 57631
# in a private mount namespace; ownership goes back to root afterwards. Phase 2: as root, finish the
# desktop (the system disk needs unshare -r, which Ubuntu 24.04 refuses to unprivileged users), Stage 0
# and the bundle. Same commands as `tools/build bundle --layout android-macos --disk-sectors 124196864 --android-gib 16`.
set -euo pipefail
umask 077
Q=/root/onepluspad-2pro-v0.9.1
P=/root/onepluspad-2pro-v0.8.1-HbNOW3IP
I=$P/inputs; O=$Q/output; M=$I/erhai-memory.json
uid=57631
H=$Q/home-nonroot
SIZE="--disk-sectors 124196864 --android-gib 16"
DESKTOP="tools/build desktop --inputs $I --output $O --esp --persistent-data --reset-after 0 --layout android-macos --memory-map $M $SIZE"
export Q P I O M uid H DESKTOP
dirs=("$Q/src" "$O" "$I" "$H")
echo "==> $(date '+%F %T') phase 1: desktop as UID $uid"; df -h / | tail -1
test ! -e "$H"; mkdir -m 0700 "$H"
test -z "$(find "$Q/src" "$O" "$I" -xdev \( \! -uid 0 -o \! -gid 0 -o -perm -4000 -o -perm -2000 \) -print -quit)"
find "${dirs[@]}" -xdev -exec chown -h --from=0:0 "$uid:$uid" -- {} +
set +e
unshare --mount --propagation private /bin/bash -c 'set -eu
umask 077
exec 8<"$Q" 9<"$P"
mount -t tmpfs -o size=1m,mode=0711,nosuid,nodev tmpfs /root
mkdir -m 0711 "$Q" "$P"
for sub in src output home-nonroot; do mkdir -m 0700 "$Q/$sub"; mount --no-canonicalize --bind "/proc/self/fd/8/$sub" "$Q/$sub"; done
mkdir -m 0700 "$P/inputs"; mount --no-canonicalize --bind /proc/self/fd/9/inputs "$P/inputs"
exec 8<&- 9<&-
cd "$Q/src"
test ! -e /root/.ssh
exec setpriv --reuid "$uid" --regid "$uid" --groups "$(stat -c %g /var/run/docker.sock),$(stat -c %g /dev/kvm)" --no-new-privs \
  /usr/bin/env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME="$H" USER=builder LOGNAME=builder \
  LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GIT_TERMINAL_PROMPT=0 DOCKER_HOST=unix:///var/run/docker.sock \
  DESKTOP="$DESKTOP" /bin/bash -c '\''set -eu
test "$(id -u)" -ne 0
test "$(git rev-parse HEAD)" = aa23e8882080121b10217f15e56ccbdbbdb60450
test -z "$(git status --porcelain)"
exec python3 $DESKTOP'\'''
rc1=$?
set -e
echo "==> $(date '+%F %T') phase 1 exit $rc1; restoring ownership"
find "${dirs[@]}" -xdev -uid "$uid" -exec chown -h --from="$uid" 0:0 -- {} +
if test -n "$(find "${dirs[@]}" -xdev \( -uid "$uid" -o -gid "$uid" \) -print -quit)"; then
  echo "Ownership restoration requires attention"; exit 107
fi
echo "ownership restored to root"
rm -rf "$H"
cd "$Q/src"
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
