import base64
import hashlib
import hmac
import json
import time
import uuid

# Cùng định dạng với wattprint_common.claims của backend WattPrint (bên ký).
MAX_TTL_S = 300
DETAILS = ("daily", "hourly")


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def verify_claim(token: str, key: str, now: float | None = None) -> tuple[uuid.UUID, str]:
    body, _, signature = token.partition(".")
    expected = _b64(hmac.new(key.encode(), body.encode(), hashlib.sha256).digest())
    if not key or not hmac.compare_digest(signature.encode(), expected.encode()):
        raise ValueError("bad signature")
    claim = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    try:
        home_id, detail, expires = uuid.UUID(claim["home_id"]), claim["detail"], claim["exp"]
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("malformed claim") from error
    if detail not in DETAILS or type(expires) is not int:
        raise ValueError("malformed claim")
    if not 0 < expires - (time.time() if now is None else now) <= MAX_TTL_S:
        raise ValueError("expired")
    return home_id, detail
