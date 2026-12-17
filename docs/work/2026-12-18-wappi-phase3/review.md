# Review: Wappi Phase 3 backend

Base: d5b5f29. R1 package snapshot: 5501f60 (`sdlc-review-d5b5f29-5501f60.md`). Budget: R1 full (Opus) plus up to two scoped rounds.

## R1 (full, Opus): must 0, should 1, minor 4

| # | Finding | Fix | Test |
|---|---|---|---|
| 1 Should | An outage while drafting (start_plan dry run, notification preference read) was taken as "no card": wrong card (notify_tier instead of a plan) or the event lost. | `proactive._away` raises on `UNAVAILABLE` from any draft, so the broker delivers the event again. | `test_a_service_away_leaves_the_event_to_be_delivered_again` (account, energy, plan dry run, notification) |
| 2 Minor | The daily check-in ran at worker start, so a restart at night pushed at night. | Job runs hourly and emits only in the home's 08:00 hour; notification keeps one push per plan. | `test_the_checkin_goes_out_only_in_the_morning_hour` |
| 3 Minor | Two taps on an old (pre-table) answer: the second waited on the message lock, then found no action (404). | `_locked` selects again after any adoption attempt, so it sees the rows the first tap moved. | `test_two_taps_on_an_old_answer_both_find_the_action` |
| 4 Minor | The result stream was cut without `action_result` when the conversation was deleted while it waited. | `result_events` ends with the last state seen. | `test_a_stream_whose_action_is_deleted_ends_with_its_last_state` |
| 5 Minor | Both money watches firing in one run made two cards and two pushes. | `proactive._waiting`: no new card while a system card for this member and home is still proposed and not expired. | `test_a_second_money_alert_while_a_card_waits_adds_nothing` |

Ruling on finding 3's other option (delete `_adopt`): kept. The task asks to keep reading old rows, and prod may run another deploy shape than dev's fixed container. Cost if wrong: about 25 lines that never run.

Declined to judge (reviewer), with the decision taken:
- A money watch hit now gives the owner two pushes: the alert and the Wappi card. Kept: they say different things (what happened, what Wappi prepared), and the alert push follows `notify_anomaly`/watch ownership as before.
- The check-in and Wappi pushes have no preference switch. Kept for now: the check-in belongs to a plan the user started, the card to a watch the user set and to consent `wappi`; both are one push per plan or per conversation.
