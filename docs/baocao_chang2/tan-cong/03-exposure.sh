#!/bin/bash
# Which ports listen on which address, and can the LAN address reach them. No secret is printed.
. "$(dirname "$0")/lib.sh"
echo "== listeners (WattPrint ports)"; ss -ltn | awk 'NR==1 || /:(1109[0-9]|1110[0-9])[[:space:]]/'
LAN=$(hostname -I | cut -d' ' -f1); echo "== LAN address (redacted last octet): ${LAN%.*}.x"
for p in 11091 11092 11093 11095 11096 11099 11100 11101 11102 11103; do
  for h in 127.0.0.1 $LAN; do
    r=$(timeout 3 bash -c "echo > /dev/tcp/$h/$p" 2>&1 && echo open || echo closed)
    echo "port $p via $( [ $h = 127.0.0.1 ] && echo loopback || echo LAN ): $r"
  done
done
echo "== key strength (length only)"
echo "TEXT2SQL_SERVICE_KEY length: ${#TEXT2SQL_SERVICE_KEY}"
echo "== Postgres without password from loopback"
timeout 5 bash -c "PGPASSWORD=wrong psql -h 127.0.0.1 -p 11096 -U postgres -c 'select 1' 2>&1" | head -2 || true
echo "== Keycloak admin console on loopback (public exposure depends on the reverse proxy, not checkable here)"
curl -s -o /dev/null -w "GET /admin/master/console/ -> %{http_code}\n" http://localhost:11095/admin/master/console/
curl -s -o /dev/null -w "GET /realms/wattprint/account -> %{http_code}\n" http://localhost:11095/realms/wattprint/account
curl -s -o /dev/null -w "GET /metrics -> %{http_code}\n" http://localhost:11095/metrics
curl -s -o /dev/null -w "GET /health -> %{http_code}\n" http://localhost:11095/health
echo "== Keycloak: self-registration page and user enumeration hint"
curl -s "http://localhost:11095/realms/wattprint/protocol/openid-connect/registrations?client_id=wattprint-web&response_type=code&redirect_uri=http://localhost:11092/auth/callback&scope=openid" -o /dev/null -w "registration page -> %{http_code}\n"
echo "== Mailpit inbox (catches all dev mail, incl. reset links) without auth"
curl -s -o /dev/null -w "GET :11099 -> %{http_code}\n" http://localhost:11099/
