import time

import pytest

from copilot_service.services import guard, llm
from copilot_service.settings import settings
from copilot_service.utils import CopilotUnavailableError

configured = llm.providers  # the real list, before the fixture adds a fake second provider
BACKUP = llm.Provider("backup", "http://backup.invalid", "b-key", "b-model", {})


@pytest.fixture(autouse=True)
def two_providers(monkeypatch):
    monkeypatch.setattr(settings, "openrouter_api_key", "or-key")
    monkeypatch.setattr(llm, "providers", lambda: [*configured(), BACKUP])
    llm._down.clear()
    yield
    llm._down.clear()


def fake(behaviour: dict):
    """Replace the one-provider attempt: behaviour[name] lists deltas, or an exception to raise
    after the deltas given before it."""
    calls = []

    async def attempt(provider, messages, tools, turn):
        calls.append(provider.name)
        for step in behaviour[provider.name]:
            if isinstance(step, Exception):
                raise step
            turn.text += step
            yield step

    return attempt, calls


async def run() -> tuple[str, llm.Turn]:
    turn = llm.Turn()
    out = [d async for d in llm.stream([], None, turn)]
    return "".join(out), turn


async def test_the_first_provider_answers_and_the_second_is_not_called(monkeypatch):
    attempt, calls = fake({"openrouter": ["a", "b"], "backup": ["x"]})
    monkeypatch.setattr(llm, "_attempt", attempt)
    assert (await run())[0] == "ab"
    assert calls == ["openrouter"]


async def test_a_provider_down_before_any_word_hands_over_to_the_other(monkeypatch):
    attempt, calls = fake({"openrouter": [CopilotUnavailableError("400")], "backup": ["hi"]})
    monkeypatch.setattr(llm, "_attempt", attempt)
    text, turn = await run()
    assert text == "hi" and turn.text == "hi"
    assert calls == ["openrouter", "backup"]


async def test_a_provider_that_fails_midway_is_not_retried_on_the_other(monkeypatch):
    attempt, calls = fake({"openrouter": ["par", CopilotUnavailableError("cut")], "backup": ["x"]})
    monkeypatch.setattr(llm, "_attempt", attempt)
    with pytest.raises(CopilotUnavailableError):
        await run()
    assert calls == ["openrouter"]


async def test_a_provider_that_just_failed_is_skipped_for_a_while(monkeypatch):
    attempt, calls = fake({"openrouter": [CopilotUnavailableError("400")], "backup": ["hi"]})
    monkeypatch.setattr(llm, "_attempt", attempt)
    await run()
    calls.clear()
    await run()
    assert calls == ["backup"]


async def test_when_every_provider_is_down_the_last_error_is_raised(monkeypatch):
    attempt, _ = fake(
        {"openrouter": [CopilotUnavailableError("a")], "backup": [CopilotUnavailableError("b")]}
    )
    monkeypatch.setattr(llm, "_attempt", attempt)
    with pytest.raises(CopilotUnavailableError):
        await run()
    # all cooling: the next question still tries them rather than failing without a call
    with pytest.raises(CopilotUnavailableError):
        await run()


async def test_without_any_key_the_assistant_is_unavailable(monkeypatch):
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    monkeypatch.setattr(llm, "providers", configured)
    with pytest.raises(CopilotUnavailableError):
        await run()


async def test_a_handover_drops_what_the_failed_provider_left_on_the_turn(monkeypatch):
    async def attempt(provider, messages, tools, turn):
        if provider.name == "openrouter":
            turn.usage, turn.calls = {"cost": 1}, [llm.Call("c1", "tool")]
            raise CopilotUnavailableError("cut")
        turn.usage = {"total_tokens": 7}
        turn.text += "hi"
        yield "hi"

    monkeypatch.setattr(llm, "_attempt", attempt)
    _, turn = await run()
    assert turn.usage == {"total_tokens": 7, "provider": "backup"}
    assert turn.calls == [] and turn.text == "hi"


