# 从 0.9.1 升级到 0.10.1（2026-12-14）

这次用 `tools/install update` 从 0.9.1 升到 0.10.1，只换了 ESP 上的启动组件。分区表、系统盘、NVRAM 和 Android 都没写，macOS 上的文件和设置也都保留。升级后已进桌面。

- **源码**：上游标签 `v0.10.1`，提交 `5c7882b42bf1229ce285d9f3b685d128a2216b25`。克隆到新目录 `$WORK/erhai-v0.10.1/src`，没有动已有的仓库。
- **安装包**：已在构建主机上打好，位置是 `BUILD_HOST:/root/onepluspad-2pro-v0.10.1/output/bundle-android-macos`，约 22 GiB。构建不在这次的记录里，所以没有构建日志。
- **安装主机**：Apple M4 Mac mini，Python 3.15.2，fastboot 37.0.1。

## 为什么可以用 update

`update` 只在新安装包的系统盘和已装的一样时才肯执行。下表对比预览读到的已装 `VERSION` 和 0.10.1 的 `install.json`：

| 字段 | 已装 0.9.1 | 0.10.1 安装包 |
|---|---|---|
| `disk_bytes` | 475611004928 | 475611004928 |
| `root_code_sha256` | `c1b49392…88934` | 相同 |
| `root_inputs_sha256` | `80b697d5…f5e0` | 相同 |
| `memory_sha256` | `0da92c1d…ac72` | 相同 |
| `project_sha256` | `2be02065…074f` | `d02a44cf…a7f2` |

只有 `project_sha256` 不同。它是 `BOOT.BIN` 里项目映像的标识，`update` 本来就要换它。上游更新日志也写明，0.10.1 可以从 `0.8.2`、`0.9.x` 或 `0.10.0` 直接 `update`。

另外，`stage0.bin` 和 `uefi-esp.img` 和 0.9.1 安装包完全相同，所以这次 `boot_a` 不需要重挂。

## 安装包核对

- 用 `umask 077` 把安装包 scp 到 `$WORK/opd2413-install/bundle-android-macos-0.10.1`，时间是 20:11:39–20:15:04，用时 3 分 25 秒。
- `install.json` 的 SHA-256 是 `056100838a80437724e15d0ecbf10a21134d90a6d2c81434a61bd9f2fdf079d5`，和设备主人给的一致。
- 用 `tools/verify_bundle.py` 核对 `files` 里的 10 个文件：大小和 SHA-256 全部一致，目录里也没有清单以外的文件。

## fastboot 卡住：前面板 USB 口

| 接法 | Mac 看到的 USB 路径 | `fastboot -s SERIAL getvar product` |
|---|---|---|
| Mac mini 前面板 USB‑C | 控制器 → Apple 内部集线器（`05ac:800b` USB2 Hub，480 Mb/s）→ 平板（`18d1:d00d`） | 30 秒内没有任何输出，被 `timeout` 终止，退出码 124 |
| Mac mini 背面雷雳口 | 控制器 → 平板，中间没有集线器 | 0.007 秒返回 `product: sun` |

这说明前面板口那次 USB 枚举是成功的，平板也确实在 fastboot 模式（`18d1:d00d` 就是 fastboot 的标识），卡住的是 fastboot 协议本身。M4 Mac mini 前面板的 USB‑C 口在机身内部经过一层 Apple 集线器，背面的雷雳口才是直接连到控制器的。

此前在另一台 Intel Mac 上，fastboot 也多次卡住，好在没有写入任何内容。那次可能是同样的原因（集线器或扩展坞），但没有验证。

**结论：在这台 Mac mini 上刷机，平板要接背面的雷雳口。** 超时那次之后，平板要重新进一次 Fastboot。

## 预览和执行

```sh
cd $WORK/erhai-v0.10.1/src
python3 tools/install update --serial SERIAL \
  --bundle $WORK/opd2413-install/bundle-android-macos-0.10.1 \
  --work $WORK/opd2413-install/work-update-0101
# 预览通过后：
caffeinate -dims python3 tools/install update --serial SERIAL \
  --bundle $WORK/opd2413-install/bundle-android-macos-0.10.1 \
  --work $WORK/opd2413-install/work-update-0101 --execute
```

