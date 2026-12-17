import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: uuid.UUID | None = None  # none: a new conversation titled by the question
    question: Question
    lang: Literal["vi", "en"] = "vi"
    # e.g. ["actions_v1"]: a client without it never sees write tools or action events
    capabilities: list[Annotated[str, StringConstraints(max_length=32)]] = Field(
        default_factory=list, max_length=8
    )


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    pinned: bool
    updated_at: datetime


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    reply: dict[str, Any] | None  # the assistant's structured reply, as `done` streamed it
    feedback: Literal["up", "down"] | None
    created_at: datetime


class ConversationRead(ConversationSummary):
    messages: list[MessageRead]


class ConversationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    pinned: bool | None = None


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Literal["up", "down"] | None
    # 👎 tells the maintainers only that an answer was rated; its words go too only when ticked.
    share_content: bool = False


class SpeakIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)
    ]  # as much as MAX_SPOKEN
    lang: Literal["vi", "en"] = "vi"


class ReplyIn(BaseModel):
    """A spoken reply to one pending card (T5b)."""

    model_config = ConfigDict(extra="forbid")

    transcript: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
    action_id: uuid.UUID
    locale: Annotated[str, StringConstraints(max_length=16)] = "vi"  # a hint, any language works


class ReplyVerdict(BaseModel):
    """confirm: the client may call confirm (only for an action that can be undone); needs_tap: a
    confirm for one that cannot, so the user taps; modify: a new chat turn with modify_hint;
    unclear: ask once more, then the buttons."""

    label: Literal["confirm", "cancel", "modify", "unclear", "needs_tap"]
    confidence: float = Field(ge=0, le=1)
    modify_hint: str | None = None


class Transcript(BaseModel):
    text: str
    language: str | None
    duration: float | None
