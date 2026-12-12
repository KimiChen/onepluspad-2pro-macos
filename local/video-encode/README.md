# 视频编码问题（v0.8.1，OPD2413）

2026-12-12 通过 SSH 只读检查平板 macOS 日志时发现，并用 gh 提交到上游：

- https://github.com/yzddmr6/onepluspad-2pro-macos/issues/210：「屏幕共享」高性能模式黑屏。HEVC 编码器拒绝 `ProfileLevel=HEVC_Main444_AutoLevel`（-12902）。草稿：issue-2-hevc-444-screen-sharing.md
- https://github.com/yzddmr6/onepluspad-2pro-macos/issues/211：H.264 编码时，`VideoEncSession::pump()` 每轮都无条件打印 `V3 fault snapshot`（valid 0），UU 远程推流时每秒 120–175 次。草稿：issue-1-h264-encode-log-spam.md

两份都是 22:3x 提交的，作者 KimiChen，没有标签。

没有报告的观察：UU 远程请求低延迟码率控制时，系统报 "Low latency RC mode requires hardware encoder"，UU 随后退回普通码率控制。
