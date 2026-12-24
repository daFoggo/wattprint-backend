import asyncio
import base64
import logging
import re
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from datetime import timedelta

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common import outbound

from copilot_service.database import SessionLocal
from copilot_service.settings import settings

from ..models import Speech
from ..utils import VoiceUnavailableError
from . import llm

log = logging.getLogger("copilot.voice")
EXT = {
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
}
# The words of this domain, spelled as the transcript should have them (OpenRouter's `keyterms`).
KEYTERMS = {
    "vi": ["Wappi", "kWh", "tiền điện", "bậc thang", "tủ lạnh", "điều hòa", "bình nóng lạnh",
           "máy giặt", "nồi cơm điện", "điện chờ"],
    "en": ["Wappi", "kWh", "tier", "fridge", "air conditioner", "water heater",
           "washing machine", "standby power"],
}  # fmt: skip
KEPT_FOR = timedelta(days=30)  # an answer is rarely heard again after that
MAX_SPOKEN = 1500  # characters read aloud per answer: each one is paid
# OpenRouter holds far more credit than a recording costs until it is transcribed, so a few at once
# are refused (402) on a small balance. The hold ends within seconds: wait, then send it again.
IN_FLIGHT_WAITS = (1.0, 2.0)
FIRST, REST = 40, 300  # a short first piece starts the voice soon; longer ones after it read better


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(settings.copilot_voice_timeout_s, connect=5.0)


def _need_key() -> None:
    """Without a key nothing is sent, so nothing is recorded either: checked before record()."""
    if not settings.openrouter_api_key:
        raise VoiceUnavailableError


def _client() -> httpx.AsyncClient:
    return outbound.client(
        "openrouter",
        headers={"Authorization": f"Bearer {settings.openrouter_api_key}"},
        timeout=_timeout(),
    )


@contextmanager
def _unavailable(path: str) -> Iterator[None]:
    """Any failure of a call to OpenRouter's /audio API is "voice unavailable", logged."""
    try:
        yield
    except httpx.HTTPError as e:
        reply = (
            e.response if isinstance(e, httpx.HTTPStatusError) and e.response.is_closed else None
        )
        log.warning("openrouter %s failed: %r %s", path, e, reply.text[:300] if reply else "")
        raise VoiceUnavailableError from e


async def _post(path: str, body: dict) -> httpx.Response:
    _need_key()
    with _unavailable(path):
        async with _client() as client:
            r = await client.post(path, json=body)
            for wait in IN_FLIGHT_WAITS:
                if r.status_code != 402 or "in_flight_budget_exhausted" not in r.text:
                    break
                log.warning("openrouter %s: credit held by other calls, sending again", path)
                await asyncio.sleep(wait)
                r = await client.post(path, json=body)
            r.raise_for_status()
            return r


async def transcribe(audio: bytes, content_type: str, lang: str) -> dict:
    """Speech to text: {text, language, duration}. OpenRouter has no streaming for it: the whole
    recording goes in one request as base64 JSON."""
    _need_key()
    await outbound.record("openrouter", "voice", ["voice recording"])
    r = await _post(
        "/audio/transcriptions",
        {
            "model": settings.openrouter_stt_model,
            "input_audio": {"data": base64.b64encode(audio).decode(), "format": EXT[content_type]},
            "language": lang,
            "keyterms": KEYTERMS[lang],
            "provider": llm.OPENROUTER_PRIVACY,  # as for chat: processors that keep nothing
        },
    )
    try:
        body = r.json()
    except ValueError:  # a 200 that is not JSON (a gateway page) is a failure too
        raise VoiceUnavailableError from None
    return {
        "text": (body.get("text") or "").strip(),
        "language": lang,
        "duration": (body.get("usage") or {}).get("seconds"),
    }


# The voice reads digits, decimals, %, °C and dates well, but spells symbols out or skips them,
# and reads 1.250.000 digit by digit: those are written as words first.
UNITS = {
    "vi": {"kWh": "ki lô oát giờ", "kW": "ki lô oát", "Wh": "oát giờ", "W": "oát", "đ": "đồng"},
    "en": {
        "kWh": "kilowatt hours",
        "kW": "kilowatts",
        "Wh": "watt hours",
        "W": "watts",
        "đ": "dong",
    },
}
UNIT = re.compile(r"(?<![^\W\d_])(kWh|kW|Wh|VNĐ|VND|₫)(?!\w)|(?<=\d)\s*(W|đ)(?!\w)")
THOUSANDS = {
    "vi": re.compile(r"(?<![\d,.])\d{1,3}(?:\.\d{3})+(?!\d)"),
    "en": re.compile(r"(?<![\d,.])\d{1,3}(?:,\d{3})+(?!\d)"),
}
CLOCK = re.compile(r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])")
SENTENCE = re.compile(r"(?<=[.!?…;])\s+|\s*\n+\s*")


