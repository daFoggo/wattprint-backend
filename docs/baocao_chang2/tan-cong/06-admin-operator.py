#!/usr/bin/env python3
"""The operator's reach through the API: the admin test account (password and client secret come
from env vars loaded from the backend .env, never printed). Read-only calls. Emails are redacted."""
import json, os, re, urllib.parse, urllib.request, urllib.error
KC = "http://localhost:11095/realms/wattprint/protocol/openid-connect/token"
API = "http://localhost:11093/api/v1"
def req(url, data=None, token=None, method=None):
    h = {"Authorization": "Bearer " + token} if token else {}
    if data is not None: data = urllib.parse.urlencode(data).encode()
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20) as x: return x.status, x.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
st, b = req(KC, {"grant_type": "password", "client_id": "wattprint-web", "client_secret": os.environ["WATTPRINT_WEB_CLIENT_SECRET"],
                 "username": "admin@wattprint.local", "password": os.environ["WATTPRINT_ADMIN_PASSWORD"], "scope": "openid"})
print("admin login ->", st)
tok = json.loads(b)["access_token"]
for path in ["/users/me", "/users", "/homes/current", "/energy/overview", "/energy/devices", "/copilot/conversations",
             "/insights/cohort", "/users/me/outbound"]:
    st, body = req(API + path, token=tok)
    summary = body[:90]
    if path == "/users" and st == 200:
        d = json.loads(body); items = d if isinstance(d, list) else d.get("items", d)
        keys = sorted(items[0]) if items else []
        summary = f"{len(items)} accounts listed, fields per account: {keys}"
    print(f"GET {path:28s} -> {st}  {re.sub(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+[.][a-z]{2,}', '<email>', summary)}")
