> **不再单独提 issue（2026-12-14）**：上游 [PR #251](https://github.com/yzddmr6/onepluspad-2pro-macos/pull/251) 已在修同一个问题，根因和改法与本文一致；写这条说明时它还没有合并。
> 本文的 0.8.1 / 0.9.1 对比数据已作为[留言](https://github.com/yzddmr6/onepluspad-2pro-macos/pull/251#issuecomment-7677207507)发到该 PR。
> 下文“还没有确认的三点”里的后两点，PR 作者根据反汇编给出了答案：日志来自这个调用失败，传来的是单位矩阵。我们没有复核，也没有实测该 PR。
> 待办：包含该修复的版本装到平板后，再查一次这条日志是否消失。

<!--
建议标题：[Bug] v0.9.1 亮屏时 WindowServer 每秒约 120 条 `IOMFB was not able to set accessibility matrix.`：未接管 PCC 时 swap_set_color_matrix 一律返回 Unsupported
模板：问题报告 / Bug Report
-->

### 受影响子系统 / Affected Subsystem

显示、GPU 与桌面合成 / Display, GPU & Compositor

### 系统版本与构建提交 / Release & Commit SHA

onepluspad-2pro-macos 0.9.1 (aa23e8882080)，macOS 27.3 (26C5035r)

### 硬件规格与外设环境 / Hardware SKU & Peripherals

OPD2413，16 GB / 512 GB；内置屏幕，USB-C 连接一台 Mac，无外接显示器

### 分区与启动形态 / Partition & Boot Layout

Android + macOS 双系统（android-macos）/ Dual boot (android-macos)

### 复现频率与回归属性 / Reproducibility & Regression

版本回归（旧版本正常，升级后必现/高频出现）/ Regression from an earlier release

### 故障现象与实测指标 / Observed Behavior & Metrics

亮屏时，WindowServer 几乎每帧打印一条 error 级日志：

```
IOMFB was not able to set accessibility matrix.
```

显示本身没有看到异常，也没有测到它对性能的影响。问题是日志被淹没，排查别的故障时很碍事。

同一台平板的对比（默认启动参数）：

| 版本 | 时间段 | 条数 |
|---|---|---|
| 0.8.1 | 12-13 09:40–13:32，其间有亮屏使用 | 0 |
| 0.9.1 | 12-13 17:16–21:18 | 521,808 |

0.9.1 上出现这条日志的共 4,432 秒，其中 4,171 秒（94%）每秒 110–129 条，和面板的 120 Hz 一致。#233 里另一台机器的抽样也是同样的变化：0.8.2 一分钟 0 条，0.9.1 一分钟 2,056 条。这里不认为它是 #233 卡顿的原因，目前没有这方面的证据。

**原因分析**

以下行号按 v0.9.1（aa23e88）。

1. 默认参数同时带 `piano-dpu-pcc=1` 和 `native-gop-display-night-shift=1`（`tools/build:1343`）。后一个参数为 1 时（和用户是否打开夜览无关），`NativeGopDisplay.cpp:943` 把 `fDpuPcc` 置 0。
2. 于是 `swap_set_color_matrix` 在 `NativeGopDisplay.cpp:3977` 直接返回，不看矩阵的内容。
3. 98c9642（首次随 0.9.0 发布）把这里的返回值从 `kIOReturnSuccess` 改成了 `kIOReturnUnsupported`。0.8.1 的默认参数也带这两项，走的是同一个分支，只是返回成功；0.8.1 的内核日志里同样有下面那条 `night shift: ... routed to PianoDpu`。

98c9642 的目的是没有应用就不报成功，这个方向是对的。但如果 WindowServer 传来的是单位矩阵（没有开启任何颜色滤镜时应当如此），不做任何事就已经满足了请求，此时返回 Unsupported 并不准确。

**还没有确认的三点：**
- 实测的是 0.8.1 和 0.9.1。“从 0.9.0 开始”是根据 98c9642 所在的版本推断的，没有在 0.9.0 上测过。
- 这条日志来自 `swap_set_color_matrix` 失败，是根据版本、默认参数和代码路径推断的，没有反汇编 CoreAnimation 验证。
- 没有记录到 WindowServer 实际传来的矩阵，因为函数在打印日志之前就返回了。

**建议的改法**

没有 PCC 接管时（`fDpuPcc == 0`），先解析矩阵：`matrix` 为空，或者 3x3 部分是单位矩阵而且偏移全为 0，返回 `kIOReturnSuccess`；其他矩阵仍返回 `kIOReturnUnsupported`。这样既消除刷屏，真正无法应用的颜色滤镜也仍会如实报错。

动手前可以先在这个提前返回的位置记录一次收到的矩阵，确认它是单位矩阵。如果不是，上面的改法就不能消除刷屏。

### 预期行为 / Expected Behavior

没有开启颜色滤镜时，WindowServer 不应每帧报错。开启了驱动无法应用的滤镜时，仍应返回不支持。

### 最小复现步骤 / Minimal Reproduction Steps

1. 安装 0.9.1，使用默认启动参数，进入桌面。
2. 保持亮屏并让画面持续更新（例如移动指针）一分钟。
3. 运行：

   ```sh
   /usr/bin/log show --last 1m --predicate 'process == "WindowServer" AND eventMessage CONTAINS "accessibility matrix"' --style compact | grep -c 'not able'
   ```

4. 结果可达约 7,200 条；0.8.1 上是 0 条。

### 诊断日志与遥测输出 / Diagnostic Logs & Telemetry

```text
0.9.1，WindowServer：
18:28:14.006 E WindowServer [com.apple.coreanimation:WindowServer] IOMFB was not able to set accessibility matrix.
18:28:14.014 E WindowServer [com.apple.coreanimation:WindowServer] IOMFB was not able to set accessibility matrix.
18:28:14.022 E WindowServer [com.apple.coreanimation:WindowServer] IOMFB was not able to set accessibility matrix.
18:28:14.031 E WindowServer [com.apple.coreanimation:WindowServer] IOMFB was not able to set accessibility matrix.

条数最多的几分钟：
18:13  8305
21:15  7206
18:43  7205
17:30  7204
21:17  7200

0.9.1，内核：
17:20:08.745 NativeGopDisplay: night shift: set_matrix (slot 309, location 9) and setBrightnessCorrection (slot 314) routed to PianoDpu
17:20:09.820 PianoDpu: night shift: PCC base unavailable for DSPP0/1
```

`Failed to set ICC curve / matrix, error = 0xE00002C7` 在 0.8.1 上就有，和这个回归无关。

### 隐私脱敏与合规确认 / Sanitization & Compliance

已移除序列号、MAC 地址、Wi-Fi 名称、账户和个人路径；没有附带 Apple 系统二进制文件。
