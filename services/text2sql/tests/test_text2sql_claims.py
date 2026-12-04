import base64
import hashlib
import hmac
import json
import time
import unittest
import uuid
from unittest.mock import AsyncMock, Mock, patch

from pydantic import SecretStr
from wattprint_common import claims

from text2sql_service.modules.text2sql.services.claim_scope import open_scope
from text2sql_service.modules.text2sql.utils.exceptions import Text2SqlClaimRejectedError
from text2sql_service.settings import settings

KEY = "k" * 40
HOME = uuid.uuid4()


def encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def sign(key: str = KEY, **changes) -> str:
    claim = {"home_id": str(HOME), "detail": "daily", "exp": int(time.time()) + 300} | changes
    body = encode(json.dumps(claim).encode())
    return f"{body}.{encode(hmac.new(key.encode(), body.encode(), hashlib.sha256).digest())}"


class ClaimTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_refused_claim_opens_no_scope(self) -> None:
        now = int(time.time())
        bad = {
            "other key": sign("x" * 40),
            "no signature": sign().split(".")[0],
            "garbage": "a.b",
            "expired": sign(exp=now - 1),
            "too long": sign(exp=now + 900),
            "level": sign(detail="minute"),
            "home not text": sign(home_id=5),
            "home not a uuid": sign(home_id="home-1"),
            "text exp": sign(exp="9999999999"),
        }
        with patch.object(settings, "text2sql_service_key", SecretStr(KEY)):
            for name, token in bad.items():
                with self.subTest(name), self.assertRaises(Text2SqlClaimRejectedError):
                    await open_scope(None, token)

    async def test_a_signed_claim_opens_a_scope_for_that_home_and_level(self) -> None:
        result = Mock()
        result.scalar_one.return_value = "token-1"
        session = Mock(execute=AsyncMock(return_value=result), commit=AsyncMock())
        with patch.object(settings, "text2sql_service_key", SecretStr(KEY)):
            token, owner = await open_scope(session, claims.sign(HOME, "daily", KEY))
        self.assertEqual((token, owner), ("token-1", f"home:{HOME}"))
        self.assertEqual(session.execute.await_args.args[1], {"h": HOME, "d": "daily"})
        session.commit.assert_awaited_once_with()

    async def test_no_claim_opens_no_scope(self) -> None:
        self.assertEqual(await open_scope(None, None), (None, None))


if __name__ == "__main__":
    unittest.main()
