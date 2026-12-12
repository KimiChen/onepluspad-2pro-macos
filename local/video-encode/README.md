# 视频编码问题（v0.8.1，OPD2413）

2026-12-12 通过 SSH 只读检查平板 macOS 日志时发现，并用 gh 提交到上游：

- https://github.com/yzddmr6/onepluspad-2pro-macos/issues/210：「屏幕共享」高性能模式黑屏。HEVC 编码器拒绝 `ProfileLevel=HEVC_Main444_AutoLevel`（-12902）。草稿：issue-2-hevc-444-screen-sharing.md
- https://github.com/yzddmr6/onepluspad-2pro-macos/issues/211：H.264 编码时，`VideoEncSession::pump()` 每轮都无条件打印 `V3 fault snapshot`（valid 0），UU 远程推流时每秒 120–175 次。草稿：issue-1-h264-encode-log-spam.md

两份都是 22:3x 提交的，作者 KimiChen，没有标签。

没有报告的观察：UU 远程请求低延迟码率控制时，系统报 "Low latency RC mode requires hardware encoder"，UU 随后退回普通码率控制。

## 文件

| 文件 | 内容 |
|---|---|
| `hevc-conclusions.md` | **HEVC 的结论汇总**：黑屏原因、能力声明和真 Mac 的差别、相关代码位置、和 #211 的共性、修复方向、验证方法、未决问题 |
| `hevc-444-hardware-capability.md` | SM8750 能不能硬件编码 HEVC 4:4:4（结论：不能），列了固件、高通驱动和上游 Linux 驱动的证据 |
| `issue-1-h264-encode-log-spam.md`、`issue-2-hevc-444-screen-sharing.md` | 提交到上游的 #211、#210 正文 |
| `data/vtprobe-results.md` | vtprobe 在 M4 Mac 和平板上的原始输出 |
| `data/screen-sharing-monitor-2210-2225.log` | 屏幕共享连接期间 15 分钟的监控记录 |
| `tools/` | `vtprobe.swift` 和在平板上跑的测量脚本，用法见上一级 README 的「接手说明」 |
