import logging
import time
import uuid
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import Response, StreamingResponse
from wattprint_common import outbound
from wattprint_common.actions import ActionResult
from wattprint_common.exceptions import UnprocessableError, errors

from copilot_service.database import DbSession
from copilot_service.dependencies import Identity, Membership

from .. import services
from ..dependencies import MEMBERSHIP_ERRORS
from ..schemas import (
    ChatIn,
    ConversationRead,
    ConversationSummary,
    ConversationUpdate,
    FeedbackIn,
    ReplyIn,
    ReplyVerdict,
    SpeakIn,
    Transcript,
)
from ..utils import AudioTooLargeError, RateLimitedError, VoiceUnavailableError

router = APIRouter()
log = logging.getLogger("copilot")


async def _guarded(events: AsyncIterator[str]) -> AsyncIterator[str]:
    """The stream always ends with done or error, even on an unexpected failure."""
    try:
        async for e in events:
            yield e
    except Exception:
        log.exception("copilot answer crashed")
        yield services.event(
            "error", {"code": "copilot_failed", "message": "The answer failed", "reply": None}
        )


@router.post(
    "/chat",
    summary=(
        "Ask Wappi. Server-sent events: `meta` {conversation_id, message_id}, `step` {label, "
        "detail} per tool, `token` {text}, then `done` {message_id, reply} (stored) or `error` "
        "{code, message, reply} (the tools' widgets so far). With capability `actions_v1` also "
        "`action_proposal` (an Action, confirmed through /actions/{id}/confirm once `done` came) "
        "and `ui_command` (a client-only change, sent just before `done`)"
    ),
    response_class=StreamingResponse,
    responses=errors(
        MEMBERSHIP_ERRORS,
        {403: "consent_required", 404: "conversation_not_found", 429: "copilot_rate_limited"},
    ),
)
async def chat(body: ChatIn, member: Membership, who: Identity, db: DbSession) -> StreamingResponse:
    outbound.require(who.consents, "wappi")  # before anything is stored or sent
    # Personal data is replaced before it is stored or reaches the model (kinds logged, not values).
    question, found = services.redact(body.question, body.lang)
    if found:
        log.info("copilot question redacted: %s", found)
    conversation_id, question_id = await services.ask(
        db, member.user_id, member.home_id, body.conversation_id, question
    )
    await db.close()  # the answer opens its own session; this one is done
    return StreamingResponse(
        _guarded(
            services.answer(member, conversation_id, question_id, body.lang, body.capabilities)
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )


ACTION_ERRORS = errors(
    MEMBERSHIP_ERRORS,
    {
        403: "consent_required",
        404: "action_not_found",
        409: "action_conflict, action_running, undo_expired, undo_failed, action_forbidden",
    },
)


@router.post(
    "/actions/{action_id}/confirm",
    summary="Carry out a proposal Wappi made, once (a repeat answers the same result); "
    "it calls no model",
    responses=ACTION_ERRORS,
)
async def confirm_action(
    action_id: uuid.UUID, member: Membership, who: Identity, db: DbSession
) -> ActionResult:
    outbound.require(who.consents, "wappi")  # a consent withdrawn since the proposal stops it
    return await services.actions.confirm(db, member, action_id)


@router.post(
    "/actions/{action_id}/cancel",
    summary="Dismiss a proposal",
    responses=ACTION_ERRORS,
)
async def cancel_action(
    action_id: uuid.UUID, member: Membership, who: Identity, db: DbSession
) -> ActionResult:
    outbound.require(who.consents, "wappi")
    return await services.actions.cancel(db, member, action_id)


@router.post(
    "/actions/{action_id}/undo",
    summary="Reverse a done action within its undo window (24 hours)",
    responses=ACTION_ERRORS,
)
async def undo_action(
    action_id: uuid.UUID, member: Membership, who: Identity, db: DbSession
) -> ActionResult:
    outbound.require(who.consents, "wappi")
    return await services.actions.undo(db, member, action_id)


@router.get(
    "/actions/{action_id}/events",
    summary="Server-sent events: one `action_result` (the body confirm answers) as soon as the "
    "action is not `executing`, or its state after 3 minutes; then the stream ends. For a "
    "confirm that answered 409 action_running, or a card opened on another device",
    response_class=StreamingResponse,
    responses=errors(MEMBERSHIP_ERRORS, {403: "consent_required", 404: "action_not_found"}),
)
async def action_events(
    action_id: uuid.UUID, member: Membership, who: Identity, db: DbSession
) -> StreamingResponse:
    outbound.require(who.consents, "wappi")
    first = await services.actions.current(db, member, action_id)  # a 404 before the stream
    return StreamingResponse(
        services.actions.result_events(member, action_id, first),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )


@router.get(
    "/conversations",
    summary="The user's conversations in this home, pinned first",
    responses=errors(MEMBERSHIP_ERRORS),
)
async def conversations(member: Membership, db: DbSession) -> list[ConversationSummary]:
    rows = await services.conversations(db, member.user_id, member.home_id)
    return [ConversationSummary.model_validate(c) for c in rows]


@router.get(
    "/conversations/{conversation_id}",
    summary="One conversation with its messages",
    responses=errors(MEMBERSHIP_ERRORS, {404: "conversation_not_found"}),
)
async def conversation(
    conversation_id: uuid.UUID, member: Membership, db: DbSession
) -> ConversationRead:
    c, messages = await services.conversation(db, member.user_id, member.home_id, conversation_id)
    return ConversationRead.model_validate(
        {**ConversationSummary.model_validate(c).model_dump(), "messages": messages}
    )


@router.patch(
    "/conversations/{conversation_id}",
    summary="Rename or pin a conversation",
    responses=errors(MEMBERSHIP_ERRORS, {404: "conversation_not_found"}),
)
async def update_conversation(
    conversation_id: uuid.UUID, body: ConversationUpdate, member: Membership, db: DbSession
) -> ConversationSummary:
    c = await services.update_conversation(
        db, member.user_id, member.home_id, conversation_id, body.model_dump(exclude_none=True)
    )
    return ConversationSummary.model_validate(c)


@router.delete(
    "/conversations",
    status_code=204,
    summary="Delete all my conversations here",
    responses=errors(MEMBERSHIP_ERRORS),
)
async def delete_all_conversations(member: Membership, db: DbSession):
    await services.delete_all_conversations(db, member.user_id, member.home_id)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=204,
    responses=errors(MEMBERSHIP_ERRORS, {404: "conversation_not_found"}),
)
async def delete_conversation(conversation_id: uuid.UUID, member: Membership, db: DbSession):
    await services.delete_conversation(db, member.user_id, member.home_id, conversation_id)


