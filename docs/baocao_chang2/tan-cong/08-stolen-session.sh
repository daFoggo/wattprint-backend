#!/bin/bash
# Stolen session: does an access token still work after its owner signs out (refresh token revoked)?
# Uses guest 5 (our own throwaway). Tokens never printed. Also checks response security headers.
. "$(dirname "$0")/lib.sh"
S=/tmp/claude-1009/-home-cuongpd-ptit-udu-s4u/02231d12-f6f3-4683-a8cc-0c3f8e4fdfe8/scratchpad
AT=$(python3 -c "import json;print(json.load(open('$S/guest5.json'))['access_token'])")
RT=$(python3 -c "import json;print(json.load(open('$S/guest5.json'))['refresh_token'])")
KC=http://localhost:11095/realms/wattprint/protocol/openid-connect
echo "before sign-out: GET /users/me -> $(curl -s -o /dev/null -w '%{http_code}' $API/users/me -H "Authorization: Bearer $AT")"
echo "sign-out (revoke the refresh token, end the SSO session) -> $(curl -s -o /dev/null -w '%{http_code}' -X POST $KC/logout -d client_id=wattprint-web -d client_secret=$WATTPRINT_WEB_CLIENT_SECRET -d refresh_token=$RT)"
echo "refresh with the revoked refresh token -> $(curl -s -o /dev/null -w '%{http_code}' -X POST $KC/token -d grant_type=refresh_token -d client_id=wattprint-web -d client_secret=$WATTPRINT_WEB_CLIENT_SECRET -d refresh_token=$RT)  (400 = refused)"
echo "after sign-out: same ACCESS token -> $(curl -s -o /dev/null -w '%{http_code}' $API/users/me -H "Authorization: Bearer $AT")"
echo "exp left (s): $(python3 - <<P
import base64,json,time
t='$AT'.split('.')[1]; d=json.loads(base64.urlsafe_b64decode(t+'='*(-len(t)%4))); print(int(d['exp']-time.time()))
P
)"
echo "== response security headers: API"
curl -s -D - -o /dev/null $API/health | grep -iE "^(server|strict-transport|x-content-type|x-frame|content-security|referrer-policy|cache-control)" || echo "(none of HSTS, nosniff, X-Frame-Options, CSP, Referrer-Policy)"
echo "== response security headers: dashboard http://localhost:11092"
curl -s -D - -o /dev/null http://localhost:11092/ | grep -iE "^(server|x-powered-by|strict-transport|x-content-type|x-frame|content-security|referrer-policy|permissions-policy)" || echo "(none)"
