import logging

import httpx
import pytest


async def test_a_keycloak_refusal_logs_no_response_body(monkeypatch, caplog):
    from account_service.services import demo

    leak = "guest-123@demo.example"

    def refuse(request):
        return httpx.Response(409, json={"errorMessage": f"User exists with same email {leak}"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(refuse)) as client:
        kc = demo._Keycloak(client)
        with caplog.at_level(logging.WARNING, logger=demo.log.name):
            for call in (kc.create(leak, "pw"), kc.grant(leak, "pw")):
                with pytest.raises(demo.DemoUnavailableError):
                    await call
    assert caplog.records and leak not in caplog.text and "User exists" not in caplog.text
