#!/bin/bash
# 重装 macOS 后恢复平板上的设置。在平板上以日常账户运行，可以重复运行。用法见 README.md。
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f '/Library/Application Support/onepluspad-2pro-macos/VERSION' ]; then
  echo "这台机器不是装了本项目的平板，没有改动任何设置" >&2
  exit 1
fi

echo "== SSH 密钥"
keys=../tablet-erhai
if [ ! -f "$keys/authorized_keys" ]; then
  echo "找不到 $PWD/$keys，要和这个目录一起从 Mac 的 ~/.ssh 拷过来；没有改动任何设置" >&2
  exit 1
fi
mkdir -p ~/.ssh
chmod 700 ~/.ssh
for file in authorized_keys id_dsa id_rsa_nopassword; do
  if [ -e ~/.ssh/$file ]; then
    cmp -s "$keys/$file" ~/.ssh/$file || echo "~/.ssh/$file 已存在而且内容不同，保留原来的"
  else
    cp "$keys/$file" ~/.ssh/$file
  fi
  chmod 600 ~/.ssh/$file
done

echo "== 免密 sudo（第一次运行要输入登录密码）"
user=$(id -un)
rule=$(mktemp)
echo "$user ALL=(ALL) NOPASSWD: ALL" > "$rule"
/usr/sbin/visudo -cf "$rule"
sudo install -o root -g wheel -m 0440 "$rule" "/etc/sudoers.d/$user"
rm -f "$rule"
sudo /usr/sbin/visudo -c

echo "== 屏幕共享：关闭高性能模式（#210）"
sudo defaults write /Library/Preferences/com.apple.ScreenSharingServer hostSettings \
  -dict-add preventHighPerformanceConnections -bool true

echo "== 睡眠：接电源时不休眠，10 分钟后只关屏幕"
sudo pmset -c sleep 0 displaysleep 10

echo "== 核对"
ssh-keygen -lf ~/.ssh/authorized_keys
sudo -k
sudo -n true && echo "免密 sudo 可用"
defaults read /Library/Preferences/com.apple.ScreenSharingServer hostSettings
pmset -g custom
