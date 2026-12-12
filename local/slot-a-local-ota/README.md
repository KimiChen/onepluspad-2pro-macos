# OPD2413 A 槽改动记录：用同版本全量包本地安装，让 A 槽成为活动槽

2026 年 12 月 12 日，国行一加平板 2 Pro（OPD2413），512 GB 存储，16 GB 内存，ColorOS `OPD2413_16.0.10.600(CN01)`，构建号 `OPD2413_11.C.35_1350_202609120016`。目标布局 `android-macos`，项目 v0.8.1。

**结论**：在 B 槽的原厂 Android 里，用已验签的同版本 C.35 全量包做「本地安装」后，平板从 A 槽正常开机。随后原版 v0.8.1 安装器的只读 `inspect` 和全新安装预览均通过，之前第 6–9 项分区类型 GUID 不符的拒绝不再出现。全程没有修改安装器、没有手改 GPT、没有用 fastboot 刷写任何分区。

## 改动前

| 项目 | 状态 |
|---|---|
| 运行中的 Android | B 槽，C.35，`sys.boot_completed=1` |
| A 槽 | `slot-unbootable:a=yes`；`boot_a`、`init_boot_a`、`vendor_boot_a` 为旧版（安全补丁 2026-01-01），与 C.35 包的镜像摘要不同 |
| 之前的切槽尝试 | 在 bootloader fastboot 里用 `--set-active=a` 切到 A 后，v0.8.1 `inspect` 两次报 `Protected partition 6 differs from the supported layout`：第 6–9 项（`vbmeta_system_a/b`、`vbmeta_vendor_a/b`）类型 GUID 与 `boards/erhai/board.toml` 预设成对相反，详见 [../OPD2413-layout-report.md](../OPD2413-layout-report.md) |
| 菜单 Android 的风险 | A 槽启动镜像与 super 里已合并的 C.35 系统版本不一致；上游 Issue #170 维护者说明这种状态下菜单里的 Android 无法启动，建议先用官方全量包让 A 槽回到一致的原厂版本 |

## 做法

1. **安装包**：本机 [../stock-C35/](../stock-C35/) 中的 `8f03d10e5a1b49f98ef3974f2e521c7b.zip`，8218645547 字节，SHA-256 `d923df1581b58ac4460bef025bf8d47039fe56c2653bd7133753bf005b6afbb9`。已用本机 OTA 公钥验签；`ota-id` 为 `OPD2413_11.C.35_1350_202609120016`，`wipe=0`，`forbid_ota_local_update=false`。清单标有 `partial_update`，但所有操作都是整块写入（REPLACE / REPLACE_XZ / ZERO），不引用源槽数据，覆盖包括动态分区在内的 50 余个分区。核验记录见 [../stock-C35/verification.json](../stock-C35/verification.json)。
2. **推到平板**（平板在 B 槽 Android，USB 调试已授权）：
   ```sh
   adb -s <SERIAL> push 8f03d10e5a1b49f98ef3974f2e521c7b.zip /sdcard/OPD2413_C35_full.zip
   adb -s <SERIAL> shell sha256sum /sdcard/OPD2413_C35_full.zip   # 与上面的 SHA-256 一致
   ```
3. **本地安装**（在平板上手动操作）：设置 → 软件更新 → 本地安装，页面显示 `OPD2413_16.0.10.600 | 7.65 GB`，安装过程不可取消或暂停。完成后点「立即重启」。截图：[安装中](local-install-progress.png)、[安装完成](local-install-done.png)。
4. **确认 A 槽开机**（adb，只读）：`ro.boot.slot_suffix=_a`、`sys.boot_completed=1`、版本与补丁日期仍为 C.35 / 2026-09-01，`persist.vendor.oplus.verify_result=merge_verify_success`。
5. **确认槽位与合并状态**：`adb reboot bootloader` 后读取 fastboot 变量：

   | 变量 | 值 |
   |---|---|
   | `is-userspace` | `no`（bootloader fastboot） |
   | `current-slot` | `a` |
   | `unlocked` | `yes` |
   | `snapshot-update-status` | `none`（虚拟 A/B 合并已完成） |
   | `slot-successful:a` / `slot-unbootable:a` / `slot-retry-count:a` | `yes` / `no` / `6` |
   | `slot-successful:b` / `slot-unbootable:b` | `yes` / `yes` |

