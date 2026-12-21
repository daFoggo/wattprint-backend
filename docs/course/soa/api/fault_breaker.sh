#!/usr/bin/env bash
# M8: breaker, half-open, bulkhead and recovery of ServiceClient against a really paused container.
# Usage: bash fault_breaker.sh <energy|text2sql>   (stack btl-wattprint running; always unpauses)
set -u
export MSYS_NO_PATHCONV=1 # Git Bash on Windows would rewrite the container path /tmp/fault_breaker.py
case $1 in
  energy) C=btl-wattprint-api; URL=http://api:11093/api/v1; P=/health ;;
  text2sql) C=btl-wattprint-text2sql; URL=http://text2sql:11093; P=/openapi.json ;;
esac
trap 'docker unpause $C >/dev/null 2>&1' EXIT
D=$(dirname "$0"); OUT=$(mktemp)
docker cp "$D/fault_breaker.py" btl-wattprint-copilot:/tmp/fault_breaker.py
docker exec btl-wattprint-copilot rm -f /tmp/go1 /tmp/go2
docker exec btl-wattprint-copilot python -u /tmp/fault_breaker.py "$1" "$URL" "$P" >"$OUT" 2>&1 &
wait_for() { until grep -q "$1" "$OUT"; do sleep 0.3; done; }
wait_for PAUSE_NOW; docker pause $C >/dev/null; echo "-- pause $C at $(date -u +%H:%M:%S)"
docker exec btl-wattprint-copilot touch /tmp/go1
wait_for UNPAUSE_NOW; docker unpause $C >/dev/null; echo "-- unpause $C at $(date -u +%H:%M:%S)"
docker exec btl-wattprint-copilot touch /tmp/go2
wait
cat "$OUT"; rm -f "$OUT"
