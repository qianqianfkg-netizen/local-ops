#!/bin/bash
# 快速停止 local-ops（总控台）。
# 双击运行；只结束「本目录 + 当前用户」的总控台进程，不会影响
# 启动台里已经运行的其他服务，也不会碰其他用户或其他项目的进程。
set -u
umask 077
cd "$(dirname "$0")" || exit 1

# 找出本目录下由 python 运行的 server.py 进程（排除重启 helper）。
find_pids() {
  ps -axo pid=,uid=,args= 2>/dev/null | awk -v uid="$(id -u)" '
    $2 == uid && $0 ~ /server\.py/ && $0 !~ /--restart-helper/ {
      line = $0
      sub(/^[[:space:]]*[0-9]+[[:space:]]+[0-9]+[[:space:]]+/, "", line)
      if (line ~ /(^|[[:space:]])(python3?|[^[:space:]]*python[^[:space:]]*)([[:space:]]|$)/) {
        print $1
      }
    }'
}

PIDS="$(find_pids)"
if [ -z "$PIDS" ]; then
  echo "没有正在运行的总控台（本目录）。"
  exit 0
fi

# 再用 cwd 过滤，确保只停止本项目的实例（而非别处同名 server.py）。
MATCHED=""
for pid in $PIDS; do
  cwd="$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | head -1)"
  if [ "$cwd" = "$PWD" ] || [ "$(cd "$cwd" 2>/dev/null && pwd -P)" = "$(pwd -P)" ]; then
    MATCHED="$MATCHED $pid"
  fi
done

if [ -z "$MATCHED" ]; then
  echo "没有正在运行的总控台（本目录）。"
  exit 0
fi

echo "正在停止总控台进程：$MATCHED"
# shellcheck disable=SC2086
kill -TERM $MATCHED 2>/dev/null || true

# 最多等待 8 秒，确认进程退出。
for _ in $(seq 1 80); do
  ALIVE=""
  for pid in $MATCHED; do
    if kill -0 "$pid" 2>/dev/null; then
      ALIVE="$ALIVE $pid"
    fi
  done
  if [ -z "$ALIVE" ]; then
    echo "总控台已停止。启动台里运行的服务不受影响。"
    exit 0
  fi
  sleep 0.1
done

echo "以下 PID 未在 8 秒内退出，可手动结束：$ALIVE" >&2
exit 1
