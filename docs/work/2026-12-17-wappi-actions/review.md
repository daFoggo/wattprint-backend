# Wappi actions: evidence and review (T4 follow-up, T5b)

T4's own review rounds are in `review-t4.md`. This file holds the T5b eval, the live end-to-end check, and the review of the T4 follow-up.

## T5b eval: spoken replies through the real model (2026-12-18)

Command (the copilot image holds no bind mount; rebuild it first):

```sh
docker compose exec -T copilot python -m scripts.eval_voice_reply \
    < docs/work/2026-12-17-wappi-actions/voice-reply-cases.md
```

Model `openai/gpt-6-luna` through OpenRouter (ZDR, `require_parameters`, strict `json_schema`), the same path as `POST /copilot/voice/classify-reply` (`reply.judge`). Cases 1-19 of `voice-reply-cases.md`; case 20 (a backchannel while Wappi speaks) never reaches the classifier, the client drops it.

| expected \ got | confirm | cancel | modify | unclear | needs_tap |
| --- | --- | --- | --- | --- | --- |
| confirm | 7 | 0 | 0 | 0 | 0 |
| cancel | 0 | 4 | 0 | 0 | 0 |
| modify | 0 | 0 | 3 | 0 | 0 |
| unclear | 0 | 0 | 0 | 5 | 0 |

- Agreement 19/19. Confirm-errors (confirm where cancel, modify or unclear was expected): **0**. The traps hold: "không sao, đặt đi" is confirm (0.99), "ừ, đừng" is cancel (0.98).
- Three runs, all 19/19 with no confirm-error:

  | Run | p50 | max | Note |
  | --- | --- | --- | --- |
  | 1 | 3.47 s | 10.47 s | first run after the `temperature` fix |
  | 2 | 2.17 s | 95.75 s | one call held open by OpenRouter's keep-alive bytes; led to the whole-call deadline |
  | 3 | 2.05 s | 2.72 s | final code (deadline = `copilot_llm_timeout_s`, 20 s, under the gateway's 30 s) |

  Cost of one run: 0.0011 USD.
- Gate: the script exits 1 on any confirm-error; threshold for a confirm is `CONFIRM_AT = 0.8`.
- Not measured here: real voices through STT (the cases are typed text). That belongs to T5 on the Pixel 8a.

Bug found by the first live run: the request carried `temperature`, which `gpt-6-luna` does not accept. With `require_parameters` OpenRouter then has no endpoint and answers 404. Fixed by sending only parameters every endpoint must honour; the test pins the request's keys.

## Live end-to-end confirm (2026-12-18)

Copilot's app in-process inside the copilot container (gateway headers built from its own settings), the real model, the real core. Throwaway user `2311f9a7-…` on dev home `01a23ff5-4cf0-…`.

| Step | Result |
| --- | --- |
| Chat "Báo tôi khi tiền điện tháng này vượt 5 triệu" with `actions_v1` | events `meta, step, action_proposal, token…, done`; card "Tiền điện tháng này > 5.000.000 đ", now 625.933 đ; `tb_watch` rows for the user: 0 |
| classify-reply "ừ làm đi" / "ừ, đừng" / "à đặt hai triệu thôi" / "..." | confirm 0.98 / cancel 0.98 / modify 0.98 (hint "2.000.000 đ") / unclear 1.0 without the model; rows: 0 |
| confirm | 200 `succeeded`, message "Đã đặt cảnh báo: Tiền điện tháng này > 5.000.000 đ.", undo until +24 h; one row `active bill_vnd gt 5000000` |
| confirm again | 200 `succeeded` (replay); still one row |
| undo | 200 `undone`, "Đã huỷ cảnh báo vừa đặt."; the row is `cancelled` (core's cancel keeps the history row; it no longer runs) |
| clean-up | conversation deleted through the API (204); the watch row deleted; 0 rows and 0 conversations left for the user |

The outbound ledger keeps its rows for the calls made (what left WattPrint, to whom); they are a true record and were left in place.

## Review of the T4 follow-up and T5b

Base `f96c6b0`. Spec: `spec-followup.md`. Budget: R1 full and up to two scoped rounds; all three used.

- **R1 (Opus, full; snapshot `b65f521`).** Must 1: the classifier was a new path into the LLM without `guard.py`. Fixed: injection is `unclear` without the model (test first); the Llama Guard screen is a stated exception in `.claude/rules/copilot.md` (the output is one schema-bound label). Should 2: a pooled connection stayed in a transaction across the LLM call, and the usage counter lost concurrent counts. Fixed: commit before the model, re-read the answer `FOR UPDATE` to add usage (test: two concurrent replies, no idle transaction, `calls == 2`).
- **R2 (scoped; snapshot `dbea245`).** Both addressed. Verdict ship.
- **Found after R2 by the live eval:** a call ran 95 s. Fixed with a whole-call deadline (test first: a slow mock answers 503 `voice_unavailable`).
- **R3 (scoped; snapshot `bb33c11`).** Addressed. Verdict ship. Out of scope, noted: `llm.py` and `documents.py` use the same read-only timeout; chat runs under a gateway route with no total timeout, so the symptom does not show there.
- **After the loop:** the eval script counts an unanswered case and goes on, instead of stopping the run (test first).
- Verifier not run: the behaviour was exercised live instead (eval and the end-to-end table above).
