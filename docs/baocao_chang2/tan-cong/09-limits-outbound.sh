#!/bin/bash
# 20 quick requests to a cheap public endpoint (is there any edge/API limit?), then what the AI
# provider was sent for our guest's 9 Wappi questions, as the outbound log shows it (fields only).
. "$(dirname "$0")/lib.sh"
S=/tmp/claude-1009/-home-cuongpd-ptit-udu-s4u/02231d12-f6f3-4683-a8cc-0c3f8e4fdfe8/scratchpad
echo "== 20 requests to GET /health"
for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code} ' $API/health; done; echo
AT=$(python3 -c "import json;print(json.load(open('$S/guest2.json'))['access_token'])")
echo "== outbound log of guest 2 (what left the system), fields and counts"
curl -s $API/users/me/outbound -H "Authorization: Bearer $AT" | python3 -c "
import sys,json,collections
d=json.load(sys.stdin); print(len(d),'entries; keys:',sorted(d[0]) if d else [])
c=collections.Counter((e.get('provider'),e.get('purpose'),tuple(e.get('data',[])),e.get('detail')) for e in d)
for k,v in c.most_common(): print(v,'x',k)"
echo "== Wappi per-minute cap per user: see conversations.py (PER_MINUTE); not exercised (each call costs money)"
