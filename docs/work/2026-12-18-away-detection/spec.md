# Away detection (T20)

Record: Orca task_765b4969867c. Lane L (energy, expect, insight and tools modules; a new route). The owner
delegated the calls ("decide the details yourself"); that is this spec's approval.

## Problem

The demo chart drops to about 99 W on 16–17/12/2026: the REFIT replay lands on 31/12/2014–1/1/2015, when house 2
stood empty. The data is real, but nothing tells the user or the baselines that it was an away period. The forecast
learns "idle" as a normal day, a savings plan counts the empty days as savings, and Wappi cannot say "you were away".

## Outcome

- The backend finds away periods from each home's own readings. It uses no dates, no holiday calendar, no per-home
  setting and no demo special case.
- `GET /api/v1/energy/away?since&until` returns them for the web and Expo banner.
- Forecast training, its level and routine inputs, device-anomaly history and savings-plan days leave away periods
  out. Past bills stay as they are.
- The Wappi tools `compare_periods` and `explain_usage` include the away periods that overlap the spans they compare (field `away`: `from`, `to` in local time, `confidence`), never those in a gap between them.

## Calibration (dev data, REFIT house 2, `reading_1h`)

| Hours | avg_w | max_w |
|---|---|---|
| Away, 15/12 10:00 to 18/12 (local) | 78–157 | mostly 80–280, one 878, one 634 |
| Normal December nights | 270–420 | 420–580 |
| Normal November nights | 120–145 | 185–230 |
| Held reading, 17/11 13:00 to 18/11 08:00 (20 h) | 153 | 153 (max = min) |

Over the 28 days before the trip, the p5 of hourly avg_w is 153 W and the p10 is 243 W. Normal days use 10–20 kWh
and away days about 2 kWh.

## Rule (pure function `find_away`, `energy/services/away.py`)

Input: hourly main-meter rows (avg_w, min_w, max_w) on a full hourly index. An hour is unknown (NaN) when it is
missing, when the meter covered under 54 minutes, or when max = min. A held value means a gap, not a quiet home.

| Step | Rule | Why |
|---|---|---|
| Floor | p5 of known hourly avg_w over the 28 days up to each hour (trailing) | The home's own standby, learnt from its data. p10 already reaches into December's heated nights. Because the window trails, a caller that reads 133 days (forecast refresh) or 393 days (training) finds the same runs as the endpoint's 28 + window. |
| Quiet hour | 3-hour centred mean of avg_w ≤ floor × 1.5 + 50 W, and the hour's max_w ≤ floor + 1000 W | The mean absorbs single fridge or defrost hours (157 W in a 78 W stretch). The max cap catches an appliance cycle such as a kettle, an AC or a washer, which a mean would hide. |
| Trim | Edge hours of a run whose own avg_w is over the threshold are dropped | The centred mean leaks one hour past each edge. Edges are trimmed by the same threshold. |
| Run | 24 or more consecutive quiet hours, no unknown hour inside | An away period lasts at least one full day. A night dip (8 h) and an office day never qualify. |
| Enough history | At least 7 full days (22 or more known hours) in the 28 days before the run | A new home has no "usual" to compare with |
| Clearly low | The run's kWh per day < 0.5 × the median kWh of the full days in the 28 days before it | Rules out a frugal but occupied day. |
| Always flat | No away when quiet hours are over 50 % of the known hours in the 28 days before the run | A home kept flat by always-on loads is never marked away. Runs already found are left out of this share and of the median, so a long trip does not hide the next one. |
| Confidence | 0.5 + 0.25 × depth + 0.25 × length, rounded to 0.01. depth = 1 − ratio / 0.5, length = min(1, hours / 72). | 0.5 at the edge of each rule, 1.0 for a 3-day run with no use |

`away_periods(session, home_id, since, until)` reads `reading_1h` for [since − 28 days, until), so the floor and the
typical day come from the home's trailing history. It returns the runs that overlap [since, until), unclipped, as
far as the read data reaches. A run that is still going is returned once it has 24 hours.

### Daily members

A daily member sees day buckets only. Hour-precise leave and return times would show when people come and go. Such a
member gets whole local days: a day that is already over counts when 18 or more of its hours lie in a run. Runs of
such days are merged, and each period runs from midnight to midnight. Confidence is the highest confidence of the
runs it covers. This is where the "≥ 18 h, so partial days count" rule applies.

## Contract

`GET /api/v1/energy/away?since=<iso>&until=<iso>` is any member's route, like `/energy/series`. The window must
use aware datetimes, have since < until, and span at most 90 days; otherwise the route answers 422.

```json
[{"start": "2026-12-15T03:00:00Z", "end": "2026-12-18T03:00:00Z", "kind": "away", "confidence": 0.91}]
```

A separate route, chosen over a field in `/energy/series`:

- `/series` returns a bare list, so a field there means a breaking change of shape for both clients.
- The banner needs the periods once per chart window, not per point.
- `/overview` covers today only.

## Effects

| Where | Change | Why it is cheap and safe |
|---|---|---|
| `expect.excluded_hours` (home and device model training) | Away hours are excluded, as demo events already are | Same mechanism; the training rows only shrink |
| `expect.feature_frame` `base_7d` | A day with 18 or more away hours is left out of the 7-day level | After a trip, the level would otherwise drop and the forecast would come out low for a week |
| `expect` presence routine (`feature_frame`, `activity_ratio`) | Away hours are unknown, not "nobody active" | The routine would otherwise learn the trip as four weeks of an empty house |
| `insight.detectors._device_anomalies` | Away periods join the demo events that `outside_events` leaves out of a device's past | The existing guard, the style the task names |
| `insight.plans.freeze_plans` and `progress` | Every hourly run sets `away: true` on the plan's stored days with 18 or more away hours (from the plan's start to now) and clears it elsewhere; `progress` leaves those days out of the sums and of `days_measured` | An empty house would read as a big saving. A trip's first day is often frozen before the trip has lasted 24 hours, so the flag follows the data; it changes no stored number. `PlanDay.away` is additive (default false). |
| Bills | None | Money of past bills never changes |

Not changed:

- `_standby_high` compares the p5 of night power. Away nights sit at the standby floor, so they do not move a p5
  and cannot raise a false alert.
- `_usage_anomaly` flags excess only, and an away day has none.

## Areas of concern

- REFIT has holes and held values. A hole breaks a run, so a trip that has a data gap in the middle shows as two
  periods, or none if each half is under 24 h. That is conservative by design.
- A long absence that fills most of the 28-day history pushes the median day down, and it can then go undetected.
  The rule prefers missing an away period to marking an occupied home.
- Every caller of `feature_frame` now reads `reading_1h` once more (about 5 weeks of one series, a few hundred rows).
