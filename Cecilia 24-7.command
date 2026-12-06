#!/bin/zsh

LABEL="com.cecilia.discordbot"
DOMAIN="gui/$(/usr/bin/id -u)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

if [[ ! -f "$PLIST" ]]; then
  echo "Chưa cài dịch vụ Cecilia 24/7."
  read -k 1 "?Nhấn phím bất kỳ để đóng..."
  exit 1
fi

if /bin/launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1; then
  echo "Cecilia 24/7 đã được bật; launchd đang quản lý bot."
else
  if /bin/launchctl bootstrap "$DOMAIN" "$PLIST"; then
    echo "Đã bật Cecilia 24/7. Bot tự chạy khi bạn đăng nhập Mac."
  else
    echo "Không bật được dịch vụ. Kiểm tra file: $PLIST"
    read -k 1 "?Nhấn phím bất kỳ để đóng..."
    exit 1
  fi
fi

read -k 1 "?Nhấn phím bất kỳ để đóng..."
