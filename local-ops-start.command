#!/bin/bash
# 快速启动 local-ops（总控台）。
# 双击运行；行为与 start.command 一致：若总控台已在运行，给出
# 「打开控制台 / 重新启动」选择，而不是盲目起第二个实例。
set -u
umask 077
cd "$(dirname "$0")"

# 按「明确版本名 → 常见安装位置 → python3」顺序挑第一个 3.12+ 解释器。
find_python_312() {
  local candidate
  for candidate in \
    "$(command -v python3.13 2>/dev/null)" \
    "$(command -v python3.12 2>/dev/null)" \
    "$HOME/.local/bin/python3.13" \
    "$HOME/.local/bin/python3.12" \
    "/opt/homebrew/bin/python3.13" \
    "/opt/homebrew/bin/python3.12" \
    "/usr/local/bin/python3.13" \
    "/usr/local/bin/python3.12" \
    "$(command -v python3 2>/dev/null)"; do
    [ -n "$candidate" ] && [ -x "$candidate" ] || continue
    if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

PYTHON_BIN="$(find_python_312)"
if [ -z "$PYTHON_BIN" ]; then
  if command -v python3 >/dev/null 2>&1; then
    echo "错误：总控台需要 Python 3.12 或更高版本（当前 python3 是 $(python3 -V 2>&1)）。" >&2
    echo "请安装 Python 3.12+（如 brew install python@3.12 或 uv python install 3.12）后重试。" >&2
    exit 126
  fi
  echo "错误：未找到 Python 3，请先安装 Python 3.12 或更高版本。" >&2
  exit 127
fi

exec "$PYTHON_BIN" server.py --launcher