@router.put(
    "/messages/{message_id}/feedback",
    status_code=204,
    summary="Rate an answer (null clears)",
    responses=errors(MEMBERSHIP_ERRORS, {404: "message_not_found"}),
)
async def feedback(message_id: uuid.UUID, body: FeedbackIn, member: Membership, db: DbSession):
    await services.rate(
        db, member.user_id, member.home_id, message_id, body.value, body.share_content
    )


MAX_AUDIO = 10 * 1024 * 1024  # about 10 minutes of Opus: far more than one question
# Speech to text and text to speech calls per user (each one is paid): a spoken turn is one plus
# one for each sentence of the answer.
VOICE_PER_MINUTE = 60
_voice_calls: dict[uuid.UUID, deque[float]] = defaultdict(deque)


def _voice_quota(user_id: uuid.UUID) -> None:
    # shortcut: counted per API process, so N processes allow N times as much; move the count to the
    # database or Redis when the API runs several workers.
    now = time.monotonic()
    calls = _voice_calls[user_id]
    while calls and now - calls[0] > 60:
        calls.popleft()
    if len(calls) >= VOICE_PER_MINUTE:
        raise RateLimitedError(
            "Too many voice requests in a minute",
            code="voice_rate_limited",
            headers={"Retry-After": "60"},
        )
    calls.append(now)


@router.post(
    "/voice/transcribe",
    summary="Speech to text: the request body is the recording (Content-Type audio/wav, "
    "audio/ogg, audio/mp4 or audio/mpeg; not audio/webm, which the model rejects), at most 10 MB",
    responses=errors(
        MEMBERSHIP_ERRORS,
        {
            403: "consent_required",
            413: "audio_too_large",
            422: "audio_type_unsupported, audio_empty",
            429: "voice_rate_limited",
            503: "voice_unavailable",
        },
    ),
)
async def transcribe(
    request: Request,
    member: Membership,
    who: Identity,
    content_type: Annotated[str, Header()],
    lang: Annotated[Literal["vi", "en"], Query()] = "vi",
) -> Transcript:
    outbound.require(who.consents, "wappi")  # one consent covers chat and voice
    _voice_quota(member.user_id)
    kind = content_type.split(";")[0].strip().lower()  # "audio/wav;codecs=1"
    if kind not in services.EXT:
        raise UnprocessableError("Unsupported audio type", code="audio_type_unsupported")
    audio = bytearray()
    async for chunk in request.stream():
        audio += chunk
        if len(audio) > MAX_AUDIO:
            raise AudioTooLargeError
    if not audio:
        raise UnprocessableError("The recording is empty", code="audio_empty")
    with outbound.scope(member.user_id, member.home_id):
        heard = await services.transcribe(bytes(audio), kind, lang)
    return Transcript.model_validate(heard)


