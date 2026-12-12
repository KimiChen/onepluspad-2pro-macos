<!--
建议标题：Android 在 B 槽时用 fastboot --set-active=a 满足「活动槽为 A」会被安装器拒绝（受保护分区 6–9 类型对调），改用同版本全量包本地安装切到 A 槽后安装正常，建议补充文档
模板：问题报告 / Bug Report
-->

### 受影响子系统 / Affected Subsystem

启动菜单与安装器 / Boot Manager & Installer

### 系统版本与构建提交 / Release & Commit SHA

onepluspad-2pro-macos v0.8.1，提交 `38402cfe6c13f6b12df8ea68de5b5f62a873fa26`，源码未改动。问题发生在安装前，`system-firmware-version` 如需可从已装好的 macOS 补充。

### 硬件规格与外设环境 / Hardware SKU & Peripherals

国行 OPD2413，16 GB 内存，512 GB 存储；ColorOS `OPD2413_16.0.10.600(CN01)`（`OPD2413_11.C.35_1350_202609120016`）；Bootloader 已解锁。主机为 Apple Silicon Mac，USB-C 直连。

### 分区与启动形态 / Partition & Boot Layout

Android + macOS 双系统（android-macos）/ Dual boot (android-macos)

### 复现频率与回归属性 / Reproducibility & Regression

仅安装或升级阶段触发 / Occurs only during install or update

### 故障现象与实测指标 / Observed Behavior & Metrics

