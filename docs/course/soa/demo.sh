#!/usr/bin/env bash
# The defense demo in one command, on the local Docker stack (compose project btl-wattprint):
#   bash docs/course/soa/demo.sh            all 6 steps, Enter between steps
#   bash docs/course/soa/demo.sh --auto     no pauses
#   bash docs/course/soa/demo.sh 3 4        only steps 3 and 4
# Steps: 1 stack up + smoke, 2 main flow through Envoy, 3 account down (fail-closed),
#        4 energy hung (breaker, bulkhead), 5 poison message to the DLQ, 6 Postman.
# Every step that stops or pauses a container starts it again, also on Ctrl+C.
set -u
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1 MSYS_NO_PATHCONV=1 # Git Bash: keep container paths like /tmp as they are
cd "$(dirname "$0")/../../.." || exit 1 # repo root
B=${BASE_URL:-http://localhost:21093/api/v1}
PY=$(command -v python || command -v python3)
AUTO=0 STEPS=()
for a in "$@"; do case $a in --auto) AUTO=1 ;; [1-6]) STEPS+=("$a") ;; *) echo "unknown argument: $a"; exit 2 ;; esac; done
[ ${#STEPS[@]} = 0 ] && STEPS=(1 2 3 4 5 6)

if [ -t 1 ] || [ -n "${DEMO_COLOR:-}" ]; then R=$'\e[31m' G=$'\e[32m' Y=$'\e[33m' C=$'\e[36m' D=$'\e[2m' BD=$'\e[1m' N=$'\e[0m'; else R= G= Y= C= D= BD= N=; fi
TMP=$(mktemp -d); command -v cygpath >/dev/null && TMP=$(cygpath -m "$TMP") # native curl on Windows needs C:/...
trap 'docker start btl-wattprint-account >/dev/null 2>&1; docker unpause btl-wattprint-api >/dev/null 2>&1; rm -rf "$TMP"' EXIT

step() { # <n> <title> <what the audience should see>
  printf '\n%s━━━ BƯỚC %s/6 · %s ━━━%s\n' "$BD$C" "$1" "$2" "$N"
  printf '%sThấy gì: %s%s\n\n' "$D" "$3" "$N"
}
say() { printf '\n%s» Nói: %s%s\n' "$BD" "$1" "$N"; }
pause() { [ $AUTO = 1 ] && return; printf '\n%s[Enter] sang bước tiếp%s ' "$D" "$N"; read -r _ </dev/tty; }
colorcode() { # 2xx green, 4xx yellow, 5xx red
  case $1 in 2*) printf '%s%s%s' "$G" "$1" "$N" ;; 4*) printf '%s%s%s' "$Y" "$1" "$N" ;; *) printf '%s%s%s' "$R" "$1" "$N" ;; esac
}
json() { "$PY" -c "import sys,json
try: d=json.load(sys.stdin)
except Exception: d={}
print($1)" 2>/dev/null; }
secret() { docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET; }
guest() { # prints an access token of a demo guest (viewer of home 2)
  curl -s -m 60 -X POST "$B/demo/homes/2/guest" -H "x-demo-secret: $(secret)" -H "x-demo-visitor: demo-$RANDOM" | json 'd.get("access_token","")'
}
# call <method> <path> <expected> <note> [token] [body]: one line with the code, time and error code
call() {
  local m=$1 p=$2 want=$3 note=$4 tok=${5:-} body=${6:-}
  local args=(-s -m 40 -o "$TMP/body" -w '%{http_code} %{time_total}' -X "$m")
  [ -n "$tok" ] && args+=(-H "Authorization: Bearer $tok")
  [ -n "$body" ] && args+=(-H 'Content-Type: application/json' -d "$body")
  local r code ms err mark
  r=$(curl "${args[@]}" "$B$p"); code=${r%% *}; ms=$("$PY" -c "print(round(${r##* }*1000))")
  err=$(json 'd.get("code") or ""' <"$TMP/body")
  [ "$code" = "$want" ] && mark="${G}✓${N}" || mark="${R}✗ cần $want${N}"
  printf '  %-6s %-28s %s %6s ms  %-22s %s %s%s%s\n' "$m" "$p" "$(colorcode "$code")" "$ms" "${err:+$err}" "$mark" "$D" "$note" "$N"
}
# probe <path> <token>: "code ms" without printing
probe() { curl -s -m 40 -o /dev/null -w '%{http_code} %{time_total}' -H "Authorization: Bearer $2" "$B$1"; }
cell() { local c=${1%% *} t=${1##* }; printf '%s %5s ms' "$(colorcode "$c")" "$("$PY" -c "print(round($t*1000))")"; }

s1() {
  step 1 "Dựng cả hệ thống bằng một lệnh" "22 container trong compose, smoke test 'smoke: PASS'"
  # up also reruns the one-shot seed (a year of readings, about 10 min), so skip it when the gateway already answers
  if [ "$(curl -s -m 5 -o /dev/null -w '%{http_code}' "$B/health")" = 200 ]; then
    printf '  %sstack đã chạy: bỏ qua docker compose up -d --wait (lần đầu mất vài phút vì seed nạp dữ liệu)%s\n' "$D" "$N"
  else
    docker compose up -d --wait 2>&1 | tail -3
  fi
  printf '  %s container đang chạy (seed, analytics-setup chạy một lần rồi thoát)\n\n' "$(docker compose ps -q | wc -l | tr -d ' ')"
  bash scripts/smoke_up.sh | sed -e "s/^ok /${G}ok${N} /" -e "s/^FAIL/${R}FAIL${N}/"
  say "Một lệnh docker compose up dựng 22 container. --wait chờ mọi service healthy rồi mới trả lệnh."
}

s2() {
  step 2 "Luồng chính qua cổng Envoy :21093" "route công khai 200, thiếu token 401, có token 200 ở cả 4 service, vi phạm quy tắc thì 403 đúng code"
  printf '  %s%-6s %-28s %s %9s  %-22s%s\n' "$D" "" "đường dẫn" "mã" "thời gian" "code lỗi" "$N"
  call GET /health 200 "công khai, không cần token"
  call GET /energy/overview 401 "thiếu token: Envoy chặn ở bộ lọc JWT"
  T=$(guest)
  [ -z "$T" ] && { printf '%sKhông lấy được token khách (seed đã xong chưa?)%s\n' "$R" "$N"; return; }
  printf '\n  %sĐăng nhập khách demo, JWT do Keycloak ký:%s %s\n\n' "$D" "$N" "$(printf '%s' "$T" | cut -d. -f2 | "$PY" -c "import sys,base64,json,time
s=sys.stdin.read().strip(); d=json.loads(base64.urlsafe_b64decode(s+'='*(-len(s)%4)))
print('iss='+d['iss'].rsplit('/',1)[-1], 'aud='+str(d.get('aud')), 'hết hạn sau', d['exp']-int(time.time()), 's')")"
  call GET /users/me 200 "account" "$T"
  call GET /energy/overview 200 "energy" "$T"
  call GET /notifications 200 "notification" "$T"
  call GET /copilot/conversations 200 "copilot" "$T"
  call PATCH /homes/current 403 "quy tắc: người xem chỉ đọc" "$T" '{"name":"Demo home"}'
  call DELETE /users/me 403 "quy tắc: tài khoản khách không tự xóa" "$T"
  curl -s -o /dev/null -X POST "$B/demo/guest/logout" -H "Authorization: Bearer $T"
  say "Envoy kiểm token, hỏi account về quyền, rồi chuyển tới đúng service. Quy tắc nghiệp vụ nằm trong service, trả 4xx kèm code cố định."
}

s3() {
  step 3 "Tắt account: cổng fail-closed" "khi account tắt, route cần đăng nhập 503 (chậm nhất 1 s, connect_timeout của Envoy), route công khai vẫn 200; bật lại thì về 200"
  T=$(guest)
  local paths=(/health /homes/provinces /users/me /energy/overview /notifications) before=() during=() after=()
  for p in "${paths[@]}"; do before+=("$(probe "$p" "$T")"); done
  printf '  %s-- docker stop btl-wattprint-account%s\n' "$Y" "$N"; docker stop -t 2 btl-wattprint-account >/dev/null
  for p in "${paths[@]}"; do during+=("$(probe "$p" "$T")"); done
  printf '  %s-- docker start btl-wattprint-account, chờ healthy%s\n' "$G" "$N"; docker start btl-wattprint-account >/dev/null
  for _ in $(seq 60); do [ "$(docker inspect -f '{{.State.Health.Status}}' btl-wattprint-account)" = healthy ] && break; sleep 2; done
  for p in "${paths[@]}"; do after+=("$(probe "$p" "$T")"); done
  printf '\n  %s%-22s %-16s %-16s %-16s%s\n' "$BD" "route" "trước" "account tắt" "bật lại" "$N"
  for i in "${!paths[@]}"; do
    printf '  %-22s %s   %s   %s\n' "${paths[$i]}" "$(cell "${before[$i]}")" "$(cell "${during[$i]}")" "$(cell "${after[$i]}")"
  done
  printf '  %s/health và /homes/provinces là route công khai, không qua ext_authz%s\n' "$D" "$N"
  curl -s -o /dev/null -X POST "$B/demo/guest/logout" -H "Authorization: Bearer $T"
  say "Envoy không hỏi được account về quyền thì chặn luôn (fail-closed), không request nào lọt qua mà chưa kiểm. Route công khai không bị ảnh hưởng."
}

s4() {
  step 4 "Treo energy: timeout, retry, circuit breaker, bulkhead" "request 1 và 2 trả 504 sau vài giây, request 3-5 trả 503 ngay (breaker mở); bulkhead 4 × 504 + 6 × 503; unpause thì 200"
  printf '  %sServiceClient chạy trong container copilot gọi energy; script docker pause energy giữa chừng (mất khoảng 1 phút)%s\n\n' "$D" "$N"
  bash docs/course/soa/api/fault_breaker.sh energy | "$PY" -c "
import sys
G,Y,R,D,BD,N = sys.argv[1:7]
names = {'before':'trước khi treo','during, breaker on':'energy treo','during, half-open trial':'nửa mở: 1 request thử',
 'during, reopened':'mở lại','during, breaker off':'tắt breaker (so sánh)','during, bulkhead':'bulkhead: 10 request cùng lúc, giới hạn 4',
 'after, breaker on':'sau unpause','after, closed':'breaker đóng'}
last=None
for line in sys.stdin:
    line=line.rstrip()
    if line.startswith('ROW '):
        phase,n,res,ms=[x.strip() for x in line[4:].split('|')]
        if phase!=last: print(f'\n  {BD}{names.get(phase,phase)}{N}'); last=phase
        code=res.split()[0]; col=G if code.startswith('2') else Y if code=='504' else R
        print(f'    request {n:>2}  {col}{res:<26}{N} {int(ms):>6} ms')
    elif line.startswith('-- '): print(f'  {D}{line}{N}')
" "$G" "$Y" "$R" "$D" "$BD" "$N"
  say "Mỗi lần thử chờ tối đa 2 s, GET được thử lại 2 lần. 5 lần thử hỏng liên tiếp thì breaker mở và trả 503 ngay, không chờ. Bulkhead giới hạn 32 lời gọi cùng lúc tới một đích (ở đây đặt 4 để thấy rõ)."
}

s5() {
  step 5 "Tin hỏng vào hàng đợi lỗi (DLQ)" "tin không đọc được bị giao 6 lần rồi sang <queue>.dlq; replay_dlq đưa về; các tin khác không bị kẹt"
  docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq' | sed -e "s/^\([0-9]\)\./${C}\1.${N}/"
  printf '\n  %s-- dọn: gỡ binding demo, xóa tin demo%s\n' "$D" "$N"
  docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup' | sed 's/^/  /'
  say "Quorum queue giao tối đa 6 lần (x-delivery-limit 5) rồi chuyển tin sang hàng đợi lỗi, các tin sau vẫn chạy. Sửa xong thì replay_dlq đưa tin về."
}

s6() {
  step 6 "Bộ Postman qua cổng" "4 bộ, 64 request, 96 assertion, 0 lỗi; có request cố ý sai quy tắc để thấy 4xx"
  local sec; sec=$(secret)
  printf '  %s%-14s %9s %11s %6s%s\n' "$BD" "bộ" "request" "assertion" "lỗi" "$N"
  for s in account energy copilot notification; do
    (cd docs/course/soa/api/postman && npx -y newman run "$s.postman_collection.json" -e local.postman_environment.json \
      --env-var demoSecret="$sec" --reporters json --reporter-json-export "$TMP/$s.json" >/dev/null 2>&1)
    "$PY" -c "
import json,sys
G,R,N=sys.argv[3:6]
st=json.load(open(sys.argv[1],encoding='utf-8'))['run']['stats']
f=st['assertions']['failed']
print(f\"  {sys.argv[2]:<14} {st['requests']['total']:>9} {st['assertions']['total']:>11} {(G if f==0 else R)}{f:>6}{N}\")
" "$TMP/$s.json" "$s" "$G" "$R" "$N" || printf '  %-14s %snewman không chạy được (cần Node, mạng để npx tải newman)%s\n' "$s" "$R" "$N"
  done
  say "Postman gọi qua Envoy như client thật, nên kiểm cả JWT, ext_authz, định tuyến và mã lỗi. Ví dụ viewer sửa nhà nhận 403 home_read_only."
}

for n in "${STEPS[@]}"; do "s$n"; [ "$n" != "${STEPS[-1]}" ] && pause; done
printf '\n%sXong demo.%s\n' "$BD$G" "$N"
