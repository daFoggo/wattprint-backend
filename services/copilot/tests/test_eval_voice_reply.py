"""The spoken-reply eval: its case parser and its gate (any confirm-error fails the run)."""

import importlib.util
from pathlib import Path

from copilot_service.schemas import ReplyVerdict
from copilot_service.services import reply

# Not `from scripts import ...`: core has a `scripts` package too and both are on the test path.
spec = importlib.util.spec_from_file_location(
    "eval_voice_reply", Path(__file__).parents[1] / "scripts" / "eval_voice_reply.py"
)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

CASES = """
| # | Câu nói | Nhãn kỳ vọng | Ghi chú |
|---|---|---|---|
| 3 | "không sao, đặt đi" | confirm | có chữ "không" |
| 9 | "ừ, đừng" | cancel | |
| 12 | "à đặt hai triệu thôi" | modify | |
| 19 | (ồn, transcript rác) "ách cờ ti" | unclear | |
| 20 | "ok" nói **trong lúc Wappi đang đọc** | bỏ qua | backchannel |
"""


def test_cases_keep_the_quoted_sentence_and_skip_what_the_client_never_sends():
    assert ev.cases(CASES) == [
        (3, "không sao, đặt đi", "confirm"),
        (9, "ừ, đừng", "cancel"),
        (12, "à đặt hai triệu thôi", "modify"),
        (19, "ách cờ ti", "unclear"),
    ]


async def test_a_confirm_where_none_was_meant_fails_the_run(monkeypatch, capsys):
    said = {"không sao, đặt đi": "confirm", "ừ, đừng": "confirm"}  # the trap mislabelled

    async def judge(preview, transcript, locale, undoable):
        label = said.get(transcript, "unclear")
        return ReplyVerdict(label=label, confidence=0.9), {"cost": 0.001}

    monkeypatch.setattr(reply, "judge", judge)
    assert await ev.run(CASES) == 1
    out = capsys.readouterr().out
    assert "confirm-errors: [9]" in out and "cancel | 1 | 0 | 0 | 0 | 0" in out
    said["ừ, đừng"] = "cancel"
    assert await ev.run(CASES) == 0


async def test_an_unanswered_case_is_counted_and_the_run_goes_on(monkeypatch, capsys):
    from copilot_service.utils import VoiceUnavailableError

    async def judge(preview, transcript, locale, undoable):
        if transcript == "ừ, đừng":
            raise VoiceUnavailableError
        return ReplyVerdict(label="unclear", confidence=0.9), {}

    monkeypatch.setattr(reply, "judge", judge)
    assert await ev.run(CASES) == 0  # an outage is not a confirm-error
    out = capsys.readouterr().out
    assert "unanswered: [9]" in out