async def test_the_cooldown_counts_from_the_moment_of_the_failure(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(llm.time, "monotonic", lambda: clock[0])

    async def attempt(provider, messages, tools, turn):
        if provider.name == "openrouter":
            clock[0] += 20  # a slow failure
            raise CopilotUnavailableError("timeout")
        yield "hi"

    monkeypatch.setattr(llm, "_attempt", attempt)
    await run()
    assert llm._down["openrouter"] == 120.0 + settings.copilot_llm_cooldown_s


async def test_a_retired_provider_left_in_the_order_setting_is_ignored(monkeypatch):
    monkeypatch.setattr(settings, "copilot_llm_order", "OpenRouter, Retired")
    assert [p.name for p in configured()] == ["openrouter"]


async def test_the_real_attempt_sends_openrouter_its_body_and_reads_its_stream(monkeypatch):
    import json

    import httpx

    sent = {}
    sse = (
        "\n\n".join(
            "data: " + json.dumps(c)
            for c in (
                {"choices": [{"delta": {"content": "Chào"}}]},
                {
                    "choices": [
                        {
                            "delta": {
                                "content": "",
                                "tool_calls": [
                                    {
                                        "id": "t1",
                                        "index": 0,
                                        "function": {"name": "w", "arguments": '{"a'},
                                    }
                                ],
                            }
                        }
                    ]
                },
                {
                    "choices": [
                        {"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '":1}'}}]}}
                    ]
                },
                {"choices": [], "usage": {"total_tokens": 9}},
            )
        )
        + "\n\ndata: [DONE]\n\n"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        sent["auth"] = request.headers["authorization"]
        sent["body"] = json.loads(request.content)
        sent["path"] = request.url.path
        return httpx.Response(
            200, content=sse.encode(), headers={"content-type": "text/event-stream"}
        )

    real = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw)
    )
    turn = llm.Turn()
    out = [d async for d in llm.stream([{"role": "user", "content": "x"}], None, turn)]
    assert out == ["Chào"] and turn.usage == {"total_tokens": 9, "provider": "openrouter"}
    assert [(c.id, c.name, c.arguments) for c in turn.calls] == [("t1", "w", '{"a":1}')]
    assert sent["auth"] == "Bearer or-key" and sent["path"].endswith("/chat/completions")
    assert sent["body"]["model"] == settings.openrouter_model
    assert sent["body"]["usage"] == {"include": True}
    assert sent["body"]["max_tokens"] == llm.MAX_TOKENS  # no cap: OpenRouter holds too much credit


HARD = llm.ProviderError("503", hard=True)


def failing(name_to_error: dict):
    async def attempt(provider, messages, tools, turn):
        if provider.name in name_to_error:
            raise name_to_error[provider.name]
        turn.text += "ok"
        yield "ok"

    return attempt


async def test_a_hard_failure_rests_the_provider_at_once(monkeypatch):
    monkeypatch.setattr(llm, "_attempt", failing({"openrouter": HARD}))
    await run()
    assert llm.resting("openrouter")


async def test_a_soft_failure_rests_the_provider_only_if_the_other_one_answers(monkeypatch):
    soft = llm.ProviderError("400", hard=False)
    monkeypatch.setattr(llm, "_attempt", failing({"openrouter": soft}))
    await run()  # backup answered the same request: it is openrouter that is broken
    assert llm.resting("openrouter")


async def test_a_request_both_providers_refuse_rests_neither(monkeypatch):
    soft = llm.ProviderError("400", hard=False)
    monkeypatch.setattr(llm, "_attempt", failing({"openrouter": soft, "backup": soft}))
    with pytest.raises(CopilotUnavailableError):
        await run()
    assert not llm.resting("openrouter") and not llm.resting("backup")


@pytest.mark.parametrize(
    ("status", "hard"),
    [(400, False), (413, False), (422, False), (401, True), (402, True), (429, True), (503, True)],
)
async def test_the_real_attempt_sorts_http_statuses_into_hard_and_soft(monkeypatch, status, hard):
    import httpx

    real = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx,
        "AsyncClient",
        lambda **kw: real(
            transport=httpx.MockTransport(lambda r: httpx.Response(status, text="no")), **kw
        ),
    )
    p = llm.providers()[0]
    with pytest.raises(llm.ProviderError) as e:
        [d async for d in llm._attempt(p, [], None, llm.Turn())]
    assert e.value.hard is hard