def spoken(text: str, lang: str) -> str:
    """The answer as read aloud: no citations or markdown, units and big numbers in words."""
    units = UNITS[lang]
    text = re.sub(r"\s*\[\d+\]", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # [label](url) → label
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"(?m)^\s*(#+|[-*•]|\d+\.)\s+", "", text)  # headings and list marks
    text = re.sub(r"[*_`]+", "", text)
    text = re.sub(r"\s*[~≈]\s*(?=\d)", " khoảng " if lang == "vi" else " about ", text)
    text = THOUSANDS[lang].sub(lambda m: re.sub(r"[.,]", "", m[0]), text)
    text = UNIT.sub(lambda m: " " + units.get(m[1] or m[2], units["đ"]), text)
    if lang == "vi":
        text = CLOCK.sub(
            lambda m: f"{int(m[1])} giờ" + (f" {int(m[2])}" if m[2] != "00" else ""), text
        )
    text = re.sub(r"\s*/\s*(?=[^\W\d_])", " mỗi " if lang == "vi" else " per ", text)  # đồng/kWh
    return re.sub(r"[ \t]+", " ", re.sub(r"\(\s+", "(", text)).strip()


def pieces(text: str) -> list[str]:
    """Whole sentences in pieces voiced one by one: the first short, the rest up to REST."""
    out: list[str] = []
    total = 0
    for s in filter(None, SENTENCE.split(text)):
        s = s[:MAX_SPOKEN]
        if total + len(s) > MAX_SPOKEN and out:
            break
        total += len(s)
        if out and len(out[-1]) + len(s) < (FIRST if len(out) == 1 else REST):
            out[-1] += (" " if out[-1][-1] in ".!?…;:," else ". ") + s  # a list line pauses too
        else:
            out.append(s)
    return out


