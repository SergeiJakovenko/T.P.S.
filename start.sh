#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p logs
if [ -f .app.pid ] && kill -0 "$(cat .app.pid)" 2>/dev/null; then
  echo "Сервер уже запущен: http://127.0.0.1:8080"
  exit 0
fi
nohup python3 app.py > logs/app.log 2>&1 &
echo $! > .app.pid
sleep 1
nohup python3 agent.py > logs/agent.log 2>&1 &
echo $! > .agent.pid
echo "Запущено: http://127.0.0.1:8080"
echo "Логи: logs/app.log, logs/agent.log"
