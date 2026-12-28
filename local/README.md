# 本机研究记录（OPD2413）

本机研究过程中留下的材料和结论。这个目录只提交在 fork 的 `local-research` 分支上，不进 `main`，也不进发给上游的 PR。

- **设备**：OnePlus Pad 2 Pro（OPD2413），16 GB / 512 GB，国行
- **ColorOS**：`OPD2413_16.0.10.600`（C.35）
- **当前系统**：2026-12-28 起是 macOS：onepluspad-2pro-macos v1.0.0（`4c19514`，macOS 27.3.1），用平板端安装器全新安装，过程见 `reinstall-1.0.0/`。实际选的布局没有记录
- **Ubuntu 时期**（历史）：2026-12-16 到 12-28 只用 onepluspad-2pro-mainline v1.0.2（Ubuntu Desktop 26.04），见 `ubuntu-1.0.2/`。那份系统和数据已清空
- **更早的 macOS 版本**（历史）：onepluspad-2pro-macos v0.10.1（`5c7882b`），2026-12-14 从 v0.9.1 用 `update` 升级；再之前，2026-12-13 从 v0.8.1（`38402cfe6c13`）只重装 macOS 升到 v0.9.1（`aa23e88`）。布局 android-macos（Android userdata 16 GiB）
- **平板 macOS 的局域网地址**：`10.0.22.120`，SSH 用户 `erhai`，用密钥登录（密钥位置不记录）。重装 macOS 会清空 Wi‑Fi、SSH 公钥等设置，地址也可能变，恢复方法见 `tablet-setup/`。升到 0.10.1 用的是 `update`，不影响这些设置。2026-12-16 换成 Ubuntu、2026-12-28 又全新安装 macOS，所以这个地址和 SSH 用户都要重新确认，SSH 等设置还没恢复
- **安装主机**：macOS 项目用 Apple M4 Mac mini（v0.14.0 起电脑只用来 `fastboot boot installer.img`），刷机时平板要接背面的雷雳口，接前面板 USB‑C 口时 fastboot 不应答。mainline（Ubuntu）的安装器要 x86_64 Linux，用的是 `BUILD_HOST`，平板接它背面的口，前面的口经过一个集线器
- **构建主机**：x86_64 Linux + Docker + KVM，文件里写作 `BUILD_HOST`。现在是 Ubuntu 26.04.1，也装了 adb 和 ARM64 binfmt。2026-12-28 已清掉 macOS 的构建目录、Apple 镜像、SDK/KDK 和 Docker 镜像

## 时间线与目录

