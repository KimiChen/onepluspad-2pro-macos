<!--
建议标题：[Bug] v0.8.1 H.264 硬件编码期间 VideoEncSession::pump() 每轮无条件打印 V3 fault snapshot（valid 0），远程桌面推流时每秒 120–175 次快照
模板：问题报告 / Bug Report
-->

### 受影响子系统 / Affected Subsystem

视频编解码与相机 / Video Codec & Camera

### 系统版本与构建提交 / Release & Commit SHA

onepluspad-2pro-macos 0.8.1 (38402cfe6c13)；macOS 27.3 (26C5035r)

### 硬件规格与外设环境 / Hardware SKU & Peripherals

OPD2413，16 GB / 512 GB；复现时没有接外设，通过 Wi-Fi 远程连接。

### 分区与启动形态 / Partition & Boot Layout

Android + macOS 双系统（android-macos）/ Dual boot (android-macos)

### 复现频率与回归属性 / Reproducibility & Regression

100% 必现（此前版本未测或同样存在）/ Always reproducible (not a known regression)

### 故障现象与实测指标 / Observed Behavior & Metrics

用网易 UU 远程（macOS 版 4.51.0 (642)）远程连接平板时，内核日志被 `Sm8750Video` 的 SMMU 故障快照刷满。快照每秒 120–175 次，每次 2 行（`V3 fault snapshot` 和 `V3 fault syndrome stale`）。断开远程后立刻停止。

**这些快照都不是真正的故障。** 开机后约 40 分钟里共记录 150,297 次快照，内容完全相同，全部是 `fault-bits 00000000`、`valid 0`、`stale`。期间没有出现过 `valid 1`、`fault syndrome valid` 或 `smmu: FAULT on the video bank`。

**触发条件是 H.264 硬件编码。** UU 推流用的是 H.264 编码会话：

```text
Sm8750VideoVTEnc: +enc opened org.erhai.sm8750video.encoder.avc pid 2460
Sm8750VideoVTEnc: HFI H.264 8-bit encoder started session 56360016 3052x2160 fps 120 br 1500000 rc 0 gop 599 stage 2
Sm8750VideoVTEnc: worker close session 56360016 status 0 frames-in 96 frames-out 96
Sm8750VideoVTEnc: HFI H.264 8-bit encoder started session 56360017 2034x1440 fps 120 br 1500000 rc 0 gop 599 stage 2
```

我做了对照：用系统自带的「屏幕共享」标准模式连接时，同样有屏幕采集（`replayd` 在工作），但它用的是软件 DCT 编码（codec 1011），连接期间快照数为 0。15 分钟监控（76 个采样）里只有零星几次：高性能模式建立和断开 HEVC 会话时 8 次（那个问题见 https://github.com/yzddmr6/onepluspad-2pro-macos/issues/210），22:15:58 有 2 次，22:23–22:24 UU 在后台重新尝试建立编码会话时有 136 次。所以触发条件是编码，与屏幕采集无关。

**反复开关 UU 远程，每次都能复现**（快照数按 10 秒统计）：

| 时间 | 操作 | 快照数 |
|---|---|---|
| 21:49 | UU 开始推流 | 每分钟从 46 次涨到 4947 次，之后每分钟 7400–10500 次 |
| 22:02:55 | 断开远程 | 0 |
| 22:04:27 | 重新打开 UU，22:04:40 自动重连 | 每 10 秒 1360–1630 次 |
| 22:06:42 | 断开远程（UU 进程保持运行） | 22:06:50 起为 0 |
| 22:08:00 | 重新连接 | 头 10 秒 238 次，之后每 10 秒 1243–1739 次 |
| 22:09:40 | 断开远程 | 0 |

**对 CPU 的影响**（`top -l 2` 第二个采样）：

| 状态 | `kernel_task` | WindowServer | UURemoteServer |
|---|---|---|---|
| 推流中（22:01） | 109% | 39% | 15% |
| 推流中（22:08:55） | 46% | 180% | 41% |
| 断开后（22:07:31） | 11% | 49% | 0.3% |
| 断开后（22:10:24） | 9% | 42% | 0.4% |

推流时内核日志约 10,000 行/30 秒，断开后为 260–300 行/30 秒。`kernel_task` 的增量里有多少来自日志、有多少来自编码本身，我没法单独拆出来。

