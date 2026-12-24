import asyncio
import base64
import json

import httpx
import pytest
from wattprint_common import outbound

from copilot_service.services import voice
from copilot_service.settings import settings
from copilot_service.utils import VoiceUnavailableError


@pytest.fixture
def wire(monkeypatch):
    """OpenRouter replaced by a handler; what was sent and what was recorded are kept."""
    seen: list[httpx.Request] = []
    recorded: list[tuple] = []
    answer = {"handler": lambda r: httpx.Response(200, json={})}

    def client(party, **kwargs):
        def handle(request):
            seen.append(request)
            return answer["handler"](request)

        transport = httpx.MockTransport(handle)
        return httpx.AsyncClient(
            base_url="https://openrouter.test/api/v1", transport=transport, **kwargs
        )

    async def record(party, purpose, data, *a, **k):
        recorded.append((party, purpose, data))

    monkeypatch.setattr(settings, "openrouter_api_key", "or-key")
    monkeypatch.setattr(outbound, "client", client)
    monkeypatch.setattr(outbound, "record", record)
    return seen, recorded, answer


async def test_transcribe_sends_the_recording_as_base64_json_and_reads_the_text(wire):
    seen, recorded, answer = wire
    answer["handler"] = lambda r: httpx.Response(
        200, json={"text": " Tháng này dùng bao nhiêu? ", "usage": {"seconds": 3.5}}
    )
    got = await voice.transcribe(b"opus", "audio/wav", "vi")
    assert got == {"text": "Tháng này dùng bao nhiêu?", "language": "vi", "duration": 3.5}
    (request,) = seen
    body = json.loads(request.content)
    assert request.url.path.endswith("/audio/transcriptions")
    assert request.headers["authorization"] == "Bearer or-key"
    assert body["model"] == settings.openrouter_stt_model
    assert body["input_audio"] == {"data": base64.b64encode(b"opus").decode(), "format": "wav"}
    assert body["language"] == "vi" and "Wappi" in body["keyterms"]
    assert body["provider"] == {"zdr": True, "data_collection": "deny"}
    assert recorded == [("openrouter", "voice", ["voice recording"])]


@pytest.mark.parametrize("status", [401, 402, 429, 502])
async def test_an_upstream_failure_is_voice_unavailable(wire, status):
    _, _, answer = wire
    answer["handler"] = lambda r: httpx.Response(status, json={"error": {"message": "x"}})
    with pytest.raises(VoiceUnavailableError):
        await voice.transcribe(b"a", "audio/mp4", "en")
    with pytest.raises(VoiceUnavailableError):
        await anext(voice.speech("Chào bạn.", "vi"))


def in_flight() -> httpx.Response:
    """OpenRouter's refusal while other calls hold the credit (seen live 2026-12-25)."""
    error = {
        "message": "This request would exceed your available credits given your current "
        "in-flight requests. Retry after in-flight requests settle, or add credits.",
        "code": 402,
        "metadata": {"reason": "in_flight_budget_exhausted"},
    }
    return httpx.Response(402, json={"error": error})


async def test_a_recording_waits_for_the_calls_that_hold_the_credit(wire, monkeypatch, caplog):
    seen, recorded, answer = wire
    monkeypatch.setattr(voice, "IN_FLIGHT_WAITS", (0, 0))
    replies = [in_flight(), in_flight(), httpx.Response(200, json={"text": "Bật đèn"})]
    answer["handler"] = lambda r: replies.pop(0)
    assert (await voice.transcribe(b"a", "audio/mp4", "vi"))["text"] == "Bật đèn"
    assert len(seen) == 3 and len(recorded) == 1  # one recording, sent until it was taken
    assert caplog.text.count("sending again") == 2


