"""The default 404 and 422 carry a `code` like an AppError and keep `detail` as FastAPI sends it."""

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from wattprint_common.exceptions import register_exception_handlers


class Item(BaseModel):
    qty: int


@pytest.fixture
async def client():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/missing")
    async def missing():
        raise HTTPException(404, "Home not found")

    @app.get("/teapot")
    async def teapot():
        raise HTTPException(418, "short", headers={"X-A": "b"})

    @app.post("/items")
    async def items(item: Item):
        return item

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        yield c


async def test_a_raised_404_has_a_code_and_keeps_its_detail(client):
    r = await client.get("/missing")
    assert r.status_code == 404
    assert r.json() == {"detail": "Home not found", "code": "not_found"}
    assert (await client.get("/nowhere")).json() == {"detail": "Not Found", "code": "not_found"}


async def test_a_422_has_a_code_and_the_detail_stays_a_list(client):
    r = await client.post("/items", json={"qty": "x"})
    body = r.json()
    assert r.status_code == 422 and body["code"] == "validation_error"
    assert isinstance(body["detail"], list) and body["detail"][0]["loc"] == ["body", "qty"]


async def test_other_http_errors_are_untouched(client):
    r = await client.get("/teapot")
    assert r.status_code == 418 and r.json() == {"detail": "short"} and r.headers["x-a"] == "b"
