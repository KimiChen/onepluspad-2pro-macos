# OPD2413 纯 macOS 构建与实机检查

2026 年 12 月 12 日，国行 OPD2413，512 GB 存储，16 GB 物理内存。

**安装包已完成，设备安装被原版分区检查拦截。** 平板已从 B 槽启动至 ColorOS C.35。`sys.boot_completed=1`，Bootloader 仍解锁。本轮未安装 OTA、未启动 A 槽 Android、未手改 GPT、未刷入 macOS、未擦除数据。

## 构建产物

| 项目 | 结果 |
|---|---|
| 项目 | v0.8.1，提交 `38402cfe6c13f6b12df8ea68de5b5f62a873fa26`，原源码未改动 |
| 构建机 | `BUILD_HOST` |
| 完整包 | `/root/onepluspad-2pro-v0.8.1-HbNOW3IP/output/bundle-macos` |
| 完整包大小 | 约 22.21 GiB，含清单与 10 个文件 |
| 构建布局 | 仅 macOS，124196864 个逻辑扇区，userdata 保留 16 GiB，ESP 1 GiB，NVRAM 8 MiB |
| macOS 分区 | 475625664512 字节，约 442.96 GiB |
| 内部系统盘 | 453578 MiB，475611004928 字节 |
| 清单 SHA-256 | `1f3a1cfc60c9947be4868468208544d5e3be129e6d57a0929f53c5a24a099d1c` |

原构建子会话使用项目的分步构建流程完成。链接器阶段使用临时非 root 身份，系统卷阶段使用原构建账户，临时身份与项目权限已复原。两个 APFS 容器、全部清单文件、内存表、系统盘内部 GPT、稀疏映像和启动配置均通过复验。Mac 上只有检查所需的清单、版本和小型 RAM 镜像，完整安装包保留在构建机私有目录。为腾出空间转存的加密下载缓存已在复验后清理，构建机保留解密映像和 SDK、KDK。

## 实机结果与下一步

原版检查在第 6 项终止。主备 GPT 的 CRC、数组和读出结果一致。第 6–9 项的类型 GUID 同时成对交换。A 槽三项原厂启动组件与 C.35 包对应镜像等长但摘要不同，不能视为一份已经验证可恢复的 C.35 备份。此次没有正式安装工作目录或恢复备份。

建议保留目前可启动的 B 槽。先核实该类型排列的兼容方式和可用恢复方案，再以支持该布局的安装器重新只读检查，生成正式安装预览。当前容量是构建参数，不能代替实机预览。全新安装需要另行明确确认清除所有系统的用户数据。

- [完整安装包复验结果](verify-bundle.json)
- [安装包清单](install.json)
- [两份 GPT 的表头摘要](inspect-8erzmgau/header-summary.json)
- [实机对照结果](inspect-irtnwtqv/report.json)
- [脱敏兼容性报告](../layout-review/OPD2413-compatibility.md)
- [离线诊断检查](../layout-review/diagnostic-tests.txt)

