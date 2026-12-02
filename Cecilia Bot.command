#!/bin/zsh

# Sửa số phút chạy bot tại đây. 0 nghĩa là chạy đến khi dừng thủ công.
ONLINE_MINUTES=180

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$PROJECT_DIR/.venv/bin/python"
LOCK_DIR="$PROJECT_DIR/.cecilia-bot.lock"

cd "$PROJECT_DIR" || exit 1
if [[ ! -x "$PYTHON" ]]; then
  echo "Không tìm thấy Python của môi trường bot: $PYTHON"
  read -k 1 "?Nhấn phím bất kỳ để đóng..."
  exit 1
fi
if [[ "$ONLINE_MINUTES" != <-> ]]; then
  echo "ONLINE_MINUTES phải là số nguyên không âm."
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

if (( ONLINE_MINUTES == 0 )); then
  echo "Cecilia đang chạy liên tục. Đóng cửa sổ này để dừng bot."
  wait "$BOT_PID"
else
  echo "Cecilia sẽ chạy tối đa $ONLINE_MINUTES phút."
  DEADLINE=$(( ONLINE_MINUTES * 60 ))
  ELAPSED=0
  while kill -0 "$BOT_PID" 2>/dev/null && (( ELAPSED < DEADLINE )); do
    sleep 1
    (( ELAPSED++ ))
  done
  if kill -0 "$BOT_PID" 2>/dev/null; then
    echo "Đã hết thời gian online; đang dừng bot."
    kill -TERM "$BOT_PID" 2>/dev/null
  fi
  wait "$BOT_PID"
fi
