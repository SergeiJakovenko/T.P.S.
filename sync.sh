#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

cmd="${1:-status}"

check() {
  echo "== strategy.py =="
  python3 strategy.py
  echo "== analysis/best_move.py =="
  python3 analysis/best_move.py >/dev/null
  echo "OK"
}

case "$cmd" in
  status)
    git status --short
    echo "---"
    git log --oneline -3
    ;;
  pull)
    git pull --rebase --autostash
    check
    ;;
  check)
    check
    ;;
  push)
    msg="${2:-}"
    if [ -z "$msg" ]; then
      echo "usage: ./sync.sh push \"сообщение коммита\"" >&2
      exit 2
    fi
    git pull --rebase --autostash
    git add -A
    if git diff --cached --quiet; then
      echo "Нечего коммитить."
      exit 0
    fi
    git commit -m "$msg"
    git push
    ;;
  *)
    echo "usage: ./sync.sh {status|pull|check|push \"msg\"}" >&2
    exit 2
    ;;
esac
