# HEVC 结论（#210），以及和 #211 的共性

2026-12-12。证据来自：平板日志（见两份 Issue 草稿）、`hevc-444-hardware-capability.md`、`data/vtprobe-results.md`。代码行号对应 fork `main`（0.8.2）。

## 结论摘要

1. **黑屏的直接原因。** 屏幕共享高性能模式请求 `ProfileLevel = HEVC_Main444_AutoLevel`。Sm8750 的 HEVC 编码器解析不了这个值，返回 -12902（`kVTParameterErr`）。`screensharingd` 重试 5 次都失败，之后不回退，`VCPRealtimeEncoder` 反复报 `No real codec!!`，画面一直是黑的。
2. **硬件做不了 HEVC 4:4:4。** 固件、高通 msm_vidc 驱动和上游 Linux iris 驱动三方面一致：HEVC 编码只支持 4:2:0 的 Main 和 Main10。所以 #210 不能靠「补上实现」修好，只能改能力声明，或者降级处理。
3. **能力声明不完整。** 用 vtprobe 对照真 Mac 和平板：

   | 查询项 | M4 Mac（Apple AVE） | 平板（Sm8750） |
   |---|---|---|
   | HEVC 硬件编码器的 `hw` 标记 | 1 | 1 |
   | HEVC `ProfileLevel` 的 `SupportedValueList` | 8 个值，含 `HEVC_Main444_AutoLevel` | **没有** |
   | HEVC 编码器的可选择属性 | `["ProfileLevel"]` | **`[]`** |
   | 设置 `HEVC_Main444_AutoLevel` | 0 | **-12902** |
   | 带低延迟码率控制创建 H.264 会话 | 0 | **-12902** |

   调用方没法事先知道这个编码器不支持 Main444，只能去试，失败了也没有回退路径。

4. **编码链路。** VideoToolbox → Apple 的 `ParavirtualizedVideoEncoder`（在 `VTEncoderXPCService` 里，guest/host 协议版本 6）→ 内核里的 `Sm8750VideoVT`（模拟 paravirt 宿主）→ Iris VPU。编码器 ID 带 `paravirtualized:` 前缀。`hw=1` 这个标记是 VideoToolbox 自己给 paravirt 编码器加的，不是问题所在。

## 代码位置（`drivers/soc/video/vt/Sm8750VideoVTEncoder.h`）

| 行 | 内容 | 和 #210 的关系 |
|---|---|---|
| 343 | `parseHevcProfileLevel()` | 只认 `HEVC_Main_*` 和 `HEVC_Main10_*`，级别有 AutoLevel、3_1、4_0、4_1、5_0、5_1、5_2 |
| 496–505 | `applyProperty("ProfileLevel")` | 解析失败返回 -12902 |
| 621 | `copyProperty("UsingHardwareAcceleratedVideoEncoder")` | 会话启动后返回 true |
| 710 | `inventoryEntry()` | 编码器清单只有 5 个键：`CMClassImplementationID`、`CMClassImplementationName`、`VTCodecName`、`VTCodecType`、`VTRating`，没有可选择属性 |
| 730 | `supportedProperties()` | `ProfileLevel` 只声明成「可读写字符串」，没有 `SupportedValueList` |
| 775 | `pixelBufferAttributes()` | 输入格式只有 `420v`、`420f`，HEVC 另加 `x420`、`xf20`，全是 4:2:0 |

解码器那边有能力表（`Sm8750VideoVTContract.h` 里的 `VTSupportedProfiles` 和 `VTPerProfileSupport`），编码器这边没有对应的声明。

## 和 #211 的共性

- **问题出在同一个地方：** 项目自己实现的编码器宿主端。编码本身是正常的，UU 那次 H.264 会话进 96 帧、出 96 帧。
- **由同一类程序触发：** 实时屏幕推流的远程桌面软件。它们长时间连续编码、高帧率（UU 请求 120 fps）、要求低延迟，屏幕共享高性能模式还要 4:4:4。#64 写的编码能力（H.264、HEVC 8-bit 和 10-bit）没有覆盖这些用法。
- **根本原因相同：** 宿主端和真实调用方的约定没对齐，出了问题也没有明确的信号。
  - #210 是能力声明：对外说的和实际能做的不一致。
  - #211 是运行时行为：只该在单次步骤里打的诊断日志，被留在了每帧都会跑的 `pump()` 里。
  - 两者都只在真实程序使用时才出现，单元测试覆盖不到。

## #210 的修复方向

1. **首选：如实声明能力。**
   - 在 `supportedProperties()` 里给 `ProfileLevel` 补上 `SupportedValueList`，只列 `parseHevcProfileLevel()` 和 `parseProfileLevel()` 实际接受的值。
   - 在 `inventoryEntry()` 里给 HEVC 编码器加上可选择属性 `ProfileLevel`，格式照 M4 Mac 的 `ave.hevc`。
   - **还不确定的地方：** paravirt 协议里，编码器清单的可选择属性用什么键名、什么结构表示。可以参考解码器那边的写法，再用 vtprobe 验证 guest 端能不能读到。
   - **预期效果（需要实测）：** VideoToolbox 按 Main444 挑编码器时会跳过 Sm8750，改用 Apple 的 HEVC 软件编码器（`hevc.vcp`，它声明了 `ProfileLevel` 选择）。这样高性能模式能出画面，但走软件编码，CPU 占用会高。另一种可能是 `screensharingd` 自己判断后回退到标准模式。
2. **备选：接受 Main444 的请求，实际按 4:2:0 Main 编码。** 建议做成开关。风险是控制端可能要求 4:4:4 码流，而且文字边缘的颜色会差一些。
3. **不可行：** 在硬件上实现 4:4:4。

## 验证方法

1. **能力声明：** 改完后在平板上跑 `tools/vtprobe.swift`，应该看到：
   - HEVC 的 `ProfileLevel` 有可选值列表，里面没有 444；
   - HEVC 编码器的可选择属性里有 `ProfileLevel`。
2. **高性能模式：** 用屏幕共享的高性能模式连接，然后检查：
   - `VTEncoderXPCService` 日志里 `CreateInstance` 那一行选中了哪个编码器；
   - 还有没有 `No real codec`；
   - 控制端有没有画面；
   - `screensharingd` 的 CPU 占用。
3. **回归：** UU 远程的 H.264 推流、屏幕共享的标准模式都不受影响。可以用 `tools/measure.sh` 对比故障快照数和 CPU。

## 未决问题

- **低延迟码率控制为什么建不起会话（-12902）。** Mac 上 Apple 的 H.264 硬件编码器同样没有可选择属性，却能建会话，说明 VideoToolbox 判断时看的是别的东西。可能是对 paravirtualized 编码器单独做了限制，也可能需要宿主端声明支持低延迟。
- **`screensharingd` 靠什么决定用不用高性能模式、怎么挑编码器，** 不清楚。
- **能不能拿 Apple 自己的 paravirt 宿主做参照。** 如果 Virtualization.framework 的 macOS 虚拟机也走这条 paravirt 编码路径（还没确认），可以在虚拟机里跑 vtprobe，拿真实宿主的回复格式来对照。