**预览**（20:18:14–20:18:39，25 秒）的过程：
1. 用 `fastboot boot` 临时启动安装包里的 RAM 安装环境 `installer.img`。
2. 读取分区表和已装的 `VERSION`，列出计划。
3. 回到 fastboot。

用 `tools/check_preview.py` 核对了 4 个条件：

| 条件 | 结果 |
|---|---|
| 退出码 0，结尾是 `Returned to fastboot without issuing storage write commands.` | 满足 |
| 已装 0.9.1，候选 0.10.1 | 满足 |
| `disk_bytes`、`root_code_sha256`、`root_inputs_sha256` 和 `install.json` 一致 | 满足 |
| 计划里没有擦除、改分区表，也不写 `macos` 系统盘分区 | 满足。计划只涉及 `/dev/sda16`（`macos_esp`），以及读取 `boot_a` |

**执行**（20:19:05–20:20:13，68 秒），按顺序：
1. 读出 `boot_a` 并算哈希。它已经带着同样的 Stage 0 和板级 UEFI，所以**没有重写**。
2. 把 ESP 上旧的 `BOOT.BIN` 和 `VERSION` 备份到 `work-update-0101/update-backup/20261214T121924Z/`。这两个文件的哈希和 0.9.1 安装包里的相同。
3. 把旧的 `BOOT.BIN` 轮转成 `BOOT.PREV.BIN`，再写入新的 `BOOT.BIN`，并换上新的 `VERSION`。每一步都是先写 `.NEW`，`sync` 之后再改名。
4. 下面几项没有写：
   - `UniXNU.efi`：和已装的相同。
   - 传感器校准包：已经存在，不再重新生成。
   - `unixnu.toml`：保留原样。
5. 日志最后是 `ESP boot components updated. boot_a, Root and Data were not written.`，之后安装器执行 `fastboot reboot`，平板重启进 0.10.1。

日志里没有任何回滚。设备主人确认平板已进桌面。

**回退办法**：如果新版本连续启动失败，启动守卫会自动退回 `BOOT.PREV.BIN`（即 0.9.1），并停在菜单。也可以用 0.9.1 的安装包再运行一次 `update`，把版本换回去。

## 升级之后

- `update` 不动系统盘和 NVRAM（日志写明 `Root and Data were not written`），所以 0.9.1 上做过的设置都还在，比如 Wi‑Fi、SSH 和账号密码。这一点和 0.9.1 那次只重装 macOS 不同。我没有登录平板去核对。
- 0.10.0 把内部驱动、启动参数、sysctl 和 USB 调试标识，从 `Piano*` / `piano-*` 统一改成了 `Sm8750*` / `sm8750-*` 和 `Erhai*` / `erhai-*`，旧名字不再兼容。`local/` 里只有 `install/unixnu-trial.toml` 用了旧名字 `piano-reset-after`，它是 0.8.1 的历史记录，现在对应的是 `erhai-reset-after`。测量脚本没有用到旧名字。
- 以后的版本，只要 `root_code_sha256`、`root_inputs_sha256` 和 `disk_bytes` 不变，就可以照这次的做法继续用 `update`。

## 文件

| 文件 | 内容 |
|---|---|
| `install/preview-update-0101.log` | 只读预览的完整输出 |
| `install/update-0101.log` | `--execute` 的完整输出 |
| `install/bundle-0.10.1-install.json` | 0.10.1 安装包的清单，只有哈希和大小，不含 Apple 文件 |
| `tools/verify_bundle.py` | 按 `install.json` 核对安装包里每个文件的大小和 SHA-256：`python3 -I tools/verify_bundle.py /path/to/bundle` |
| `tools/check_preview.py` | 按 `install.json` 核对 `update` 预览日志的 4 个条件：`python3 -I tools/check_preview.py preview.log /path/to/bundle/install.json` |

安装包本身、`work-update-0101/` 里的备份（含 Apple 文件），都留在本机 `$WORK/opd2413-install/`，没有放进来。

## 脱敏

| 原内容 | 替换为 |
|---|---|
| 设备序列号 | `SERIAL` |
| 本机工作目录 | `$WORK` |
| macOS 的临时目录 `/var/folders/…/T/` | `$TMPDIR/` |
| 构建主机地址 | `BUILD_HOST` |

`update` 的日志里没有磁盘 GUID 和分区唯一 GUID。我也按设备 GUID 清单扫过，确实没有。
