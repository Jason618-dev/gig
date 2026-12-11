#!/bin/bash
# Career Compass 30+ 一键启动脚本
# 用法: ./start.sh   (已运行则不会重复启动)

PORT="${PORT:-8898}"
DIR="/Users/jason/HermesWorkspace/career-compass-skill"
PY="/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
LOG="$DIR/web/server.log"

if lsof -iTCP:$PORT -sTCP:LISTEN -P -n >/dev/null 2>&1; then
  echo "✅ 服务已在端口 $PORT 运行中"
  exit 0
fi

cd "$DIR" || exit 1
PORT=$PORT nohup "$PY" -u "$DIR/web/server.py" >> "$LOG" 2>&1 &
echo "🚀 服务已启动 (PID $!) 端口 $PORT"
sleep 1
curl -sS -m 3 "http://127.0.0.1:$PORT/api/health" && echo ""
