# FIRED benchmark with a small download

Use only the FIRED 50 Hz summary for six dates and three meters. This provides matching active, reactive and apparent power. Dates are 2020-07-22, 23, 25, 26, 28 and 29. Meters are three-phase mains `smartmeter001`, fridge `powermeter09` and kettle `powermeter16`. Download via the [Annoticity API](https://github.com/voelkerb/annoticity#api). Each day comes to about 259 MB during download and about 0.84 MB after preparing arrays. The official full summary includes other meters and dates. [FIRED archive options](https://github.com/voelkerb/FIRED_dataset_helper#download).

Each file is available as `https://annoticity.voelkerb.com/api/datasets/fired/meters/<meter>/days/<date>`. Save it as `<date>-<meter>.bin`. Run from the backend repository with its locked NILM environment:

```powershell
python -m scripts.nilm_fired <cache-directory> <development.json>
python -m scripts.nilm_fired <cache-directory> <results.json> --final
```

The loader accepts the three source files or a compact per-day NPZ with the arrays returned by `load`. To reproduce compaction, write the feature dictionary as individual NPZ arrays, label array as `y` and JSON-encoded coverage as `coverage`. Validate by reading before removing working copies.

All arms predict both probes jointly for the same 15-second bins. Each uses the current completed bin and the preceding 45 seconds. The P arm at one second adds within-bin min, max, standard deviation and last value. P/Q/S adds reactive and apparent power statistics. Date 26 is development. The final dates are later observations from the same apartment. The coverage guard enforces at least 95% common bins. A short independent transport check decoded synchronized waveform samples at 8 kHz on mains and 2 kHz on a submeter. The benchmark quantifies P/Q/S derived from waveforms. Harmonics and transient morphology need their own matched-window evaluation.

## Final scoring

| Input | Date | Load | ON bins | Precision | Recall | Energy F1 | Actual kWh | Estimated kWh |
|---|---|---|---:|---:|---:|---:|---:|---:|
| p_15s | 2020-07-28 | fridge | 3218 | 0.983 | 0.945 | 0.926 | 0.630 | 0.611 |
| p_15s | 2020-07-28 | kettle | 16 | 0.571 | 0.750 | 0.508 | 0.126 | 0.231 |
| p_15s | 2020-07-29 | fridge | 2676 | 0.901 | 0.810 | 0.821 | 0.535 | 0.515 |
| p_15s | 2020-07-29 | kettle | 11 | 0.240 | 0.545 | 0.327 | 0.092 | 0.208 |
| p_1s | 2020-07-28 | fridge | 3218 | 0.972 | 0.956 | 0.929 | 0.630 | 0.624 |
| p_1s | 2020-07-28 | kettle | 16 | 0.385 | 0.938 | 0.491 | 0.126 | 0.312 |
| p_1s | 2020-07-29 | fridge | 2676 | 0.909 | 0.877 | 0.860 | 0.535 | 0.528 |
| p_1s | 2020-07-29 | kettle | 11 | 0.256 | 0.909 | 0.356 | 0.092 | 0.349 |
| pqs_1s | 2020-07-28 | fridge | 3218 | 0.972 | 0.957 | 0.932 | 0.630 | 0.621 |
| pqs_1s | 2020-07-28 | kettle | 16 | 0.368 | 0.875 | 0.494 | 0.126 | 0.309 |
| pqs_1s | 2020-07-29 | fridge | 2676 | 0.987 | 0.800 | 0.859 | 0.535 | 0.467 |
| pqs_1s | 2020-07-29 | kettle | 11 | 0.256 | 0.909 | 0.361 | 0.092 | 0.341 |

Six compact files total 5,049,170 bytes. The downloaded day binaries were removed after validating the compressed arrays.

See [final JSON](results.json), [development JSON](development.json) and [review](review.md).
