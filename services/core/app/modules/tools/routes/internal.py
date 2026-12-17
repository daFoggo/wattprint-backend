from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import text
from wattprint_common.identity import require_service_key

from app.common.erase import begin, finish
from app.dependencies import DbSession

from ..schemas import ToolIn, ToolOut
from ..services import TOOLS, WRITES, Ctx, run_tool

router = APIRouter(
    prefix="/internal/tools",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


async def _run(db: DbSession, name: str, body: ToolIn) -> dict:
    ctx = Ctx(
        db,
        body.home_id,
        datetime.now(UTC),
        body.lang,
        user_id=body.user_id,
        question=body.question,
        read_only=body.read_only,
        detail=body.detail,
        dry_run=body.dry_run,
        sql=body.sql,
        discard=body.discard,
    )
    out, ok, ms = await run_tool(ctx, name, body.args)
    res = ToolOut(
        ok=ok,
        ms=ms,
        data=out.data,
        detail=out.detail,
        tier=out.tier,
        sources=out.sources,
        widgets=out.widgets,
        links=out.links,
        sql=out.sql,
    )
    return res.model_dump(mode="json")


@router.post("/{name}", summary="Run one energy tool for the asking home")
async def call_tool(
    name: str,
    body: ToolIn,
    db: DbSession,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> dict:
    if name not in TOOLS:
        raise HTTPException(404, "unknown tool")
    if name not in WRITES or body.dry_run:  # a dry run saves nothing: no key, no record
        return await _run(db, name, body)
    if not idempotency_key:
        raise HTTPException(422, "a write needs an Idempotency-Key")
    key = f"tool:{idempotency_key}"
    state = await begin(db, key, "tools")
    if state == "done":
        sql = "SELECT result FROM public.tb_idempotency WHERE key = :k"
        return await db.scalar(text(sql), {"k": key})
    if state != "run":
        raise HTTPException(409, "this call is still running")
    try:
        result = await _run(db, name, body)
    except Exception:
        await db.rollback()
        await finish(db, key, "failed")
        raise
    await finish(db, key, "done", result)
    return result
