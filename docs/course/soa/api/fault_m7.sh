#!/usr/bin/env bash
# M7.3: the fault scenarios, measured through the gateway on a running stack.
# Usage: bash fault_m7.sh <account|copilotdb|db|rabbitmq|notification|smtp|energy|text2sql|keycloak>
# Stops one container per run and always starts it again.
set -u
B=${BASE_URL:-http://localhost:21093/api/v1}
N=${SAMPLES:-10}
SECRET=$(docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET)
DOWN=""
trap '[ -n "$DOWN" ] && { docker unpause $DOWN >/dev/null 2>&1; docker start $DOWN >/dev/null 2>&1; }' EXIT

now() { date -u +%H:%M:%S; }
down() { DOWN=$1; echo "-- stop $1 at $(now)"; docker stop -t 2 "$1" >/dev/null; }
up() {
  echo "-- start $DOWN at $(now)"; docker start "$DOWN" >/dev/null
  for _ in $(seq 60); do
    case $(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$DOWN") in
      healthy | running) break ;;
    esac
    sleep 2
  done
  echo "-- $DOWN ready at $(now)"; DOWN=""
}
guest() { # prints an access token
  curl -s -X POST "$B/demo/homes/2/guest" -H "x-demo-secret: $SECRET" -H "x-demo-visitor: fault-$1-$RANDOM" |
    python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])'
}
# probe <label> <path>: N samples -> codes and min / median / max seconds
probe() {
  local label=$1 path=$2 out=()
  for _ in $(seq "$N"); do
    out+=("$(curl -s -o /dev/null -m 40 -w '%{http_code} %{time_total}' -H "Authorization: Bearer $T" "$B$path")")
    sleep 0.3
  done
  printf '%s\n' "${out[@]}" | python -c '
import sys, collections, statistics as s
rows = [l.split() for l in sys.stdin if l.strip()]
c = collections.Counter(r[0] for r in rows); t = [float(r[1]) for r in rows]
print("| %s | %s | %.3f / %.3f / %.3f |" % (sys.argv[1], " ".join(f"{k}x{v}" for k, v in c.items()), min(t), s.median(t), max(t)))
' "$label"
}
routes() {
  echo "## $1"
  probe "GET /health (public)" /health
  probe "GET /homes/provinces (public)" /homes/provinces
  probe "GET /energy/overview" /energy/overview
  probe "GET /users/me" /users/me
  probe "GET /notifications" /notifications
  probe "GET /copilot/conversations" /copilot/conversations
}
stack_fault() { # <container>
  T=$(guest "$1")
  routes before
  down "$1"; routes during; up
  routes after
  curl -s -o /dev/null -X DELETE "$B/users/me" -H "Authorization: Bearer $T"
}
# an alert event for a home that does not exist: it travels the real path and mails nobody
emit_alert() {
  docker exec -i btl-wattprint-api python - <<'PY'
import asyncio, uuid
from app.database import SessionLocal
from wattprint_common.events import emit

async def main():
    async with SessionLocal() as s:
        home = uuid.uuid4()
        await emit(s, "energy.alert.opened", {"alert_id": str(uuid.uuid4()), "home_id": str(home),
            "kind": "fault_test", "severity": "warning", "device_name": None, "payload": {},
            "dedup_key": "fault-test", "watch_owner_id": None})
        await s.commit()
        print(home)

asyncio.run(main())
PY
}
sql() { docker exec "$1" psql -U "$2" -d "$3" -tAc "$4"; }
energy_sql() { sql btl-wattprint-db postgres wattprint "$1"; }
note_sql() { sql btl-wattprint-notification-db notification notification "$1"; }
state_of() { # <home>
  echo "outbox unpublished=$(energy_sql "select count(*) from tb_outbox where published_at is null and payload->>'home_id'='$1'")" \
    "notification rows=$(note_sql "select count(*)||' '||coalesce(string_agg(status,','),'') from tb_notification where target='home:$1'")"
}

