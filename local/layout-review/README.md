# 本地复核说明

[兼容性报告](OPD2413-compatibility.md)包含可供维护者审阅的文字。原始串口记录、设备内存表、系统镜像和备份应保留在本地。当前只生成了本地文件，未提交 Issue。

## 如何复核

在本目录执行以下命令。需要 Python 3.11 或以上版本以及项目测试所需的主机工具。脚本从上一级的 `src` 加载 v0.8.1 的项目测试，读取同级的 [脱敏布局差异](../slot-a-layout-check.json)，使用项目的模拟 fastboot 和模拟串口。无需连接平板或构建机。

```sh
python3 -B offline_review.py
```

脚本将测试日志输出到标准错误流，将汇总 JSON 输出到标准输出。保留的本次结果见 [results.json](results.json) 和 [model-tests.txt](model-tests.txt)。`upstream-tests.txt` 是先前独立运行的 6 项基线测试，已包含在最终每组 8 项原项目测试中，不重复计数。

## 如何理解结果

- 两套独立配置分别固定所有受保护分区的预期值。枚举仅限 3 种已知类型的 81 种有序组合。匹配结果验证模型按预期工作，不能证明这种分区表适用于实机。
- 原版在读取第 6 项时停止。模拟用例为第 15 项等未确认字段沿用项目默认值。默认 16 GiB userdata 和用于检查容量的示例镜像大小不代表用户已选定分区尺寸。
- 模拟恢复由项目的虚拟串口处理。写入检查沿用 `Acceptance.writes()` 覆盖的命令范围，包括 fastboot 刷入、擦除、GPT 写入和读写挂载等。备份后类型排列变化的测试仅在模拟连接时使用变化后的配置，以单独触发续装及恢复中的相等性检查。
- 本目录没有可供刷入的镜像。设备上次已从 B 槽正常进入 Android。等待明确适配和恢复依据期间，保留当前状态。

## 新增的本机只读核验

[参考摘要](c35-reference.json)来自已验签的本机 C.35 原厂包。[提取程序](ota_reference.py)复核整个 ZIP 的 SHA-256，按 [AOSP 清单定义](https://android.googlesource.com/platform/system/update_engine/+/refs/heads/main/update_metadata.proto)读取六项分区镜像的字节数及摘要。该包标有 `partial_update`，无法据此保证系统能恢复。A 槽启动组件比对仅涵盖与原厂包长度相同的 `boot_a`、`init_boot_a` 和 `vendor_boot_a`。其余镜像不用于推断整个分区的字节内容。

[分区校验](gpt_evidence.py)按 [UEFI GPT 结构](https://github.com/tianocore/edk2/blob/master/MdePkg/Include/Uefi/UefiGpt.h)核对主表和备份的头、分区数组、CRC32、实测扇区范围及原安装器报告。固定仅用于这台 512 GB 设备实测的 32 个 GPT 条目槽位和 15 个在用分区。[会话检查](inspect_evidence.py)自身不会选择槽位、启动镜像或写入存储。只有已有的原项目只读会话且设备身份、挂载状态、磁盘只读位和已知布局均符合预期，才继续取得启动组件和内存摘要。结果保留原版拒绝原因，无安装授权。

在此目录可离线复核 [16 项测试结果](diagnostic-tests.txt)。测试用例不接触平板。

```sh
python3 -B -m unittest -v test_gpt_evidence test_inspect_evidence
```

[构建包核验](check_bundle.py)按 v0.8.1 核对私有安装包和构建机上记录的清单哈希。脚本仅检查本地文件。通过核验也必须在设备上另行通过原版分区检查与安装预览。

submitted https://github.com/yzddmr6/onepluspad-2pro-macos/issues/209 on 2026-12-12 21:40