@router.post(
    "/voice/classify-reply",
    summary="What a spoken reply means for one pending card: confirm, cancel, modify, unclear, "
    "or needs_tap (a confirm for an action that cannot be undone). Runs nothing: the client "
    "calls confirm itself",
    responses=errors(
        MEMBERSHIP_ERRORS,
        {
            403: "consent_required",
            404: "action_not_found",
            409: "action_conflict",
            429: "voice_rate_limited",
            503: "voice_unavailable",
        },
    ),
)
async def classify_reply(
    body: ReplyIn, member: Membership, who: Identity, db: DbSession
) -> ReplyVerdict:
    outbound.require(who.consents, "wappi")  # one consent covers chat and voice
    _voice_quota(member.user_id)
    with outbound.scope(member.user_id, member.home_id):
        return await services.actions.classify(
            db, member, body.action_id, body.transcript, body.locale
        )


@router.post(
    "/voice/speak",
    summary="Part of Wappi's answer read aloud as it is written: an MP3 stream "
    "(not kept; the web player joins the streams of one answer)",
    response_class=StreamingResponse,
    responses={
        **errors(
            MEMBERSHIP_ERRORS,
            {
                403: "consent_required",
                422: "text_empty",
                429: "voice_rate_limited",
                503: "voice_unavailable",
            },
        ),
        200: {"content": {"audio/mpeg": {}}},
    },
)
async def speak(body: SpeakIn, member: Membership, who: Identity) -> StreamingResponse:
    outbound.require(who.consents, "wappi")  # one consent covers chat and voice
    _voice_quota(member.user_id)
    audio = services.speech(body.text, body.lang)
    with outbound.scope(member.user_id, member.home_id):
        first = await anext(audio, b"")  # a failure before any sound: an error status, not a cut
    if not first:  # only symbols: nothing to read, and the call was not paid for
        raise UnprocessableError("Nothing to read aloud", code="text_empty")

    async def stream() -> AsyncIterator[bytes]:
        try:
            yield first
            async for piece in audio:
                yield piece
        except VoiceUnavailableError:
            return  # logged; the reading ends where the voice failed
        finally:
            await audio.aclose()  # the listener left: voice nothing more

    return StreamingResponse(
        stream(), media_type="audio/mpeg", headers={"Cache-Control": "no-store"}
    )


@router.get(
    "/messages/{message_id}/speech",
    summary="One of Wappi's answers read aloud: an MP3 stream that starts after its first sentence",
    response_class=StreamingResponse,
    responses={
        **errors(
            MEMBERSHIP_ERRORS,
            {
                403: "consent_required",
                404: "message_not_found",
                429: "voice_rate_limited",
                503: "voice_unavailable",
            },
        ),
        200: {"content": {"audio/mpeg": {}}},
    },
)
async def speech(
    message_id: uuid.UUID,
    member: Membership,
    who: Identity,
    db: DbSession,
    lang: Annotated[Literal["vi", "en"], Query()] = "vi",
) -> StreamingResponse:
    outbound.require(who.consents, "wappi")  # one consent covers chat and voice
    text = await services.answer_text(db, member.user_id, member.home_id, message_id)
    kept = await services.kept_speech(db, message_id, lang)
    await db.close()
    if kept is not None:  # heard before: no new reading, nothing paid, not counted
        return Response(kept, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
    _voice_quota(member.user_id)
    used: list[str] = []
    audio = services.speech(text, lang, used)
    with outbound.scope(member.user_id, member.home_id):  # the call is recorded for this person
        first = await anext(audio, b"")  # a failure before any sound: an error status, not a cut

    async def stream() -> AsyncIterator[bytes]:
        read = [first]
        try:
            yield first
            async for piece in audio:
                read.append(piece)
                yield piece
        except VoiceUnavailableError:
            return  # logged; the reading ends where the voice failed, and is not kept
        finally:
            await audio.aclose()  # the listener left: voice nothing more
        if first:
            await services.keep_speech(message_id, lang, used[0], b"".join(read))

    return StreamingResponse(
        stream(), media_type="audio/mpeg", headers={"Cache-Control": "no-store"}
    )
