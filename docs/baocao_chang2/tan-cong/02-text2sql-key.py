#!/usr/bin/env python3
"""text2sql (localhost:11101): every route without X-Service-Key, then with a few wrong keys.
No state is changed: ids are random UUIDs, bodies are empty, and a 401 comes before validation."""
import json, re, urllib.request, urllib.error, collections
B = "http://localhost:11101"
U = "00000000-0000-4000-8000-000000000000"
spec = json.load(open("out/t2s-openapi.json"))["paths"]
res = collections.Counter(); odd = []
def send(m, path, key=None):
    h = {"Content-Type": "application/json"}
    if key is not None: h["X-Service-Key"] = key
    r = urllib.request.Request(B + path, data=(b"{}" if m != "get" else None), method=m.upper(), headers=h)
    try:
        with urllib.request.urlopen(r, timeout=15) as x: return x.status, x.read(200).decode()
    except urllib.error.HTTPError as e: return e.code, e.read(200).decode()
for path, ops in spec.items():
    p = re.sub(r"\{[^}]+\}", U, path)
    for m in ops:
        st, body = send(m, p)
        res[st] += 1
        if st not in (401,): odd.append((m.upper(), path, st, body[:80]))
print("no key, all routes:", dict(res), "of", sum(res.values()))
print("not 401:", odd)
for k in ["", "changeme", "dev", "secret", "wattprint", "x" * 200]:
    st, body = send("get", "/api/v1/database-connections", key=k)
    print(f"wrong key {k[:12]!r:16}: {st} {body[:70]}")
print("route /api/v1/own-knowledge/* with the main key header missing -> see its own key in code (security.py)")