[安装文档](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/docs/INSTALL.md#准备)要求「当前活动槽是 A」，但没有说明 Android 正跑在 B 槽时该怎么切过去。这台平板此前接收过 ColorOS OTA，起始状态是：Android 在 B 槽，`slot-unbootable:a=yes`；A 槽的 `boot_a`、`init_boot_a`、`vendor_boot_a` 是旧版（安全补丁 2026-01-01），与 C.35 包中的镜像摘要都不同。

**1. 用 `fastboot --set-active=a` 切槽：安装器拒绝**

在 bootloader fastboot 里 `--set-active=a` 后，`current-slot=a`、`slot-unbootable:a=no`、`slot-successful:a=no`、`slot-retry-count:a=7`。原版 `tools/install inspect` 两次都在 `layout.validate()` 停止：

```text
ValueError: Protected partition 6 differs from the supported layout
```

主备 GPT 的 CRC 和分区数组都正常，前 14 项的编号、名称、起止 LBA 与 [board.toml](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/boards/erhai/board.toml) 一致，只有下面四项的类型 GUID 与预设成对相反：

| 分区 | v0.8.1 预设 | `--set-active=a` 后实测 |
|---|---|---|
| 6 `vbmeta_system_a` | `1344859D-3A6A-4C14-A316-9E696B3A5400` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` |
| 7 `vbmeta_system_b` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` | `1344859D-3A6A-4C14-A316-9E696B3A5400` |
| 8 `vbmeta_vendor_a` | `5A33B410-CD1F-4987-A6F3-1E6282A671D1` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` |
| 9 `vbmeta_vendor_b` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` | `5A33B410-CD1F-4987-A6F3-1E6282A671D1` |

即使绕过这项检查，A 槽三件套仍是旧版，与 super 里已合并的 C.35 系统不一致。按 #170 中维护者的说明，含 Android 的布局装好后菜单里的 Android 会起不来。

**2. 改用同版本全量包本地安装：安装器通过，安装成功**

1. `fastboot --set-active=b` 回到 B 槽，正常进入 Android。
2. 把同版本 C.35 全量包（`ota-id` 为 `OPD2413_11.C.35_1350_202609120016`，`wipe=0`，已用机内 `otacerts` 验签）推到内部存储根目录，在「设置 → 软件更新 → 本地安装」中安装（页面显示 `OPD2413_16.0.10.600 | 7.65 GB`），完成后点「立即重启」。
3. 平板从 A 槽开机：`ro.boot.slot_suffix=_a`，`sys.boot_completed=1`。进 bootloader fastboot 后：`current-slot=a`、`slot-successful:a=yes`、`slot-unbootable:a=no`、`snapshot-update-status=none`。
4. 原版 v0.8.1 `inspect` 直接通过，没有任何受保护分区报错；`--layout android-macos` 的只读预览、`--erase-android` 安装、试启动校验和 `boot_a` 读回均通过。
5. 安装器备份到 `--work/backup/` 的 A 槽三件套，SHA-256 与 C.35 包内对应镜像一致。装好后从 UniXNU 菜单选 Android，能正常进入原厂 Android 首次设置。

`layout.validate()` 会比对前 14 项的类型 GUID，它通过说明第 6–9 项已与预设一致。由此推断：这两对 vbmeta 分区的类型是在 Android 经 OTA 切换活动槽时交换的，bootloader 的 `fastboot --set-active` 不交换它们。这一点没有逐字节对比 OTA 前后的 GPT，仅是推断。

### 预期行为 / Expected Behavior

平板的 Android 正跑在 B 槽时，文档能告诉用户怎样得到安装器认可、且 A 槽 Android 与系统一致的状态，而不是让用户自己尝试 `fastboot --set-active=a`。

建议：

1. 在 INSTALL.md「准备」中补充：`fastboot getvar current-slot` 为 `b` 时，不要用 `fastboot --set-active=a`，而是在 B 槽的原厂 Android 里本地安装同版本 ColorOS 16 全量包，让系统写入 A 槽并切过去；确认 A 槽能开机、`snapshot-update-status=none` 后再开始安装。同时重申不要安装 ColorOS 17。
2. 第 6–9 项类型成对对调时，安装器继续拒绝，但可以在报错里提示「活动槽可能是用 fastboot 切换的」并指向上述文档。

### 最小复现步骤 / Minimal Reproduction Steps

1. 准备一台 Android 当前在 B 槽运行的 OPD2413（例如接收过一次 ColorOS OTA），Bootloader 已解锁。
2. 进入 bootloader fastboot，运行 `fastboot --set-active=a`。
3. 运行 `python3 tools/install inspect --serial SERIAL --installer-image installer.img`，在第 6 项报 `Protected partition 6 differs from the supported layout`，没有写入。
4. `fastboot --set-active=b` 进入 Android，本地安装同版本全量包并重启，平板从 A 槽开机。
5. 回到 bootloader fastboot 再运行第 3 步的命令，检查通过，后续可正常预览与安装。

### 诊断日志与遥测输出 / Diagnostic Logs & Telemetry

已把序列号换成 `SERIAL`，主机路径换成 `WORK`、`BUNDLE`。

`fastboot --set-active=a` 之后：

```text
HOST fastboot -s SERIAL getvar current-slot
current-slot: a
HOST fastboot -s SERIAL getvar is-userspace
is-userspace: no
HOST fastboot -s SERIAL getvar unlocked
unlocked: yes
HOST fastboot -s SERIAL boot WORK/artifacts/installer.img
Sending 'boot.img' (98304 KB)                      OKAY [  2.262s]
Booting                                            OKAY [  0.290s]
SERIAL installer-device inspect
Traceback (most recent call last):
  ...
  File "WORK/src/tools/installer/main.py", line 174, in wait_ram_session
    self.existing = validate(self.table)
  File "WORK/src/tools/installer/layout.py", line 113, in validate
    need((part.number, part.first, part.last, part.name, part.kind) ==
  File "WORK/src/tools/installer/layout.py", line 41, in need
    raise ValueError(message)
ValueError: Protected partition 6 differs from the supported layout
```

本地安装同版本全量包、从 A 槽开机之后：

```text
$ fastboot getvar ...
is-userspace: no
current-slot: a
unlocked: yes
snapshot-update-status: none
slot-successful:a: yes
slot-unbootable:a: no
slot-retry-count:a: 6
slot-successful:b: yes
slot-unbootable:b: yes

HOST fastboot -s SERIAL boot BUNDLE/installer.img
Sending 'boot.img' (98304 KB)                      OKAY [  2.266s]
Booting                                            OKAY [  0.291s]
SERIAL installer-device inspect
Number  First LBA      Last LBA       Bytes           Name
     1              6              7            8192  ssd
   ...
     6          16904          16919           65536  vbmeta_system_a
     7          16920          16935           65536  vbmeta_system_b
     8          16936          16951           65536  vbmeta_vendor_a
     9          16952          16967           65536  vbmeta_vendor_b
   ...
    14         369388        3617585     13304619008  super
    15        3617586      124196858    493892702208  userdata
SERIAL sync; (sleep 1; reboot-bootloader) >/dev/null 2>&1 &
Returned to fastboot without issuing storage write commands.
```

### 隐私脱敏与合规确认 / Sanitization & Compliance

- [x] 我已移除序列号、MAC/蓝牙地址、Wi-Fi 名称、个人账户及路径信息，且未附带 Apple 系统二进制文件 / I have removed serial numbers, MAC addresses, Wi-Fi SSIDs, account names, and personal paths, and attached no Apple binaries