async def test_a_recording_stops_waiting_after_the_last_try(wire, monkeypatch):
    seen, _, answer = wire
    monkeypatch.setattr(voice, "IN_FLIGHT_WAITS", (0, 0))
    answer["handler"] = lambda r: in_flight()
    with pytest.raises(VoiceUnavailableError):
        await voice.transcribe(b"a", "audio/mp4", "vi")
    assert len(seen) == 3


async def test_an_empty_balance_is_not_tried_again(wire):
    seen, _, answer = wire
    answer["handler"] = lambda r: httpx.Response(
        402, json={"error": {"message": "This request requires at least $0.50 in balance"}}
    )
    with pytest.raises(VoiceUnavailableError):
        await voice.transcribe(b"a", "audio/mp4", "vi")
    assert len(seen) == 1


async def test_a_streamed_upstream_error_is_voice_unavailable_and_logged(wire, caplog):
    _, _, answer = wire

    async def body():  # as OpenRouter sends it: a body not read yet when the status arrives
        yield b'{"error": {"message": "upstream 502"}}'

    answer["handler"] = lambda r: httpx.Response(502, content=body())
    with pytest.raises(VoiceUnavailableError):
        await anext(voice.speech("Chào bạn.", "vi"))
    lines = [r.getMessage() for r in caplog.records if r.name == "copilot.voice"]
    assert any("502" in line and "upstream 502" in line for line in lines)
    assert not any("or-key" in line for line in lines)


async def test_without_a_key_nothing_is_sent_or_recorded(wire, monkeypatch):
    seen, recorded, _ = wire
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    with pytest.raises(VoiceUnavailableError):
        await voice.transcribe(b"a", "audio/wav", "vi")
    with pytest.raises(VoiceUnavailableError):
        await anext(voice.speech("Chào bạn.", "vi"))
    assert seen == [] and recorded == []


async def test_the_first_sentence_is_sent_as_it_arrives(wire):
    _, _, answer = wire

    async def body():
        for _ in range(4):
            yield b"\xff\xfb" + b"x" * 1500

    answer["handler"] = lambda r: httpx.Response(200, content=body())
    out = [p async for p in voice.speech("Chào bạn.", "vi")]
    assert len(out) > 1 and b"".join(out) == (b"\xff\xfb" + b"x" * 1500) * 4


async def test_a_padded_id3_tag_larger_than_the_held_back_start_is_dropped_whole(wire):
    _, _, answer = wire
    tag = b"ID3\x04\x00\x00" + bytes([0, 0, 0x28, 0x00]) + b"\0" * 5120  # 5120 bytes of tag
    audio = b"\xff\xfbAUDIO" * 400

    async def body():
        data = tag + audio
        for i in range(0, len(data), 1000):
            yield data[i : i + 1000]

    answer["handler"] = lambda r: httpx.Response(200, content=body())
    out = b"".join([p async for p in voice.speech("Chào bạn.", "vi")])
    assert out == audio


async def test_speech_voices_each_piece_in_the_language_s_voice_as_mp3(wire):
    seen, recorded, answer = wire
    answer["handler"] = lambda r: httpx.Response(200, content=b"\xff\xfbMP3")
    text = "Tháng này nhà bạn dùng 320 kWh. " + "Tiền điện khoảng một triệu đồng nhé bạn. " * 12
    out = [p async for p in voice.speech(text, "vi")]
    assert len(out) == len(seen) >= 2 and set(out) == {b"\xff\xfbMP3"}
    body = json.loads(seen[0].content)
    assert seen[0].url.path.endswith("/audio/speech")
    assert body["model"] == settings.openrouter_tts_model
    assert body["voice"] == settings.openrouter_tts_voice_vi
    assert body["response_format"] == "mp3"
    assert body["provider"]["zdr"] is True
    assert "ki lô oát giờ" in body["input"]  # units spoken as words
    assert recorded == [("openrouter", "voice", ["answer text"])]  # one row per reading

    seen.clear()
    [p async for p in voice.speech("Hello there.", "en")]
    assert json.loads(seen[0].content)["voice"] == settings.openrouter_tts_voice_en