case $1 in
  account) stack_fault btl-wattprint-account ;;
  copilotdb) stack_fault btl-wattprint-copilot-db ;;
  db) stack_fault btl-wattprint-db ;;
  rabbitmq | notification)
    down "btl-wattprint-$1"
    H=$(emit_alert); sleep 15
    echo "during: $(state_of "$H")"
    [ "$1" = notification ] && docker exec btl-wattprint-rabbitmq rabbitmqctl -q list_queues name messages | grep notification
    up; sleep 40
    echo "after:  $(state_of "$H")"
    note_sql "delete from tb_notification where target='home:$H'" >/dev/null
    ;;
  smtp)
    T=$(guest smtp)
    curl -s -o /dev/null -X PUT "$B/users/me/consents/email" -H "Authorization: Bearer $T" \
      -H 'Content-Type: application/json' -d '{"granted":true}'
    down btl-wattprint-mailpit
    curl -s -w ' %{http_code} %{time_total}\n' -X POST "$B/notifications/test" -H "Authorization: Bearer $T" -H "Idempotency-Key: fault-$RANDOM"
    sleep 30
    routes during
    q="select status, attempts, next_attempt_at - now() from tb_notification where kind='test' order by created_at desc limit 1"
    echo "during: $(note_sql "$q")"
    up; sleep 90
    echo "after:  $(note_sql "$q")"
    curl -s -o /dev/null -X DELETE "$B/users/me" -H "Authorization: Bearer $T"
    ;;
  energy | text2sql)
    # energy stops the api container; text2sql stops the text2sql container (the copilot's ask path)
    TARGET=btl-wattprint-api; [ "$1" = text2sql ] && TARGET=btl-wattprint-text2sql
    ask() {
      docker exec -i btl-wattprint-copilot python - <<'PY'
import time, httpx
from wattprint_common import claims
from copilot_service.settings import settings as s
claim = claims.sign("01a210cd-5df5-7002-8f19-2528324e652e", "hourly", s.text2sql_service_key)
body = {"connection_id": s.text2sql_connection_id, "question": "How many devices does this home have?", "claim": claim}
t, last, event = time.monotonic(), "", ""
with httpx.stream("POST", s.text2sql_url + "/api/v1/text2sql/chat/stream", json=body,
                  headers={"X-Service-Key": s.text2sql_service_key}, timeout=120) as r:
    for line in r.iter_lines():
        if line.startswith("event: "): event = line[7:]
        elif line.startswith("data: ") and event == "done": last = line[6:300]
    print(r.status_code, f"{time.monotonic() - t:.1f}s", last)
PY
    }
    T=$(guest energy)
    echo "before: $(ask)"
    down "$TARGET"
    echo "during: $(ask 2>&1 | tail -1)"
    routes during
    up
    echo "after:  $(ask)"
    curl -s -o /dev/null -X DELETE "$B/users/me" -H "Authorization: Bearer $T"
    ;;
  keycloak)
    T=$(guest keycloak)
    probe "GET /users/me before" /users/me
    DOWN=btl-wattprint-keycloak; docker pause $DOWN >/dev/null; echo "-- pause $DOWN at $(now)"
    curl -s -w ' %{http_code} %{time_total}\n' -X DELETE "$B/users/me" -H "Authorization: Bearer $T"
    probe "GET /users/me during (deleted account)" /users/me
    sleep 20
    acct() { sql btl-wattprint-account-db account account "select state, attempts, user_id from tb_deletion_saga order by updated_at desc limit 1"; }
    echo "during: $(acct)"
    docker unpause $DOWN >/dev/null; echo "-- unpause at $(now)"; DOWN=""
    for i in $(seq 30); do
      case $(acct) in DONE*) break ;; esac
      sleep 10
    done
    echo "after:  $(acct) at $(now)"
    ;;
esac
