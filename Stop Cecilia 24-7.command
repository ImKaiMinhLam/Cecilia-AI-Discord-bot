#!/bin/zsh

LABEL="com.cecilia.discordbot"
DOMAIN="gui/$(/usr/bin/id -u)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

if /bin/launchctl bootout "$DOMAIN" "$PLIST" 2>/dev/null; then
  echo "Đã dừng dịch vụ Cecilia 24/7."
else
  echo "Dịch vụ Cecilia 24/7 hiện không chạy."
fi

read -k 1 "?Nhấn phím bất kỳ để đóng..."
