<!--
建议标题：[Bug] v0.8.1 「屏幕共享」高性能模式黑屏：HEVC 编码器拒绝 ProfileLevel=HEVC_Main444_AutoLevel（-12902），实时编码器随后反复报 No real codec
模板：问题报告 / Bug Report
-->

### 受影响子系统 / Affected Subsystem

视频编解码与相机 / Video Codec & Camera

### 系统版本与构建提交 / Release & Commit SHA

onepluspad-2pro-macos 0.8.1 (38402cfe6c13)；macOS 27.3 (26C5035r)

### 硬件规格与外设环境 / Hardware SKU & Peripherals

被控端：OPD2413，16 GB / 512 GB，没有接外设。
控制端：Apple M4 Mac，macOS 27.2.1 (26B131)，用系统自带的「屏幕共享」App。
两端在同一个局域网里，平板走 Wi-Fi。

### 分区与启动形态 / Partition & Boot Layout

Android + macOS 双系统（android-macos）/ Dual boot (android-macos)

### 复现频率与回归属性 / Reproducibility & Regression

100% 必现（此前版本未测或同样存在）/ Always reproducible (not a known regression)

### 故障现象与实测指标 / Observed Behavior & Metrics

平板上开启「屏幕共享」后，在 Mac 上用「屏幕共享」App 以**高性能**模式连接，能连上，但画面一直是黑的。断开后改用**标准**模式连接就正常。

**高性能模式的 HEVC 会话建立失败。** 高性能模式请求 HEVC 4:4:4 编码，VideoToolbox 选中了本项目的 `Sm8750Video native HEVC encoder`，但这个编码器不接受 `ProfileLevel = HEVC_Main444_AutoLevel`，返回 -12902（`kVTParameterErr`）：

1. 22:11:08 前后，`screensharingd` 连续创建了 5 次 hvc1 会话，每次都在设置 `ProfileLevel` 时失败，随即销毁会话，并报 `unable to set encoding profile -12902` 和 `frameRateError -12902`。
2. 22:11:10，`ScreensharingAgent` 又创建了一次，同样失败。
3. 22:11:10 到 22:11:29，`VTEncoderXPCService` 里的 `VCPRealtimeEncoder` 不停地报 `PT: No real codec!!` 和 `video encoder is busy, err = -12915`，20 秒内各约 608 次。这段时间控制端一直黑屏。

同时出现的 `CompressionSessionOptions` 报 -12900，应该不是原因：UU 远程的 H.264 会话也会报这个错误，但那边编码是正常的。

**标准模式正常。** 标准模式下 `screensharingd` 改用自带的软件 DCT 编码（`primary CODEC now 1011`、`higher quality DCT codec`），不经过硬件编码器。连接正常，之后 15 分钟的监控里屏幕共享本身没有出现异常。操作时 `screensharingd` 约占 20–90% CPU，WindowServer 约占 50–150%。

**原因（看源码推断）：**

- [`Sm8750VideoVTEncoder.h#L343-L358`](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/drivers/soc/video/vt/Sm8750VideoVTEncoder.h#L343-L358)：`parseHevcProfileLevel()` 只认 `HEVC_Main_*` 和 `HEVC_Main10_*`。
- [`Sm8750VideoVTEncoder.h#L494-L505`](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/drivers/soc/video/vt/Sm8750VideoVTEncoder.h#L494-L505)：解析失败时 `applyProperty("ProfileLevel")` 返回 -12902。
- `drivers/soc/video` 里搜不到任何 4:4:4（`444`、`Main444`、`RExt`）相关代码。

我没有核实 Iris VPU 3.5 的硬件能不能做 HEVC 4:4:4 编码。

### 预期行为 / Expected Behavior

在真 Mac 上，高性能模式能正常显示画面。

这台设备上，如果硬件做不了 HEVC 4:4:4，至少不应该黑屏：最好让控制端回退到标准模式，或者提示不支持高性能模式。`screensharingd` 根据什么判断能不能用高性能模式（比如编码器清单里有 hvc1，或 `ProfileLevel` 返回哪个错误码），我没有查清楚，所以不提具体修法。

### 最小复现步骤 / Minimal Reproduction Steps

1. v0.8.1 进入 macOS 桌面，在「系统设置 → 通用 → 共享」里打开「屏幕共享」。
2. 在另一台 Mac 上打开「屏幕共享」App，以高性能模式连接平板，画面是黑的。
3. 在平板终端执行：
   ```sh
   /usr/bin/log show --last 2m --style compact --predicate 'process BEGINSWITH "VTEncoder" AND (eventMessage CONTAINS "ProfileLevel" OR eventMessage CONTAINS "No real codec")'
   ```
   能看到 `HEVC_Main444_AutoLevel` 的 -12902 错误，后面跟着大量 `No real codec!!`。
4. 断开后改用标准模式连接，画面正常。

### 诊断日志与遥测输出 / Diagnostic Logs & Telemetry

```text
22:11:07.931 screensharingd     [com.apple.coremedia:VTCompression] <<<< VT-CS >>>> VTCompressionSessionCreateWithOptions: [...:CS/KNE] new compression session (primary-session): codec hvc1
22:11:08.180 VTEncoderXPCService <<<< ParavirtualizedVideoEncoder >>>> ParavirtualizedVideoEncoder_CreateInstanceWithSpecification: encoder ... codecType hvc1, encoderID <private> -> 0, guestProtocolVersion 6 hostProtocolVersion 6 hostInfo [VTHostBuildVersion = Sm8750Video native HEVC encoder], guestBuildVersion 26C5035r
22:11:08.180 VTEncoderXPCService <<<< ParavirtualizedVideoEncoder >>>> ParavirtualizedVideoEncoder_SetProperty: (encoder ...) error -12900 in setting property CompressionSessionOptions with value [LoggingIdentifier = CS/KNE, ClientName = screensharingd]
22:11:08.181 VTEncoderXPCService <<<< ParavirtualizedVideoEncoder >>>> ParavirtualizedVideoEncoder_SetProperty: (encoder ...) error -12902 in setting property ProfileLevel with value HEVC_Main444_AutoLevel
22:11:08.181 E screensharingd    unable to set encoding profile -12902
22:11:08.181 screensharingd     <<<< VT-CS >>>> vtCompressionSessionFinalize: [...:CS/KNE] finalizing compression session
22:11:08.182 E screensharingd    frameRateError -12902
（22:11:08.182–22:11:08.191 同样的「创建 → 设置 ProfileLevel 失败 → 销毁」又重复了 4 次：CS/TAR、CS/VDB、CS/PAK、CS/ONP）
22:11:10.243 ScreensharingAgent 的会话 CS/YPB 同样在 ProfileLevel 处失败

22:11:10.948 E VTEncoderXPCService (VCPRealtimeEncoder) PT: No real codec!!
22:11:10.949 E VTEncoderXPCService (VCPRealtimeEncoder) <private>: video encoder is busy, err = -12915
（22:11:10–22:11:29 每秒约 30 对，共约 608 对）

# 断开后改用标准模式连接
22:11:34.567 screensharingd primary CODEC now 1011  old CODEC 0
22:11:35.326 screensharingd higher quality DCT codec
22:11:35.410 screensharingd screen updates: 1  codec: 1011
```

### 隐私脱敏与合规确认 / Sanitization & Compliance

- [x] 我已移除序列号、MAC/蓝牙地址、Wi-Fi 名称、个人账户及路径信息，且未附带 Apple 系统二进制文件 / I have removed serial numbers, MAC addresses, Wi-Fi SSIDs, account names, and personal paths, and attached no Apple binaries