| 目录 | 内容 | 结论 |
|---|---|---|
| `ram-check/` | 第一轮「仅 macOS」布局的构建，以及用 RAM 安装器做的实机只读检查（inspect 报告） | 安装包构建完成，但原版分区检查在第 6 项拒绝，原因和 #209 相同 |
| `layout-review/` | v0.8.1 安装器为什么拒绝这台设备：GPT 证据脚本、离线复核、测试，以及 #209 的草稿（`issue-body.md`，旧版是 `issue-body.prev.md`） | `fastboot --set-active=a` 会让分区 6–9 的类型 GUID 成对对调，安装器因此拒绝。已提交 [#209](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/209) |
| `slot-backup-review/` | 改动前对 A/B 槽启动文件和 GPT 的只读备份报告，以及兼容预演。只有文本，镜像和 GPT 二进制留在本机 | 备份前后哈希一致；B 槽三个启动文件和 C.35 一致，A 槽的不一致。这份备份不含 userdata 和 super，不是完整的恢复链路 |
| `slot-a-local-ota/` | 怎么把 A 槽切成可用：在 B 槽的 Android 里用同版本 C.35 全量包「本地安装」，附截图和 inspect 日志 | 本地安装后 A 槽正常，原版安装器的 inspect 能通过 |
| `install/` | 全新安装（android-macos）的完整日志、`install-state.json`、试启动用的启动菜单配置 `unixnu-trial.toml`、安装器备份清单 `installer-backup.json`（带安装前的分区表 `installer-backup-table.txt`），以及在构建主机上打包 bundle 的脚本 | 试启动之后 `ioreg` 报错，安装中断；用 `resume --port /dev/cu.usbmodemSERIAL1` 续装成功，`boot_a` 校验通过 |
| `macos-diagnostics/` | 装好后第一次开机的 macOS 报错检查 | 没有 panic；主要问题是视频编码刷日志、coreaudiod workgroup 报错、xprotectd/mobileactivationd 反复退出 |
| `video-encode/` | UU 远程和屏幕共享的对照实验、#210/#211 的草稿、SM8750 HEVC 4:4:4 硬件能力调查；`tools/` 里是 VideoToolbox 能力探测程序和测量脚本，`data/` 里是屏幕共享 15 分钟的监控记录 | 已提交 [#210](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/210)、[#211](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/211)。这块 VPU 不能硬件编码 HEVC 4:4:4 |
| `upgrade-0.9.1/` | 2026-12-13 从 0.8.1 升到 0.9.1：构建主机上的两阶段构建脚本和日志、只重装 macOS 的预览和执行日志、安装包清单 | 升级成功并已进桌面；Android 和分区表不变，本机身份保留。构建主机要按「UID 57631 编译、root 打系统卷」分两阶段跑，空间只够勉强绕过预检 |
| `tablet-setup/` | 重装 macOS 后恢复平板设置的脚本：SSH 密钥（文件只在本机 `~/.ssh/tablet-erhai/`，不提交）、免密 sudo、关闭屏幕共享高性能模式、接电源不休眠 | 2026-12-13 已在 0.9.1 上恢复这几项 |
| `upgrade-0.10.1/` | 2026-12-14 用 `update` 从 0.9.1 升到 0.10.1：预览和执行日志、安装包清单、安装包和预览的核对脚本，以及 fastboot 在前面板 USB 口卡住的排查 | 升级成功并已进桌面，用时 68 秒。只换了 ESP 上的 `BOOT.BIN` 和 `VERSION`，`boot_a`、系统盘和数据都没写，没有回滚。fastboot 要接 Mac mini 背面的雷雳口 |
| `ubuntu-1.0.2/` | 2026-12-16 放弃 macOS，换成 mainline v1.0.2 的 Ubuntu（只用 Linux 布局）：回原厂、KernelSU、分区、`install.py` 三个阶段的日志和记录，以及两个核对脚本 | 已进 Ubuntu。分区为 Android 16 GiB、Linux 根 60 GiB、home 384 GiB。`fastboot erase frp` 被 bootloader 拒绝，经同意跳过。原厂分区表在 Mac 和构建主机上各有一份，两份相同 |
| `reinstall-1.0.0/` | 2026-12-28 从 Ubuntu 装回 macOS，项目 v1.0.0：先刷回原厂 `init_boot_a`，再 `fastboot boot installer.img`，其余在平板上完成；附当天两台机器的清理清单和还留着的备份 | 已进 macOS 桌面。没有取回安装器日志，各项功能还没逐一检查 |

## 脱敏

从原始位置拷过来时做了以下替换：

| 原内容 | 替换为 |
|---|---|
| 设备序列号 | `SERIAL` |
| 磁盘 GUID、分区唯一 GUID、vbmeta 的 PARTUUID | `<redacted>` |
| 本机工作目录 | `$WORK` |
| 构建主机地址 | `BUILD_HOST` |

分区类型 GUID 保留了，#209 的分析要用到它们。

有三点要注意：
- 脚本里的路径也被替换成了 `$WORK`，所以 `layout-review/` 里的脚本不能直接运行。
- `installer-backup.json` 里的 `table_sha256` 和 `gpt_sha256` 是对原始文件算的，和脱敏后的文本对不上。
- 分区镜像、GPT 二进制备份和安装 bundle 都没有放进来，它们还在本机原来的位置。

## 待办

- 平板 Android 的 `frp` 没擦（bootloader 不允许），Android 里可能设不了锁屏和指纹，需要时再处理，见 `ubuntu-1.0.2/`。
- ~~构建主机上 Ubuntu 的两份安装镜像和 rootfs 分片可以删~~：2026-12-16 经设备主人同意已删除，构建主机空闲从 39 GiB 增加到 60 GiB。拼好的整份 rootfs、Android 三件套备份和原厂分区表备份都保留。（2026-12-28 的清理又删掉了整份 rootfs，两份备份仍在，见 `reinstall-1.0.0/`）
- v1.0.0 装好后还没做的：
  - 检查各项功能，重点是合盖再打开后锁屏能不能解锁（上游 #997）。
  - 恢复 SSH、免密 sudo、屏幕共享和睡眠设置。`tablet-setup/` 要用的 `~/.ssh/tablet-erhai/` 在 Mac 上已经找不到，要先重新准备密钥文件；账户名变了，命令里的 `erhai` 也要换。
  - 下次在平板上更新前，先看上游 #994（从 0.17.0 更新到 1.0.0 停在「检查设备」）修好没有。
