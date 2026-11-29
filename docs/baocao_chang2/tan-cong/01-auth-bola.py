#!/usr/bin/env python3
"""Probes: forged tokens, BOLA between two demo guests, BFLA, mass assignment, CORS, error leakage.
Tokens are read from a private scratch dir and never printed."""
import base64, hashlib, hmac, json, subprocess, sys, tempfile, os, urllib.request, urllib.error
S = "/tmp/claude-1009/-home-cuongpd-ptit-udu-s4u/02231d12-f6f3-4683-a8cc-0c3f8e4fdfe8/scratchpad"
API = "http://localhost:11093/api/v1"
g2 = json.load(open(f"{S}/guest2.json"))["access_token"]
g5 = json.load(open(f"{S}/guest5.json"))["access_token"]
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
def parts(t): return [json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))) for p in t.split(".")[:2]]

def call(method, path, token=None, body=None, headers=None, raw=None):
    h = dict(headers or {})
    if token: h["Authorization"] = "Bearer " + token
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if data is not None: h.setdefault("Content-Type", "application/json")
    r = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=20) as x: return x.status, x.read().decode(), dict(x.headers)
    except urllib.error.HTTPError as e: return e.code, e.read().decode(), dict(e.headers)

def show(label, method, path, **kw):
    st, body, hd = call(method, path, **kw)
    print(f"{label:58s} {method:6s} {path[:60]:60s} -> {st}  {body[:110].replace(chr(10),' ')}")
    return st, body, hd

print("== claims of a guest token (values redacted)")
hdr, pl = parts(g2)
print("header:", {k: v for k, v in hdr.items() if k != "kid"}, "| azp:", pl.get("azp"), "| aud:", pl.get("aud"),
      "| typ:", pl.get("typ"), "| lifetime_s:", pl["exp"] - pl["iat"], "| realm_roles:", pl.get("realm_access", {}).get("roles"))

print("\n== S1 forged or invalid tokens on GET /users/me")
signing = lambda h, p: b64(json.dumps(h).encode()) + b"." + b64(json.dumps(p).encode())
pl2 = dict(pl); 
none_tok = (signing({"alg": "none", "typ": "JWT"}, pl2) + b".").decode()
hs = signing({"alg": "HS256", "typ": "JWT", "kid": hdr.get("kid")}, pl2)
hs_tok = (hs + b"." + b64(hmac.new(b"secret", hs, hashlib.sha256).digest())).decode()
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["openssl", "genrsa", "-out", f"{d}/k.pem", "2048"], capture_output=True)
    rs = signing({"alg": "RS256", "typ": "JWT", "kid": hdr.get("kid")}, pl2)
    sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"{d}/k.pem"], input=rs, capture_output=True).stdout
    rs_tok = (rs + b"." + b64(sig)).decode()
admin = dict(pl2); admin["realm_access"] = {"roles": ["admin"]}
head, pay, sg = g2.split(".")
tamper = head + "." + b64(json.dumps(admin).encode()).decode() + "." + sg
for label, t in [("no header", None), ("garbage", "abc.def.ghi"), ("alg=none, real claims", none_tok),
                 ("HS256 signed with a guessed key", hs_tok), ("RS256 signed by attacker key, real kid", rs_tok),
                 ("real token, payload edited to realm role admin", tamper),
                 ("real token with last signature char flipped", g2[:-2] + ("A" if g2[-2] != "A" else "B") + g2[-1])]:
    show(label, "GET", "/users/me", token=t)
show("real guest token (control)", "GET", "/users/me", token=g2)

print("\n== S2 token of a service account / other client: reading code only (token.py:25 azp check, aud check :20)")

print("\n== S3 BFLA: guest (viewer) on admin and owner-only routes")
show("guest -> GET /users (admin list)", "GET", "/users", token=g2)
show("guest -> POST /homes/current/invites", "POST", "/homes/current/invites", token=g2)
show("guest -> GET /homes/current/members", "GET", "/homes/current/members", token=g2)
show("guest -> POST /demo/homes/2/guest wrong secret", "POST", "/demo/homes/2/guest", headers={"X-Demo-Secret": "wrong"})
show("no auth -> POST /demo/homes/2/guest, no secret", "POST", "/demo/homes/2/guest")
show("guest -> POST /demo/homes/5/guest, no secret", "POST", "/demo/homes/5/guest", token=g2)

print("\n== S4 BOLA: guest5 (home 5) reaching ids of home 2")
st, body, _ = call("GET", "/energy/devices", token=g2)
devs2 = json.loads(body); ids2 = [d["id"] for d in (devs2 if isinstance(devs2, list) else devs2.get("devices", []))][:2]
print("home-2 device ids seen by guest2:", len(ids2))
for i in ids2:
    show("guest2 own device (control)", "GET", f"/energy/devices/{i}", token=g2)
    show("guest5 reads home-2 device id", "GET", f"/energy/devices/{i}", token=g5)