async def test_a_network_error_is_a_hard_failure(monkeypatch):
    import httpx

    def boom(request):
        raise httpx.ConnectError("down")

    real = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(boom), **kw)
    )
    with pytest.raises(llm.ProviderError) as e:
        [d async for d in llm._attempt(llm.providers()[0], [], None, llm.Turn())]
    assert e.value.hard is True


async def test_the_turn_says_which_provider_answered(monkeypatch):
    monkeypatch.setattr(llm, "_attempt", failing({"openrouter": HARD}))
    _, turn = await run()
    assert turn.usage["provider"] == "backup"


async def test_the_guard_does_not_call_a_provider_that_is_resting(monkeypatch):
    llm._down["openrouter"] = time.monotonic() + 60

    def boom(*a, **k):
        raise AssertionError("the guard called a resting provider")

    monkeypatch.setattr(guard.httpx, "AsyncClient", boom)
    assert await guard.unsafe("how do I steal power?") is None


def test_the_answer_records_which_providers_its_rounds_came_from():
    from copilot_service.services.chat import Answer

    a = Answer("vi")
    a.count({"prompt_tokens": 5, "provider": "openrouter", "cost": 0.5})
    a.count({"completion_tokens": 2, "provider": "backup"})
    a.count({"completion_tokens": 1, "provider": "backup"})
    assert a.usage["providers"] == ["openrouter", "backup"] and a.usage["cost"] == 0.5


@pytest.mark.parametrize(
    ("code", "hard"), [(400, False), (422, False), (429, True), (503, True), (None, True)]
)
async def test_an_error_chunk_inside_a_200_stream_is_sorted_by_its_code(monkeypatch, code, hard):
    import json

    import httpx

    err = {"message": "x", **({"code": code} if code else {})}
    sse = "data: " + json.dumps({"error": err}) + "\n\n"
    real = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx,
        "AsyncClient",
        lambda **kw: real(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, content=sse.encode())), **kw
        ),
    )
    with pytest.raises(llm.ProviderError) as e:
        [d async for d in llm._attempt(llm.providers()[0], [], None, llm.Turn())]
    assert e.value.hard is hard


async def test_a_refused_call_logs_openrouters_reason(monkeypatch, caplog):
    import httpx

    error = {"message": "not available in your region", "metadata": {"flagged_input": "my words"}}
    answer = httpx.Response(403, json={"error": error})
    real = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(lambda r: answer), **kw),
    )
    monkeypatch.setattr(settings, "openrouter_api_key", "k")
    with pytest.raises(llm.ProviderError) as e:
        [d async for d in llm._attempt(configured()[0], [], None, llm.Turn())]
    assert "not available in your region" in caplog.text
    assert "my words" not in caplog.text  # a moderation refusal quotes the question
    assert "region" not in e.value.message  # the message reaches the user


async def test_openrouter_is_asked_to_keep_and_train_on_nothing(monkeypatch):
    import json

    import httpx

    from copilot_service.services import documents

    zdr = {"zdr": True, "data_collection": "deny"}
    monkeypatch.setattr(settings, "openrouter_api_key", "k")
    assert configured()[0].extra["provider"] == zdr
    monkeypatch.setattr(settings, "openrouter_fallback_model", "b")
    assert configured()[0].extra["models"] == ["b"]
    monkeypatch.setattr(settings, "openrouter_fallback_model", "")  # empty: no fallback
    assert "models" not in configured()[0].extra

    bodies = []

    def answer(request):
        bodies.append((request.url.host, json.loads(request.content)))
        if request.url.path.endswith("/embeddings"):
            n = len(bodies[-1][1]["input"])
            return httpx.Response(200, json={"data": [{"embedding": [0.0] * 1024}] * n})
        return httpx.Response(200, json={"choices": [{"message": {"content": "safe"}}]})

    real = httpx.AsyncClient
    for module in (guard, documents):
        monkeypatch.setattr(
            module.httpx,
            "AsyncClient",
            lambda **kw: real(transport=httpx.MockTransport(answer), **kw),
        )
    await guard.unsafe("Hôm nay bao nhiêu kWh?")
    await documents._call("k", "m", ["x"])
    assert [b.get("provider") for _, b in bodies] == [zdr, zdr]
    assert bodies[0][1]["max_tokens"] == 32  # uncapped, a low balance would skip the guard
    assert bodies[0][1]["temperature"] == 0  # the same question always gets the same verdict
