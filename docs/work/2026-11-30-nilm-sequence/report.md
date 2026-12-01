# Pooled sequence NILM on REFIT and ECO

The long-context model was the strongest of the paired REFIT variants. It earned an operating point for refrigeration. The fixed ECO evaluation supports offline follow-up and rejects automatic labeling for this pilot.

The estimator jointly learns scores and watts for refrigeration, kettle and washer from nine REFIT homes. Each arm sees the same sampled rows and uses current and trailing meter data. Multi-scale features describe power variation over 1, 4, 16 and 32 minutes. Missing or rejected loads remain unattributed. Only the REFIT validation homes selected the context and thresholds. Selection used the confirmed joint allocation after meter balancing. The validation development minimum was 90% reference coverage before the existing 95% external gate. H8/H19/H21 were excluded from this loop. The paired 0.50 development mean Energy F1 was 0.247 for short history and 0.427 for multi-scale history. The frozen operating cutoff for refrigeration was 0.35. Kettle and washer remained disabled.

## Frozen ECO test

| Home | Reference coverage | ON intervals | Precision | Recall | Energy F1 | Eligibility |
|---|---:|---:|---:|---:|---:|---|
| H1 | 99.97% | 75 | 0.561 | 0.586 | 0.637 | Eligible |
| H2 | 99.93% | 222 | 0.917 | 0.686 | 0.749 | Eligible |
| H3 | 75.90% | 97 | 0.574 | 0.952 | 0.598 | Insufficient coverage |
| H4 | 99.58% | 0 | 1.000 | 0.682 | 0.410 | Insufficient ON intervals |
| H5 | 100.00% | 100 | 0.520 | 0.956 | 0.607 | Eligible |
| H6 | 100.00% | 392 | 0.711 | 0.932 | 0.720 | Eligible |

Only H2 met precision and recall on the four eligible homes. Refrigeration had median Energy F1 0.679 across those four. The posthoc confidence sweep tried 11 cutoffs from 0.20 to 0.95. H2 remained the only eligible home with a tested point satisfying the precision, recall and energy targets together. That sweep provides diagnostic evidence against fixing this result with a confidence threshold alone. It did not alter the frozen model, threshold or pilot decision.

On H4 the combined plug reference was above the ON threshold throughout scored intervals, and precision therefore does not measure resistance to false alarms. H3 has missing reference observations. The frozen dates measure five days per home. The class is monitored refrigeration, including the freezer branch where ECO provides one.

## Product decision

Among the tested 15-second P-only options, keep the multi-scale model as the research comparator. WattPrint can show verified appliance totals when a dedicated meter provides them. An inferred label from the current fleet model has insufficient independent precision for automatic rollout. The FIRED comparison established the feasibility of low-volume summaries from richer electrical input. The next discriminating test requires synchronized P and an additional electrical feature on multiple labeled households, with the same P-only model and meter-aware calibration as comparators. The UK-DALE Annoticity mains files checked here provided apparent power in VA, whereas this model was calibrated on active power in W. Those files were excluded.

## Reproducibility

ECO inputs come from the public Annoticity day API under meters, with exact day and meter IDs in the manifest. Keep the downloaded binaries outside Git. Run from the backend repository with locked dependencies:

```powershell
python -m scripts.nilm_sequence docs/work/2026-11-30-nilm-sequence/results.json --eco <eco-cache>
```

The full paired development and frozen ECO tables are in [results.json](results.json). Two review rounds and verification evidence are in [review.md](review.md). The fixed development comparator is preserved in [development-final.json](development-final.json). The diagnostic confidence sweep is in [eco-posthoc-thresholds.json](eco-posthoc-thresholds.json).

Sources. [REFIT data descriptor](https://doi.org/10.1038/sdata.2016.122), [ECO study](https://vs.inf.ethz.ch/publ/papers/beckel-2015-dissertation.pdf), [Annoticity API](https://github.com/voelkerb/annoticity#api).
