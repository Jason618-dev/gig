#!/bin/bash
# Career Compass 30+ 守护脚本：每 60 秒自检，掉线自动拉起。
# 用法: nohup ./keepalive.sh >/dev/null 2>&1 &
PORT="${PORT:-8898}"
DIR="/Users/jason/HermesWorkspace/career-compass-skill"
PY="/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
LOG="$DIR/web/server.log"

while true; do
  if ! lsof -iTCP:$PORT -sTCP:LISTEN -P -n >/dev/null 2>&1; then
    cd "$DIR" || exit 1
    PORT=$PORT nohup "$PY" -u "$DIR/web/server.py" >> "$LOG" 2>&1 &
    echo "$(date '+%Y-%m-%d %H:%M:%S') 服务掉线，已自动拉起 (PID $!)" >> "$DIR/web/keepalive.log"
  fi
  sleep 60
done