## 结果

- 原版 v0.8.1 只读检查通过：`python3 tools/install inspect --serial <SERIAL> --installer-image .../installer.img`，读到 15 个分区，没有报受保护分区不符，最后 `Returned to fastboot without issuing storage write commands`。日志：[inspect-after-ota.log](inspect-after-ota.log)。
- `layout.validate()` 会逐项比对前 14 个分区的编号、起止 LBA、名称和类型 GUID（`tools/installer/layout.py` 第 112–115 行），它通过说明第 6–9 项的类型现在与板级预设一致。本次没有另外导出改动后的完整 GPT 类型表。
- 全新安装只读预览（`--layout android-macos`，默认 16 GiB `userdata`）生成完整计划：前 14 项不变，`userdata` 16 GiB，`macos_esp` 1 GiB，`macos_nvram` 8 MiB，`macos` 475625664512 字节（约 442.96 GiB）。日志：[preview-fresh.log](preview-fresh.log)（含分区唯一 GUID，属设备私有信息，勿外传）。

## 后续：全新安装结果

同日用原版 v0.8.1 安装器完成 `android-macos` 全新安装（`--work $WORK/opd2413-install/work-fresh-20261212`）。首次运行在试启动后找串口时，macOS 主机的 `ioreg` 报 `can't obtain child`，安装器退出；当时系统盘、ESP、NVRAM、身份文件已写好，`boot_a` 仍是 RAM 安装器。等 RAM 会话空闲 900 秒回到 fastboot 后，按文档用相同 `--bundle`、`--work` 加 `--erase-android` 运行 `resume`，并用 `--port /dev/cu.usbmodemSERIAL1` 指定 RAM 安装器串口绕开 `ioreg`，试启动校验与 `boot_a` 写入、全量读回均通过。装好后开机出现 UniXNU 菜单，从菜单选 Android 能正常进入原厂 Android 首次设置，说明 A 槽启动镜像与 super 中的系统一致。日志：`$WORK/opd2413-install/install-fresh-20261212.log`、`resume-fresh-20261212.log`。

## 推断与未核实的部分

- **推断**：第 6–9 项的类型 GUID 是在 Android 通过 OTA 切换活动槽时随之交换的；bootloader 里的 `fastboot --set-active=a` 不交换这几项，所以之前手动切槽后与预设相反。这与 Qualcomm bootctrl 切槽时交换部分分区类型的做法相符，但没有逐字节对比 OTA 前后的 GPT，属于推断。
- **已核实（安装时）**：全新安装开始时安装器把 A 槽三件套备份到 `$WORK/opd2413-install/work-fresh-20261212/backup/current/` 与 `backup/android/`。两份的 `boot_a`、`init_boot_a`、`vendor_boot_a` SHA-256 均与 [../layout-review/c35-reference.json](../layout-review/c35-reference.json) 中 C.35 包的参考值一致，说明本地安装后 A 槽启动镜像就是 C.35。
- B 槽现在被标记为 `slot-unbootable:b=yes`，不能当作回退方案。

## 注意事项

- 不要用 `fastboot --set-active=a` 代替这一步：那样 A 槽启动镜像仍是旧版，类型 GUID 也不会对上。
- 本地安装只用同版本 ColorOS 16 全量包。不要安装 ColorOS 17：社区反馈它的 bootloader 进不了 fastboot。
- 装好含 Android 的多系统布局后，不要再在 Android 里接受任何 ColorOS 系统更新（上游 Issue #170）。
