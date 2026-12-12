# 2026-12-12 平板 macOS 报错检查

通过 SSH 只读检查平板上的 macOS，看日志和诊断报告。全新安装 android-macos 布局后第一次开机。

## 环境

- macOS 27.3 (26C5035r)，Darwin 25.5.0
- 固件 `onepluspad-2pro-macos 0.8.1 (38402cfe6c13)`
- Mac17,11，16 GB，8 核
- 开机时间 21:44:24
- 运行着网易 UU 远程 4.51.0 (642)
- 局域网地址 `10.0.22.120`，用 `ssh erhai@10.0.22.120` 密钥登录；屏幕共享地址是 `vnc://10.0.22.120`

zsh 里的 `log` 是内建命令，查系统日志要写全路径 `/usr/bin/log`。

## 结论

本次开机没有内核崩溃（panic），也没有应用崩溃报告。但开机 17 分钟就记录了约 14.9 万条 error/fault 日志，主要来源见下表。另外还有一类默认级别的日志刷屏（`Sm8750Video`），不在这 14.9 万条里，单独列在表后。

| 来源 | 条数（21:44 以来） | 判断 |
|---|---|---|
| `coreaudiod` | 57,824 | 几乎全是 `HALS_IOThread.mm Failed to start the workgroup with code: -1 - Operation not supported`，约每秒 70 条，说明内核不支持音频线程的 workgroup。上游没有相关 Issue，对音频的实际影响没有核实 |
| `cfprefsd` | 16,058 | `Couldn't open <private> due to No such file or directory`，噪音 |
| `dasd` | 7,559 | 缺少 powerlog 数据库文件 `CurrentBackgroundProcessingDB.BGSQL`，噪音 |
| `WindowServer` | 6,637 | CoreAnimation 渲染上下文 pid 不匹配、`hid_event_callback: Invalid event type`、ICC 色彩矩阵/曲线和环境亮度设置失败 |
| `audiomxd` | 6,498 | 蓝牙音频路由报 `No user logged in`，噪音 |
| `kernel` | 19,170 | 其中 16,222 条是 IOSurface 的 `buffer->fClientTask not found`；814 条是 `host_statistics64() count is larger than expected`，日志里说多半是 sysmond 的 bug |

**默认级别日志刷屏：`Sm8750Video` 故障快照。** UU 远程推流时触发 H.264 硬件编码，`pump()` 每轮都打两行故障快照（`valid 0`），每秒 120–175 次。到 22:27 一共 150,297 次快照，没有一次是真故障。已提交 #211，详见 `../video-encode/`。

## 守护进程反复退出

| 服务 | 运行次数 | 最后退出码 | 上游 |
|---|---|---|---|
| `com.apple.security.xprotectd` | 97 | 1 | #168 |
| `com.apple.mobileactivationd` | 97 | 78 (EX_CONFIG) | 没有相关 Issue，在非 Apple 硬件上可能本来就这样 |

## 诊断报告

- **Safari 卡顿（`.spin`）**：开机 132 秒时，Safari 对 HID 输入事件的响应慢了 3.46 秒，应该是开机初期负载高。
- **关机卡顿（`shutdownStall`）**：21:39，`spindump -i` 能直接解出来，不需要 root。卡住的进程有：
  - `com.apple.DriverKit-IOUserDockChannelSerial`
  - `duetexpertd`
  - 项目自带的 GPU 监视脚本 `perl - --watch --start-gpu`（PID 27）
  - launchd 的关机卡顿任务，它在等 spindump 结束
- 另有几份早于安装时间的报告：JetsamEvent、autobugcapture 的 .diag、`iconservicesagent` 的 .ips。它们的时间戳可能来自时钟偏差或镜像构建，没有展开分析。

## CPU（`top -l 2` 第二个采样）

| 状态 | `kernel_task` | WindowServer | UURemoteServer |
|---|---|---|---|
| UU 推流中 | 46–109% | 39–180% | 15–41% |
| UU 断开 | 9–11% | 42–49% | 约 0.3% |
| 屏幕共享标准模式连接中 | 6–19% | 10–150% | —（`screensharingd` 操作时 20–90%） |

## 远程桌面对照实验（结论在 `../video-encode/`）

- **UU 远程**：开关 3 次，每次一连上就刷故障快照，断开立刻归零。UU 推流用的是 H.264（avc1）硬件编码。
- **屏幕共享标准模式**：用软件 DCT 编码（codec 1011），不刷日志。
- **屏幕共享高性能模式**：要 `HEVC_Main444_AutoLevel`，编码器返回 -12902，黑屏。已提交 #210。这块 VPU 本身就不能做 HEVC 4:4:4 编码。

## 用过的只读命令

```sh
/usr/bin/log show --start "2026-12-12 21:44:00" --style compact --predicate 'messageType == error OR messageType == fault'
/usr/bin/log show --last 30s --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "V3 fault snapshot"' | tail -n +2 | wc -l
launchctl print system/com.apple.security.xprotectd | grep -E 'runs =|last exit'
spindump -i /Library/Logs/DiagnosticReports/<file>.shutdownStall -o /tmp/stall.txt
top -l 2 -s 3 -o cpu -n 8 -stats pid,command,cpu
```

## 待办

- erhai 账号还在用默认密码，屏幕共享也开着，局域网里能连 5900 端口。应该改密码（`passwd`），或者关掉屏幕共享。
- UU 远程请求低延迟码率控制时，系统报 `Low latency RC mode requires hardware encoder`，UU 退回普通码率控制。原因没查清，还没报告给上游。
