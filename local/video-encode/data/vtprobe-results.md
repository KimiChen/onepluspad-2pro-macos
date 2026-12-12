# vtprobe 原始输出（2026-12-12）

程序源码在 `../tools/vtprobe.swift`。它只做只读查询：建立 1920×1080 的编码会话，读取能力信息后立刻销毁，不编码任何帧。

一共跑了两轮：
- 第一轮看编码器清单、`ProfileLevel` 的可选值，以及能不能建会话；
- 第二轮在源码里加了一行，打印每个编码器的可选择属性（`SupportedSelectionProperties`）。

第二轮里，`selection:` 这一行属于它**下面**那一行的编码器。

## M4 Mac（macOS 27.2.1，26B131），第一轮

```text
== encoder list (avc1/hvc1)
  com.apple.videotoolbox.videoencoder.ave.avc | name=Apple H.264 (HW) | hw=1 | perf=400
  com.apple.videotoolbox.videoencoder.h264 | name=Apple H.264 (SW) | hw=- | perf=200
  com.apple.videotoolbox.videoencoder.ave.hevc | name=Apple HEVC (HW) | hw=1 | perf=400
  com.apple.videotoolbox.videoencoder.hevc.vcp | name=Apple HEVC (SW) | hw=- | perf=0
== hvc1 default: create status 0
  UsingHardwareAcceleratedVideoEncoder=1
  ProfileLevel SupportedValueList count=8 has444=true
    HEVC_Main_AutoLevel, HEVC_Main10_AutoLevel, HEVC_Main444_AutoLevel, HEVC_Main44410_AutoLevel, HEVC_Main42210_AutoLevel, HEVC_Monochrome_AutoLevel, HEVC_Monochrome10_AutoLevel, HEVC_MainStill_AutoLevel
  ProfileLevel keys: ["PropertyType", "ReadWriteStatus", "SupportedValueList"]
  set ProfileLevel HEVC_Main444_AutoLevel -> 0
== avc1 low-latency RC: create status 0
  UsingHardwareAcceleratedVideoEncoder=-
  ProfileLevel SupportedValueList count=33 has444=false
    H264_Baseline_AutoLevel, H264_ConstrainedBaseline_AutoLevel, H264_Main_AutoLevel, H264_High_AutoLevel, H264_ConstrainedHigh_AutoLevel
  ProfileLevel keys: ["SupportedValueList"]
```

## 平板（macOS 27.3，26C5035r，onepluspad-2pro-macos 0.8.1），第一轮

```text
NativeAdrenoMetal: vtprobe: device Adreno (TM) 830 (raytracing disabled)
== encoder list (avc1/hvc1)
  com.apple.videotoolbox.videoencoder.h264 | name=Apple H.264 (SW) | hw=- | perf=200
  paravirtualized:org.erhai.sm8750video.encoder.avc | name=paravirtualized:Sm8750Video native H.264 (HW) | hw=1 | perf=400
  com.apple.videotoolbox.videoencoder.hevc.vcp | name=Apple HEVC (SW) | hw=- | perf=0
  paravirtualized:org.erhai.sm8750video.encoder.hevc | name=paravirtualized:Sm8750Video native HEVC (HW) | hw=1 | perf=400
== hvc1 default: create status 0
  UsingHardwareAcceleratedVideoEncoder=1
  ProfileLevel SupportedValueList count=0 has444=false
  ProfileLevel keys: ["PropertyType", "ReadWriteStatus"]
  set ProfileLevel HEVC_Main444_AutoLevel -> -12902
== avc1 low-latency RC: create status -12902
```

## 第二轮：可选择属性

M4 Mac：

```text
    selection: []
  com.apple.videotoolbox.videoencoder.ave.avc | name=Apple H.264 (HW) | hw=1 | perf=400
    selection: []
  com.apple.videotoolbox.videoencoder.h264 | name=Apple H.264 (SW) | hw=- | perf=200
    selection: ["ProfileLevel"]
  com.apple.videotoolbox.videoencoder.ave.hevc | name=Apple HEVC (HW) | hw=1 | perf=400
    selection: ["ProfileLevel"]
  com.apple.videotoolbox.videoencoder.hevc.vcp | name=Apple HEVC (SW) | hw=- | perf=0
```

平板：

```text
    selection: []
  com.apple.videotoolbox.videoencoder.h264 | name=Apple H.264 (SW) | hw=- | perf=200
    selection: []
  paravirtualized:org.erhai.sm8750video.encoder.avc | name=paravirtualized:Sm8750Video native H.264 (HW) | hw=1 | perf=400
    selection: ["ProfileLevel"]
  com.apple.videotoolbox.videoencoder.hevc.vcp | name=Apple HEVC (SW) | hw=- | perf=0
    selection: []
  paravirtualized:org.erhai.sm8750video.encoder.hevc | name=paravirtualized:Sm8750Video native HEVC (HW) | hw=1 | perf=400
```

平板上跑完后，`/tmp/vtprobe` 已经删除。
