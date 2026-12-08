"""Constraints and indexes of copilot's own tables, on copilot's test database."""

import re
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from copilot_service.database import engine


def vec(i: int, dim: int = 1024) -> list[float]:
    v = [0.0] * dim
    v[i] = 1.0
    return v


def lit(v: list[float]) -> str:
    return "[" + ",".join(str(x) for x in v) + "]"


@pytest.fixture
async def conn():
    """One transaction per test, rolled back: nothing stays in the shared test database."""
    async with engine.connect() as c:
        outer = await c.begin()
        yield c
        await outer.rollback()


async def rejected(db, sql: str, /, constraint: str, **params) -> None:
    """The statement must fail on exactly the named constraint (savepoint keeps `db` usable)."""
    sp = await db.begin_nested()
    with pytest.raises(IntegrityError) as exc:
        await db.execute(text(sql), params)
    cause = exc.value.orig.__cause__
    if constraint.startswith("not_null:"):  # NOT NULL violations carry a column, not a name
        assert cause.column_name == constraint.removeprefix("not_null:")
    else:
        assert re.fullmatch(constraint, cause.constraint_name or ""), cause.constraint_name
    await sp.rollback()


async def mk_document(c) -> uuid.UUID:
    return await c.scalar(
        text("INSERT INTO public.tb_document (title, doc_type) VALUES ('D', 'guide') RETURNING id")
    )


async def mk_chunk(c, doc_id, ord_, body="x", vector=None) -> uuid.UUID:
    return await c.scalar(
        text(
            "INSERT INTO public.tb_chunk (document_id, ord, body, embedding, embedding_model) "
            "VALUES (:d, :o, :b, CAST(:v AS vector), 'm') RETURNING id"
        ),
        {"d": doc_id, "o": ord_, "b": body, "v": lit(vector or vec(0))},
    )


async def test_chunk_fts_matches_unaccented_vietnamese(conn):
    doc = await mk_document(conn)
    await mk_chunk(conn, doc, 1, "Tiết kiệm điện")
    await mk_chunk(conn, doc, 2, "Điều hòa nhiệt độ", vec(1))
    hits = (
        (
            await conn.execute(
                text(
                    "SELECT ord FROM public.tb_chunk WHERE tsv @@ "
                    "plainto_tsquery('simple', public.immutable_unaccent(:q))"
                ),
                {"q": "tiet kiem dien"},
            )
        )
        .scalars()
        .all()
    )
    assert hits == [1]
    # d-stroke is folded too
    assert await conn.scalar(text("SELECT public.immutable_unaccent('Đđ')")) == "Dd"
    assert await conn.scalar(
        text("SELECT tsv @@ plainto_tsquery('simple', 'dieu') FROM public.tb_chunk WHERE ord = 2")
    )


async def test_chunk_hnsw_index_exists_and_nearest_is_correct(conn):
    indexdef = await conn.scalar(
        text(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = 'public' "
            "AND tablename = 'tb_chunk' AND indexname = 'ix_chunk_embedding'"
        )
    )
    assert indexdef and "hnsw" in indexdef and "vector_cosine_ops" in indexdef
    assert "m='16'" in indexdef and "ef_construction='64'" in indexdef
    doc = await mk_document(conn)
    for i in range(5):
        await mk_chunk(conn, doc, i, f"c{i}", vec(i))
    near = [0.0] * 1024
    near[3], near[4] = 0.9, 0.1
    top = await conn.scalar(
        text("SELECT ord FROM public.tb_chunk ORDER BY embedding <=> CAST(:v AS vector) LIMIT 1"),
        {"v": lit(near)},
    )
    assert top == 3


async def test_chunk_unique_ord_and_not_null_embedding(conn):
    doc = await mk_document(conn)
    await mk_chunk(conn, doc, 1)
    await rejected(
        conn,
        "INSERT INTO public.tb_chunk (document_id, ord, body, embedding, embedding_model) "
        "VALUES (:d, 1, 'x', CAST(:v AS vector), 'm')",
        "uq_tb_chunk_document_id",
        d=doc,
        v=lit(vec(0)),
    )
    await rejected(
        conn,
        "INSERT INTO public.tb_chunk (document_id, ord, body, embedding_model) "
        "VALUES (:d, 2, 'x', 'm')",
        "not_null:embedding",
        d=doc,
    )


async def test_delete_document_removes_chunks(conn):
    doc = await mk_document(conn)
    await mk_chunk(conn, doc, 1)
    await conn.execute(text("DELETE FROM public.tb_document WHERE id = :d"), {"d": doc})
    assert (
        await conn.scalar(
            text("SELECT count(*) FROM public.tb_chunk WHERE document_id = :d"), {"d": doc}
        )
        == 0
    )


async def test_document_type_check(conn):
    sql = "INSERT INTO public.tb_document (title, doc_type) VALUES ('t', :t)"
    for t in ("standard", "guide", "tariff", "expert_rule", "other"):
        await conn.execute(text(sql), {"t": t})
    await rejected(conn, sql, "ck_tb_document_doc_type", t="blog")
    lang = await conn.scalar(
        text(
            "INSERT INTO public.tb_document (title, doc_type) VALUES ('t', 'other') RETURNING lang"
        )
    )
    assert lang == "vi"


async def test_message_role_check(conn):
    cid = await conn.scalar(
        text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id"),
        {"h": uuid.uuid4(), "u": uuid.uuid4()},
    )
    sql = "INSERT INTO ai.ai_message (conversation_id, role, content) VALUES (:c, :r, 'x')"
    for role in ("user", "assistant", "tool", "system"):
        await conn.execute(text(sql), {"c": cid, "r": role})
    await rejected(conn, sql, "ck_ai_message_ck_ai_message_role", c=cid, r="bot")
