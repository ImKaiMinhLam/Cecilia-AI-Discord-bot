#!/bin/zsh

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$PROJECT_DIR/.venv/bin/python"
LOCK_DIR="$PROJECT_DIR/.cecilia-bot.lock"

cd "$PROJECT_DIR" || exit 1
if /bin/launchctl print "gui/$(/usr/bin/id -u)/com.cecilia.discordbot" >/dev/null 2>&1; then
  echo "Cecilia đang được dịch vụ chạy nền 24/7 quản lý. Dùng Stop Cecilia 24-7.command để dừng."
  read -k 1 "?Nhấn phím bất kỳ để đóng..."
  exit 0
fi
if [[ ! -x "$PYTHON" ]]; then
  echo "Không tìm thấy Python của môi trường bot: $PYTHON"
  read -k 1 "?Nhấn phím bất kỳ để đóng..."
  exit 1
fi
if [[ -d "$LOCK_DIR" ]]; then
  OLD_PID="$(cat "$LOCK_DIR/bot_pid" 2>/dev/null)"
  OLD_COMMAND=""
  if [[ "$OLD_PID" == <-> ]]; then
    OLD_COMMAND="$(ps -p "$OLD_PID" -o command= 2>/dev/null)"
  fi
  if [[ "$OLD_COMMAND" == *"bot.py"* ]]; then
    echo "Cecilia đã chạy (PID $OLD_PID). Không khởi chạy bản thứ hai."
    read -k 1 "?Nhấn phím bất kỳ để đóng..."
    exit 0
  fi
  rm -f "$LOCK_DIR/bot_pid"
  rmdir "$LOCK_DIR" 2>/dev/null
fi

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "Không lấy được khoá chạy bot. Kiểm tra thư mục $LOCK_DIR."
  read -k 1 "?Nhấn phím bất kỳ để đóng..."
  exit 1
fi

"$PYTHON" -u bot.py &
BOT_PID=$!
echo "$BOT_PID" > "$LOCK_DIR/bot_pid"

cleanup() {
  if kill -0 "$BOT_PID" 2>/dev/null; then
    kill -TERM "$BOT_PID" 2>/dev/null
  fi
  wait "$BOT_PID" 2>/dev/null
  rm -f "$LOCK_DIR/bot_pid"
  rmdir "$LOCK_DIR" 2>/dev/null
}
trap cleanup EXIT
trap 'exit 0' INT TERM

echo "Cecilia đang chạy. Đóng cửa sổ Terminal này để dừng bot."
wait "$BOT_PID"
