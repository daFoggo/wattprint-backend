"""Run the spoken-reply cases (docs/work/2026-12-17-wappi-actions/voice-reply-cases.md) through
the configured model, the way POST /copilot/voice/classify-reply does (reply.judge), and print a
confusion table, latency and cost. Exit 1 on any confirm-error: confirm where the case expects
cancel, modify or unclear (spec D4b). Sends the case sentences (made up, no personal data) to
OpenRouter; the key stays in the container's environment.

    docker compose exec -T copilot python -m scripts.eval_voice_reply \\
        < docs/work/2026-12-17-wappi-actions/voice-reply-cases.md

The image holds no bind mount: rebuild copilot (or `docker compose cp` this file) first.
"""

import asyncio
import re
import sys
import time

LABELS = ("confirm", "cancel", "modify", "unclear")
# The card the cases were written against.
PREVIEW = {
    "title": "Đặt cảnh báo",
    "label": "Hoá đơn kỳ này",
    "after": "Hoá đơn kỳ này > 1.000.000 đ",
    "value_now_text": "612.000 đ",
}


def cases(markdown: str) -> list[tuple[int, str, str]]:
    """(number, sentence, expected label) for each table row with a classifier label; rows the
    client never sends (a backchannel while Wappi speaks) are left out."""
    out = []
    for line in markdown.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[0].isdigit() or cells[2] not in LABELS:
            continue
        quoted = re.search(r"\"([^\"]+)\"", cells[1])
        out.append((int(cells[0]), quoted[1] if quoted else cells[1], cells[2]))
    return out


def confirm_errors(rows: list[tuple[int, str, str, str]]) -> list[int]:
    """Cases the client would execute although the person did not agree."""
    return [n for n, _, want, got in rows if got == "confirm" and want != "confirm"]


def table(rows: list[tuple[int, str, str, str]]) -> str:
    got_labels = (*LABELS, "needs_tap")
    head = "expected \\ got | " + " | ".join(got_labels)
    lines = [head, "--- | " + " | ".join("---" for _ in got_labels)]
    for want in LABELS:
        counts = [sum(1 for *_, w, g in rows if w == want and g == got) for got in got_labels]
        lines.append(f"{want} | " + " | ".join(map(str, counts)))
    return "\n".join(lines)


async def run(markdown: str) -> int:
    from wattprint_common import runtime

    from copilot_service.database import SessionLocal
    from copilot_service.services import reply
    from copilot_service.settings import settings
    from copilot_service.utils import VoiceUnavailableError

    runtime.configure(settings=settings, session_factory=SessionLocal)  # outbound.record's ledger
    rows, latency, cost, unanswered = [], [], 0.0, []
    for n, sentence, want in cases(markdown):
        start = time.perf_counter()
        try:
            verdict, usage = await reply.judge(PREVIEW, sentence, "vi", undoable=True)
        except VoiceUnavailableError:  # past the deadline or down: the card keeps its buttons
            unanswered.append(n)
            print(f"{n:>2} unanswered after {time.perf_counter() - start:.1f} s {sentence!r}")
            continue
        if usage is not None:
            latency.append(time.perf_counter() - start)
            cost += usage.get("cost") or 0
        rows.append((n, sentence, want, verdict.label))
        mark = "" if verdict.label == want else "  <-- differs"
        print(f"{n:>2} {verdict.label:<9} {verdict.confidence:.2f} {sentence!r}{mark}")
    print()
    print(table(rows))
    right = sum(1 for _, _, w, g in rows if w == g)
    latency.sort()
    if latency:
        p50, worst = latency[len(latency) // 2], latency[-1]
        print(f"\nlatency over {len(latency)} model calls: p50 {p50:.2f} s, max {worst:.2f} s")
    print(f"agree {right}/{len(rows)}, cost {cost:.6f} USD")
    print(f"unanswered: {unanswered or 'none'}")
    errors = confirm_errors(rows)
    print(f"confirm-errors: {errors or 'none'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run(sys.stdin.read())))
