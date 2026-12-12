### 启动菜单与安装器

请问 OPD2413 选择 A 槽后，下面两对类型 GUID 同时对调是否属于已知的原厂布局？在不改动受保护分区的前提下，有没有受支持的方式完成纯 macOS 首次安装预览，并保留回退能力？

### 环境与复现

- 国行 OPD2413，16 GB RAM、512 GB 存储，ColorOS `OPD2413_16.0.10.600(CN01)`，C.35。Apple Silicon Mac 经 USB 连接。原厂 15 分区布局，未安装过本项目。
- 原项目 v0.8.1，提交 `38402cfe6c13f6b12df8ea68de5b5f62a873fa26`。未改源码。失败发生在安装前，尚无 macOS 内的 `ioreg` 输出。
- B 槽能正常启动。Bootloader 已解锁，快照状态为 `none`。进入 bootloader fastboot 选择 A，核对 `current-slot=a`、`is-userspace=no`、`unlocked=yes`。未尝试启动 A 槽 Android。
- 用原项目 `tools/install inspect` 临时启动 RAM 安装器。重复读取时均在 `layout.validate` 的第 6 项停止，尚未产生安装计划。检查后已选回 B，Android 正常。未手改 GPT、刷写镜像或安装 OTA。

### 只读诊断

主备 GPT 表头和分区数组的 CRC32 均通过，两份分区数组相同。共 124196864 个 4096 字节扇区，最后可用 LBA 124196858。表头声明 32 个条目，每项 128 字节，使用其中 15 项。受保护的前 14 项编号、名称、起止 LBA 与板级配置一致。只在以下位置发现类型差异。表内为类型 GUID 的前八位。

| 分区 | v0.8.1 预设 | 选择 A 后读取 |
|---|---|---|
| 6 `vbmeta_system_a` | `1344859D` | `FE3AB853` |
| 7 `vbmeta_system_b` | `FE3AB853` | `1344859D` |
| 8 `vbmeta_vendor_a` | `5A33B410` | `FE3AB853` |
| 9 `vbmeta_vendor_b` | `FE3AB853` | `5A33B410` |

缺少切槽前的完整 GPT，无法判断差异的来源。另有一项恢复方面的疑问，`boot_a`、`init_boot_a` 和 `vendor_boot_a` 与已验签 C.35 OTA 包中对应目标镜像长度一致但摘要均不同。该包标有 `partial_update=true`。这是否影响仅 macOS 布局首次安装时备份的可恢复性？

原 v0.8.1 安装器配合相同安装包和模拟设备，标准布局可生成只读预览，仅将上述四项类型换成实测排列即复现错误。源码对比显示 v0.8.2 的这段检查及板级配置相同，未在实机上尝试 v0.8.2。

### 诊断日志

已移除设备序列号、个人目录与主机信息。无附件或系统二进制文件。

```text
HOST fastboot -s DEVICE getvar current-slot
current-slot: a
Finished. Total time: 0.009s
HOST fastboot -s DEVICE getvar is-userspace
is-userspace: no
Finished. Total time: 0.008s
HOST fastboot -s DEVICE getvar unlocked
unlocked: yes
Finished. Total time: 0.007s
HOST fastboot -s DEVICE boot WORK/artifacts/installer.img
Sending 'boot.img' (98304 KB)                      OKAY [  2.262s]
Booting                                            OKAY [  0.290s]
Finished. Total time: 2.587s
SERIAL installer-device inspect
Traceback (most recent call last):
  File "WORK/src/tools/install", line 10, in <module>
    cli()
    ~~~^^
  File "WORK/src/tools/installer/main.py", line 1197, in cli
    app.connect()
    ~~~~~~~~~~~^^
  File "WORK/src/tools/installer/main.py", line 155, in connect
    self.wait_ram_session(timeout=timeout)
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "WORK/src/tools/installer/main.py", line 174, in wait_ram_session
    self.existing = validate(self.table)
                    ~~~~~~~~^^^^^^^^^^^^
  File "WORK/src/tools/installer/layout.py", line 113, in validate
    need((part.number, part.first, part.last, part.name, part.kind) ==
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
         (fixed['number'], fixed['first'], fixed['last'], fixed['name'], fixed['type']),
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
         f'Protected partition {part.number} differs from the supported layout')
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "WORK/src/tools/installer/layout.py", line 41, in need
    raise ValueError(message)
ValueError: Protected partition 6 differs from the supported layout
```