LONG = "Câu thứ nhất khá dài để vượt ngưỡng. " + "Câu thứ hai cũng dài hơn nhiều. " * 12


async def test_a_listener_who_leaves_cancels_the_piece_being_voiced_ahead(wire):
    seen, _, _ = wire
    audio = voice.speech(LONG, "vi")
    await anext(audio)  # the first sentence arrives; the second is being voiced meanwhile
    n = len(seen)
    await audio.aclose()
    await asyncio.sleep(0.05)
    assert len(seen) == n  # nothing is asked for after the listener left


async def test_a_later_piece_that_fails_ends_the_reading_without_a_crash_or_a_copy(wire):
    _, _, answer = wire
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(200, content=b"\xff\xfbMP3")
        return httpx.Response(502, json={"error": {"message": "x"}})

    answer["handler"] = handler
    audio = voice.speech(LONG, "vi")
    got = [await anext(audio)]
    with pytest.raises(VoiceUnavailableError):
        async for chunk in audio:
            got.append(chunk)  # the route stops here, keeps nothing
    assert len(calls) >= 2 and got


def _main_down(request):
    if json.loads(request.content)["model"] == settings.openrouter_tts_model:
        return httpx.Response(502, content=b"error code: 502")
    return httpx.Response(200, content=b"\xff\xfbMP3")


async def test_a_reading_the_main_voice_cannot_start_is_read_whole_by_the_fallback(wire, caplog):
    seen, _, answer = wire
    answer["handler"] = _main_down
    used: list[str] = []
    out = [p async for p in voice.speech(LONG, "vi", used)]
    tried = [(b["model"], b["voice"]) for b in (json.loads(r.content) for r in seen)]
    fallback = (settings.openrouter_tts_fallback_model, settings.openrouter_tts_fallback_voice)
    assert out and set(out) == {b"\xff\xfbMP3"}
    assert tried[0] == (settings.openrouter_tts_model, settings.openrouter_tts_voice_vi)
    assert len(tried) > 2 and set(tried[1:]) == {fallback}  # one voice for the whole reading
    assert all(json.loads(r.content)["provider"]["zdr"] is True for r in seen)
    assert used == ["/".join(fallback)]
    switch = [r.getMessage() for r in caplog.records if "reading with" in r.getMessage()]
    assert switch == [f"tts {tried[0][0]} cannot start, reading with {fallback[0]}"]


async def test_a_main_voice_that_hangs_hands_the_reading_to_the_fallback_soon(wire, monkeypatch):
    seen, _, answer = wire
    monkeypatch.setattr(voice, "START_S", 0.05)

    async def handler(request):
        if json.loads(request.content)["model"] == settings.openrouter_tts_model:
            await asyncio.sleep(5)  # well short of the client's read timeout, still too long
        return httpx.Response(200, content=b"\xff\xfbMP3")

    answer["handler"] = handler
    used: list[str] = []
    out = await asyncio.wait_for(anext(voice.speech("Chào bạn.", "vi", used)), 1)
    assert out == b"\xff\xfbMP3" and used[0].startswith(settings.openrouter_tts_fallback_model)


async def test_without_a_fallback_a_main_voice_failure_is_voice_unavailable(wire, monkeypatch):
    seen, _, answer = wire
    answer["handler"] = _main_down
    monkeypatch.setattr(settings, "openrouter_tts_fallback_model", "")
    with pytest.raises(VoiceUnavailableError):
        await anext(voice.speech("Chào bạn.", "vi"))
    assert len(seen) == 1


async def test_a_ok_reply_that_is_not_json_is_voice_unavailable(wire):
    _, _, answer = wire
    answer["handler"] = lambda r: httpx.Response(200, content=b"<html>gateway</html>")
    with pytest.raises(VoiceUnavailableError):
        await voice.transcribe(b"a", "audio/wav", "vi")
