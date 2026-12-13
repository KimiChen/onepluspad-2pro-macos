# 重装 macOS 后恢复平板设置

只重装 macOS（`--keep-android-linux`）会清空 macOS 里的文件和设置。这里保存了 2026-12-13 在 0.9.1 上恢复过的几项，下次重装后运行一次脚本就行。

| 设置 | 内容 |
|---|---|
| SSH 密钥 | 把 `authorized_keys`、`id_dsa`、`id_rsa_nopassword` 放回 `~/.ssh`，权限设为仅自己可读；已有的文件不覆盖 |
| 免密 sudo | `/etc/sudoers.d/erhai`：`erhai ALL=(ALL) NOPASSWD: ALL` |
| 屏幕共享 | `com.apple.ScreenSharingServer` 的 `preventHighPerformanceConnections` 设为真，关闭高性能模式，避免黑屏（[#210](https://github.com/yzddmr6/onepluspad-2pro-macos/issues/210)） |
| 睡眠 | 接电源时不休眠，10 分钟后只关屏幕。用电池时不改 |

## 密钥文件

三个密钥文件**不提交到 git**，只保存在这台 Mac 的 `~/.ssh/tablet-erhai/`（2026-12-13 从平板拷来）。换 Mac 或清理 `~/.ssh` 前要另外备份；平板上的密钥有改动时，也要重新拷一份到这里。

## 用法

1. 在平板上连好 Wi‑Fi，打开「远程登录」。
2. 在平板的终端里运行 `passwd`，改掉公开的默认密码。**这一步要先做**：有了免密 sudo，知道密码的人登录后就能完全控制平板。
3. 在 Mac 上、仓库根目录下运行（地址变了就换成新的）：

   ```sh
   ssh-keygen -R 10.0.22.120
   scp -r local/tablet-setup ~/.ssh/tablet-erhai erhai@10.0.22.120:
   ssh -t erhai@10.0.22.120 'bash tablet-setup/setup.sh; rm -r tablet-setup tablet-erhai'
   ```

   重装后平板的主机密钥会变，第一条命令删掉旧的记录。最后会删掉拷到平板主目录的两个临时目录，所以脚本中途失败时，要从 `scp` 那一步重来。连接时和第一次用 `sudo` 时要输入登录密码，之后就不用了。
4. 断开正在用的屏幕共享，重新连接后新设置才生效。

## 注意

- 按电源键仍会让平板休眠并断网，接着电源也一样。
- Wi‑Fi、UU 远程和登录密码不在脚本里，要手动设置。
- `tools/install update` 不清空 macOS，升级后一般不用再运行。
