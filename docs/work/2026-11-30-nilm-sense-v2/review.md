# Review Sense v2

- Base: `4edcf0de93eafda5bf263e837dd3a0f7ffc42593`, snapshot v1. Lane L, one full review and up to two scoped follow-ups.
- R1, snapshot `e7b64104457003d04fb6cfc8218078aed54e476f`. Fix all eight findings.
- R2, snapshot `eeab3fa57cfdbc274800647121d0b13520a6f603`. All findings addressed. Verdict ship for offline evaluation.

| # | R1 | Resolution checked in R2 |
|---|---|---|
| 1 | Scoring lost burst grouping and ignored potentially matching unnamed clusters. | Reuse the temporal group in scoring. Competing labels and unnamed matches cause abstention. |
| 2 | Single-channel targets omitted extra monitored appliances in the same class. | Sum same-class channels. Verify all 20 homes against workbook tabs and the experiment dates. H11 channel 1 was installed after the fitting window. |
| 3 | Clipped aggregate distorted both comparison and energy balance. | Use raw finite meter watts for resampling and balance. |
| 4 | Sparse data could produce an unbalanced total through NaN baseload. | Allocate zero baseload when the meter is finite with insufficient support. Preserve missing meter rows. |
| 5 | Constant plug draw could incorrectly label an unrelated event. | Require compatible changes relative to before and after the event. |
| 6 | Unmetered classes were described as physically absent. | Flag them as unmetered and report unverified kWh. |
| 7 | One validation cluster could enable a class. | Require three accepted clusters, 80% cluster precision and correct clusters in two homes. Store counts and contributing homes. Added a regression after R2. |
| 8 | Centered baseload uses future readings. | Spec records up to 24 hours of lookahead and describes the benchmark as retrospective. |

R1 regressions reproduced clipping, a missing baseload allocation, coincident constant plug load, and missing burst-group information before the correction. No findings rejected or deferred. The benchmark verdict is tracked in [report.md](report.md).

The machine checks use a temporary locked CPython 3.14 environment. The automatic hook selected CPython 3.15 and attempted a PyYAML source build that requires Visual C++ tools. Ruff lint, format and boundary checks passed when rerun in the locked environment. The warehouse/API suite requires Docker, whose engine was unavailable in this session. The isolated NILM tests run without the DB fixture.
Final isolated run collected 22 passing tests across v1 and v2. Full offline benchmark exited 0 on H8, H19 and H21.
