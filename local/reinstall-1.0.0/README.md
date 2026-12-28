# 从 Ubuntu 装回 macOS，项目 v1.0.0（2026-12-28）

平板从只用 Ubuntu（见 `../ubuntu-1.0.2/`）换回 onepluspad-2pro-macos，用的是 0.14.0 起提供的平板端安装：电脑只运行一条 `fastboot boot installer.img`，其余在平板上触控完成。设备主人已确认进入 macOS 桌面。

- **版本**：v1.0.0，提交 `4c19514fc7847b5dd0d81e6828c0347e28923fb3`，macOS 27.3.1（26C91，按发布说明）。
- **用到的电脑**：Mac mini。平板直连，没有经过集线器（`Location ID: 0x01100000`，480 Mb/s）。
- **数据**：全新安装，Android 和 Ubuntu 的数据都清空。开始前设备主人确认 Ubuntu 已备份。
- **时间**：北京时间（UTC+8）。

## 没有记录或没有验证的

- 平板上实际选的布局、各系统大小和管理员账户名。建议的是「Android + macOS」（macOS 约 443 GiB，Android 16 GiB）。
- 安装器自己的日志。它在平板 ESP 的 `EFI/erhai-installer/install.log`，没有取回。
- 进桌面之后的各项功能，包括睡眠唤醒。
- 项目用 ColorOS C.34 开发和测试，这台是 C.35；这次能装成，但 C.35 不在它写明的测试范围里。

## 时间线

| 时间 | 步骤 | 结果 |
|---|---|---|
| 20:16:15 | 从 GitHub Release 下载 `installer.img`（100663296 字节） | SHA-256 `95e2d643d40c9b1e473f6bafc1ecf1ca014e6bf3186fdcbccdcc037614a3b5e6`，和 Release 公布的一致 |
| 20:16:21 | 在 Android 里用 `su` 读 A 槽三件套的哈希，然后 `adb reboot bootloader` | `boot_a` `ccbe7c52`、`vendor_boot_a` `9ee7f463` 是原厂；`init_boot_a` `f9ce8188` 是 KernelSU 修补过的 |
| 20:16:49 | 逐条 `getvar` | `product: sun`、`is-userspace: no`、`current-slot: a`、`unlocked: yes` |
| 20:16:52 | `fastboot flash init_boot_a`，写回原厂 C.35（`1b105412`） | OKAY |
| 20:16:56 | `fastboot boot installer.img` | 发送和启动都 OKAY |
| 20:18 前 | 平板出现安装器欢迎屏 | 设备主人确认 |
| 21:13 前 | 平板上完成安装，进入 macOS 桌面 | 设备主人确认 |

## 命令

```sh
adb -s SERIAL reboot bootloader
fastboot -s SERIAL getvar product          # 再依次查 is-userspace、current-slot、unlocked
fastboot -s SERIAL flash init_boot_a $WORK/opd2413-install/work-fresh-20261212/backup/android/init_boot_a.img
fastboot -s SERIAL boot $WORK/opd2413-install/v1.0.0/installer.img
```

## 为什么先刷回原厂 `init_boot_a`

安装文档说含 Android 的布局要求 `init_boot_a`、`vendor_boot_a` 是原厂内容，否则拒绝安装。读 v1.0.0 的源码（`tools/installer/tablet.py` 的 `prepare_backup`、`main.py` 的 `check_aux_boot`），这台平板当时的情况不一样：分区表是 `linux` 类型，`boot_a` 又没有被改过，安装器会直接把平板上现有的三件套当作原厂备份，再拿它和平板自己比，结果总是一致。也就是说，带 KernelSU 的 `init_boot_a` 不会被拒绝，而是被当成原厂内容存进 ESP，以后「恢复 Android」写回的也是它。这是读代码得出的，没有实际试过。先刷回原厂，备份里就是干净的三件套。

同一份源码里，`tools/installer/layout.py` 的 `validate` 能识别只有 `linux_rootfs`、`linux_data` 的分区表，所以不用像装 Ubuntu 时那样先恢复原厂分区表。

`main.py` 的 `original_table` 还表明：第一次备份的分区表如果不含 macOS 分区，电脑端的恢复会还原成那份分区表。这次安装前是 Ubuntu 布局，所以要回到 `userdata` 占满磁盘的原厂布局，应该用 Mac 上 `work-fresh-20261212` 的备份，不要只靠 ESP 上那份。

## 以后更新

- 启动菜单里选「安装与更新」→「检查新版本」，不需要电脑，数据保留。
- 2026-12-28 查看时，上游有两条和这台有关的未解决报告：从 0.17.0 在平板上更新到 1.0.0 停在「检查设备」（[#994](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/994)）；开盖唤醒后锁屏卡死（[#997](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/997)）。
- 不要在 Android 里装 ColorOS 更新，也不要升到 ColorOS 17。

## 同一天的清理

经设备主人确认后删除，不可恢复。

**Mac**（数据盘空闲从 136 GiB 增加到 162 GiB）：
- `$WORK/opd2413-install/` 下的 `bundle-android-macos-0.10.1`、`work-keep-091`、`work-update-0101`。
- `$WORK/erhai-v0.8.1.8VvJhLRg/` 下的 `inputs`（SDK、KDK）、`artifacts`、`ram-check-v081`、`src`。
- `$WORK/erhai-v0.9.1`、`$WORK/erhai-v0.10.1`（源码，没有本地改动）。
- 0.8.1 和 0.9.1 的安装包在清理前就已经不在，会话记录里没有找到删除它们的操作。

**`BUILD_HOST`**（空闲从 60 GiB 增加到 93 GiB）：
- `/root/onepluspad-2pro-v0.8.1-HbNOW3IP`（含 Apple 镜像、SDK、KDK 和构建缓存）、`-v0.9.1`、`-v0.10.1`。
- `/root/onepluspad-2pro-mainline-v1.0.2-release`、拼好的 rootfs、`/root/kernelsu-v3.3.2`。
- `out/device-backup-SERIAL/` 里重复的三件套、临时启动镜像和一次性 SSH 密钥。
- 3 个 Docker 镜像和全部构建缓存。

所以旧版的构建步骤（`../install/`、`../upgrade-0.9.1/`）现在要重新准备输入才能跑。上游从 0.13.0 起提供预构建包，正常安装不再需要自己构建。

## 还留着的备份

删除后重新核对过哈希。

| 备份 | 位置 | 用途 |
|---|---|---|
| 原厂分区表（`fc2a798c`）和原厂 C.35 三件套 | Mac：`$WORK/opd2413-install/work-fresh-20261212/backup` | 回到原厂 |
| 原厂和 KernelSU 修补后的 `init_boot_a` | Mac：`$WORK/opd2413-install/kernelsu-v3.3.2/` | 去掉或重做 KernelSU |
| 完整的 C.35 系统包（8218645547 字节，这次只核对了大小） | Mac：`$WORK/erhai-v0.8.1.8VvJhLRg/stock-C35/` | 本地安装整个原厂系统 |
| 最早的 A/B 槽备份（这次没有重新核对） | Mac：`$WORK/erhai-v0.8.1.8VvJhLRg/private-slot-backup-vhhd72lv/` | 参考 |
| 分区表和装 Ubuntu 前的 Android 三件套 | `BUILD_HOST:/root/onepluspad-2pro-mainline-v1.0.2/out/` | mainline 的 `restore-android` |

## 脱敏

序列号写作 `SERIAL`，本机工作目录写作 `$WORK`，构建主机写作 `BUILD_HOST`。这个目录只有文字，没有安装镜像、分区镜像、日志和密钥。