- 下面几条是 0.9.1、0.10.1 时期留下的，平板已装回 macOS，可以在 v1.0.0 上复测。
- 升级到 0.9.1 后，平板上 erhai 账号回到默认密码，确认已用 `passwd` 改掉。SSH、免密 sudo、屏幕共享和睡眠设置已恢复（见 `tablet-setup/`）。0.10.1 的 `update` 不会改变这些设置。（2026-12-28 已全新安装，不再适用）
- #210 的修法：给 `ProfileLevel` 补上可选值列表，并让 HEVC 编码器支持按 `ProfileLevel` 选择。硬件做不了 4:4:4，所以只能改能力声明或降级，详见 `video-encode/hevc-conclusions.md`。代码从 `main` 切新分支改。
- #211 已在上游 0.9.1 修复（#209 也已关闭）。可以用 `video-encode/tools/measure.sh` 在 UU 推流时复测一下。
- UU 远程的低延迟码率控制为什么建不起会话（报 -12902），还没查清。

## 接手说明

- **构建**：上游从 0.13.0 起提供预构建包，正常安装不用自己构建。下面是旧版的做法，构建主机上的输入已在 2026-12-28 清掉，要重新准备。只能在 x86_64 Linux 上跑，需要 Docker 和 KVM。Apple Silicon 的 Mac 上没有 Docker 和 `/dev/kvm`，构建不了。0.8.1 打包的步骤见 `install/build-android-macos-bundle.sh`；0.9.1 在构建主机上为什么要分两阶段、怎么腾空间，见 `upgrade-0.9.1/README.md`。
- **安装和升级**：v0.14.0 起在平板上完成，做法见 `reinstall-1.0.0/README.md`；之后更新在启动菜单的「安装与更新」里做。以下是旧版在 Mac 上用 `tools/install` 的做法。系统盘不变的新版本用 `tools/install update`；系统盘变了就只重装 macOS（`--keep-android-linux`，这个布局还要加 `--android-backup`），做法见 `upgrade-0.9.1/README.md`。`update` 的做法和核对脚本见 `upgrade-0.10.1/`，先跑 `tools/verify_bundle.py` 核对安装包，再用 `tools/check_preview.py` 核对预览。在 Mac mini 上刷机，平板要接背面雷雳口。这台平板装了 Android，不要在 ColorOS 里做 OTA（见上游 #170）。如果安装中途因为 `ioreg` 报错停下，用 `resume` 加 `--port` 指定串口续装，详见 `slot-a-local-ota/README.md` 的「后续」一节。
- **Ubuntu**：安装和重装都在 `BUILD_HOST` 上用 mainline 的 `tools/install.py` 完成，分 `backup`、`prepare`、`install --erase-linux` 三步，前提是 Android 里有 KernelSU、Shell 有 root、装了 `erhai_switch` 模块。`prepare` 之后先用 `ubuntu-1.0.2/tools/check_prepared.py` 核对，再 `install`。Ubuntu 起不来时用 `--phase restore-android` 写回 Android 三件套。做法和备份位置见 `ubuntu-1.0.2/README.md`。平板现在没有 Ubuntu，v1.0.2 的附件也已删除，要用时重新下载。
- **连平板**：macOS 时期是 `ssh erhai@10.0.22.120`（用密钥登录），查系统日志要用 `/usr/bin/log`。2026-12-28 全新安装后还没有恢复，地址和账户名要重新确认。
- **测量脚本**：`video-encode/tools/` 里的 `.sh` 都在平板上运行，比如：

  ```sh
  ssh erhai@10.0.22.120 'bash -s' < video-encode/tools/measure.sh
  ```

  - `measure.sh`：最近 30 秒的故障快照数、内核日志行数、CPU 占用。
  - `watch.sh`：每 15 秒记录一次，持续 15 分钟。
  - `log-encoder-*.sh`：查编码会话的建立、属性设置和错误。里面写死了当天的时间窗口，换时间要先改。
- **改代码**：在 fork 的 `main` 上切新分支，不要从这个分支切。按 `AGENTS.md` 的流程写计划文件，并跑 `tools/pr-check`。另外，未经设备主人明确同意，不要对平板执行命令。