**原因（看源码推断）：**

- [`VideoEncSession.h#L550-L556`](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/drivers/soc/video/VideoEncSession.h#L550-L556)：`pump()` 每一轮都会调用 `o.checkFault()`。
- [`VideoBringup.h#L940-L951`](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/drivers/soc/video/VideoBringup.h#L940-L951)：`checkFault()` 不检查有没有故障，每次都先用 `hw.note()` 打出 `V3 fault snapshot` 和 `V3 fault syndrome` 两行，然后才判断 `f.fsr & vsmmu::kFsrFaults`。
- 在 `drivers/soc/video` 的会话代码里，只有编码会话的 `pump()` 在轮询路径上调用 `checkFault()`，解码会话的轮询里没有这个调用。这和「只有编码会触发」的现象一致。

`checkFault()` 的其他调用点（`bootCore()`、`collapse()`、`resume()`、`prepareResidentSession()`、`teardown()` 等）都是单次步骤，在那里每次都打快照没什么问题。但 `pump()` 每帧都会跑，放在这里就变成了刷屏。

### 预期行为 / Expected Behavior

没有 SMMU 故障时，编码热路径不应输出日志。真正的故障已经有 `smmu: FAULT on the video bank` 这一行报告。

以下修法仅供参考：
- `checkFault()` 只在 `f.fsr & vsmmu::kFsrFaults` 不为 0 时才打这两行；
- 或者给 `pump()` 一个不打日志的检查函数，bring-up 路径保持原样。

### 最小复现步骤 / Minimal Reproduction Steps

1. v0.8.1 进入 macOS 桌面，安装网易 UU 远程 4.51.0 (642)，授予「屏幕录制」权限。
2. 从另一台设备用 UU 远程连接这台平板。
3. 在平板终端执行下面的命令，结果是几千次：
   ```sh
   /usr/bin/log show --last 30s --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "V3 fault snapshot"' | tail -n +2 | wc -l
   ```
4. 断开远程（UU App 不用退出），40 秒后再执行一次，结果是 0。
5. 改用「屏幕共享」标准模式连接，再执行一次，结果仍是 0。

我只用 UU 远程验证过。不过按上面的代码路径，任何走 `org.erhai.sm8750video.encoder.avc` 的 H.264 编码会话应该都会触发。

### 诊断日志与遥测输出 / Diagnostic Logs & Telemetry

```text
# 推流期间的快照，开机以来 150,297 次，内容全部相同
2026-12-12 21:45:21.991 Df kernel[0:c81] (Sm8750Video) Sm8750Video: V3 fault snapshot bank 75 raw 00000400 fault-bits 00000000 format 2 valid 0 far 0001effb355b65df fsynr0 00170c05
2026-12-12 21:45:21.991 Df kernel[0:c81] (Sm8750Video) Sm8750Video: V3 fault syndrome stale CBFRSYNRA 000069b2 SID 69b2 (FSYNR0 is not SID)

# 开机以来的统计（截至 22:27）
V3 fault snapshot 总数        150297
其中 valid 1                  0
fault syndrome valid          0
smmu: FAULT on the video bank 0

# 每分钟快照数（UU 21:49 开始推流）
21:45 5 | 21:47 46 | 21:49 4947 | 21:50 8967 | 21:51 9948 | 21:52 9692 | 21:53 9561
21:54 10509 | 21:55 9476 | 21:56 7418 | 21:57 7358 | 21:58 7585 | 21:59 8309 | 22:00 8764

# UU 重连时创建的 VideoToolbox 会话（VTEncoderXPCService）
ParavirtualizedVideoEncoder_CreateInstanceWithSpecification: encoder # codecType avc1, encoderID <private> -> 0, guestProtocolVersion 6 hostProtocolVersion 6 hostInfo [VTHostBuildVersion = Sm8750Video native H.264 encoder], guestBuildVersion 26C5035r
```

### 隐私脱敏与合规确认 / Sanitization & Compliance

- [x] 我已移除序列号、MAC/蓝牙地址、Wi-Fi 名称、个人账户及路径信息，且未附带 Apple 系统二进制文件 / I have removed serial numbers, MAC addresses, Wi-Fi SSIDs, account names, and personal paths, and attached no Apple binaries
