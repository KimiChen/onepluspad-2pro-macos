# OPD2413 在 A 槽只读检测时，四个 vbmeta 分区类型 GUID 与 v0.8.1 预设成对相反

## 环境

- 国行 OnePlus Pad 2 Pro，512 GB 存储，16 GB 内存，原厂 Android 布局，暂未安装 macOS 或 Linux。
- ColorOS `OPD2413_16.0.10.600(CN01)`，构建号 `OPD2413_11.C.35_1350_202609120016`。
- 主机为 Apple Silicon Mac。RAM 安装器在 x86_64 Linux 上用 v0.8.1（`38402cfe6c13f6b12df8ea68de5b5f62a873fa26`）构建，未改源码。
- 目标为首次安装，仅 macOS。失败发生在独立的只读 inspect 阶段。

## 已观察到的过程

1. 解锁 Bootloader 后正常运行 Android，起初 `current-slot=b`、`slot-unbootable:a=yes`、`slot-successful:a=yes`，B 可启动且成功，`snapshot-update-status=none`。
2. 在 bootloader fastboot 通过 `--set-active=a` 切到 A，未启动 A 槽 Android。此时 `current-slot=a`、`slot-unbootable:a=no`、`slot-successful:a=no`、`slot-retry-count:a=7`。
3. 原版 `tools/install inspect` 使用项目 RAM 安装器启动成功，设备身份校验通过，随后在 `tools/installer/layout.py` 的 `validate()` 处停止。

```text
ValueError: Protected partition 6 differs from the supported layout
```

4. 回到 bootloader 后仍处于 A 槽，再次临时启动同一 RAM 安装器。macOS 自动选择串口时短暂报 ioreg 错误，按设备串口重新连接后，原项目 `wait_ram_session()` 再次调用 `validate()`，得到相同错误。两次读取的受保护分区差异相同。
5. 未执行安装、擦除、手工改表或 OTA，也未调整校验条件。已恢复 B 槽，Android 正常启动。

## 分区对比

实测共 124196864 个 4096 字节扇区，最后可用 LBA 为 124196858，共 15 个分区。与 `boards/erhai/board.toml` 对比，前 14 个受保护分区的编号、名称、起止 LBA 一致。仅以下四个分区的类型 GUID 不同。这里列的是分区类型，不含设备特有的 GUID。

| 编号 | 分区 | 项目预设类型 | A 槽实测类型 |
|---|---|---|---|
| 6 | `vbmeta_system_a` | `1344859D-3A6A-4C14-A316-9E696B3A5400` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` |
| 7 | `vbmeta_system_b` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` | `1344859D-3A6A-4C14-A316-9E696B3A5400` |
| 8 | `vbmeta_vendor_a` | `5A33B410-CD1F-4987-A6F3-1E6282A671D1` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` |
| 9 | `vbmeta_vendor_b` | `FE3AB853-5B66-4D4A-BF85-8D90AF1C2C4A` | `5A33B410-CD1F-4987-A6F3-1E6282A671D1` |

## 希望维护者确认

这种排列是否属于 OPD2413 C.35 的正常槽位切换行为？v0.8.1 是否有受支持的处理方式，可以在保留全部受保护分区及原始类型 GUID 的情况下完成只读检查与仅 macOS 安装？目前没有切换前的完整 GPT 类型记录，尚不能判断差异是否由切槽引起。

参考 [布局校验](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/tools/installer/layout.py) 和 [板级配置](https://github.com/yzddmr6/onepluspad-2pro-macos/blob/v0.8.1/boards/erhai/board.toml)。
