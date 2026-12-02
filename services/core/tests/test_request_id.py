import logging


async def test_the_id_is_echoed_generated_and_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.access"):
        r = await client.get("/api/v1/health", headers={"X-Request-Id": "abc-123"})
        assert r.headers["x-request-id"] == "abc-123"
        assert len(r.headers.get_list("x-request-id")) == 1
        other = await client.get("/api/v1/health")
    assert other.headers["x-request-id"] not in ("", "abc-123")
    assert "abc-123 GET /api/v1/health 200" in caplog.text
