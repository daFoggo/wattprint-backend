#!/usr/bin/env bash
# Smoke test of a running stack: the five services healthy, the gateway up, a demo guest signs in,
# the Overview answers 200. Run from the repo root with Git Bash or any POSIX shell:
#   bash scripts/smoke_up.sh
# Another compose project or port: COMPOSE="docker compose -p btl-wattprint-clean" API_PORT=31093 bash scripts/smoke_up.sh
set -u
cd "$(dirname "$0")/.." || exit 1
COMPOSE=${COMPOSE:-docker compose}
B=${BASE_URL:-http://localhost:${API_PORT:-21093}/api/v1}
T2S=${TEXT2SQL_URL:-http://127.0.0.1:${TEXT2SQL_ADMIN_PORT:-21101}/api/v1/health}
start=$SECONDS
fail=0
ok() { printf 'ok    %s\n' "$1"; }
bad() { printf 'FAIL  %s\n' "$1"; fail=1; }

for s in api account copilot notification text2sql; do
  id=$($COMPOSE ps -q "$s" 2>/dev/null)
  h=$([ -n "$id" ] && docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$id")
  [ "$h" = healthy ] && ok "health $s" || bad "health $s ($h)"
done

code() { curl -s -o /dev/null -m 20 -w '%{http_code}' "$@"; }
[ "$(code "$B/health")" = 200 ] && ok "gateway $B/health" || bad "gateway $B/health"
[ "$(code "$T2S")" = 200 ] && ok "text2sql $T2S" || bad "text2sql $T2S"

PY=$(command -v python3 || command -v python)
json() { "$PY" -c"import sys,json;d=json.load(sys.stdin);print($1)" 2>/dev/null; }
KEY=$(curl -s -m 20 "$B/demo/homes" | json 'd[0]["key"]')
[ -n "$KEY" ] && ok "demo home $KEY" || { bad "demo homes (is the seed done?)"; KEY=2; }
TOKEN=$(curl -s -m 60 -X POST "$B/demo/homes/$KEY/guest/mobile" | json 'd["access_token"]')
[ -n "$TOKEN" ] && ok "guest token (viewer of home $KEY)" || bad "guest sign-in"
r=$(curl -s -o /dev/null -m 30 -w '%{http_code} %{time_total}s' -H "Authorization: Bearer $TOKEN" "$B/energy/overview")
[ "${r%% *}" = 200 ] && ok "GET /energy/overview ${r}" || bad "GET /energy/overview ${r}"

echo "smoke: $([ $fail = 0 ] && echo PASS || echo FAIL) in $((SECONDS - start)) s"
exit $fail
