# OPD2413 C.35 在 A 槽检查时，如何识别两对 vbmeta 分区类型同时反序的布局？

## 1. 问题定义与端到端价值

国行 OnePlus Pad 2 Pro，512 GB 存储，16 GB 内存，ColorOS `OPD2413_16.0.10.600(CN01)`，版本 C.35。计划首次安装，仅 macOS。使用原项目 [v0.8.1](https://github.com/yzddmr6/onepluspad-2pro-macos/tree/38402cfe6c13f6b12df8ea68de5b5f62a873fa26) 的 RAM 安装器，两次读取均在分区检查阶段中止。

```text
ValueError: Protected partition 6 differs from the supported layout
```

实机原来从 B 启动，A 被标记为不可启动。通过 bootloader fastboot 选择 A 后，设备报告 `current-slot=a`、`slot-unbootable:a=no`、`slot-successful:a=no`、`slot-retry-count:a=7`。仅临时启动 RAM 安装器，未启动 A 槽 Android。检查结束后已恢复 B，Android 正常启动。未通过安装器写盘，未手改 GPT，未安装 OTA。

**想请维护者确认，只读检查能否在保留分区保护的同时，明确报告该排列？** 有无同机型同固件的参考记录，能确认该排列在 A 槽的含义及原厂恢复条件？

## 2. 行为参照与根因边界

磁盘共 124196864 个 4096 字节扇区，最后可用 LBA 为 124196858，共 15 个分区。原 userdata 为 493892702208 字节。前 14 项的编号、名称和起止 LBA 与[板级配置](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/boards/erhai/board.toml#L647-L673)一致。下表只列发生差异的**类型 GUID**，表中用前八位简写，测试按完整 GUID 比较。

| 编号 | 名称 | 起止 LBA | v0.8.1 预设 | 选择 A 后实测 |
|---|---|---|---|---|
| 6 | `vbmeta_system_a` | 16904–16919 | `1344859D` | `FE3AB853` |
| 7 | `vbmeta_system_b` | 16920–16935 | `FE3AB853` | `1344859D` |
| 8 | `vbmeta_vendor_a` | 16936–16951 | `5A33B410` | `FE3AB853` |
| 9 | `vbmeta_vendor_b` | 16952–16967 | `FE3AB853` | `5A33B410` |

[设备端采集](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/boot/installer/device#L29-L32)逐项读取 GPT。[主机端校验](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/layout.py#L107-L123)按编号逐项比较，在第一个差异处终止。原版在进入 userdata 和后续布局检查前就已停止。

[Qualcomm CAF 的参考实现](https://github.com/LineageOS/android_hardware_qcom_bootctrl/blob/lineage-24.0-caf/boot_control.cpp#L481-L520)有切槽时交换部分分区类型的逻辑，其[清单](https://github.com/LineageOS/android_hardware_qcom_bootctrl/blob/lineage-24.0-caf/gpt-utils/gpt-utils.h#L147-L164)列有 `vbmeta_system`，未列 `vbmeta_vendor`。缺少这台设备切换前的完整 GPT 和本机型引导程序的对应证据。现有结果无法判断差异何时产生，也不能据此推断 GPT 损坏、A 能正常启动或两种排列等价。

## 3. 最小架构机制与接口契约

建议先在主机端只读诊断中显示全部差异，并继续拒绝未确认的写入布局。若后续证据支持该排列，可在板级配置中完整描述四项的有序类型，沿用同一个校验函数。第 7、9 项共用一个类型，比较无序集合或允许每项独立二选一都会放过错误组合。

- 继续检查 A 槽、解锁状态、bootloader fastboot、设备身份、磁盘几何、分区名称和范围、userdata 以及后续所有分区。保留原始类型、唯一 GUID 和属性。
- [分区计划](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/layout.py#L161-L178)复制前 14 项。[命令生成函数](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/layout.py#L221-L239)从已保留 14 项的假设开始。建议在生成命令前对旧表与目标表的前 14 项做完整相等断言，发现变化立即终止。
- 保留[安装前后的重读校验](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/main.py#L451-L474)、[续装时的全表比较](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/main.py#L517-L533)和[恢复时的备份比较](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/main.py#L1096-L1110)。两次读取之间即使从一种已知排列变为另一种，也要停止。

## 4. 验证矩阵与放行判据

基于项目公开测试构造模拟分区表，将实测几何信息和四项类型差异与配置逐一核对。磁盘及分区唯一 GUID、属性和 userdata 类型等沿用合成样本。测试在独立进程中分别加载原配置与只改四项类型的假设配置，未将兼容逻辑加入安装器。

| 检查 | 结果 |
|---|---|
| 原版对实测排列的模拟表执行校验及规划 | 均复现第 6 项拒绝 |
| 其余字段固定，四个位置各取三种已知类型之一 | 共 81 组，两套配置各自只匹配一组，另 79 组均被拒绝 |
| 两套配置各 78 项错误输入 | 合计 156 项均被拒绝，包括分区编号、名称、边界、类型、磁盘及容量异常 |
| 假设保留 16 GiB userdata，仅 macOS | 两套计划均保留前 14 项，GPT 命令仅涉及第 15–18 项 |
| 每套配置各运行 8 项项目测试和 2 项补充测试 | 合计 20 次通过，含备份失败、启动试验失败、回读不符、续装和恢复 |
| 两套配置分别模拟 B 槽、锁定、fastbootd | 连接均在引导前被拒绝 |
| 备份后改变第 6 项唯一 GUID、第 9 项属性或两对类型排列 | 每套配置下 3 种变化 × 续装及恢复两条路径均拒绝，测试记录中无对应写入 |

16 GiB 仅用于测试。模拟的 GPT 编辑范围不包括安装过程中对启动分区等的其他写入。测试使用虚拟设备与合成备份，没有实际运行磁盘分区工具，未验证真实 GPT 恢复、引导链或 A 槽启动能力。原版仍拒绝实测排列。

进入实机安装前还需明确该排列的设备依据、A 槽启动组件的完整性及可用恢复路径，经支持该布局的安装器完成本机只读检查和安装预览。不能把这组模拟结果用于授权写入。

## 5. 影响范围与安全隔离边界

本次只做离线验证，项目生产代码变更为 0 行。建议先单独审阅 `tools/installer/layout.py` 的只读诊断与 `tests/installer` 的负例。若日后支持新布局，再独立审查 `boards/erhai/board.toml`、规划、备份、续装和恢复路径。当前未改变任何权限、沙盒、SMMU 或分区写保护策略。无损升级、保留其他系统的重装、跨布局恢复及其他设备均未获实机验证。

## 2026 年 12 月 12 日实机复核

**维护者需要确认的核心问题**是 OPD2413 在 C.35 下从 B 选择 A 后，能否只读识别这两对类型 GUID 同时交换的情况。目标为首次安装纯 macOS。希望明确可以安全进入正式预览的条件，以及原厂恢复时对 A 槽三份启动组件的要求。

- 选择 A 时，bootloader fastboot 报告已解锁、当前 A、A 可尝试启动但尚未成功，B 可启动且此前成功，快照更新状态为 `none`。没有启动 A 槽 Android。
- 已完成原版 v0.8.1 的纯 macOS 构建。两个 APFS 容器、10 个安装包文件、映像长度、启动配置及系统盘内部 GPT 均已检查。安装包内的内存布局摘要与这次从 RAM 环境重新读取的值一致。
- 使用与本次安装包逐字节相同的原版 RAM 安装器。原版主机程序在 `validate()` 中仍以 `Protected partition 6 differs from the supported layout` 停止。随后在同一只读 RAM 环境中独立检查。磁盘只读位为 1，挂载点只有 RAM 根和虚拟文件系统。
- 两份 GPT 均声明 32 个条目，每项 128 字节，使用其中 15 项。两个表头的 CRC32、分区数组的 CRC32 均通过，主备分区数组一致，与项目读取的 15 项完全相符。前 14 项仅第 6、7、8、9 项的类型 GUID 与配置不同，排列同上。第 15 项的名称、起始地址、类型和长度均符合原厂布局。此检查没有改变 v0.8.1 的判断。
- 通过原版 `installer-device boot-info` 读取三项完整分区的长度与 SHA-256，对照已通过本机 OTA 公钥验签的 C.35 包，在 payload 清单中读取目标镜像的长度及摘要。

| A 槽分区 | 两边长度（字节） | 与 C.35 参考摘要比对 |
|---|---:|---|
| `boot_a` | 100663296 | 不同 |
| `init_boot_a` | 8388608 | 不同 |
| `vendor_boot_a` | 100663296 | 不同 |

这些差异无法单独确定 A 槽固件版本、可启动性或 GPT 变体的成因。原厂包标有 `partial_update=true`，没有用它执行安装或恢复。项目作者在 [Issue #170](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/170#issuecomment-7578911179) 中说明了已安装系统的启动关系。此处关心首次安装与恢复的独立检查。

检查后已由 bootloader fastboot 选择 B，回到原厂 Android。已验证 C.35、B 槽、Bootloader 解锁和系统启动完成。未取得正式安装预览，未对 GPT 或系统分区执行手工写入，未刷写、未擦除用户数据。
