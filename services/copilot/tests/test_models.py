from datetime import date

from sqlalchemy import select, text

from copilot_service.database import SessionLocal
from copilot_service.models import Chunk, Conversation, Document, Message, ToolCall


def vec(i: int, dim: int = 1024) -> list[float]:
    v = [0.0] * dim
    v[i] = 1.0
    return v


async def test_orm_round_trip_of_every_copilot_model(make_member):
    me = await make_member("owner")
    async with SessionLocal() as s:
        try:
            conv = Conversation(home_id=me.home_id, user_id=me.user_id, title="hi")
            s.add(conv)
            await s.flush()
            msg = Message(conversation_id=conv.id, role="assistant", content="hello")
            doc = Document(title="Guide TEST", doc_type="guide", published_at=date(2026, 1, 1))
            s.add_all([msg, doc])
            await s.flush()
            s.add_all(
                [
                    ToolCall(
                        message_id=msg.id,
                        tool="sql",
                        input={"q": 1},
                        sql_text="select 1",
                        unit="kWh",
                        duration_ms=5,
                        ok=True,
                    ),
                    Chunk(
                        document_id=doc.id,
                        ord=1,
                        body="Tiết kiệm điện",
                        embedding=vec(7),
                        embedding_model="m",
                        token_count=4,
                    ),
                ]
            )
            await s.flush()
            ids = (conv.id, msg.id, doc.id)
            s.expire_all()
            assert (await s.get(Conversation, ids[0])).created_at is not None
            assert (await s.get(Message, ids[1])).content == "hello"
            assert (await s.scalar(select(ToolCall.input))) == {"q": 1}
            assert (await s.get(Document, ids[2])).lang == "vi"
            chunk = (await s.execute(select(Chunk).where(Chunk.document_id == ids[2]))).scalar_one()
            assert chunk.tsv == "'dien':3 'kiem':2 'tiet':1"
            assert list(chunk.embedding)[7] == 1.0
        finally:
            await s.rollback()
            async with SessionLocal() as c, c.begin():
                await c.execute(text("DELETE FROM public.tb_document WHERE title = 'Guide TEST'"))
