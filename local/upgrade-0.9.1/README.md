# 从 0.8.1 升级到 0.9.1（2026-12-13）

平板（OPD2413，16 GB / 512 GB，`android-macos` 布局）从 0.8.1 升到上游 v0.9.1（`aa23e88`）。方式是**只重装 macOS**（`--keep-android-linux`）：Android 和分区表保持不变，macOS 的文件和设置清空。装完已进入桌面。

## 为什么不能用 `update`

0.8.2 改了系统盘（Wi‑Fi 改成 `en0` 等），所以从 0.8.0 或 0.8.1 升级，只能只重装 macOS。0.9.0 和 0.9.1 的发布说明写的都是这个要求。两个安装包的清单可以印证：

| 字段 | 0.8.1 | 0.9.1 |
|---|---|---|
| `layout`、`disk_bytes`、`store_bytes`、`memory_sha256` | 相同 | 相同 |
| `root_code_sha256`（系统的代码身份） | `c1b49392…` | `c1b49392…` |
| `root_inputs_sha256`（系统盘的构建输入） | `00591a53…` | `80b697d5…` |

构建输入变了，`update` 就会拒绝。布局参数相同，所以只重装 macOS 时分区表不变。

跳过 0.9.0 直接装 0.9.1 的原因：0.9.1 包含了 0.9.0 的全部改进，另外还修了 #211（编码日志刷屏）和 #209（安装文档补充了从 B 槽切到 A 槽的正确做法）。#210 还没修，屏幕共享的高性能模式应该仍然黑屏。

## 在构建主机上构建

0.8.1 到 0.9.1，构建输入的要求没有变化（iPhoneOS 26.5 SDK、macOS 26.1 SDK、KDK 26.5.2、内存表）。所以直接复用了构建主机上 0.8.1 的 `inputs` 目录。参数和当初安装时一致：

```sh
tools/build bundle --inputs …/inputs --output …/output --layout android-macos --disk-sectors 124196864 --android-gib 16
```

实际上 `tools/build bundle` 没法在这台主机上一次跑完，下面三个问题逐一处理。

### 1. 磁盘空间

构建主机只有一块 116 GiB 的盘，开始时只剩 9.3 GiB。`bundle` 的预检要求输出目录所在分区有 **75 GiB** 空闲。

- 删除 0.8.1 的构建输出（52 GiB）。删之前确认过 Mac 上那份 0.8.1 安装包的 10 个文件都和清单哈希一致。
- 删除 `inputs/products/disk/<hash>/disk.img`（21 GiB）。这是 0.8.1 系统盘的产物缓存，和输出目录里的 `disk.img` 是硬链接，不删就释放不了空间；0.9.1 的系统盘反正要重建。
- 解密好的 Apple 系统镜像（`141-22106/22145/22233-021.dmg`，共 17 GiB）挪进 `inputs/apple/26C5035r/`。构建时用符号链接指向它们，不会再下载或复制。

这样空出 66 GiB，仍然不到 75 GiB。所以没有直接跑 `bundle`，而是按它内部的顺序逐条执行同样的命令：`kernel`、`installer-build`、`desktop`、`stage0`、`installer-pack`。从 67 GiB 空闲开始，打包完还剩 13 GiB，实际用掉约 54 GiB。

### 2. 构建身份：root 和非 root 都会卡在某一步

| 用什么身份 | 在哪一步失败 | 原因 |
|---|---|---|
| root | `desktop` 里的工具程序链接（`utilities.py`） | Darling 链接容器 `gunyahvm-macos-appleclang:20260608` 里的用户是 builder（UID 57631）。用 root 跑时，临时 home 目录的属主是 0，报 `Cannot create /home/builder/.darling: Permission denied`。这个镜像本身也没法用 root 构建（`useradd -u 0` 会失败） |
| UID 57631 | `desktop` 里打系统卷（`build_volumes.py` 调用 `unshare -r`） | Ubuntu 24.04 默认 `kernel.apparmor_restrict_unprivileged_userns = 1`，不允许非特权用户创建用户命名空间 |

解决办法是分两个阶段跑，见 [build-host/build2.sh](build-host/build2.sh)，和 0.8.1 当时的做法一样：

1. 把 `src`、`inputs`、`output` 临时改成 UID 57631 所有，在独立的挂载命名空间里用 `setpriv --reuid 57631` 跑 `desktop`。这个命名空间里 `/root` 被 tmpfs 遮住，只绑定挂载了需要的目录。跑到打系统卷时按预期失败，然后把属主全部改回 root，并检查没有遗漏。
2. 用 root 再跑一次 `desktop`，复用第一阶段的产物，只补上系统卷；然后跑 `stage0` 和 `installer-pack`。

