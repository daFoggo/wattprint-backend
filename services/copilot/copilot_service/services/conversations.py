import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value
from wattprint_common.events import emit

from ..models import ActionRow, Conversation, Message
from ..utils import (
    ConversationNotFoundError,
    MessageNotFoundError,
    RateLimitedError,
)

PER_MINUTE = 20  # questions per user per minute, across their conversations


async def _own(
    s: AsyncSession, user_id: uuid.UUID, home_id: uuid.UUID, conversation_id: uuid.UUID
) -> Conversation:
    c = await s.get(Conversation, conversation_id)
    if c is None or c.user_id != user_id or c.home_id != home_id:
        raise ConversationNotFoundError
    return c


async def ask(
    s: AsyncSession,
    user_id: uuid.UUID,
    home_id: uuid.UUID,
    conversation_id: uuid.UUID | None,
    question: str,
) -> tuple[uuid.UUID, uuid.UUID]:
    """Store the question (in a new conversation when none is named): (conversation, message)."""
    recent = await s.scalar(
        select(func.count())
        .select_from(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Conversation.user_id == user_id,
            Message.role == "user",
            Message.created_at > datetime.now(UTC) - timedelta(minutes=1),
        )
    )
    if recent >= PER_MINUTE:
        raise RateLimitedError(headers={"Retry-After": "60"})
    if conversation_id is None:
        c = Conversation(user_id=user_id, home_id=home_id, title=question[:80])
        s.add(c)
        await s.flush()
    else:
        c = await _own(s, user_id, home_id, conversation_id)
    m = Message(conversation_id=c.id, role="user", content=question)
    s.add(m)
    await s.flush()
    c.updated_at = func.now()
    await s.commit()
    return c.id, m.id


async def conversations(s: AsyncSession, user_id: uuid.UUID, home_id: uuid.UUID):
    """Pinned first, then most recent."""
    return (
        await s.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id, Conversation.home_id == home_id)
            .order_by(Conversation.pinned.desc(), Conversation.updated_at.desc())
            .limit(100)
        )
    ).all()


async def conversation(s, user_id, home_id, conversation_id):
    c = await _own(s, user_id, home_id, conversation_id)
    messages = (
        await s.scalars(
            select(Message)
            .where(Message.conversation_id == c.id, Message.role.in_(("user", "assistant")))
            .order_by(Message.id)
        )
    ).all()
    rows = await s.scalars(
        select(ActionRow)
        .where(ActionRow.message_id.in_([m.id for m in messages]))
        .order_by(ActionRow.message_id, ActionRow.ord)
    )
    held: dict[uuid.UUID, list[dict]] = {}
    for r in rows:
        held.setdefault(r.message_id, []).append(r.body)
    for m in messages:  # shown as `done` streamed them; an older answer keeps its own (P3)
        if m.id in held:
            set_committed_value(m, "reply", {**(m.reply or {}), "actions": held[m.id]})
    return c, messages


async def update_conversation(s, user_id, home_id, conversation_id, changes: dict) -> Conversation:
    c = await _own(s, user_id, home_id, conversation_id)
    for k, v in changes.items():
        setattr(c, k, v)
    await s.commit()
    await s.refresh(c)
    return c


async def delete_conversation(s, user_id, home_id, conversation_id) -> None:
    c = await _own(s, user_id, home_id, conversation_id)
    await s.execute(delete(Conversation).where(Conversation.id == c.id))
    await s.commit()


async def delete_all_conversations(s, user_id, home_id=None) -> None:
    """Every conversation of this user in this home (every home when None); messages, tool calls
    and read-aloud audio cascade."""
    gone = delete(Conversation).where(Conversation.user_id == user_id)
    await s.execute(gone if home_id is None else gone.where(Conversation.home_id == home_id))
    await s.commit()


async def answer_text(s, user_id, home_id, message_id: uuid.UUID) -> str:
    """The text of one of Wappi's answers to this user in this home."""
    text = await s.scalar(
        select(Message.content)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Message.id == message_id,
            Message.role == "assistant",
            Conversation.user_id == user_id,
            Conversation.home_id == home_id,
        )
    )
    if text is None:
        raise MessageNotFoundError
    return text


async def rate(
    s, user_id, home_id, message_id: uuid.UUID, value: str | None, share_content: bool = False
) -> None:
    """Stores the verdict. A new thumbs-down also emits copilot.feedback.negative in the same
    transaction; the question and answer go in only when the user agreed to share them (ids are
    time-ordered: the question is the last user message before the answer)."""
    answer = await answer_text(s, user_id, home_id, message_id)
    before = await s.scalar(select(Message.feedback).where(Message.id == message_id))
    await s.execute(update(Message).where(Message.id == message_id).values(feedback=value))
    if value == "down" and before != "down":  # a retry or double click is not a new complaint
        event = {
            "message_id": message_id,
            "share_content": share_content,
            "user_id": user_id,
            "home_id": home_id,
            "data": ["rating", "question", "answer"] if share_content else ["rating"],
        }
        if share_content:
            question = await s.scalar(
                select(Message.content)
                .where(
                    Message.conversation_id
                    == select(Message.conversation_id)
                    .where(Message.id == message_id)
                    .scalar_subquery(),
                    Message.role == "user",
                    Message.id < message_id,
                )
                .order_by(Message.id.desc())
                .limit(1)
            )
            event |= {"question": (question or "")[:600], "answer": answer[:1500]}
        await emit(s, "copilot.feedback.negative", event)
    await s.commit()
