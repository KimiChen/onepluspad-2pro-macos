# 从 macOS 换成只用 Ubuntu（2026-12-16）

这次放弃了 macOS，把平板换成 [onepluspad-2pro-mainline](https://github.com/yzddmr6/onepluspad-2pro-mainline) v1.0.2 的 Ubuntu Desktop 26.04（GNOME），走「只用 Linux」布局：Android 只留 16 GiB 救急。首次开机已由设备主人确认进入 Ubuntu。

- **上游项目**：`yzddmr6/onepluspad-2pro-mainline`，标签 `v1.0.2`，提交 `c0285888fde6e0a6e980d8f86f8dc9eef89f9d1a`，克隆在 `BUILD_HOST:/root/onepluspad-2pro-mainline-v1.0.2`。
- **最终分区**：`userdata` 16 GiB、`linux_rootfs` 60 GiB、`linux_data`（Ubuntu 的 `/home`）384 GiB，第 1–14 个原厂分区不变。
- **用到的电脑**：回原厂这一步在 Mac mini 上，用 macOS 项目 v0.10.1 的 `tools/install restore-android`；其余都在 `BUILD_HOST`（Ubuntu 26.04.1 LTS、rootful Docker 29.10.2），平板直接插在它上面。
- **时间**：下文都是北京时间（UTC+8）。`commands.jsonl` 里记的是 UTC，比北京时间少 8 小时。

## 为什么要先回原厂

mainline 的安装流程只认原厂分区表：`prepare-dualboot.py` 要求 `userdata` 是最后一个分区，并且起点和原厂一致。平板当时是 macOS 项目的 android-macos 布局，`userdata` 后面还有 `macos_esp`、`macos_nvram`、`macos` 三个分区，不满足。所以第一步用 macOS 项目的 `restore-android`，配合装 macOS 之前存的 `$WORK/opd2413-install/work-fresh-20261212/backup`，恢复原厂分区表和原厂 C.35。

## 时间线

| 时间 | 步骤 | 在哪 | 结果 |
|---|---|---|---|
| 04:22–04:35 | 下载 v1.0.2 的 8 个附件，`SHA256SUMS` 校验 7 项，拼接 rootfs | BUILD_HOST | 全部 OK |
| 04:25:38–04:26:03 | `restore-android` 预览 | Mac | 退出码 0，检查全部通过 |
| 04:26:44–04:27:43 | `restore-android --erase-android` | Mac | 退出码 0，平板回到原厂 ColorOS |
| 约 05:00 | 装 KernelSU，刷入修补后的 `init_boot_a` | BUILD_HOST | Shell 拿到 root，`check-device` 通过 |
| 05:03:00–05:06:56 | RAM 启动 setup 镜像，预览并写入新分区表 | BUILD_HOST | 退出码 0 |
| 05:07 前后 | `fastboot erase` `userdata`、`metadata`、`frp` | BUILD_HOST | 前两个 OKAY，**`frp` 被拒绝** |
| 之后 | Android 重新初始化，重装 KernelSU 管理器，装切换模块 | 平板 | 模块 `erhai_switch` v0.4.2 启用 |
| 05:18:50–05:19:01 | `install.py --phase backup` | BUILD_HOST | 退出码 0 |
| 05:19:07–05:23:28 | `install.py --phase prepare` | BUILD_HOST | 退出码 0 |
| 05:23:56–05:32:17 | `install.py --phase install --erase-linux` | BUILD_HOST | 退出码 0，重启进 Ubuntu |

## 构建主机的准备

- **装软件**：`adb`（1.0.41）和 `qemu-user-binfmt`，后者注册 ARM64 binfmt（`qemu-aarch64`，flags `POF`）。Ubuntu 26.04 上 `qemu-user-static` 已经没有安装候选，`apt-get install` 会直接失败，要改装 `qemu-user-binfmt`。
- **腾空间**（都经设备主人同意）：
  - 删掉 `/root/onepluspad-2pro-v0.10.1/output`（54 GiB）。0.10.1 安装包在 Mac 上有核对过的副本。空闲从 12 GiB 变成 44 GiB。
  - 下载附件后剩 35 GiB。估算 `prepare` 峰值要 40 GiB 左右（见下文），于是又删掉 `/root/onepluspad-2pro-v0.8.1-HbNOW3IP/inputs/products/disk`（22 GiB），这是构建 macOS 系统盘留下的缓存，之前和 0.10.1 的 output 是硬链接，所以删 output 时没有释放。Apple 镜像、SDK、KDK 都没动。删完空闲 56 GiB。
- **附件**：放在 `/root/onepluspad-2pro-mainline-v1.0.2-release/`。

  | 文件 | 大小（字节） |
  |---|---|
  | `ubuntu-pad2pro-v1.0.2-rootfs.squashfs.part0` / `part1` / `part2` | 1992294400 / 1992294400 / 470405120 |
  | `ubuntu-pad2pro-v1.0.2-setup-boot.img` | 100618240 |
  | `erhai-switch-v1.0.2.zip` | 11861 |
  | 两份 `*.manifest.json`、`SHA256SUMS` | 小文件 |

  三段拼成 `ubuntu-pad2pro-v1.0.2-rootfs.squashfs`，4454993920 字节，SHA-256 `161317c82f76e303eb10fe606e1aac55b8ec8d7670a9488c0bc93d35a58300d7`，和 `SHA256SUMS`、rootfs 清单都一致；清单里的 `release_integration_commit` 也是 `c0285888`。按刷机指南用硬链接放到仓库的 `out/desktop-root/rootfs.squashfs`，`out/` 被 git 忽略。

## 阶段 1：回原厂（`restore-android`）

日志在 `restore-android/`。用的是 macOS 项目 v0.10.1 源码和 0.10.1 安装包里的 `installer.img`，平板接 Mac mini 背面雷雳口。

- **预览**：安装器先核对了序列号、磁盘、备份里分区表的哈希、前 14 个原厂分区和现在完全一致、三件套备份完好，然后才打印计划。当前分区表 18 个分区，恢复后 15 个，`userdata` 回到 493892702208 字节（460 GiB）。
- **执行**：把 `installer.img` 写进 `boot_a` 并临时启动 → 上传 `gpt.bin`，`sgdisk --load-backup` 恢复分区表并校验 → 擦除 `userdata`、`metadata` → 依次刷回原厂 `init_boot_a`、`vendor_boot_a`、`boot_a` → 重启。最后一行是 `Original Android boot and saved GPT restored.`
- 这一步计划里本来就不擦 `frp`。

## 阶段 2：KernelSU

mainline 的安装器要在 Android 里用 `su` 读写分区，所以要先装 KernelSU（LKM 方式）。

- **固件**：`ro.build.fingerprint` 是 `OnePlus/OPD2413/OP615EL1:16/AP3A.240617.008/V.55b3cb5-2fe3128-2fe3127:user/release-keys`（`OPD2413_16.0.10.600(CN01)`），和 v1.0.2 `packaging/installation.json` 里认可的第二个指纹完全一致。内核 `6.6.118-android15-8`，KMI 是 `android15-6.6`。
- **管理器**：GitHub 上 `tiann/KernelSU` 的 v3.3.2 `KernelSU_v3.3.2_32767-release.apk`，SHA-256 `6ec8cf9b…`，和 Releases 页公布的一致，用 `adb install` 装上。
- **修补**：把原厂 C.35 的 `init_boot_a.img` 推到平板，设备主人在 KernelSU 里「选择一个文件」修补。修补后的 ramdisk 比原厂多了 `kernelsu.ko`、`init.real`、`ksu_config` 三项。两份镜像的哈希见 `kernelsu/SHA256SUMS`：原厂 `1b105412…`，修补后 `f9ce8188…`。
- **刷入**：`adb reboot bootloader` → `fastboot flash init_boot_a kernelsu_patched_….img` → `fastboot reboot`。设备主人给 Shell 授 root 后，`su -c id` 返回 `uid=0(root) … context=u:r:ksu:s0`，`install.py --phase check-device` 输出 `OPD2413, tested Android firmware and active slot A: OK`。
- 修补过的 `init_boot_a` 在后面擦 `userdata` 时不受影响，一直留着；但管理器 App 和授权会随 `userdata` 一起清掉，阶段 4 要重装一次。

## 阶段 3：给 Ubuntu 分区

日志在 `repartition/`。

1. 用 `su` 读出当时的三件套备份到 `BUILD_HOST:…/out/device-backup-SERIAL/`，和平板上读回的哈希一致。
2. 在构建主机上生成一次性的 SSH 密钥，用 `tools/authorize-setup-ssh.py` 写进 setup 镜像的副本。密钥只留在构建主机上，没有读过私钥内容，也没有放进这里。
3. 在构建主机上开 HTTP 服务（端口 8088），提供 rootfs 和 `prepare-dualboot.py`，用完即关。`repartition/http.log` 显示 05:03:10 平板通过 USB 网络（`192.168.77.2`）拉取了 rootfs。
4. `fastboot boot` 临时启动 setup 镜像。它只在内存里运行，会话限时 30 分钟（`erhai.session=1800`）。构建主机新出现的 USB 网卡临时配上 `192.168.77.10/24`，SSH 约 180 秒后可用。
5. **预览**：`prepare-dualboot.py --android-gib 16`，退出码 0。脚本两边的 SHA-256 都是 `423afbab…`。输出 `New layout: Android 16 GiB, Linux root 60 GiB, Linux home uses the remainder.`，并把分区表备份存到平板的 `/run`。备份拷回构建主机后哈希一致。
6. **条件**（设备主人授权「满足就执行」）：预览退出码 0；方案是 Android 16 GiB、Linux 根 60 GiB、home 用剩余空间；前 14 个原厂分区不变，只改 `userdata` 并在后面新增两个分区；分区表备份已拷回且哈希一致。四条都满足。
7. **写入**：加 `--erase-android`，05:06:56 退出码 0，`sgdisk` 输出 `No problems found`（另有几条这台设备 GPT 本来就有的标准警告）。`userdata` 的起点、类型、GUID 和名字都不变，只是缩小。

   | # | 名称 | 起始扇区 | 结束扇区 | 大小 |
   |---|---|---|---|---|
   | 1–14 | `ssd` … `super` | 不变 | 不变 | 不变 |
   | 15 | `userdata` | 3617586 | 7811889 | 16.0 GiB |
   | 16 | `linux_rootfs` | 7813120 | 23541759 | 60.0 GiB |
   | 17 | `linux_data` | 23541760 | 124196858 | 384.0 GiB |

8. **擦除**：重启进 fastboot 后，`erase userdata` OKAY，`erase metadata` OKAY，`erase frp` 被拒绝：

   ```
   Erasing 'frp'                                      FAILED (remote: 'Erase is not allowed for Critical Partitions
   ')
   fastboot: error: Command failed
   ```

   这台平板的 bootloader 已解锁，但没有做过 `fastboot flashing unlock_critical`，所以不让擦关键分区。按约定先停下来，设备主人决定跳过 `frp` 直接重启。没有用 `unlock_critical`，也没有用 root 直接往 `frp` 写零。按 mainline 文档，后果是：如果以前在 Android 里设过锁屏，之后可能设不了锁屏、指纹和人脸。只拿 Android 救急的话影响不大。

**原厂分区表的两份备份完全相同**：这一步存下的 `BUILD_HOST:…/out/device-backup-SERIAL/gpt.bin` 和 Mac 上 `work-fresh-20261212/backup/gpt.bin` 的 SHA-256 都是 `fc2a798c05487bbcd8cf40cb9e00f2c1b24df114e64bf152cbc2f852c6a1a875`，也就是说阶段 1 恢复出来的确实是原来的原厂分区表。

## 阶段 4：Android 再准备

`userdata` 擦了，Android 重新初始化。设备主人做完初始设置、打开 USB 调试，我用 `adb install` 重装了同一份 KernelSU 管理器，设备主人重新给 Shell 授 root。在 Android 里看 `userdata` 正好是 17179869184 字节，`linux_rootfs`、`linux_data` 都在。

然后把 `erhai-switch-v1.0.2.zip`（SHA-256 `23bcf30b…`，和 `SHA256SUMS` 一致）推到「下载」目录，设备主人在 KernelSU 里装上并重启。ZIP 里只有安装脚本、切换脚本 `erhai-switch`、`switch-common.sh` 和一个 WebUI 页面，不含启动镜像；模块 id `erhai_switch`，版本 v0.4.2。

## 阶段 5：装 Ubuntu（`install.py`）

日志和记录在 `install/`。`tools/summarize_commands.py` 可以把 `commands.jsonl` 整理成「时间、退出码、用时、命令」一行一条，全部 36 条命令退出码都是 0。

- **`backup`**：用 `su` 读出 Android 三件套（`boot` `ccbe7c52…`、`init_boot` `f9ce8188…`（KernelSU 修补版）、`vendor_boot` `9ee7f463…`），以及本机的传感器数据（`persist/sensors`）和 SoC 信息。这些都只留在构建主机的 `out/install-device/`，没有放进这里。
- **`prepare`**：
  - 下载 10 个按 SHA-256 锁定的 deb 包（AOSP `ext2simg` 的依赖和 squashfs-tools），在本机编译 `ext2simg`。
  - 在按摘要锁定的 `ubuntu@sha256:33ceb719…` 容器里（`--network none`）解开 rootfs，生成 ext4 镜像，`e2fsck -fn` 都通过：`ERHAI_ROOT` 用了 184646 个 inode、2530506/15728640 个块；`ERHAI_HOME` 是空的。
  - 转成 sparse：`linux_rootfs.img` 10364955016 字节（9.65 GiB），`linux_data.img` 7616107636 字节（7.09 GiB），展开后正好等于两个分区的大小。我用 `tools/check_prepared.py` 核对过，输出 `CONDITIONS OK`。
  - **空间**：事先估算峰值约 40 GiB。rootfs 解开约 10.9 GiB；`linux_data` 因为 `lazy_itable_init=0` 要实际写出约 6 GiB 的 inode 表和 1 GiB 日志；两份 raw 要等两份 sparse 都生成后才删。峰值没有实测；跑完时空闲从 56 GiB 降到 39 GiB。
- **`install --erase-linux`**：
  - 先核对序列号、槽位、固件、分区和 Android 三件套都和 `backup` 时一致，然后 `adb reboot bootloader`，核对 `product: sun`、`current-slot: a`、`unlocked: yes`、`is-userspace: no`，以及两个分区在 fastboot 里的大小（`0xF00000000`、`0x5FFDFFB000`）和 Android 里看到的一致。
  - 依次擦除并刷入：`linux_rootfs` 用时 250 秒（39 段），`linux_data` 184 秒（32 段）。fastboot 对两个 sparse 镜像都打印了 `skip copying … avb footer` 的警告，写入都返回 OKAY，安装器之后也没报错。
  - 重启进 Android，由切换模块执行 `erhai-switch to-ubuntu --no-reboot`：先保存当前的 Android 三件套，再写入 Ubuntu 三件套并逐个读回核对，`boot_a` `784d6456…`、`init_boot_a` `2bd3cd75…`、`vendor_boot_a` `76898966…`，和 `prepared.json` 里的一致。
  - `installed.json` 的状态是 `WRITTEN_AND_BOOT_TRIPLET_VERIFIED; first boot acceptance pending`。随后重启，设备主人确认进入了 Ubuntu。
- 安装器只写了 `linux_rootfs`、`linux_data` 和 A 槽三件套，分区表、Android 的 `userdata`、B 槽和固件都没写。

## USB 口

构建主机机箱前面的 USB 口经过一个 Terminus 4 口集线器（`1a40:0101`）。平板一开始接在那里（`usb:3-9.2`，480M），adb 能用。为了避免像 Mac mini 前面板那样 fastboot 卡住，刷写前请设备主人换到背面口，之后一直在 `usb:3-8`（直接接在 Bus 3 根集线器上）。前面板口上没有实际试过 fastboot，所以这里只是预防，不是验证过的结论。

## 回退和备份

| 备份 | 位置 | 用途 |
|---|---|---|
| 原厂分区表 + 原厂 C.35 三件套 | `$WORK/opd2413-install/work-fresh-20261212/backup`（Mac）；分区表另有一份 `BUILD_HOST:…/out/device-backup-SERIAL/gpt.bin`，两份相同 | 回到原厂 |
| 原厂和 KernelSU 修补后的 `init_boot_a` | `$WORK/opd2413-install/kernelsu-v3.3.2/`（Mac） | 去掉或重做 KernelSU |
| 装 Ubuntu 前的 Android 三件套（含 KernelSU）和传感器数据 | `BUILD_HOST:/root/onepluspad-2pro-mainline-v1.0.2/out/install-device/` | Ubuntu 起不来时，用 `install.py --phase restore-android` 写回 |

日常切换不用这些：Ubuntu 里用「Switch to Android」，Android 里用 KernelSU 里切换模块的 WebUI 选「Reboot to Ubuntu」。不要在 ColorOS 里接收 OTA，也不要重新锁 bootloader。

## 遗留

- `frp` 没擦，Android 里可能设不了锁屏和指纹。
- 构建主机 `out/install-device/images/` 里的两份安装镜像（约 17 GiB）和 rootfs 三段分片（约 4.1 GiB）已在 2026-12-16 经设备主人同意删除，空闲从 39 GiB 增加到 60 GiB。以后重装时 `prepare` 会用拼好的整份 `out/desktop-root/rootfs.squashfs`（`161317c8…`）重新生成安装镜像；这份 rootfs 和 Release 的其余附件已在 2026-12-28 删除，重装要先重新下载。分片删掉后，`SHA256SUMS` 里那三行分片校验没法再跑。
- 2026-12-28 平板又装回 macOS，这套 Ubuntu 已清空，见 `../reinstall-1.0.0/`。
- （写于 2026-12-16）平板上已经没有 macOS：`tablet-setup/` 和 macOS 的局域网地址、SSH 都只作历史记录。Ubuntu 的账户由设备主人自己设置，这里不记录。

## 文件

| 路径 | 内容 |
|---|---|
| `restore-android/` | macOS 项目 `restore-android` 的预览和执行日志 |
| `kernelsu/SHA256SUMS` | 原厂和修补后 `init_boot_a` 的哈希（镜像本身不放进来） |
| `repartition/` | `prepare-dualboot.py` 的预览和写入输出、写入后的分区表、HTTP 服务日志 |
| `install/` | `install.py` 三个阶段的输出、`commands.jsonl`、`prepared.json`、`installed.json` 等记录 |
| `tools/check_prepared.py` | 核对 `prepare` 的结果：两份镜像都在，大小和平板分区一致 |
| `tools/summarize_commands.py` | 把 `commands.jsonl` 整理成一行一条命令 |

## 脱敏

| 原内容 | 替换为 |
|---|---|
| 设备序列号 | `SERIAL` |
| 磁盘 GUID | `<redacted>` |
| 本机工作目录 | `$WORK` |
| 构建主机地址 | `BUILD_HOST` |

`BUILD_HOST` 上的 `/root/…` 路径保留了。日志里没有分区唯一 GUID；我按这台平板两份 GPT 记录里的 GUID 清单扫过，只有磁盘 GUID 出现，已经替换。UFS 型号 `KLUFG4NHHB-F0G1` 和 SoC 型号信息不是设备专属的，保留。传感器数据、SoC 信息文件、分区镜像、SSH 密钥都没有放进来。
