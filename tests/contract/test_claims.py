import base64
import json
import uuid

import pytest
from wattprint_common import claims

KEY, HOME, NOW = "k" * 40, uuid.uuid4(), 1_000_000


def test_a_signed_claim_verifies():
    got = claims.verify(claims.sign(HOME, "hourly", KEY, now=NOW), KEY, now=NOW + 10)
    assert got == {"home_id": str(HOME), "detail": "hourly", "exp": NOW + 300}


def test_sign_refuses_a_long_ttl_a_bad_detail_and_no_key():
    for args in [(HOME, "hourly", KEY, 301), (HOME, "hourly", KEY, 0), (HOME, "minute", KEY)]:
        with pytest.raises(claims.ClaimError):
            claims.sign(*args)
    with pytest.raises(claims.ClaimError):
        claims.sign(HOME, "daily", "")


def test_verify_rejects_expired_forged_and_wrong_key():
    tok = claims.sign(HOME, "daily", KEY, ttl=60, now=NOW)
    with pytest.raises(claims.ClaimError, match="expired"):
        claims.verify(tok, KEY, now=NOW + 60)
    with pytest.raises(claims.ClaimError, match="signature"):
        claims.verify(tok, "x" * 40, now=NOW)
    body, sig = tok.split(".")
    other = {"home_id": str(uuid.uuid4()), "detail": "daily", "exp": NOW + 60}
    forged = base64.urlsafe_b64encode(json.dumps(other).encode()).decode().rstrip("=")
    with pytest.raises(claims.ClaimError, match="signature"):
        claims.verify(f"{forged}.{sig}", KEY, now=NOW)
    for junk in ["", "abc", "a.b.c"]:
        with pytest.raises(claims.ClaimError):
            claims.verify(junk, KEY, now=NOW)


def _signed(payload):
    body = claims._b64(json.dumps(payload).encode())
    return f"{body}.{claims._mac(body, KEY)}"


def test_verify_rejects_a_validly_signed_claim_that_breaks_the_rules():
    for payload in [
        {"home_id": "h", "detail": "minute", "exp": NOW + 10},
        {"home_id": "h", "detail": "daily", "exp": NOW + 301},
        {"home_id": "h", "detail": "daily"},
        {"home_id": "h", "detail": "daily", "exp": "123"},
        {"home_id": "h", "detail": "daily", "exp": True},
    ]:
        with pytest.raises(claims.ClaimError):
            claims.verify(_signed(payload), KEY, now=NOW)


# wattprint-agent verifies this token too (tests/test_text2sql_claims.py): change both.
SHARED_TOKEN = (
    "eyJob21lX2lkIjogIjExMTExMTExLTIyMjItNDMzMy04NDQ0LTU1NTU1NTU1"
    "NTU1NSIsICJkZXRhaWwiOiAiaG91cmx5IiwgImV4cCI6IDEwMDAzMDB9.JtS"
    "a8A3LqLpFrIp9yR3RqORTzzKtceBJ5RlXcL1tivk"
)
SHARED_HOME = uuid.UUID("11111111-2222-4333-8444-555555555555")


def test_the_token_text2sql_also_checks_is_unchanged():
    assert claims.sign(SHARED_HOME, "hourly", KEY, now=NOW) == SHARED_TOKEN
