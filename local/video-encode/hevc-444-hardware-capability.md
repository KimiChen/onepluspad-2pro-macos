# SM8750（Iris VPU 3.5）能否硬件编码 HEVC 4:4:4

2026-12-12 核对，结论：**不能**。四个来源一致：HEVC 编码只支持 4:2:0，8-bit 和 10-bit（Main 和 Main10）。#210 只能从「如实声明能力，让调用方回退」这个方向修，没法在硬件上实现。

## 证据

### 1. 本机 VPU 固件 `firmware/vendor/erhai/Sm8750Video/vpu35_4v.mbn`

来源：OnePlus C.34 vendor.img，v0.8.1 和 0.8.2 里是同一个文件。

- 固件只有这 6 种输入格式（`Format Select ...`），全部是 4:2:0：
  - NV12、NV21、NV12_4x4TILE、NV12_UBWC
  - YUV420_TP10_UBWC、P010
- 编码器 `venus_venc_swi.c` 的 `encSWICalcInputPlaneInfo` 后面紧跟 `Unsupported Chroma_format in ubwc FW !!`。
- 固件里的 HEVC profile 名称只有 `HFI_HEVC_PROFILE_MAIN` 和 `HFI_HEVC_PROFILE_MAIN_STILL_PIC`。另有一条错误信息间接表明支持 Main10。
- `422/444 not supported` 在 VP9 解码代码附近，说的是解码，不是编码。

### 2. 高通下游驱动 msm_vidc，sun 平台（即 SM8750）

文件：OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8750，分支 `oneplus/sm8750_b_16.0.0_oneplus_13`，`vendor/qcom/opensource/video-driver/driver/platform/sun/src/msm_vidc_sun.c`

- L290 `{ENC_CODECS, H264 | HEVC | HEIC}`
- L455–460：HEVC/VP9/AV1 的 `PIX_FMTS` 是 NV12、NV21、NV12C、P010、TP10C。
- L85–119：`color_format_data_sun` 只有 NV12、NV21、NV12C、TP10C、RGBA、P010、META。
  - RGBA 只是编码器的输入格式，进编码器后会转成 4:2:0 再编码。
- HEVC 的 profile 掩码是 Main、Main Still、Main10、Main10 Still 和两个 MultiView，全是 4:2:0 profile。
- 全文搜索 422、444、RExt、NV16、NV24、P210、Y210，没有任何相关结果（只匹配到时钟频率和寄存器值里的数字）。

### 3. 上游 Linux iris 驱动

torvalds/linux master，`drivers/media/platform/qcom/iris/`

- `iris_platform_vpu3x.c`：`sm8750_data` 使用固件 `qcom/vpu/vpu35_p4.mbn`，走 gen2 HFI。
- `iris_venc.c`：编码器输入格式只有 `V4L2_PIX_FMT_NV12` 和 `V4L2_PIX_FMT_QC08C`。
- 子代理报告：gen2 编码能力表里 HEVC profile 的上限是 Main10。这一条我没有逐行复核。

### 4. 高通 Snapdragon 8 Elite 产品简介（子代理读的 PDF，没有复核）

只写了「10-bit HEIF / HEVC video capture」，没有提到 4:2:2、4:4:4 或 RExt。

## 对照：真 Mac（M4）

`ProfileLevel` 可选值有 8 个，包括 `HEVC_Main444_AutoLevel`、`HEVC_Main44410_AutoLevel` 和 `HEVC_Main42210_AutoLevel`。屏幕共享的高性能模式依赖这个能力。

## 对 #210 修法的含义

- **不可行：** 在硬件上实现 4:4:4。
- **可选方案一：如实声明能力（首选）。** 照真 Mac 的格式，给 `ProfileLevel` 补上可选值列表，只列 Main 和 Main10 各级别；让 HEVC 编码器在清单里支持按 `ProfileLevel` 选择。之后验证 `screensharingd` 会不会改用 Apple 自带的 HEVC 软件编码器（`hevc.vcp`，它声明了按 `ProfileLevel` 选择），或者回退到标准模式。
- **可选方案二：接受 Main444 的请求，实际按 4:2:0 编码。** 要验证控制端能不能正常显示，建议做成开关。