st, body, _ = call("GET", "/insights/plans/history", token=g2); print("plans/history g2:", st, body[:80])
al = call("GET", "/insights/alerts", token=g2)[1]
try:
    aid = json.loads(al)[0]["id"]
    show("guest2 own alert PATCH read-only (control)", "PATCH", f"/insights/alerts/{aid}", token=g2, body={"status": "read"})
    show("guest5 PATCH alert of home 2", "PATCH", f"/insights/alerts/{aid}", token=g5, body={"status": "read"})
    show("guest5 feedback on alert of home 2", "POST", f"/insights/alerts/{aid}/feedback", token=g5, body={"useful": True})
except Exception as e: print("no alert id:", e, al[:100])
cv = "00000000-0000-7000-8000-000000000001"
show("guest5 conversation with a made-up id", "GET", f"/copilot/conversations/{cv}", token=g5)
show("guest5 speech of a made-up message id", "GET", f"/copilot/messages/{cv}/speech", token=g5)
show("guest5 delete watch of made-up id", "DELETE", f"/insights/watches/{cv}", token=g5)
show("guest5 member PATCH made-up user", "PATCH", f"/homes/current/members/{cv}", token=g5, body={"detail": "full"})

print("\n== S5 mass assignment (viewer sessions: bodies change nothing; 403/422 either way)")
show("PATCH home with role/home_id/ai_detail", "PATCH", "/homes/current", token=g2, body={"role": "owner", "home_id": cv, "ai_detail": "hourly"})
show("PATCH member with role", "PATCH", f"/homes/current/members/{cv}", token=g2, body={"detail": "full", "role": "owner"})
show("POST chat with extra field user_id/home_id", "POST", "/copilot/chat", token=g2, body={"question": "x", "home_id": cv, "user_id": cv})
show("PATCH preferences with is_admin", "PATCH", "/users/me/preferences", token=g2, body={"is_admin": True})
show("accept invite body extra role", "POST", "/homes/invites/accept", token=g2, body={"code": "ABCDEFGHJK", "role": "owner"})

print("\n== S6 query params forcing finer resolution (full viewer: shows which params exist)")
import urllib.parse
for label, q in [("1 day window, max_points=2000 (full viewer: finest step)", "since=2026-11-27T00:00:00%2B07:00&until=2026-11-27T06:00:00%2B07:00&max_points=2000"),
                 ("resolution=1m (unknown param is ignored)", "since=2026-11-20T00:00:00%2B07:00&until=2026-11-27T00:00:00%2B07:00&resolution=1m")]:
    st, body, _ = call("GET", "/energy/series?" + q, token=g2)
    pts = json.loads(body) if st == 200 else []
    ts = [p["ts"] for p in pts[:3]]
    print(f"{label:62s} -> {st}, {len(pts)} points, first ts {ts}")
spec = json.load(open("out/openapi.json"))["paths"]["/api/v1/energy/series"]["get"]["parameters"]
print("series params:", [(p["name"], p["schema"].get("type")) for p in spec])

print("\n== S7 CORS")
for origin in ["https://evil.example", "http://localhost:11092", "null", "http://localhost:11092.evil.example"]:
    for method, extra in [("OPTIONS", {"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"}), ("GET", {})]:
        st, body, hd = call(method, "/health", headers={"Origin": origin, **extra})
        print(f"Origin={origin:38s} {method:7s} -> {st} ACAO={hd.get('access-control-allow-origin')} ACAC={hd.get('access-control-allow-credentials')}")

print("\n== S8 error leakage")
show("malformed JSON body", "POST", "/copilot/chat", token=g2, raw=b"{not json")
show("bad uuid in path", "GET", "/energy/devices/not-a-uuid", token=g2)
show("huge limit/date", "GET", "/energy/series?from=9999-99-99", token=g2)
show("question 3000 chars", "POST", "/copilot/chat", token=g2, body={"question": "a" * 3000})
show("SQL-ish query param", "GET", "/energy/series?from=%27%20OR%201%3D1--", token=g2)
show("unknown route", "GET", "/nope", token=g2)
show("wrong method", "DELETE", "/health")
st, body, hd = call("GET", "/health"); print("server headers:", {k: v for k, v in hd.items() if k.lower() in ("server", "x-powered-by", "via")})
for p in ["/docs", "/redoc", "/openapi.json"]:
    r = urllib.request.Request("http://localhost:11093" + p)
    try: print(p, urllib.request.urlopen(r).status)
    except urllib.error.HTTPError as e: print(p, e.code)