主机的 AppArmor 设置没有改动。

### 3. 网络

第一次跑第二阶段时，启动镜像步骤拉取 `github.com/UniXNU/UniXNU.git` 时连接超时（300 秒）。网络恢复后，只重跑第二阶段就成功了，见 [build-host/build3.sh](build-host/build3.sh)。

### 时间线

| 时间 | 事件 |
|---|---|
| 15:46–15:48 | 第一次用 root 跑（[build.sh](build-host/build.sh)）。内核有缓存，1 分钟就好；然后在工具程序链接处失败 |
| 15:49–16:08 | 第一阶段，UID 57631，19 分钟 |
| 16:08–16:27 | 第二阶段，root：系统卷 16:16 完成，之后拉取 GitHub 超时 |
| 16:28–16:33 | 只重跑第二阶段：desktop 36 秒，Stage 0 1 秒，打包 4 分钟 |

安装包的 10 个文件在构建主机和 Mac 上都按清单校验通过。用 `scp` 拷回 Mac 共 22 GiB，用了 3 分 23 秒。

## 安装

平板在 bootloader fastboot，A 槽，已解锁。`--android-backup` 指向首次安装时备份的原厂启动分区，这三个文件的哈希和 C.35 原厂镜像一致。

```sh
python3 tools/install --serial SERIAL --bundle $WORK/opd2413-install/bundle-android-macos-0.9.1 \
  --layout android-macos --android-gib 16 --keep-android-linux \
  --android-backup $WORK/opd2413-install/work-fresh-20261212/backup/android \
  --work $WORK/opd2413-install/work-keep-091            # 预览；执行时在末尾加 --execute
```

- **预览**（[preview-keep-091.log](install/preview-keep-091.log)）：显示 `GPT unchanged`，18 个分区逐行和平板现有的一致；没有任何 `erase`；本机身份和 `unixnu.toml` 先读出，重写 ESP 后写回。
- **执行**（[install-keep-091.log](install/install-keep-091.log)，17:04–17:20，约 16 分钟）：
  1. 备份分区表和 A 槽的三个启动分区；
  2. 把 RAM 安装环境写进 `boot_a`；
  3. 刷写 `macos_esp`、`macos_nvram`、`macos`（系统盘 525 秒）；
  4. 写回身份和传感器包；
  5. 用 `fastboot boot` 临时试启动新的 `boot_a`，然后写入并整分区读回，哈希一致（`994b3e44…`）。
- **为什么要重挂 `boot_a`**：两个版本的 `stage0.bin` 相同，但 `uefi-esp.img`（板级 UEFI）变了，所以 `boot_a` 要重新生成。原厂 Android 内核保留。
- **告警**：只有 3 条 fastboot 的「sparse 镜像跳过 AVB 尾部」，全新安装时也一样，无害。
- **本机身份**：安装后 ESP 上的 `IDENTITY.BIN` 和首次安装时生成的完全相同，序列号、MLB、Wi‑Fi 和蓝牙地址都不变。

## 装完以后

- 自动登录进桌面，账户 `erhai`，密码是 FAQ 里公开的默认密码。要先用 `passwd` 改掉。
- Wi‑Fi、远程登录（SSH 公钥）、屏幕共享和 UU 远程都要重新设置。装完时平板不在网络上，原因就是 Wi‑Fi 设置被清空了。
- 以后的 0.9.x 版本如果系统盘没变，可以直接用 `tools/install update`，不用再清空 macOS。到时候注意要用同样的 `--android-gib 16 --disk-sectors 124196864` 构建。

## 文件

| 文件 | 内容 |
|---|---|
| `build-host/build.sh` | 第一次用 root 直接跑的脚本 |
| `build-host/build2.sh` | 两阶段构建脚本（UID 57631，然后 root） |
| `build-host/build3.sh` | 只跑第二阶段 |
| `build-host/*.log` | 对应的日志：`dry-run.log` 是预检只报空间不足的记录，`build-root-attempt1.log`、`build2.log`、`build3.log` 依次对应上面三个脚本 |
| `install/preview-keep-091.log`、`install/install-keep-091.log` | 预览和执行的完整输出 |
| `install/install-state-keep-091.json` | 安装器的状态记录（布局、清单哈希、`boot_a` 校验值） |
| `install/installer-backup-keep-091.json` | 这次安装前的备份清单 |
| `install/bundle-0.9.1-install.json` | 0.9.1 安装包清单 |

文件里的序列号、设备专属 GUID、本机路径和构建主机地址都已替换成占位符，规则和上一级 README 相同。构建主机上的路径（`/root/…`）保持原样。日志里出现的 APFS 卷 UUID 是构建时生成的，和设备无关，所以保留了。
