"""Signed claim naming the one home (and level) a text2sql request may read (target.md 7.5).

token = base64url(JSON {home_id, detail, exp}) + "." + base64url(HMAC-SHA256 of the first part).
Not used for authorization yet: text2sql still resolves the scope token (M6.2 switches it over).
"""

import base64
import hashlib
import hmac
import json
import time

MAX_TTL_S = 300
DETAILS = ("daily", "hourly")


class ClaimError(ValueError):
    """The claim is malformed, forged, expired or asks for more than it may."""


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _mac(payload: str, key: str) -> str:
    return _b64(hmac.new(key.encode(), payload.encode(), hashlib.sha256).digest())


def sign(home_id, detail: str, key: str, ttl: int = MAX_TTL_S, now: float | None = None) -> str:
    if not key:
        raise ClaimError("no signing key")
    if detail not in DETAILS:
        raise ClaimError("detail must be daily or hourly")
    if not 0 < ttl <= MAX_TTL_S:
        raise ClaimError(f"ttl must be 1..{MAX_TTL_S} seconds")
    exp = int((time.time() if now is None else now) + ttl)
    body = _b64(json.dumps({"home_id": str(home_id), "detail": detail, "exp": exp}).encode())
    return f"{body}.{_mac(body, key)}"


def verify(token: str, key: str, now: float | None = None) -> dict:
    if not key:
        raise ClaimError("no signing key")
    body, _, sig = token.partition(".")
    if not hmac.compare_digest(sig.encode(), _mac(body, key).encode()):
        raise ClaimError("bad signature")
    try:
        claim = json.loads(_unb64(body))
        home_id, detail, exp = claim["home_id"], claim["detail"], claim["exp"]
    except (ValueError, KeyError, TypeError) as e:
        raise ClaimError("malformed claim") from e
    if detail not in DETAILS or not isinstance(home_id, str):
        raise ClaimError("malformed claim")
    if not isinstance(exp, int) or isinstance(exp, bool):
        raise ClaimError("malformed claim")
    left = exp - (time.time() if now is None else now)
    if left <= 0:
        raise ClaimError("expired")
    if left > MAX_TTL_S:
        raise ClaimError("lives longer than 300 s")
    return {"home_id": home_id, "detail": detail, "exp": exp}