L3_KBPS = {
    1: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


def frames(mp3: bytes) -> bytes:
    """The MP3's audio frames alone: without its ID3 tag, and without the Xing/Info frame that gives
    the length of this piece only. Pieces stripped so play one after another as one stream."""
    at = 0
    if mp3[:3] == b"ID3" and len(mp3) >= 10:
        size = sum((b & 0x7F) << (7 * (3 - i)) for i, b in enumerate(mp3[6:10]))
        at = 10 + size + (10 if mp3[5] & 0x10 else 0)
    head = mp3[at : at + 4]
    if len(head) == 4 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0:
        version, layer = (head[1] >> 3) & 3, (head[1] >> 1) & 3
        kbps, rate = (head[2] >> 4), (head[2] >> 2) & 3
        if layer == 1 and version != 1 and 0 < kbps < 15 and rate < 3:  # Layer III
            length = (144 if version == 3 else 72) * L3_KBPS[1 if version == 3 else 2][kbps] * 1000
            length = length // RATES[version][rate] + ((head[2] >> 1) & 1)
            if b"Xing" in mp3[at : at + 40] or b"Info" in mp3[at : at + 40]:
                at += length
    return mp3[at:]


def _voice_id(lang: str) -> str:
    return settings.openrouter_tts_voice_vi if lang == "vi" else settings.openrouter_tts_voice_en


def _voices(lang: str) -> list[tuple[str, str]]:
    """Model and voice to read in, in the order tried: the main one, then the fallback if set."""
    main = (settings.openrouter_tts_model, _voice_id(lang))
    fallback = settings.openrouter_tts_fallback_model
    return [main, (fallback, settings.openrouter_tts_fallback_voice)] if fallback else [main]


START_S = 5.0  # a voice with a fallback behind it must start within this (MAI: about 0.7s)
HEAD_BYTES = 2048  # held back from a piece's start: enough to find and drop its ID3 and Xing frames


def _head_need(head: bytes) -> int:
    """Bytes to hold back: a big (padded) ID3 tag is skipped whole, then the Xing frame follows."""
    if head[:3] == b"ID3" and len(head) >= 10:
        size = sum((b & 0x7F) << (7 * (3 - i)) for i, b in enumerate(head[6:10]))
        return max(HEAD_BYTES, 10 + size + (10 if head[5] & 0x10 else 0) + HEAD_BYTES)
    return HEAD_BYTES


async def _stream(
    client: httpx.AsyncClient, text: str, voice: tuple[str, str]
) -> AsyncIterator[bytes]:
    """One piece as MP3 frames, chunk by chunk as OpenRouter voices it (`stream_format` "audio",
    the only one the MAI voices offer: raw bytes, no SSE)."""
    body = {
        "model": voice[0],
        "input": text,
        "voice": voice[1],
        "response_format": "mp3",
        "provider": llm.OPENROUTER_PRIVACY,
    }
    head, sent = b"", False
    with _unavailable("/audio/speech"):
        async with client.stream("POST", "/audio/speech", json=body) as r:
            if r.is_error:
                await r.aread()  # an unread body cannot be logged once the stream closes
            r.raise_for_status()
            async for chunk in r.aiter_bytes():
                if sent:
                    yield chunk
                    continue
                head += chunk
                if len(head) >= _head_need(head):
                    sent = True
                    yield frames(head)
    if not sent:  # a short piece ended inside the held-back start
        if not head:
            raise VoiceUnavailableError
        yield frames(head)


async def _collect(client: httpx.AsyncClient, text: str, voice: tuple[str, str]) -> bytes:
    return b"".join([c async for c in _stream(client, text, voice)])


async def speech(text: str, lang: str, used: list[str] | None = None) -> AsyncIterator[bytes]:
    """Text to speech as one MP3 stream. The first sentence is sent as it is voiced and the second
    is voiced meanwhile; each later one is voiced while the one before it plays. One connection
    serves the whole reading. The voice that starts the first sentence reads them all (named in
    `used`): a reading never changes voice, and a later failure ends it."""
    parts = pieces(spoken(text, lang))
    if not parts:
        return
    _need_key()
    await outbound.record("openrouter", "voice", ["answer text"])
    async with _client() as client:
        voices = _voices(lang)
        for i, voice in enumerate(voices):
            first = _stream(client, parts[0], voice)
            try:
                async with asyncio.timeout(START_S if i + 1 < len(voices) else None):
                    head = await anext(first)
                break
            except VoiceUnavailableError, TimeoutError:
                await first.aclose()
                if i + 1 == len(voices):
                    raise
                log.warning("tts %s cannot start, reading with %s", voice[0], voices[i + 1][0])
        if used is not None:
            used.append("/".join(voice))
        nxt = asyncio.create_task(_collect(client, parts[1], voice)) if len(parts) > 1 else None
        try:
            yield head
            async for chunk in first:
                yield chunk
            for i in range(1, len(parts)):
                audio = await nxt
                nxt = (
                    asyncio.create_task(_collect(client, parts[i + 1], voice))
                    if i + 1 < len(parts)
                    else None
                )
                yield audio
        finally:
            await first.aclose()
            if nxt:
                nxt.cancel()
                await asyncio.gather(nxt, return_exceptions=True)  # reads its error, none is lost


async def kept_speech(s: AsyncSession, message_id, lang: str) -> bytes | None:
    """The newest reading of the answer in this language, in whatever voice it was read."""
    return await s.scalar(
        select(Speech.audio)
        .where(Speech.message_id == message_id, Speech.lang == lang)
        .order_by(Speech.created_at.desc())
        .limit(1)
    )


async def keep_speech(message_id, lang: str, voice: str, audio: bytes) -> None:
    """Keeps a reading that went to its end; a failure to keep it only costs a new reading. A
    fallback reading is not kept: once the main voice is back, the answer is read in it."""
    if voice != "/".join(_voices(lang)[0]):
        return
    try:
        async with SessionLocal() as s:
            await s.execute(
                insert(Speech)
                .values(message_id=message_id, lang=lang, voice=voice, audio=audio)
                .on_conflict_do_nothing()
            )
            await s.commit()
    except SQLAlchemyError as e:
        log.warning("speech not kept: %r", e)


async def prune_speech(s: AsyncSession) -> None:
    await s.execute(delete(Speech).where(Speech.created_at < func.now() - KEPT_FOR))
