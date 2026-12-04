import base64
import hashlib
import hmac
import json
import time
import unittest
import uuid
from unittest.mock import patch

from pydantic import SecretStr

from text2sql_service.core.setting import config
from text2sql_service.modules.text2sql.services.claim_scope import open_scope
from text2sql_service.modules.text2sql.utils.claims import verify_claim
from text2sql_service.modules.text2sql.utils.exceptions import Text2SqlClaimRejected

KEY = "k" * 40
HOME = uuid.uuid4()


def encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def sign(key: str = KEY, **changes) -> str:
    claim = {"home_id": str(HOME), "detail": "daily", "exp": int(time.time()) + 300} | changes
    body = encode(json.dumps(claim).encode())
    return f"{body}.{encode(hmac.new(key.encode(), body.encode(), hashlib.sha256).digest())}"


class ClaimTests(unittest.TestCase):
    def test_a_signed_claim_names_the_home_and_level(self) -> None:
        self.assertEqual(verify_claim(sign(), KEY), (HOME, "daily"))

    def test_bad_claims_are_refused(self) -> None:
        now = int(time.time())
        bad = {
            "other key": sign("x" * 40), "no signature": sign().split(".")[0], "garbage": "a.b",
            "expired": sign(exp=now - 1), "too long": sign(exp=now + 900), "level": sign(detail="minute"),
            "home": sign(home_id=5), "text exp": sign(exp="9999999999"),
        }
        for name, token in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                verify_claim(token, KEY)
        with self.assertRaises(ValueError):
            verify_claim(sign(""), "")

    def test_a_refused_claim_opens_no_scope(self) -> None:
        with patch.object(config, "text2sql_service_key", SecretStr(KEY)):
            with self.assertRaises(Text2SqlClaimRejected) as caught:
                open_scope(None, sign("x" * 40))
        self.assertEqual(caught.exception.status, 401)
        self.assertIsNone(open_scope(None, None))


class SharedTokenTests(unittest.TestCase):
    # Signed by wattprint-fastapi (tests/contract/test_claims.py): change both.
    TOKEN = (
        "eyJob21lX2lkIjogIjExMTExMTExLTIyMjItNDMzMy04NDQ0LTU1NTU1NTU1"
        "NTU1NSIsICJkZXRhaWwiOiAiaG91cmx5IiwgImV4cCI6IDEwMDAzMDB9.JtS"
        "a8A3LqLpFrIp9yR3RqORTzzKtceBJ5RlXcL1tivk"
    )

    def test_the_token_wattprint_signs_verifies_here(self) -> None:
        with patch("time.time", return_value=1_000_010):
            got = verify_claim(self.TOKEN, KEY)
        self.assertEqual(got, (uuid.UUID("11111111-2222-4333-8444-555555555555"), "hourly"))


if __name__ == "__main__":
    unittest.main()
