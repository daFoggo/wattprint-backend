# Supervised state of the art in NILM and its transfer to unseen homes

Scope note. Residential, low-frequency (<= 1 Hz) supervised NILM, 2015-2026, read against the target use case (new home, aggregate only, no per-home labels). Reading status is tagged on every source: [FULL TEXT READ], [PARTIAL: sections named], or [ABSTRACT/SNIPPET ONLY]. Numbers were taken from the paper's own tables; where a table had to be reconstructed from PDF text order this is said. All "x-fold" or "% drop" figures that I computed myself are in the Inferences blocks, not in Cited Findings. A register of all sources with reading status is at the end of the last section.

## 1. NILMFormer (EDF, KDD 2025): what must be trained, with what data, what it delivers on seen vs unseen homes, what EDF deployed

### Takeaway
NILMFormer is a fully supervised, one-model-per-appliance, sequence-to-sequence Transformer trained on sub-metered houses (4 UK-DALE houses, 17 REFIT houses, hundreds of private EDF houses) at 1-30 min sampling with active power only; every number in the paper is already an unseen-house, same-dataset number, and there is no seen-house, cross-dataset or event-detection (F1) result. On unseen UK-DALE/REFIT houses it is the best of 11 models but its matching ratio is only 0.05-0.19 for microwave, 0.17-0.36 for washing machine and 0.20-0.33 for REFIT dishwasher; what EDF deployed is a weekly batch job on 30-min smart-meter data returning per-period energy shares for large loads, not real-time per-appliance tracking.

### Cited Findings

Citation. A. Petralia, P. Charpentier, Y. Kadhi, T. Palpanas, "NILMFormer: Non-Intrusive Load Monitoring that Accounts for Non-Stationarity", Proc. 31st ACM SIGKDD (KDD '25), pp. 4761-4772, doi:10.1145/3711896.3737251; arXiv:2506.05880v1 (6 Jun 2025). [FULL TEXT READ: arXiv PDF incl. appendices A-C; reference list skimmed] — [arXiv](https://arxiv.org/abs/2506.05880); page range and DOI as given in the NILMBench2026 reference list [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

Problem setting and labels
- The model "takes as input a subsequence of an entire household smart meter reading and outputs the individual consumption for an appliance" (Sec. 4.1); the input is a univariate active-power series plus its timestamps (minute, hour, day-of-week, month), no reactive power, no voltage/current (Sec. 3, Sec. 4.1.3) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Labels needed: time-aligned per-appliance sub-meter power for every training house; the paper uses datasets "that provide the total power consumed by the house ... and the individual load power measurement for a set of appliances" (Sec. 5.1). No label from the test home is used — [NILMFormer](https://arxiv.org/abs/2506.05880)
- One model per appliance: results are reported per "disaggregation case" (dataset x appliance), and for deployment "The final delivered algorithm uses a separate model for each appliance" (Sec. 6.1) — [NILMFormer](https://arxiv.org/abs/2506.05880)

Datasets, sampling, windows (Table 1, Sec. 5.1)
- UKDALE: 5 houses, avg 223 days, resampled to 1 min, max power 6000 W, appliances dishwasher, washing machine, microwave, kettle, fridge. REFIT: 20 houses, avg 150 days, 1 min, max 10000 W, dishwasher, washing machine, microwave, kettle. EDF1 (private): 10 min, max 24000 W, central heater, heat pump, water heater, "white usages" (dishwasher + washing machine + dryer merged into one channel). EDF2 (private): 24 houses, avg 1 year, 30 min, max 13000 W, electric vehicle — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Window lengths w = 128, 256, 512 samples, non-overlapping; windows with missing values discarded; data scaled by the dataset max power (Sec. 5.1.3, 5.2.1). At 1 min this is 2.1 h, 4.3 h, 8.5 h of context; at 30 min, 2.7 to 10.7 days — window lengths from [NILMFormer](https://arxiv.org/abs/2506.05880); durations are simple arithmetic
- Internal inconsistency (report, do not resolve): Table 1 lists EDF1 with 369 houses while Sec. 5.1.2 says "358 houses in France between 2010 and 2014"; Sec. 5.1 also says "For EDF2, which contains more than 350 houses, 70% of the houses were used for training" although EDF2 is the 24-house dataset; and Fig. 4 / Sec. 5.3 label the electric-vehicle case "EDF1" while Table 1 puts EV in EDF2 — [NILMFormer](https://arxiv.org/abs/2506.05880)

Train/test protocol
- "we evaluate the model's performance based on real-world scenarios using unseen data from different houses within the same dataset ... Distinct houses were used for training and evaluation" (Sec. 5.1.3) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- UKDALE: houses 1, 3, 4, 5 train, house 2 test ("only houses 1 and 2 contained all the appliances"); 80% of house 1 trains, 20% validates. REFIT and EDF1: 2 houses test, 1 house validation, remaining houses train. The other private dataset: 70% train / 10% validation / 20% test by house — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Appendix C: "All reported scores are averaged over three household-disjoint train/test splits generated with seeds {0, 1, 2}" (the UKDALE split is nevertheless fixed to house 2 in Sec. 5.1.3) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Training recipe (Table 5): Adam, lr 1e-4, ReduceLROnPlateau, batch 64, max 50 epochs, early stopping 10 epochs, MSE loss; hardware 4x Tesla V100. NILMFormer has 0.385 M parameters at all three window lengths (Table 4) — [NILMFormer](https://arxiv.org/abs/2506.05880)

Baselines and metrics
- Ten baselines re-implemented in PyTorch (BERT4NILM from the authors' code) "using the default parameters provided by the authors": BiLSTM, BiGRU, FCN (seq2point's CNN used seq2seq), UNet-NILM, DAResNet, DiffNILM, BERT4NILM, Energformer, STNILM, TSILNet (Sec. 5.2, App. C) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Two metrics only: MAE (W) and Matching Ratio MR = sum min(pred, true) / sum max(pred, true). No F1/precision/recall, no SAE, no per-house variance (Sec. 5.2.2) — [NILMFormer](https://arxiv.org/abs/2506.05880)

Headline numbers, all on unseen houses of the same dataset (Table 2, mean of 3 runs; values listed as w=128 / 256 / 512; columns reconstructed from the PDF text stream and cross-checked against the paper's prose on the fridge case)

| Dataset, appliance | NILMFormer MAE (W) | NILMFormer MR | BERT4NILM MAE (W) | BERT4NILM MR |
|---|---|---|---|---|
| UKDALE dishwasher | 22.9 / 16.7 / 24.1 | 0.534 / 0.626 / 0.442 | 32.2 / 34.4 / 34.4 | 0.270 / 0.239 / 0.265 |
| UKDALE fridge | 31.6 / 34.4 / 33.3 | 0.364 / 0.291 / 0.315 | 25.6 / 27.0 / 26.6 | 0.473 / 0.447 / 0.452 |
| UKDALE kettle | 8.7 / 11.0 / 9.8 | 0.705 / 0.635 / 0.666 | 11.0 / 12.6 / 13.6 | 0.642 / 0.608 / 0.583 |
| UKDALE microwave | 10.1 / 10.1 / 8.3 | 0.144 / 0.130 / 0.187 | 8.7 / 9.1 / 10.4 | 0.220 / 0.170 / 0.111 |
| UKDALE washing machine | 12.4 / 8.5 / 10.8 | 0.247 / 0.358 / 0.268 | 16.4 / 26.3 / 31.5 | 0.137 / 0.084 / 0.090 |
| REFIT dishwasher | 29.1 / 45.5 / 42.7 | 0.332 / 0.312 / 0.205 | 49.3 / 44.2 / 56.0 | 0.081 / 0.145 / 0.117 |
| REFIT kettle | 9.3 / 12.5 / 8.6 | 0.522 / 0.454 / 0.526 | 16.9 / 9.2 / 10.6 | 0.437 / 0.504 / 0.462 |
| REFIT microwave | 5.7 / 9.7 / 6.4 | 0.110 / 0.050 / 0.082 | 10.7 / 10.7 / 10.7 | 0.074 / 0.056 / 0.029 |
| REFIT washing machine | 18.9 / 22.3 / 20.6 | 0.250 / 0.172 / 0.168 | 33.6 / 34.8 / 31.0 | 0.172 / 0.109 / 0.090 |
| EDF1 heater | 283.4 / 263.6 / 255.8 | 0.520 / 0.525 / 0.521 | 312.1 / 297.2 / 283.3 | 0.457 / 0.458 / 0.456 |
| EDF1 heat pump | 270.5 / 276.2 / 258.1 | 0.548 / 0.545 / 0.533 | 288.5 / 292.0 / 295.9 | 0.504 / 0.504 / 0.475 |
| EDF1 water heater | 88.2 / 91.8 / 92.4 | 0.686 / 0.676 / 0.668 | 113.1 / 126.3 / 111.2 | 0.613 / 0.591 / 0.615 |
| EDF1 white appliances | 90.8 / 86.1 / 79.5 | 0.209 / 0.231 / 0.215 | 105.2 / 104.2 / 94.2 | 0.203 / 0.189 / 0.178 |
| EDF2 electric vehicle | 102.5 / 111.8 / 114.3 | 0.617 / 0.582 / 0.616 | 169.2 / 168.6 / 152.5 | 0.472 / 0.456 / 0.544 |

- Table 2 summary rows (avg MAE / avg MR / avg rank over all cases): NILMFormer 70.7 / 0.400 / 1.833; STNILM 81.2 / 0.326 / 3.571; BERT4NILM 84.5 / 0.328 / 3.536; BiGRU 94.5 / 0.304 / 4.464; Energformer 93.2 / 0.291 / 4.798; FCN 107.8 / 0.261 / 6.0; UNet-NILM 116.0 / 0.241 / 6.833; TSILNet 114.5 / 0.237 / 7.476; BiLSTM 122.5 / 0.222 / 8.143; DiffNILM 122.2 / 0.184 / 9.036; DAResNet 261.3 / 0.146 / 10.31 — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Authors' reading: "an improvement of over 15% in terms of MAE and 22% in MR (on average across all the datasets and cases) compared to the second-best model for each metric, STNILM and BERT4NILM" (Sec. 5.3) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Stated weakness: "NILMFormer is outperformed only on the Fridge disaggregation case on the UKDALE dataset by UNet-NILM. This is because the fridge is always ON ... the scheme adopted to address the non-stationary nature of the data caused the model to struggle when isolating the constant, baseline consumption" (Sec. 5.3). UNet-NILM fridge: MAE 23.3 / 26.0 / 29.8, MR 0.536 / 0.485 / 0.425 — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Ablation (Fig. 5, critical-difference ranks): plain RevIN normalisation is worse (rank 4.88) than no stationarisation at all (3.43); TokenStats + ProjStats is best (1.71); the authors conclude "level information is crucial for NILM". TimeRPE concatenated (2.21) beats learnable PE (4.38) and no PE (4.48) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Seen-home results: none. The paper has no experiment in which the test house contributed training data, and no cross-dataset experiment — [NILMFormer](https://arxiv.org/abs/2506.05880)

What EDF deployed (Sec. 6)
- Service: "Mon Suivi Conso" (web + mobile). Before NILMFormer, appliance feedback was annual and came from semi-supervised statistics using customers' static information; an intermediate internal study used time-series extrinsic regression for monthly feedback — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Pipeline: the client's 30-min series is cut into tumbling windows, "Each subsequence is then passed to a NILMFormer instance trained to disaggregate the signal for a specific appliance", predictions are concatenated and then summed over the day, week or month. For the comparison with TSER baselines the authors "reused the different instances of NILMFormer trained on timestamp energy disaggregation in Section 5.3" (EDF1/EDF2); the training data of the production models is not described separately — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Output shown to users: share of each appliance in total consumption (example screen: "Heater 47% of your total electricity consumption"), by day, month, year, in kWh and euros — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Scale: hosted on 6 AWS EC2 m6i.8xlarge (32 vCPU each); "The individual appliance consumption estimation runs weekly on the entire customer base that has consented to data analysis--around 3.6 million customers"; about 100 customer requests per second, whole base in about 11 hours; integration by EDF subsidiary DATANUMIA, "gradually replacing the existing solution" — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Versus TSER baselines on the EDF datasets (Fig. 7a): "51% reduction in MAE for daily consumption compared to the second-best baseline (XGBoost), and a 151% reduction in MAE for monthly consumption compared to ... Inception" (the 151% figure is quoted as printed; a reduction above 100% is not meaningful as stated) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- Code: official repository with NILMFormer and "10 recent SotA NILM baselines re-implemented in PyTorch"; example run uses dataset UKDALE, sampling_rate 1min, window_size 128. The EDF datasets are private — [NILMFormer repo README](https://github.com/adrienpetralia/NILMFormer) [FULL TEXT READ: README]

Independent re-evaluations of NILMFormer
- NILMBench2026 (UK-DALE B1,B2 -> B4; REDD B1-3 -> B6; REFIT B2,B3 -> B4): best mean MAE on all three cross-building tables (15.42, 11.56, 15.84 W) but cross-building F1 of 0.53 (UK-DALE), 0.14 (REFIT) and 0.26 (REDD -> REFIT); see Section 2 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- arXiv:2611.25678 (10 s sampling, UK-DALE houses 1,3,4,5 -> 2 and REDD 2-6 -> 1, aggregate = sum of target sub-meters): NILMFormer UK-DALE F1 washing machine 28.41%, dishwasher 46.06%, kettle 95.80%, microwave 49.18%, fridge 94.24%; MAE 9.13 / 16.22 / 3.00 / 5.88 / 11.30 W. REDD F1: washing machine 22.37%, dishwasher 26.99%, microwave 60.50%, fridge 80.54% (Table IV, mean of 9 runs) — [Peeris et al. 2026](https://arxiv.org/abs/2611.25678) [FULL TEXT READ]

### Inferences
- NILMFormer answers "which supervised architecture is best on an unseen house of the same dataset at 1-min active power", and nothing else: no P+Q, no sub-minute sampling, no cross-dataset, no state/event metric, no seen-vs-unseen gap. A label-free method that claims tier B (>= 1 Hz, P+Q) cannot take a NILMFormer number from the paper as a like-for-like baseline; it has to be retrained at the same sampling rate and inputs.
- The amount of supervision behind the deployed system is large and private (hundreds of sub-metered French houses over 1-4 years at 10-30 min). The public-data versions rest on 4 (UK-DALE) and 17 (REFIT) labelled houses.
- Even the best supervised model leaves most small/sparse loads poorly matched on an unseen home (MR <= 0.19 microwave, <= 0.36 washing machine, <= 0.33 REFIT dishwasher, about 0.21-0.23 for EDF white appliances). The loads where it is strong on unseen homes are large, long-running ones (water heater MR about 0.68, EV about 0.6, heater/heat pump about 0.52-0.55, kettle 0.45-0.70).
- The average-MAE summary row is dominated by the EDF heating cases (hundreds of W) because MAE is not normalised; the per-case rank is the more meaningful summary.
- NILMFormer's unseen-house numbers move by a factor of 2-3 with protocol: UK-DALE house 2 kettle MAE is 8.7-11.0 W at 1 min on the real aggregate (original paper) and 3.0 W at 10 s on a sum-of-submeters aggregate (arXiv:2611.25678). A comparison table must fix sampling rate, aggregate type and test house.

### Gaps
- No seen-home figures and no cross-dataset figures exist in the NILMFormer paper, so its own seen-to-unseen drop is unknown; the only cross-dataset figures are third-party (NILMBench2026).
- The paper does not report F1/precision/recall or per-house dispersion; it does not say which two REFIT houses were held out for each seed.
- The exact number of EDF houses is ambiguous (358 vs 369; "more than 350" attributed to EDF2).
- Field accuracy of the deployed service (against ground truth in customer homes) is not reported; only infrastructure and usage statistics are.
- I did not read the ACM camera-ready version; the arXiv v1 was used (ACM DL is not openly fetchable).

## 2. NILMBench2026 (BuildSys 2026): protocol, the sixteen models, datasets and resolutions, unseen-home results, winner, seen-to-unseen drop

### Takeaway
NILMBench2026 trains per-appliance supervised models on 2-3 sub-metered buildings and tests on one other building (same dataset, T2) or another dataset (T3, REDD <-> REFIT); by mean MAE NILMFormer wins all three cross-building tables, but by F1 it wins only on UK-DALE (mean F1 0.53), nothing detects a washing machine on the REFIT test home (F1 0.00-0.01 for all models) and a constant "Mean" predictor beats every model on REFIT microwave MAE. The authors' own conclusion is "No Single Model Wins" and "generalization remains the main barrier to real-world deployment".

### Cited Findings

Citation. A. Kuloor, A. Singh, H. Dhru, N. Batra, "NILMBENCH2026: A Benchmark for Energy Disaggregation", BuildSys '26 (13th ACM Int. Conf. on Systems for Energy-Efficient Buildings, Cities, and Transportation), June 22-25, 2026, Banff, Canada, 11 pages, doi:10.1145/3744256.3812587, CC BY 4.0. [FULL TEXT READ] — [NILMBench2026 PDF](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

Protocol
- Datasets: REDD (USA, 6 buildings, 3-19 days), UK-DALE (UK, 5 buildings, 655 days), REFIT (UK, 20 buildings, 2 years). AMPds, iAWE, BLUED, DRED excluded as single-building; Pecan Street excluded as not freely available (Sec. 3.2, Table 2) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Appliances: fridge, microwave, kettle, washing machine, dishwasher, television (Sec. 3.2) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Resolutions: 1 minute and 15 minutes (Sec. 3.3). The paper never mentions reactive power or the power type fed to the models; data handling is through the NILMTK Experiment API — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- T1 intra-building: train on 30 days of building 1, test on a held-out week of building 1 (all three datasets). T2 cross-building: UK-DALE train B1, B2 -> test B4; REDD train B1, B2, B3 -> test B6; REFIT train B2, B3 -> test B4. T3 cross-dataset: REDD B1, B2, B3 -> REFIT B2; REFIT B2, B5, B6 -> REDD B1 (Sec. 3.4) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Static split, not cross-validation: "we use a static split for Task T2 because the buildings in our dataset have disjoint temporal coverage" (Sec. 3.4) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Metrics: MAE; F1 after thresholding with "the standard NILMTK activation thresholds (e.g., 50W for the fridge, 200W for the microwave)", with a +-20% threshold sensitivity check in which "absolute F1-scores fluctuated by an average of 0.05" but rankings were stable; FLOPs, parameters, inference time (Sec. 3.5) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Tuning: Optuna, 20 trials per model, "optimizing validation MAE"; search space sequence length 49-499, epochs 10-50, batch 128/256/512, lr 1e-5 to 1e-2. Results are means of 3 runs. Hardware: NVIDIA A100 40 GB (Sec. 3.5-3.6) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

The sixteen models (Sec. 4, Table 14)
- Recurrent/hybrid: RNN (Kelly and Knottenbelt), WindowGRU, ConvLSTM, RNN with Attention, RNN with Attention + Classification. Convolutional: Seq2Point, Seq2Seq, TCN, ResNet, ResNet with Classification. Transformer: BERT (BERT4NILM-style tokenised input), Reformer, NILMFormer. Specialised: DAE, MSDC, MSDC-CRF. A "Mean" predictor is listed as the first row of every result table; MSDC-CRF appears only in the efficiency table; MSDC is absent from the REFIT tables — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Cost (Table 14): NILMFormer 134.96 GFLOPs, 383 K parameters; TCN 20.45 GFLOPs, 69 K; Seq2Point 72.02 GFLOPs, 3620 K; BERT 5.35 GFLOPs, 803 K; RNN Att. Cl. 349.32 GFLOPs, 4940 K — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

Unseen-building results, MAE in W (Tables 6-8; "Mean" is the constant-mean baseline)

UK-DALE T2 (train B1, B2 -> test B4), Table 6

| Model | Fridge | Washing m. | Microwave | Kettle | Mean error |
|---|---|---|---|---|---|
| Mean baseline | 43.60 | 31.88 | 22.96 | 37.86 | 34.08 |
| NILMFormer | 18.08 | 14.53 | 17.39 | 11.67 | 15.42 |
| Seq2Point | 20.06 | 23.64 | 19.98 | 10.05 | 18.43 |
| MSDC | 23.09 | 23.76 | 19.41 | 10.67 | 19.23 |
| ResNet | 27.66 | 20.39 | 22.27 | 10.33 | 20.16 |
| TCN | 18.99 | 28.94 | 22.83 | 12.60 | 20.84 |
| RNN Att. Cl. | 17.96 | 36.91 | 20.10 | 12.28 | 21.81 |
| DAE | 26.34 | 31.72 | 20.55 | 11.11 | 22.43 |
| Seq2Seq | 26.70 | 31.04 | 19.70 | 12.67 | 22.53 |
| ResNet Cl. | 24.66 | 31.54 | 16.18 | 18.06 | 22.61 |
| BERT | 29.85 | 25.34 | 18.59 | 21.17 | 23.74 |
| WindowGRU | 22.99 | 26.68 | 27.14 | 18.49 | 23.83 |
| Reformer | 43.60 | 29.02 | 21.83 | 12.81 | 26.82 |
| RNN Att. | 21.67 | 29.91 | 25.36 | 31.88 | 27.20 |
| ConvLSTM | 20.32 | 36.77 | 23.48 | 29.20 | 27.44 |
| RNN | 43.92 | 25.87 | 23.32 | 42.00 | 33.78 |

REDD T2 (train B1-B3 -> test B6), Table 7: mean error Mean 39.64; NILMFormer 11.56; RNN 12.64; ResNet 13.05; MSDC 13.35; Seq2Point 13.39; DAE 14.11; ResNet Cl. 14.36; Reformer 14.84; BERT 15.12; RNN Att. 15.33; Seq2Seq 16.36; WindowGRU 17.16; TCN 17.94; ConvLSTM 21.30; RNN Att. Cl. 24.68. Per appliance, NILMFormer: fridge 31.26, washing machine 2.64, dishwasher 0.78; best fridge is RNN Att. Cl. 18.39 (Mean baseline 74.64); dishwasher values are all between 0.33 and 3.88 against a Mean baseline of 13.25 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

REFIT T2 (train B2, B3 -> test B4), Table 8

| Model | Television | Washing m. | Microwave | Kettle | Mean error |
|---|---|---|---|---|---|
| Mean baseline | 31.22 | 22.80 | 5.22 | 36.45 | 23.93 |
| NILMFormer | 28.89 | 2.13 | 7.25 | 25.10 | 15.84 |
| ResNet Cl. (printed mean 17.88; its four printed cells average 17.70) | 28.25 | 14.79 | 7.15 | 20.62 | 17.88 |
| TCN | 30.43 | 12.67 | 7.21 | 22.94 | 18.31 |
| ConvLSTM | 31.36 | 12.74 | 7.32 | 23.53 | 18.74 |
| RNN Att. Cl. | 26.50 | 13.98 | 7.32 | 28.04 | 18.96 |
| BERT | 28.54 | 7.08 | 7.65 | 34.74 | 19.50 |
| Seq2Point | 36.89 | 13.97 | 7.80 | 20.15 | 19.70 |
| WindowGRU | 26.20 | 25.26 | 5.83 | 23.06 | 20.09 |
| ResNet | 31.25 | 18.86 | 6.85 | 23.48 | 20.11 |
| Reformer | 30.46 | 15.68 | 5.41 | 32.48 | 21.01 |
| RNN | 26.53 | 24.20 | 6.59 | 29.93 | 21.81 |
| Seq2Seq | 36.10 | 18.28 | 6.25 | 28.15 | 22.20 |
| DAE | 29.95 | 19.30 | 6.57 | 38.66 | 23.62 |
| RNN Att. | 34.16 | 24.35 | 6.98 | 31.02 | 24.13 |

Unseen-building F1 (Tables 11-12; no F1 table is given for T1 or for REDD T2)

| UK-DALE T2 (test B4) | Fridge | Washing m. | Microwave | Kettle | Mean F1 |
|---|---|---|---|---|---|
| Mean baseline | 0.60 | 0.06 | 0.00 | 0.02 | 0.17 |
| NILMFormer | 0.84 | 0.50 | 0.10 | 0.68 | 0.53 |
| Seq2Point | 0.75 | 0.30 | 0.14 | 0.59 | 0.45 |
| MSDC | 0.75 | 0.27 | 0.20 | 0.43 | 0.41 |
| Seq2Seq | 0.67 | 0.28 | 0.27 | 0.35 | 0.39 |
| ResNet | 0.66 | 0.31 | 0.19 | 0.38 | 0.39 |
| RNN Att. Cl. | 0.81 | 0.24 | 0.17 | 0.30 | 0.38 |
| ResNet Cl. | 0.71 | 0.24 | 0.21 | 0.25 | 0.35 |
| TCN | 0.80 | 0.23 | 0.20 | 0.11 | 0.34 |
| WindowGRU | 0.65 | 0.09 | 0.19 | 0.37 | 0.33 |
| ConvLSTM | 0.82 | 0.29 | 0.08 | 0.02 | 0.30 |
| DAE | 0.69 | 0.24 | 0.14 | 0.06 | 0.28 |
| RNN Att. | 0.77 | 0.14 | 0.12 | 0.02 | 0.26 |
| RNN | 0.74 | 0.15 | 0.14 | 0.02 | 0.26 |
| BERT | 0.64 | 0.08 | 0.13 | 0.06 | 0.23 |
| Reformer | 0.60 | 0.19 | 0.00 | 0.02 | 0.20 |

| REFIT T2 (test B4) | Television | Washing m. | Microwave | Kettle | Mean F1 |
|---|---|---|---|---|---|
| Mean baseline | 0.45 | 0.00 | 0.00 | 0.03 | 0.12 |
| WindowGRU | 0.45 | 0.00 | 0.36 | 0.56 | 0.34 |
| ConvLSTM | 0.52 | 0.00 | 0.22 | 0.42 | 0.29 |
| TCN | 0.51 | 0.00 | 0.27 | 0.32 | 0.28 |
| Seq2Point | 0.42 | 0.01 | 0.06 | 0.50 | 0.25 |
| RNN Att. | 0.44 | 0.00 | 0.24 | 0.19 | 0.22 |
| ResNet Cl. | 0.48 | 0.00 | 0.00 | 0.39 | 0.22 |
| RNN Att. Cl. | 0.47 | 0.00 | 0.17 | 0.13 | 0.19 |
| RNN | 0.51 | 0.00 | 0.00 | 0.12 | 0.16 |
| Reformer | 0.45 | 0.00 | 0.00 | 0.13 | 0.15 |
| BERT | 0.56 | 0.00 | 0.00 | 0.03 | 0.15 |
| NILMFormer | 0.19 | 0.00 | 0.00 | 0.35 | 0.14 |
| ResNet | 0.47 | 0.00 | 0.00 | 0.10 | 0.14 |
| DAE | 0.47 | 0.00 | 0.02 | 0.06 | 0.14 |
| Seq2Seq | 0.45 | 0.00 | 0.00 | 0.03 | 0.12 |

Cross-dataset results (Tables 9, 10, 13)
- REDD -> REFIT, mean MAE (W): Mean baseline 55.46; ConvLSTM 39.16; NILMFormer 40.25; Reformer 42.24; Seq2Point 43.33; RNN 45.06; RNN Att. 46.28; WindowGRU 47.78; ResNet 48.07; RNN Att. Cl. 50.16; Seq2Seq 50.98; DAE 51.27; BERT 52.37; ResNet Cl. 53.03; TCN 53.49. Dishwasher MAE is 61.27-63.37 W for every model except BERT (99.83) against a Mean baseline of 72.03 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- REDD -> REFIT, F1 (fridge / washing machine / dishwasher / mean): Mean baseline 0.54 / 0.13 / 0.15 / 0.27; TCN 0.72 / 0.31 / 0.18 / 0.40; ResNet Cl. 0.58 / 0.34 / 0.09 / 0.34; DAE 0.63 / 0.21 / 0.19 / 0.34; BERT 0.58 / 0.14 / 0.31 / 0.34; RNN Att. Cl. 0.72 / 0.27 / 0.02 / 0.34; Reformer 0.76 / 0.24 / 0.00 / 0.33; RNN 0.75 / 0.24 / 0.00 / 0.33; NILMFormer 0.77 / 0.00 / 0.01 / 0.26; Seq2Point 0.59 / 0.06 / 0.00 / 0.22; ConvLSTM 0.33 / 0.06 / 0.00 / 0.13 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- REFIT -> REDD, mean MAE (W): Mean baseline 55.49; Seq2Point 25.98; NILMFormer 26.30; RNN Att. 27.43; TCN 29.44; Seq2Seq 29.69; ResNet 31.45; ConvLSTM 32.77; RNN Att. Cl. 32.83; DAE 33.23; ResNet Cl. 33.33; WindowGRU 38.03; Reformer 39.06; RNN 39.76; BERT 46.27 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

Seen-building reference (T1, 1-minute columns of Tables 3-5; test = held-out week of B1)
- UK-DALE B1 (fridge / washing machine / microwave / kettle): Mean baseline 42.91 / 49.44 / 11.21 / 34.50; NILMFormer 14.23 / 3.01 / 4.72 / 5.75; Seq2Point 13.99 / 4.19 / 5.28 / 6.40; TCN 17.39 / 9.72 / 7.14 / 10.14; MSDC 15.53 / 4.07 / 6.46 / 7.66; BERT 24.06 / 31.83 / 12.21 / 32.60 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- REDD B1 (fridge / washing machine / microwave / dishwasher): NILMFormer 15.00 / 25.24 / 12.27 / 9.80; Seq2Point 12.09 / 16.11 / 12.50 / 7.57; Mean baseline 71.40 / 46.48 / 31.58 / 39.19 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- REFIT B1 (fridge / washing machine / microwave / dishwasher): NILMFormer 12.47 / 22.12 / 1.65 / 24.74; Seq2Point 10.76 / 21.23 / 3.59 / 23.70; Mean baseline 39.91 / 34.17 / 4.05 / 105.68 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Resolution effect in T1: "At 1-minute, deep convolutional networks like Seq2Point and TCN demonstrate superior performance ... NILMFormer proves most robust at the 15-minute resolution" (Sec. 6.2) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

Authors' conclusions and stated limitations
- "No Single Model Wins ... real-world deployment will likely require an ensemble or multi-expert system"; "Most models fail to generalize to unseen buildings and datasets"; "MAE is Misleading for Sparse Events: Always predicting 'off' yields low MAE but misses all activations"; TCN gives "competitive accuracy at a fraction of the cost of heavyweights like NILMFormer" (Sec. 6.12) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Failure analysis: on the REFIT television "the model has not learned the general, abstract features of a 'television' but has instead memorized the specific electrical fingerprint of a single instance" (Sec. 6.5); for REFIT microwave "none of the models generate a prediction that corresponds to the high-power ground truth events" (Sec. 6.8, Fig. 3) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Limitations stated (Sec. 7): UK/USA only; six appliance types, no EV/heat pump/solar; "fixed train-test splits rather than k-fold cross-validation"; offline batch inference only, no streaming latency or concept drift — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Future directions named by the authors (Sec. 8): unsupervised domain adaptation "without requiring ground-truth labels for every new deployment", multi-task state classification, adaptive denormalisation, generative augmentation, maintained leaderboards — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Code: the paper points to the nilmtk-contrib repository; its README lists the PyTorch models and marks NILMFormer as an "implementation requiring experiment validation for new claims" — [nilmtk-contrib README](https://github.com/nilmtk/nilmtk-contrib/blob/master/README.md) [PARTIAL: model table read]

Limitation I noticed (not stated in the paper)
- UK-DALE building 4, the T2 test home, has shared sub-meters: meter 6 is "washing_machine_microwave_breadmaker" (washing machine, microwave and breadmaker on one channel), meter 3 is "kettle_radio", meter 5 is a "freezer", meter 2 is "tv_dvd_digibox_lamp" — [UK-DALE metadata, building4.yaml](https://github.com/JackKelly/UK-DALE_metadata/blob/master/building4.yaml) [FULL TEXT READ: file]

### Inferences
- Winner depends on the metric. By mean MAE: NILMFormer is first in T2 on UK-DALE, REDD and REFIT and second in both T3 directions (behind ConvLSTM, behind Seq2Point). By mean F1: NILMFormer first on UK-DALE T2 (0.53), but tied 11th-13th of 14 on REFIT T2 (0.14, where WindowGRU leads with 0.34) and behind eight models and the Mean baseline (0.27) on REDD -> REFIT (0.26 vs TCN 0.40). The cleanest illustration is the REFIT washing machine: NILMFormer has the best MAE (2.13 W) and F1 0.00, i.e. it wins by predicting almost nothing.
- Seen-to-unseen drop, UK-DALE, my arithmetic from Tables 3 and 6 (mean of the four appliances, 1-min T1 column): NILMFormer 6.93 W on seen B1 -> 15.42 W on unseen B4 (x2.2); Seq2Point 7.47 -> 18.43 (x2.5); TCN 11.10 -> 20.84 (x1.9); the Mean baseline is flat (34.52 -> 34.08). Per appliance for NILMFormer: washing machine 3.01 -> 14.53 (x4.8), microwave 4.72 -> 17.39 (x3.7), kettle 5.75 -> 11.67 (x2.0), fridge 14.23 -> 18.08 (x1.3). REDD fridge: NILMFormer 15.00 -> 31.26 (x2.1), Seq2Point 12.09 -> 33.25 (x2.8). These ratios mix "unseen" with "different house, different usage" because T1 and T2 use different test buildings, and the T2/T3 captions do not state the resolution (I assume 1 minute).
- Skill over the constant-mean predictor on unseen homes (best model vs Mean baseline, mean MAE): UK-DALE -55%, REDD -71%, REFIT -34%, REDD -> REFIT -29%, REFIT -> REDD -53%. On REFIT B4 microwave no model beats the Mean baseline (5.22 W vs 5.41-7.80 W), and on REFIT B4 television five of the fourteen models are worse than it (31.22 W).
- Unseen-home F1 by appliance class at 1 min: fridge 0.60-0.84 (but the Mean baseline already scores 0.60, since a constant above 50 W is "always on"); kettle 0.02-0.68; washing machine 0.00-0.50; microwave 0.00-0.36; dishwasher (cross-dataset) 0.00-0.31. A label-free method that reaches F1 around 0.5 on washing machine or 0.3 on microwave in an unseen home would already be at or above every supervised model in this benchmark under this protocol.
- Because of the shared sub-meters in UK-DALE building 4, the washing-machine and microwave targets of the UK-DALE T2 test are not clean single-appliance ground truth; those two columns (and the fridge column, if it was scored against the freezer channel) should be treated as indicative only. I could not verify from the paper how the benchmark resolved these channels.
- Each T2/T3 cell is one test home. Given that between-house variance exceeds between-model variance (Section 3, Ombiro), model rankings from this benchmark are weakly supported.

### Gaps
- Table captions for T2, T3 and the F1 tables do not state the temporal resolution; the paper reports 15-min results only for T1.
- The input power type (active vs apparent mains) is not stated; for REDD the NILMTK converter exposes apparent-power mains (see Section 6), so the REDD experiments may mix power types. Not verifiable from the paper.
- The validation split used for Optuna tuning (which building, which period) is not described, so I cannot rule out tuning on data from the test building.
- No per-run standard deviations are printed, no F1 for T1 (so no seen-vs-unseen F1 drop can be computed), no F1 table for REDD T2 or for REFIT -> REDD.
- No 1 Hz or P+Q experiment; tier B and tier C are not covered at all.

## 3. arXiv 2611.00920 (appliance state detection in unseen homes, classical ML) and arXiv 1912.06200 (transferability metrics): protocols and numbers

### Takeaway
On REFIT at about 8 s resolution, validating on houses not seen in training drops support-weighted ON-state F1 from 0.548 (pooled cross-validation) to 0.447, with a dishwasher collapse from 0.512 to 0.224, and a calibrated CNN under the identical leave-house-out protocol reaches only 0.496 against published deep-learning figures of 0.78-0.91 obtained under other protocols. Klemenjak et al. (2019) give the vocabulary to report this (GR, AUH/EUH, G-loss/MGL) and show that models with F1 0.86-0.98 on the training house fall to 0.42-0.61 on eight unseen houses for the fridge and to 0.10-0.22 for the washing machine.

### Cited Findings

A. Z. Ombiro, "Non-intrusive appliance state detection in unseen homes using classical machine learning", arXiv:2611.00920v3 [cs.LG], 14 Nov 2026 (single author, Strathmore University, Nairobi; preprint, journal not named). [FULL TEXT READ: main text; Supplementary Tables S1-S16 not read] — [arXiv](https://arxiv.org/abs/2611.00920)

- Task: per-sample ON/OFF classification of five appliances (fridge, washing machine, dishwasher, kettle, microwave) from the aggregate; supervised with labels derived from the appliance sub-meter channels using Kelly and Knottenbelt ON thresholds (fridge 50 W, washing machine 20 W, dishwasher 10 W, kettle 2000 W, microwave 200 W), without minimum on/off durations (Sec. 3.2, Table 2) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Data: REFIT, 20 UK houses, about 8 s, aggregate active power only. Houses per appliance: fridge 18, washing machine 19, dishwasher 15, kettle 16, microwave 16. ON share in pooled data: fridge 31.5%, washing machine 3.14%, dishwasher 4.73%, kettle 0.62%, microwave 0.38%. Each house reduced to 60,000 samples by stratified random sampling that preserves the ON/OFF ratio (Sec. 3.1-3.3) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Inputs: FS-A = instantaneous aggregate power + hour of day (2 features); FS-B = FS-A + rolling mean, std, min, max, skewness, kurtosis over the 15 most recent samples (about 2 min, causal), first difference, rolling mean absolute difference, day of week (11 features) (Table 3) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Design: 7 models (logistic regression, decision tree, k-NN, SVM-RBF, random forest, XGBoost, LightGBM) x 2 feature sets x 4 imbalance strategies (none, class weighting, SMOTE, ADASYN) x 5 appliances = 280 combinations, 270 fitted. Protocol 1: nested 5x3 stratified CV on pooled samples ("training and test folds contain samples from the same houses"). Protocol 2: leave-house-out with stratified group 5-fold so that "each fold was tested on three or four houses not seen in training", repeated on 3 further partitions for the 4 fastest models; "more than 5,000 models were fitted and tested on held-out houses" (Sec. 3.6, 3.9) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Same-protocol deep baseline: 1-D CNN "similar in design to sequence-to-point models", window of 99 samples (about 13 min) of aggregate power and its first difference, four conv layers, class-weighted loss; a calibrated variant holds out about 20% of the training houses for early stopping and threshold selection, with a centred window and with a causal 50-sample window (Sec. 3.9) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)

Headline numbers (Tables 7, 9, 11)

| Appliance | Best classical, pooled CV F1 | Same config on unseen houses F1 (precision / recall; fold range) | Change | CNN uncalibrated, unseen | CNN calibrated causal, unseen |
|---|---|---|---|---|---|
| Fridge | 0.556 | 0.474 (0.380 / 0.692; 0.292-0.580) | -0.082 | 0.468 | 0.497 |
| Washing machine | 0.532 | 0.474 (0.619 / 0.392; 0.330-0.537) | -0.058 | 0.490 | 0.632 |
| Dishwasher | 0.512 | 0.224 (0.457 / 0.156; 0.099-0.295) | -0.288 | 0.344 | 0.390 |
| Kettle | 0.570 | 0.421 (0.511 / 0.366; 0.229-0.591) | -0.149 | 0.150 | 0.533 |
| Microwave | 0.324 | 0.224 (0.199 / 0.279; 0.126-0.307) | -0.100 | 0.080 | 0.249 |
| Support-weighted F1 | 0.548 | 0.447 | -0.101 | 0.450 | 0.496 |
| Unweighted mean F1 | 0.499 | 0.363 | | 0.307 | 0.460 |

- Variance decomposition of F1 over the 270 configurations (pooled CV): appliance 37.7%, feature set 13.2%, model 7.5%, imbalance strategy 2.1%; on unseen houses the imbalance share rises to 9.1% and the model share falls to 3.6% (Sec. 4.7, 4.9, Fig. 8) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- On the leave-house-out folds, fold-level F1 variance is 52.8% appliance, 27.3% "group of test houses within each appliance", 4.6% model: "The houses on which a model is tested therefore account for about six times more of this variance than the choice among the seven models" (Sec. 4.8) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Feature engineering: mean F1 0.220 -> 0.335 pooled (+52%) and 0.189 -> 0.288 on unseen houses (+52%); class weighting vs no correction: +32% pooled, +69% on unseen houses (Sec. 4.3, 4.9) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Model selection: "the configuration with the highest pooled score was not the best on unseen houses for any of the five appliances" (Table 10; cost up to 0.150 F1 for the dishwasher). Nested house-grouped selection: weighted F1 0.455 vs 0.446 for pooled selection, oracle 0.471; gain not significant (Wilcoxon p = 0.09) (Sec. 4.9) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Accuracy is uninformative: "Accuracy exceeded the F1 score in all 270 configurations. The mean accuracy was 0.862 ... the mean F1 score was 0.278"; for microwave with FS-A, XGBoost and SVM-RBF had F1 = 0.000 at accuracy 0.996 (Sec. 4.1) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Comparison with published deep learning on REFIT (as compiled by the author, not re-run): Tanoni et al. micro-F1 0.63 on three held-out houses; Langevin et al. average ON-state F1 0.76; Pirnat et al. weighted F1 0.91 under "an 80:20 split of mixed data synthesised from the measurement datasets" where "The paper does not state whether the split was random, chronological or by house". The same-protocol CNN "does not reproduce the weighted F1 scores of 0.78 to 0.91" (Sec. 2.2, 4.10, Table 12) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Data-quality findings on REFIT: aggregates of houses 11 and 21 affected by rooftop solar; house 11 "fridge" channel does not behave as a fridge (ON 0.22% of the time at about 1007 W); house 4 kettle ON 0.004% of the time; kettle channels of houses 17 and 21 share a monitor with a toaster; five wrong or missing kettle/microwave channel assignments in the author's first channel map (houses 12, 13, 15, 21) had to be corrected (Sec. 3.2) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Deployment statements: "No method tested here, classical or deep, provides reliable event detection for all five appliances in unseen houses"; a deployment "should also either fine-tune on a short labelled period in the target home or restrict itself to the appliances that transfer best, the fridge and the washing machine" (Sec. 5.5) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Limitations stated (Sec. 5.6): single dataset; each fold tests only 3-4 houses; most leave-house-out results use hyperparameters fixed from pooled tuning; the CNN is small and untuned; only the CNN had its threshold calibrated; the weighted F1 is dominated by the fridge (79% of ON samples); p-values descriptive. Code and corrected channel map released — [Ombiro 2026](https://arxiv.org/abs/2611.00920), [code](https://github.com/IncognitoGK9/non_intrusive_load_management)
- Limitations I noticed: per-sample F1 on a stratified subsample of 60,000 samples per house, not on a continuous stream and not event-level; the "seen" figure is pooled-sample CV (random samples of the same houses and periods), which is a looser notion of "seen" than a later time segment of a training house; energy is not estimated at all.

B. C. Klemenjak, A. Faustine, S. Makonin, W. Elmenreich, "On Metrics to Assess the Transferability of Machine Learning Models in Non-Intrusive Load Monitoring", arXiv:1912.06200v1, 12 Dec 2019 (publication venue not verified by me). [FULL TEXT READ] — [arXiv](https://arxiv.org/abs/1912.06200)

- Evaluation strategies: 1-to-1, 1-to-N and M-to-N testing (trained on M houses, tested on those M and N unseen houses) (Sec. II) — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Metrics: Generalisation Ratio GR = #seen tests : #unseen tests; G-loss = 100 x (1 - ACC_unseen / ACC_seen)% for accuracy-type metrics and 100 x (ERR_unseen / ERR_seen - 1)% for error metrics; Mean Generalisation Loss MGL = mean G-loss over the N unseen houses (defined only for one seen house); AUH / EUH = mean accuracy / error on unseen houses (Sec. II-IV) — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Case-study protocol: train on house 1 of SynD (a synthetic dataset), test on a held-out part of the same house (seen) and on eight houses from REDD, REFIT and ECO (unseen), 10 s sampling, 14-day test sets, nine NILMTK / NILMTK-contrib algorithms (CO, DSC, FHMM, Hart85, DAE, RNN, Seq2Point, Seq2Seq, WindowGRU); GR = 1:8 (Sec. V, Table I) — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)

| Algorithm | Fridge F1 seen | Fridge AUH (8 unseen) | Fridge MAE seen (W) | Fridge EUH (W) | Washer F1 seen | Washer AUH | Washer MAE seen (W) | Washer EUH (W) |
|---|---|---|---|---|---|---|---|---|
| Seq2Point | 0.97 | 0.42 | 1.63 | 42.98 | 0.89 | 0.22 | 4.15 | 56.50 |
| Seq2Seq | 0.96 | 0.49 | 2.18 | 42.90 | 0.46 | 0.14 | 7.02 | 62.92 |
| WindowGRU | 0.98 | 0.61 | 1.65 | 40.91 | 0.38 | 0.10 | 11.79 | 109.9 |
| RNN | 0.86 | 0.58 | 5.85 | 46.18 | 0.83 | 0.11 | 2.17 | 78.96 |
| DAE | 0.93 | 0.51 | 3.11 | 43.12 | 0.37 | 0.16 | 12.89 | 80.94 |
| FHMM | 0.83 | 0.55 | 8.52 | 51.38 | 0.32 | 0.17 | 62.99 | 244.1 |
| CO | 0.82 | 0.55 | 8.86 | 51.61 | 0.16 | 0.18 | 232.8 | 176.8 |
| Hart85 | 0.31 | 0.56 | 40.29 | 45.45 | 0.15 | 0.18 | 49.84 | 67.78 |
| DSC | 0.33 | 0.46 | 39.94 | 78.77 | 0.26 | 0.19 | 52.91 | 104.4 |

- MGL on MAE reaches 2533.98% (Seq2Point, fridge) and 3534.61% (RNN, washing machine) per Tables IV-V; the running text says "increases of up to 3234.61%" for the washing-machine study, which disagrees with the table value — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Authors' advice: "we advise future investigators to incorporate at least generalisation ratio (GR) and accuracy on unseen houses (AUH/EUH) into their evaluations"; MGL "is only defined for 1-to-1 and 1-to-N testing scenarios" (Sec. VII). Code: [nilm-transferability-metrics](https://github.com/klemenjak/nilm-transferability-metrics) — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)

### Inferences
- The Ombiro result gives the best-controlled seen-vs-unseen delta available for state detection: about -0.10 weighted F1 (-18% relative) and -0.136 unweighted (-27% relative) at 8 s active power, with the programme-based dishwasher losing 56% of its F1. In Klemenjak's metric this is a G-loss of about 18% on weighted F1.
- Under an honest leave-house-out protocol the "supervised state of the art" for ON/OFF detection on REFIT sits at F1 about 0.5-0.63 for washing machine, 0.4-0.53 for kettle, 0.22-0.39 for dishwasher, 0.22-0.25 for microwave and about 0.5 for fridge (small models). These are the right-sized numbers for a label-free method to be compared with at tier A-like resolution; published 0.8-0.9 figures come from protocols that are not unseen-house.
- The Klemenjak case studies are an extreme case (training on ONE synthetic house), so their 20-35x MAE inflation is an upper bound on the generalisation loss, not a typical value; the unseen-house MAE of about 40-45 W for a fridge is close to what a constant predictor would give.
- Both papers show the choice of test houses matters more than the choice of model; any baseline table for a new method needs several unseen houses and per-house dispersion.

### Gaps
- Ombiro reports no energy-estimation metric (MAE/SAE) and no event-level metric; the supplementary per-house results were not read.
- The Ombiro preprint is single-author and not yet peer-reviewed as far as the arXiv record shows; the deep baseline is a small untuned CNN, so the "deep vs classical" gap under leave-house-out for strong architectures (NILMFormer, BERT4NILM) on REFIT is still unmeasured in that protocol.
- Klemenjak et al. do not report per-house G-loss for the real case studies (only the synthetic illustration in Table II), and MGL is undefined for the M-to-N setting that all modern papers use.

## 4. Other baselines that must appear in a 2026 paper, their unseen-home numbers, and what P+Q input adds

### Takeaway
The same named baseline produces unseen-house numbers that differ by a factor of two or more across papers (BERT4NILM mean MAE on UK-DALE house 2: 13.6 W, 18.6 W, or about 19.5 W depending on sampling, training houses and aggregate type), so baselines must be re-run under one protocol rather than quoted. All of the 2018-2026 deep baselines I read use aggregate active power only; the only unseen-house evidence on reactive power is one 2018 study (about +8% F1 on UK-DALE per a secondary review), while every other P+Q result is seen-house on AMPds/AMPds2.

### Cited Findings

Foundational baselines
- Kelly and Knottenbelt, "Neural NILM" (BuildSys 2015, arXiv:1507.06594): three nets (LSTM, denoising autoencoder, "rectangles") on UK-DALE, tested "against a house not seen during training and against houses seen during training"; training/testing houses per appliance (Table 3): kettle 1,2,3,4 -> 5; fridge 1,2,4 -> 5; washing machine 1,5 -> 2; microwave 1,2 -> 5; dishwasher 1,2 -> 5; training data mixes real aggregate windows with synthetic aggregates built "by randomly combining real appliance activations"; the stated deployment picture is "once trained, our neural nets do not need ground truth appliance data from each house" — [Neural NILM](https://arxiv.org/abs/1507.06594) [PARTIAL: abstract, Sec. 1-3 excerpts and Table 3 read; results are bar charts and were not extracted]
- Zhang et al., "Sequence-to-point learning with neural networks for NILM" (AAAI 2018, arXiv:1612.09106): one CNN per appliance, window 599 samples, all sliding windows used, active power; UK-DALE train houses 1,3,4,5 -> test house 2; REDD train houses 2-6 -> test house 1. UK-DALE unseen house 2 MAE (W): kettle 7.439, microwave 8.661, fridge 20.894, dishwasher 27.704, washing machine 12.663, overall 15.472 +- 7.718; SAE overall 0.321; AFHMM 82.79, seq2seq(Kelly) 93.488, seq2seq(this paper) 17.999. REDD unseen house 1 MAE: microwave 28.199, fridge 28.104, dishwasher 20.048, washing machine 18.423, overall 23.693 +- 4.494; SAE 0.270 (Tables 2-3) — [seq2point](https://arxiv.org/abs/1612.09106) [PARTIAL: experiments section and tables read]

Transformer-era baselines on unseen houses
- Yue et al., "Efficient Localness Transformer for Smart Sensor-Based Energy Disaggregation" (arXiv:2203.16537): 6 s, window 599, seq2point setting; UK-DALE train houses 1, 5 -> test house 2 (houses 3, 4 excluded "as active power is not available in the mains"); REDD train 2-6 -> test 1, where "only apparent power is available for mains. As such, we use apparent power for mains and active power for appliance" (Sec. IV) — [ELTransformer](https://arxiv.org/abs/2203.16537) [PARTIAL: evaluation section and Tables I-IV read]

| Unseen test house | Seq2Point MAE / F1 | SGNet MAE / F1 | BERT4NILM MAE / F1 | ELTransformer MAE / F1 |
|---|---|---|---|---|
| UK-DALE house 2, average | 14.33 / 0.63 | 15.37 / 0.64 | 18.59 / 0.58 | 12.92 / 0.65 |
| UK-DALE dishwasher | 24.43 / 0.70 | 23.66 / 0.77 | 22.03 / 0.74 | 17.89 / 0.79 |
| UK-DALE fridge | 12.97 / 0.92 | 16.59 / 0.89 | 15.60 / 0.86 | 12.27 / 0.91 |
| UK-DALE kettle | 7.05 / 0.88 | 7.34 / 0.89 | 7.98 / 0.89 | 6.95 / 0.95 |
| UK-DALE microwave | 9.43 / 0.26 | 9.15 / 0.31 | 19.96 / 0.23 | 8.78 / 0.39 |
| UK-DALE washer | 17.76 / 0.43 | 20.15 / 0.37 | 27.38 / 0.18 | 18.74 / 0.21 |
| REDD house 1, average | 37.13 / 0.39 | 36.70 / 0.38 | 39.02 / 0.37 | 34.71 / 0.41 |
| REDD dishwasher | 22.75 / 0.41 | 21.35 / 0.39 | 19.85 / 0.40 | 18.18 / 0.44 |
| REDD fridge | 66.76 / 0.51 | 65.75 / 0.50 | 67.28 / 0.51 | 65.52 / 0.51 |
| REDD microwave | 24.14 / 0.27 | 19.66 / 0.25 | 17.88 / 0.22 | 15.82 / 0.29 |
| REDD washer | 34.89 / 0.35 | 40.04 / 0.38 | 51.10 / 0.36 | 39.35 / 0.40 |

- Liu and Fan (arXiv:2609.18315, Sep 2026): multi-appliance models, 6 s (REDD, UK-DALE) and 8 s (REFIT), windows of 720 samples; train REDD house 3 / UK-DALE house 1 / REFIT houses 3, 5, 9, 20; test REDD house 1 / UK-DALE house 2 / REFIT house 2. Macro MAE on the unseen house (W, mean +- sd of 3 trials; REDD / UK-DALE / REFIT): FLAME 14.07 +- 0.91 / 8.30 +- 0.25 / 14.57 +- 0.24; HMMOE 15.98 / 10.88 / 19.78; MATNilm 17.04 / 10.23 / 18.75; BERT4NILM 16.70 +- 0.96 / 13.60 +- 1.31 / 23.53 +- 1.03; MA-NILM 26.74 / 14.63 / 22.87 (Table II). Per-appliance F1 of the proposed method on the unseen house: REDD dishwasher 0.78, fridge 0.86, microwave 0.52, washer-dryer 0.91; UK-DALE kettle 0.98, microwave 0.43, fridge 0.71, dishwasher 0.74, washing machine 0.86; REFIT kettle 0.62, microwave 0.27, fridge 0.82, dishwasher 0.77, washing machine 0.80 (Table I). The authors note BERT4NILM "does not reproduce the masked training of the original model" and that the evidence is "three data sets, one unseen household each" — [Liu and Fan 2026](https://arxiv.org/abs/2609.18315) [FULL TEXT READ except part of Sec. III-B]
- Peeris et al. (arXiv:2611.25678, Nov 2026): 10 s, UK-DALE 1,3,4,5 -> 2 and REDD 2-6 -> 1, per-appliance models, windows 128/256/512, means of 9 runs; "In both training and testing, the aggregate is the sum of the target appliances' submeter readings ... rather than the measured mains"; UK-DALE models trained for 3 epochs only ("a conservative lower bound for all models"). UK-DALE F1 (washing machine / dishwasher / kettle / microwave / fridge): proposed KLT-TCN 23.12 / 32.59 / 77.27 / 73.94 / 94.87%; NILMFormer 28.41 / 46.06 / 95.80 / 49.18 / 94.24%; BERT4NILM 18.00 / 56.34 / 90.74 / 67.42 / 95.00%; BiLSTM 7.20 / 18.51 / 55.51 / 10.33 / 38.37%; BiGRU 8.08 / 27.74 / 78.10 / 6.16 / 7.71%. REDD F1 (washing machine / dishwasher / microwave / fridge): proposed 34.23 / 42.79 / 47.78 / 87.42%; NILMFormer 22.37 / 26.99 / 60.50 / 80.54%; BERT4NILM 44.12 / 61.40 / 49.79 / 88.88% (Table IV). A plain TCN without the KLT front end gets UK-DALE kettle F1 17.36% and fridge 40.96% (Table V) — [Peeris et al. 2026](https://arxiv.org/abs/2611.25678) [FULL TEXT READ]
- NILMFormer Table 2 (1 min, UK-DALE house 2 unseen, w = 128; MAE W / MR) for the remaining 2019-2024 baselines: STNILM dishwasher 33.3 / 0.257, fridge 36.9 / 0.364, kettle 9.8 / 0.665, microwave 8.9 / 0.185, washer 21.4 / 0.114; Energformer 41.4 / 0.096, 26.5 / 0.471, 13.5 / 0.595, 9.0 / 0.201, 29.4 / 0.136; BiGRU 30.8 / 0.326, 36.7 / 0.363, 9.8 / 0.670, 12.8 / 0.088, 20.6 / 0.109; FCN (seq2point CNN run seq2seq) 39.8 / 0.171, 25.8 / 0.493, 17.4 / 0.515, 14.6 / 0.116, 24.9 / 0.114; UNet-NILM 36.4 / 0.280, 23.3 / 0.536, 16.2 / 0.535, 13.8 / 0.062, 22.7 / 0.109; DiffNILM (diffusion) 59.2 / 0.018, 28.8 / 0.494, 15.3 / 0.573, 16.7 / 0.011, 34.8 / 0.021. DiffNILM degrades sharply with longer windows (kettle MAE 15.3 -> 63.1 -> 88.3 W) — [NILMFormer](https://arxiv.org/abs/2506.05880)
- NILMBench2026 adds TCN, ResNet(+classification), MSDC, Reformer, WindowGRU, ConvLSTM, DAE, RNN(+attention) at 1 min; see Section 2 for their unseen-building MAE/F1 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Literature-wide picture up to 2021: Huber et al. compiled best reported MAE and F1 "from the observed, unseen evaluation scenario" per dataset and appliance and caution that "Results have been generated under broadly differing settings"; common traits of the best results were sampling intervals of 10 s or less, a large receptive field, GAN losses, multi-task (state + power) learning and post-processing (Sec. 4.1) — [Huber et al. 2021, Energies 14(9):2390](https://doi.org/10.3390/en14092390) [PARTIAL: Sec. 3.2.1, 3.2.3, 3.3.2, 3.6, 4.1, 4.2, 4.5.1 read]
- Torch-NILM defines a four-category benchmark after Symeonidis et al.: (1) single building, train/test on disjoint periods; (2) single-building training, test on another building of the same dataset; (3) multi-building training, unseen building of the same dataset; (4) multi-building training, test on a different dataset (UK-DALE -> REFIT/REDD). The paper's case-study results (S2P, NFED, DAE) are given as figures only — [Torch-NILM, Energies 15(7):2647](https://www.mdpi.com/1996-1073/15/7/2647) [PARTIAL: Sec. 4.1, 5.2, 6.3-6.4, 8-10 read]

P+Q (and other electrical) inputs
- "The active power from the aggregate measurement is the only input for most of the reviewed works" (Sec. 3.3.2) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- Valenti et al. (IJCNN 2018, denoising autoencoder with P and Q, AMPds and UK-DALE), as summarised by Huber et al.: "an average improvement of around 12.5% in the seen and 8% in the unseen evaluation scenario. (Average F1-scores for P in seen and unseen scenarios are 0.68 and 0.58, respectively.) ... the reported improvement is small or negative for purely resistive loads, such as kettle and electric oven" — [Huber et al. 2021](https://doi.org/10.3390/en14092390). A search-result summary of the original abstract gives "8.1% ... on the AMPds dataset and 8.4% on the UK-DALE dataset" (energy-based F1) — [Valenti et al. 2018, ResearchGate record](https://www.researchgate.net/publication/326632452_Exploiting_the_Reactive_Power_in_Deep_Neural_Models_for_Non-Intrusive_Load_Monitoring) [ABSTRACT/SNIPPET ONLY]. The two summaries do not give the same numbers; I could not open the original.
- "With the exception of those in [22] [Valenti et al.], all results originate from seen evaluation scenarios ... it is unclear how much they help to disaggregate an appliance type" (Sec. 4.2) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- WaveNILM (Harell, Makonin, Bajic, ICASSP 2019), AMPds2 (one Canadian house, 1 min, I/P/Q/S available), 90/10 temporal split, i.e. seen house. Estimated accuracy on real ("noisy") aggregate, Table 1: input P 82.6% (all 20 loads) / 90.9% (deferrable loads); P and Q 87.5% / 93.9%; all four inputs with P output 88.4% / 94.2%. "the main benefit is achieved when introducing reactive power Q as an input, with subsequent additions providing marginal improvement" — [WaveNILM](https://arxiv.org/abs/1902.08736) [PARTIAL: Sec. 3-5 read]
- Other seen-house P+Q evidence relayed by Huber et al.: on AMPds, P+Q vs P gives +6% estimation accuracy and P,Q,I,S +7% (WaveNILM); Kaselimi et al. 2019 report 40-50% lower MAE/RMSE with P,Q,I,S vs P (MAE for P alone 36.7 W) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- Which public datasets even allow a P+Q test (mains power types as listed in Table 1 of the source): AMPds2 P,Q,S (1 house); ECO P,Q (6 houses); iAWE P,Q,S (1 house); UK-DALE P,S for houses 1, 2, 5 and S only for houses 3, 4; REFIT P only — [Klemenjak et al. 2020, arXiv:2008.10985](https://arxiv.org/abs/2008.10985) [FULL TEXT READ]. ENERTALK records active and reactive power at 15 Hz for the whole house and individual appliances in 22 Korean houses — [ENERTALK data descriptor](https://doi.org/10.1038/s41597-019-0212-5) [PARTIAL: keyword scan of the PDF only]
- None of the following use reactive power as input: NILMFormer, NILMBench2026, Ombiro 2026, ELTransformer, Liu and Fan 2026, Peeris et al. 2026, D'Incecco et al. ("In NILM, the active power data are used"), RefQuery, Xiong et al. 2026 — each source as cited in this document.
- The 2026 Energy and Buildings paper on cross-country generalisation (EdgeTCNformer; REDD, UK-DALE, REFIT, ENERTALK; leave-one-house-out) "operates on a single-channel time series of aggregate active power" according to a search-result extract — [ScienceDirect record](https://www.sciencedirect.com/science/article/pii/S0378778826006924) [ABSTRACT/SNIPPET ONLY; publisher page returned HTTP 403]

### Inferences
- A defensible 2026 baseline set for unseen-home comparison at low frequency: Seq2Point (still within about 1-4 W of the best model's mean MAE on unseen houses in the ELTransformer and NILMBench re-runs), a TCN (cheap, best cross-dataset F1 in NILMBench), BERT4NILM (ubiquitous, but unstable across re-implementations), NILMFormer (current reference), plus a constant-mean/always-off predictor and an FHMM or Hart-type unsupervised baseline. UNet-NILM, DiffNILM, Energformer and STNILM are dominated by NILMFormer under its own protocol and are optional.
- Reported unseen-house numbers for a fixed baseline and test house vary widely with protocol. BERT4NILM, UK-DALE house 2: macro MAE 13.60 W (6 s, trained on house 1, multi-appliance variant), 18.59 W (6 s, trained on houses 1 and 5), about 19.5 W (10 s, sum-of-submeters aggregate, 3 epochs; my average of the five appliance MAEs) and, at 1 min, 8.7-34.4 W depending on appliance. Kettle F1 for NILMFormer is 95.8% in one paper (10 s, denoised aggregate, house 2) and 0.68 in another (1 min, building 4). Quoting numbers across papers is therefore not a valid comparison.
- Across all sources the appliance ordering on unseen homes is stable: kettle and fridge transfer best (mostly F1 0.7-0.98 at 6-10 s, with exceptions such as REDD fridge 0.51 and REFIT kettle 0.62), dishwasher and washing machine are intermediate and highly house-dependent (F1 0.2-0.9), microwave is consistently the worst (F1 0.1-0.5, MR <= 0.2), and unseen REDD houses are harder than unseen UK-DALE houses (average F1 0.37-0.41 vs 0.58-0.65 in the ELTransformer re-runs).
- Sampling rate matters for sparse loads: kettle/microwave detection on unseen homes is much better at 6-10 s (kettle F1 0.88-0.98 on UK-DALE house 2) than at 1 min (0.02-0.68), consistent with Huber's observation that the best results use <= 10 s sampling. This is relevant to tier A (15 s), which sits near the fast end of the "low-frequency" literature.
- For tier B the literature offers no modern unseen-home P+Q baseline. The evidence that Q helps is (a) one 2018 DAE study with roughly +8% F1 on unseen UK-DALE houses and no gain for resistive loads, and (b) several seen-house AMPds/AMPds2 studies with gains from about 3-6 points of estimation accuracy to 40-50% lower error. A paper claiming a tier-B advantage will have to produce its own supervised P+Q baseline (for example NILMFormer/TCN with a second input channel) on a multi-house P+Q dataset (ECO, ENERTALK, UK-DALE houses 1/2/5 with P and S), because none can be cited.

### Gaps
- I could not open the original BERT4NILM paper (ACM NILM'20 workshop, doi:10.1145/3427771.3429390; the repository README shows results only as images), so its own reported UK-DALE/REDD numbers are not in these notes; all BERT4NILM figures here are third-party re-runs.
- Valenti et al. 2018 (the only unseen-house P+Q study) was not readable in full; its numbers reach me only through Huber et al. and a search snippet that disagree in detail.
- Bonfigli et al. 2017 (Applied Energy 208, AFAMAP with active and reactive power) was not read; it is the applied-energy-journal precedent for P+Q with factorial HMMs.
- I did not find, in the sources read, any 2023-2026 supervised deep model evaluated on unseen homes with P+Q input at >= 1 Hz, nor any leave-house-out supervised benchmark on ENERTALK or ECO with Q. I cannot say whether none exists or whether my search missed it.
- The EdgeTCNformer paper (Energy and Buildings 2026), the Rafiq et al. 2024 Energy and Buildings review (doi:10.1016/j.enbuild.2024.113890) and Schirmer and Mporas (IEEE TSG review) could not be fetched (publisher blocks); no number from them is used.
- The review arXiv:2306.05017 (Irani Azad, Rajabi, Estebsari, 2023) [PARTIAL: Sec. IV-VI read, rest keyword-scanned] contains no unseen-home protocol or transfer discussion; it only restates Neural NILM-era UK-DALE figures (e.g. microwave F1 about 0.21-0.35) and is not a usable source for generalisation numbers — [arXiv:2306.05017](https://arxiv.org/abs/2306.05017)

## 5. Cross-dataset / cross-country transfer, domain adaptation and transfer learning: how much target-home data or labels are needed to recover performance

### Takeaway
Zero-shot transfer within one country can be free (seq2point trained on REFIT scores 11.8 W mean MAE on UK-DALE versus 15.5 W when trained on UK-DALE itself) but UK <-> US transfer costs roughly a third in MAE and collapses event detection for dishwasher, washing machine and microwave; the published remedies that recover performance all use sub-metered labels from the target home (a "small subset", or 1-7 days), which the target use case forbids. Label-free adaptation (unsupervised domain adaptation with unlabelled target aggregates) exists and reports 2-58% lower MAE than no adaptation, but I could read only one such paper in full and none evaluates the 1-3 week, aggregate-only, >= 1 Hz P+Q setting.

### Cited Findings

Zero-shot cross-dataset results
- NILMBench2026 T3: REDD -> REFIT best mean MAE 39.16 W (ConvLSTM) vs Mean baseline 55.46 W, best mean F1 0.40 (TCN), dishwasher F1 <= 0.31 and washing-machine F1 <= 0.34 for every model; REFIT -> REDD best mean MAE 25.98 W (Seq2Point) vs 55.49 W; "a symmetric performance collapse ... a fundamental, bidirectional challenge" (Sec. 6.4, Tables 9, 10, 13) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- D'Incecco, Squartini, Zhong, "Transfer Learning for Non-Intrusive Load Monitoring", IEEE Trans. Smart Grid 11(2):1419-1429, 2020, doi:10.1109/TSG.2019.2938068; arXiv:1902.08835v3. [FULL TEXT READ: arXiv v3] Seq2point, one model per appliance, active power, 8 s (UK-DALE down-sampled from 6 s), window 599. Source = REFIT with per-appliance training houses (kettle 10 houses / 59.19 M samples; microwave 3 / 18.22 M; fridge 3 / 19.33 M; dishwasher 5 / 30.82 M; washing machine 7 / 43.47 M) and separate validation and test houses (Table I). Targets = UK-DALE houses 1 and 2 and REDD houses 1-3 — [D'Incecco et al.](https://arxiv.org/abs/1902.08835)

| Test set | Trained on the target dataset (from seq2point paper) | Trained on REFIT, applied directly | REFIT CNN frozen + dense layers fine-tuned on target labels | AFHMM |
|---|---|---|---|---|
| REFIT unseen houses, mean MAE (W) | 13.72 (SAE 0.702) | n/a | n/a | 71.92 |
| UK-DALE, mean MAE (W) / SAE | 15.47 / 0.321 | 11.80 / 0.172 | 25.00 / 0.349 | 55.78 / 2.51 |
| REDD, mean MAE (W) / SAE | 23.69 / 0.270 | 32.06 / 0.457 | 26.42 / 0.054 | 62.79 / 2.28 |

- Per appliance, REFIT -> UK-DALE direct transfer MAE (W): kettle 6.26, microwave 4.77, fridge 17.00, dishwasher 16.49, washing machine 14.84. REFIT -> REDD direct: microwave 23.11, fridge 38.64, dishwasher 29.68, washing machine 36.83; after fine-tuning the dense layers on REDD: 27.79, 34.91, 25.00, 17.99; NDE on REDD falls from 0.75 to 0.37 (Tables V-VI) — [D'Incecco et al.](https://arxiv.org/abs/1902.08835)
- Authors' conclusion: "when the training and test data are in a similar domain, seq2point learning can be directly applied to the test data without fine tuning; when the training and test data are in different domains, seq2point learning needs fine tuning"; and "fine tuning on the similar domain may cause overfitting" (UK-DALE MAE worsens from 11.80 to 25.00 W after fine-tuning). Only the fully connected layers are tuned, "by using a small subset from the test data"; CNN layers trained on the washing machine can be reused for other appliances — [D'Incecco et al.](https://arxiv.org/abs/1902.08835)
- Inconsistency in that paper: the text says REFIT "houses 13 and 21 were using solar panel energy production, which were thus not used", yet Table I lists house 13 among the training houses for kettle and dishwasher — [D'Incecco et al.](https://arxiv.org/abs/1902.08835)
- Murray et al., "Transferability of neural network approaches for low-rate energy disaggregation", ICASSP 2019, doi:10.1109/ICASSP.2019.8682486. [FULL TEXT READ: author manuscript] CNN and GRU two-branch (state + power) nets, 8 s, active power; "perform both training and testing on balanced data" (50/50 on/off windows). F1 (CNN / GRU): same-dataset unseen REDD house 2 microwave 0.95 / 0.95, dishwasher 0.71 / 0.74, fridge 0.67 / 0.67; same-dataset unseen REFIT house 2 microwave 0.82 / 0.87, dishwasher 0.82 / 0.82, fridge 0.93 / 0.85, washing machine 0.79 / 0.86; REFIT -> REDD house 2 microwave 0.41 / 0.49, dishwasher 0.44 / 0.57, fridge 1.00 / 0.98; REDD -> REFIT house 2 microwave 0.70 / 0.78, dishwasher 0.80 / 0.62, fridge 0.67 / 0.67; REFIT -> UK-DALE house 1 microwave 0.79 / 0.70, dishwasher 0.21 / 0.46, fridge 1.00 / 0.69 (Tables 3-7). The REDD-trained fridge model "is biased to predicting the fridge always being on" on REFIT — [Murray et al. 2019](https://strathprints.strath.ac.uk/66112/)
- Klemenjak et al. 2019: models trained on one synthetic house (SynD) lose 33-57% of fridge F1 and 57-87% of washing-machine F1 (deep models) on eight unseen real houses; see Section 3 — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Leave-one-house-out plus zero-shot cross-dataset evaluation on REDD, UK-DALE, REFIT and ENERTALK is reported in a 2026 Energy and Buildings article; a search-result extract of a related seminar abstract says "zero-shot cross-dataset evaluation exposes substantial limitations under regional and acquisition-domain shift" — [ScienceDirect record](https://www.sciencedirect.com/science/article/pii/S0378778826006924) [ABSTRACT/SNIPPET ONLY]

Supervised adaptation: how many target labels
- Garcia-Marrero, Petrone, Monmasson, "Lightweight and Scalable Transfer Learning Framework for Load Disaggregation" (RefQuery), arXiv:2603.04998v1, Mar 2026. [PARTIAL: abstract, Sec. IV-V read] Source: all 20 REFIT houses, one month (June 2014), 8 s, window 599. Targets: UK-DALE houses 1, 2 and REDD houses 1, 3, each with about one month of data; adaptation uses 7 days or 1 day of labelled target data, the rest is test. With 1 day, "for DW and WM, only a single activation occurs within the adaptation period" — [RefQuery](https://arxiv.org/abs/2603.04998)

| Target, metric (average over appliances) | SA-S2P (D'Incecco fine-tuning) 7 days | SA-S2P 1 day | MA-TRF (multi-appliance Transformer) 7 days | MA-TRF 1 day | RefQuery 7 days | RefQuery 1 day |
|---|---|---|---|---|---|---|
| UK-DALE house 1, MAE (W) | 8.25 | 13.49 | 7.54 | 9.30 | 7.35 | 8.53 |
| UK-DALE house 1, F1 | 0.649 | 0.496 | 0.718 | 0.610 | 0.682 | 0.657 |
| REDD house 1, MAE (W) | 18.42 | 22.35 | 14.28 | 16.59 | 14.94 | 17.77 |
| REDD house 1, F1 | 0.644 | 0.516 | 0.643 | 0.508 | 0.651 | 0.611 |

- Relative change from 7 days to 1 day of labels (Tables V, VII): UK-DALE house 1 average MAE +63.5% (SA-S2P), +70.5% (MA-CNN), +23.3% (MA-TRF), +16.1% (RefQuery); average F1 -23.6%, -38.8%, -15.0%, -3.7%. REDD house 1 average F1 -19.9%, -20.7%, -21.0%, -6.1%. With 1 day, MA-TRF microwave F1 on REDD house 1 is 0.000. Even with 7 days, microwave F1 stays low (UK-DALE house 1: 0.168 / 0.224 / 0.383 / 0.010 for the four methods) — [RefQuery](https://arxiv.org/abs/2603.04998)
- The paper contains no zero-day (no adaptation) row, so the benefit of 1 day of labels over none is not reported — [RefQuery](https://arxiv.org/abs/2603.04998)
- More labelled source houses keep helping: Huber et al. relay that Shin et al. (Energies 12:1696, 2019) found for the washing machine that "the disaggregation error steadily decreases with each house added to the training dataset without any sign of saturation until 40 houses", and that the NILM vendor Net2Grid "bases their NILM service on data from hundreds of houses" — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- Ombiro recommends, but does not test, "fine-tuning on a short, labelled period in the target home" — [Ombiro 2026](https://arxiv.org/abs/2611.00920)

Unsupervised domain adaptation (no target labels, unlabelled target aggregate used)
- Xiong et al., "Adversarial and Hierarchical Distribution Alignment Network for Nonintrusive Load Monitoring", Electronics 15(3):655, Feb 2026 (open access). [PARTIAL: abstract, Sec. 3.1-3.2, 3.5, 4 read] TCN feature extractor + domain discriminator + CORAL + MK-MMD; "the source domain has limited labeled data and the target domain has abundant unlabeled data"; REDD, UK-DALE, SynD; everything resampled to 1 s, window 600, training windows class-balanced to an OFF:ON ratio of 0.2; metrics MAE and hourly SAE only. No-adaptation baseline -> proposed, MAE (W): UK-DALE house 1 -> house 2: kettle 15.55 -> 13.32, microwave 20.62 -> 13.64, dishwasher 32.99 -> 28.73, washing machine 50.68 -> 25.93, fridge 37.20 -> 32.45; SynD -> UK-DALE house 1: 16.37 -> 11.94, 23.80 -> 12.89, 92.69 -> 56.78, 38.42 -> 36.56, 60.64 -> 42.83; SynD -> REDD house 1: microwave 21.20 -> 8.93, dishwasher 26.12 -> 13.76, washing machine 50.53 -> 49.32, fridge 35.05 -> 23.84 (Tables 3-4; table columns reconstructed from PDF text order). Reported improvements range from 2.39% to 57.87% MAE across cross-domain cases; a fine-tuning baseline with a few target labels (CTL) is not consistently better than the unsupervised method — [Xiong et al. 2026](https://doi.org/10.3390/electronics15030655)
- Liu, Zhong, Qiu, Wang, "Unsupervised Domain Adaptation for Nonintrusive Load Monitoring Via Adversarial and Joint Adaptation Network", IEEE Trans. Industrial Informatics, 2021: adversarial + joint adaptation over feature and label space on REDD, UK-DALE, REFIT and Pecan Street; a search summary reports error improvements up to about 67% for some appliances — [IEEE Xplore record](https://ieeexplore.ieee.org/document/9380223/) [ABSTRACT/SNIPPET ONLY]
- Chang, Li, Shi, Zomaya, "Taming the Domain Shift in Multi-source Learning for Energy Disaggregation", KDD 2023: unsupervised multi-source domain adaptation (HLD-MDAN) with a target-domain generalisation bound, evaluated on three residential datasets — [ACM DL record](https://dl.acm.org/doi/10.1145/3580305.3599910) [ABSTRACT/SNIPPET ONLY]
- Yin, Zhou, Chen, Yang, "Toward Non-I.I.D. in Load Disaggregation: An Unsupervised Domain Adaptation Framework for Heterogeneous Energy Consumption Sectors", IEEE TII 21(1):663-672, 2025, doi:10.1109/TII.2024.3456858: adversarial feature augmentation from source appliance states plus a domain-invariant extractor, "accomplishing NILM tasks in Non-I.I.D. samples without additional labels", best of six models in three multi-dataset scenarios — [AAU research portal abstract](https://vbn.aau.dk/da/publications/toward-non-iid-in-load-disaggregation-an-unsupervised-domain-adap/) [ABSTRACT/SNIPPET ONLY]
- NILMBench2026 names unsupervised domain adaptation as the first future direction: "enabling models to adjust to varying grid voltages and appliance signatures without requiring ground-truth labels for every new deployment" — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

### Inferences
- Size of the cross-country penalty with no adaptation, my arithmetic: seq2point REFIT -> REDD is +35% mean MAE relative to training on REDD itself (32.06 vs 23.69 W); fine-tuning the dense layers with target labels recovers most of it (26.42 W, +12%). Same-country transfer REFIT -> UK-DALE is 24% better than native training (11.80 vs 15.47 W), which says that many source houses matter more than matching the dataset. Caveat: the "native" column is copied from another paper with a different test set (UK-DALE house 2 only; the transfer rows test on houses 1 and 2) and 6 s instead of 8 s data.
- "How much target data to recover performance": the only quantified answers are in labelled days. Seven labelled days in the target home give average F1 about 0.65-0.72 (UK-DALE) and 0.64-0.65 (REDD); one labelled day costs classic fine-tuning 20-24% of that F1 and 60-70% more MAE, while embedding-only adaptation loses 4-6% F1. For programme-based loads one day means one activation. None of this is admissible in the target use case (no per-home labels); these numbers are best presented as an upper-bound reference line ("what 1 day / 7 days of sub-metering would buy").
- The supervised-family method that matches the target use case most closely is unsupervised domain adaptation: shared labelled prior + unlabelled aggregate of the new home. It should be one of the baselines of a label-free paper. Its evidence base is thin in what I could read: one open-access paper with a single target house per case, class-balanced windows at 1 s, MAE/SAE only, no event metric, and gains that are large for some appliances (microwave, dishwasher) and near zero for others (washing machine SynD -> REDD 2.4%).
- A fair reading of the cross-dataset literature is that the binding constraint is diversity of labelled source houses (Shin et al. via Huber: still improving at 40 houses; EDF: hundreds of private houses), which public data (5-20 houses per dataset) cannot supply. That is the opening for a method that learns from the unlabelled target home instead.

### Gaps
- D'Incecco et al. do not state how much target data the "small subset" used for fine-tuning contains (in the text I read), so their recovery cannot be expressed in days.
- I found no paper that reports performance as a function of the amount of UNLABELLED target-home data (e.g. 1, 2, 3 weeks), and none that performs domain adaptation with P+Q or at tier C; the full texts of the three IEEE/ACM UDA papers were not accessible, so their protocols and numbers are unknown to me beyond abstracts.
- RefQuery reports no zero-shot row; the Energy and Buildings 2026 cross-country paper could not be read, so its leave-one-house-out and zero-shot numbers on ENERTALK (the one dataset with reactive power in that study) are missing here.
- Few-shot, self-supervised pretraining, foundation-model and LLM-based transfer were deliberately left out (another researcher's scope).

## 6. Recognised evaluation pitfalls and recommended practice

### Takeaway
The documented ways to overstate NILM performance are: testing on houses (or random samples of houses) used in training, selecting models with pooled validation, reporting accuracy or un-normalised MAE on sparse loads, balancing or sub-sampling the test set, and using sum-of-submeters ("denoised") aggregates; each has a measured effect size in the sources below. Recommended practice converges on: house-grouped splits stated explicitly (GR), per-appliance minority-class F1 plus a normalised energy error alongside MAE, a trivial predictor as reference, several unseen houses with dispersion, real mains with the noise-to-aggregate ratio reported, and one common protocol for all compared methods.

### Cited Findings

Leakage between training and test homes
- Pooled (sample-level) cross-validation vs leave-house-out on REFIT: support-weighted F1 0.548 vs 0.447, dishwasher 0.512 vs 0.224; the most-cited deep result (0.91) uses an 80:20 split whose grouping is not stated, and a CNN under leave-house-out reaches 0.450-0.496 — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Selection leakage: the configuration chosen by pooled CV was not the best on unseen houses for any of five appliances (up to 0.150 F1 lost); pooled validation "rewarded configurations that exploit house-specific patterns and penalised imbalance correction" — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- "Seen" results measure detection of "a particular appliance" while "unseen" results measure detection of "an appliance type"; cross-domain transfer had "only been investigated in" five of the reviewed papers by 2021 (Sec. 3.2.1) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- "the majority of studies in NILM scholarship has mainly focused on testing on seen buildings"; "most studies test transferability on only a few unseen houses" — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Even benchmark papers use a single unseen house per dataset: NILMBench2026 (fixed splits, stated as a limitation), Liu and Fan 2026 ("one unseen household each"), ELTransformer, seq2point — sources as cited in Sections 2 and 4.
- Between-house variance dominates: test-house group explains 27.3% of fold-level F1 variance vs 4.6% for the model; leave-house-out fold F1 for one appliance ranges e.g. 0.229-0.591 (kettle) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)

Metrics that reward predicting zero
- Accuracy: 0.996 accuracy with F1 = 0.000 (microwave); accuracy exceeded F1 in all 270 configurations — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- MAE: "A model can achieve a deceptively low MAE score by correctly predicting zero for these long inactive periods, even if it completely fails to identify the critical high-power activations" (Sec. 6.6). In the benchmark's own tables the constant Mean predictor has the lowest MAE of all on REFIT microwave (5.22 W) and NILMFormer has the best REFIT washing-machine MAE (2.13 W) with F1 0.00 — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- F1 is itself threshold-dependent: +-20% on the ON threshold moves F1 by 0.05 on average; and a constant predictor above the threshold scores F1 0.60 on a fridge (Mean baseline, UK-DALE T2) — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)
- Recommendation to use normalised metrics "so that low-power appliances and appliances with a significant power consumption can be compared" (Sec. IV-B) — [Klemenjak, Makonin, Elmenreich 2020, arXiv:2001.07708](https://arxiv.org/abs/2001.07708) [FULL TEXT READ]
- A decision threshold tuned on validation houses changes the ranking: CNN kettle F1 0.150 (fixed 0.5 threshold) vs 0.533 (calibrated) — [Ombiro 2026](https://arxiv.org/abs/2611.00920)

Activation-balanced or sub-sampled windows
- Many authors balance windows with and without activations during training; "it remains unclear how exactly activation balancing influences the disaggregation quality" (Sec. 3.2.3) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- Balancing the TEST set changes what F1 means: Murray et al. state "The testing data was also balanced ... balancing the test data clearly shows the network is working well if it has an F1-score above 0.5"; their microwave F1 of 0.82-0.95 on unseen houses is on 50/50 windows, against 0.10-0.39 on continuous unseen-house data in NILMBench2026 and ELTransformer — [Murray et al. 2019](https://strathprints.strath.ac.uk/66112/); comparison figures from Sections 2 and 4
- Other examples of non-natural sampling in sources used here: OFF:ON ratio forced to 0.2 (Xiong et al. 2026); 50% synthetic aggregates in training (Kelly and Knottenbelt 2015); 60,000 stratified samples per house (Ombiro 2026, ON/OFF ratio preserved) — sources as cited.
- Test-set size: RMSE for the same models on REDD house 6 falls as the test share shrinks (e.g. CO air conditioner 231.3 -> 74.2 -> 41.2 at test-set ratios 25.9% / 17.1% / 8.5%); proposal to report the test set ratio (TSR) and event ratio (EVR) (Table II) — [Klemenjak et al. 2020, arXiv:2001.07708](https://arxiv.org/abs/2001.07708)

Sum-of-submeters ("denoised" / synthetic) aggregates
- Dedicated study: Klemenjak, Makonin, Elmenreich, "Investigating the performance gap between testing on real and denoised aggregates in NILM", arXiv:2008.10985v2 (Energy Informatics 2021). [FULL TEXT READ] Same models (CO, LSTM, Seq2Point), 10 s, 70/15/15 temporal split per house, tested on the real mains and on the sum of sub-meters. MAE real -> denoised (W), Seq2Point: REFIT house 2 (NAR 65.1%) dishwasher 25.3 -> 8.5, fridge 23.9 -> 12.4, kettle 9.7 -> 3.2, microwave 2.8 -> 1.1, washing machine 24.1 -> 11.3; UK-DALE house 5 (NAR 27.5%) dishwasher 8.3 -> 4.1, electric oven 17.4 -> 9.1, fridge 20.6 -> 16.4, washing machine 17.3 -> 13.7 (Table 2). "testing on denoised aggregate signals can lead to a distorted image of the actual capabilities of load disaggregation algorithms" — [Klemenjak et al. 2020, arXiv:2008.10985](https://arxiv.org/abs/2008.10985)
- Noise-to-aggregate ratio (share of the mains not explained by sub-meters) in public data: ECO house 2 5.9%, AMPds2 17.8%, UK-DALE house 5 27.5%, REFIT house 2 65.1%, ECO house 5 84.7% (Table 1 and text) — [Klemenjak et al. 2020, arXiv:2008.10985](https://arxiv.org/abs/2008.10985)
- AMPds: on denoised aggregates WaveNILM reaches 99.0-99.1% estimated accuracy ("We consider this problem largely solved") vs 92.3-94.7% on the real aggregate — [WaveNILM](https://arxiv.org/abs/1902.08736)
- Recent papers still do it: Peeris et al. 2026 train and test on "the sum of the target appliances' submeter readings" (Sec. III-C) — [Peeris et al. 2026](https://arxiv.org/abs/2611.25678)
- Terminology: Huber et al. propose "observed" vs "synthetic" for noised vs denoised and restrict their literature comparison to "the observed, unseen evaluation scenario" as "closest to an actual application" — [Huber et al. 2021](https://doi.org/10.3390/en14092390)

Data and label quality in the benchmark homes
- Mixed power types: for UK-DALE houses 3 and 4 the mains is apparent power while appliances are active power; "The same applies to all sites of the REDD dataset, according to the NILMTK dataset converter" — [Klemenjak et al. 2020, arXiv:2008.10985](https://arxiv.org/abs/2008.10985); ELTransformer feeds REDD apparent-power mains — [ELTransformer](https://arxiv.org/abs/2203.16537)
- Shared sub-meters in a popular test home: UK-DALE house 4 channels "washing_machine_microwave_breadmaker", "kettle_radio", "tv_dvd_digibox_lamp" — [UK-DALE metadata](https://github.com/JackKelly/UK-DALE_metadata/blob/master/building4.yaml)
- REFIT: mis-mapped kettle/microwave channels, a "fridge" channel that is not a fridge, shared kettle/toaster monitors, solar-affected aggregates (Sec. 3.2) — [Ombiro 2026](https://arxiv.org/abs/2611.00920). Conflict between sources on which REFIT houses have solar: Ombiro names houses 11 and 21; D'Incecco et al. name houses 13 and 21 — [D'Incecco et al.](https://arxiv.org/abs/1902.08835)
- Unequal tuning effort: baselines run with "default parameters provided by the authors" (NILMFormer) or "no hyperparameter is tuned for an individual architecture" (Liu and Fan), so rankings "may therefore reflect both architectural properties and compatibility with that setting" — [NILMFormer](https://arxiv.org/abs/2506.05880), [Liu and Fan 2026](https://arxiv.org/abs/2609.18315)
- Training-set size and forced grid changes alter the "best" configuration for 4 of 5 appliances — [Ombiro 2026](https://arxiv.org/abs/2611.00920)

Recommended practice as stated by the sources
- Nine-item reporting checklist (Table 13): (1) report ON-class F1 or another minority-class metric, not accuracy; (2) validate on houses unseen during training and state the split; (3) select models, features and imbalance strategies with house-grouped validation; (4) report per appliance with variability over folds or houses; (5) report the imbalance strategy per appliance; (6) state training-set size and test its effect; (7) report the hyperparameter search space including forced changes; (8) compare models with a test over appliances or houses, not single scores; (9) compare methods, deep and classical, under one protocol — [Ombiro 2026](https://arxiv.org/abs/2611.00920)
- Report at least GR and AUH/EUH; use G-loss/MGL to expose overfitting — [Klemenjak et al. 2019](https://arxiv.org/abs/1912.06200)
- Report the noise-to-aggregate ratio (NAR), the test-set ratio (TSR) / event ratio (EVR), all pre-processing (resampling, cleaning, balancing), both classification and energy-estimation performance, and normalised metrics — [Klemenjak et al. 2020, arXiv:2001.07708](https://arxiv.org/abs/2001.07708)
- Report MAE and F1 as a common minimum, define standard train/test folds per dataset in machine-readable form, publish code and trained models (Sec. 4.1) — [Huber et al. 2021](https://doi.org/10.3390/en14092390)
- Supplement MAE with event metrics and qualitative failure analysis; move to leaderboards on held-out, out-of-distribution data — [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

### Inferences
- Rough effect sizes to keep in mind when reading any published number: seen/pooled vs unseen house, -18% to -56% F1 and x2 or more MAE; denoised vs real aggregate, x1.2 to x3 MAE (larger where the unmetered share is larger); balanced vs natural test windows, microwave F1 0.8-0.95 vs 0.1-0.4; 1-min vs 6-10 s sampling, kettle F1 0.02-0.68 vs 0.88-0.98; single-house test, model ranking unreliable.
- For the target paper (label-free, new home): (a) every baseline and the proposed method should be scored on the same unseen homes with real mains, natural (unbalanced) continuous test periods, and per-home results; (b) per appliance report an event/state metric (F1 with stated threshold, ideally event-level), an energy metric normalised by true energy (SAE/NDE/MR) and MAE; (c) include a constant-mean or always-off predictor row, as NILMBench does, because several supervised models do not beat it; (d) state NAR per test home, the power type of the mains, and any shared sub-meter ground truth; (e) treat UK-DALE house 4, REDD mains (apparent power) and REFIT houses with solar or mislabelled channels as known hazards.
- Since a label-free method cannot use per-home thresholds tuned on sub-meter data, the Ombiro observation that calibration alone moves kettle F1 from 0.15 to 0.53 means the comparison must state, for both sides, where decision thresholds come from (training houses only).

### Gaps
- None of the sources read gives a quantitative study of event-level (as opposed to sample-level) F1 on unseen homes, or of long-horizon identity stability of a detected appliance; those metrics, central to "discover and keep a stable identity", have no supervised reference numbers in this literature as far as I read.
- The effect of activation balancing on TEST metrics is documented only indirectly (Murray et al. vs other papers on different data); I found no controlled experiment.
- Pereira and Nunes (WIREs 2018, metrics review) and Klemenjak et al. (BuildSys 2019, "Electricity consumption data sets: pitfalls and opportunities") are cited by the sources above but were not read.
- Reinhardt and Klemenjak (e-Energy 2020, synthetic benchmarking of eight algorithms) was only read at abstract level [ABSTRACT/SNIPPET ONLY] — [author PDF](https://www.areinhardt.de/publications/2020/Reinhardt_eEnergy_2020.pdf)

### Source register and reading status

| Source | Venue, year | Status |
|---|---|---|
| Petralia et al., NILMFormer, arXiv:2506.05880 / doi:10.1145/3711896.3737251 | KDD 2025 | FULL TEXT READ (arXiv v1 incl. appendices) |
| NILMFormer repository README | GitHub | FULL TEXT READ |
| Kuloor et al., NILMBench2026, doi:10.1145/3744256.3812587 | BuildSys 2026 | FULL TEXT READ |
| nilmtk-contrib README | GitHub | PARTIAL (model table) |
| Ombiro, arXiv:2611.00920v3 | preprint, Nov 2026 | FULL TEXT READ (main text; supplement not read) |
| Klemenjak et al., arXiv:1912.06200 | preprint, Dec 2019 | FULL TEXT READ |
| Klemenjak et al., arXiv:2001.07708 | IEEE ISGT 2020 | FULL TEXT READ |
| Klemenjak et al., arXiv:2008.10985 | Energy Informatics 2021 | FULL TEXT READ |
| D'Incecco et al., arXiv:1902.08835 | IEEE Trans. Smart Grid 2020 | FULL TEXT READ (arXiv v3) |
| Murray et al., Strathprints 66112 | ICASSP 2019 | FULL TEXT READ (author manuscript) |
| Peeris et al., arXiv:2611.25678 | preprint, Nov 2026 (submitted to IEEE) | FULL TEXT READ |
| Liu and Fan, arXiv:2609.18315 | preprint, Sep 2026 | FULL TEXT READ except part of Sec. III-B |
| Garcia-Marrero et al. (RefQuery), arXiv:2603.04998 | preprint, Mar 2026 | PARTIAL (abstract, Sec. IV-V) |
| Yue et al. (ELTransformer), arXiv:2203.16537 | preprint, 2022 | PARTIAL (evaluation section, Tables I-IV) |
| Zhang et al. (seq2point), arXiv:1612.09106 | AAAI 2018 | PARTIAL (experiments, Tables 1-3) |
| Kelly and Knottenbelt (Neural NILM), arXiv:1507.06594 | BuildSys 2015 | PARTIAL (excerpts, Table 3) |
| Huber et al., doi:10.3390/en14092390 | Energies 2021 | PARTIAL (Sec. 3.2.1, 3.2.3, 3.3.2, 3.6, 4.1, 4.2, 4.5.1) |
| Virtsionis Gkalinikis et al. (Torch-NILM), Energies 15(7):2647 | Energies 2022 | PARTIAL (Sec. 4.1, 5.2, 6.3-6.4, 8-10) |
| Harell et al. (WaveNILM), arXiv:1902.08736 | ICASSP 2019 | PARTIAL (Sec. 3-5) |
| Xiong et al., doi:10.3390/electronics15030655 | Electronics 2026 | PARTIAL (abstract, Sec. 3.1-3.2, 3.5, 4) |
| Irani Azad et al., arXiv:2306.05017 | preprint, 2023 | PARTIAL (Sec. IV-VI; rest keyword-scanned) |
| UK-DALE metadata building4.yaml | dataset documentation | FULL TEXT READ (file) |
| Shin et al., ENERTALK data descriptor, doi:10.1038/s41597-019-0212-5 | Scientific Data 2019 | PARTIAL (keyword scan) |
| Reinhardt and Klemenjak, e-Energy 2020 | ACM e-Energy 2020 | ABSTRACT/SNIPPET ONLY |
| Valenti et al., IJCNN 2018 | IJCNN 2018 | ABSTRACT/SNIPPET ONLY (via Huber et al. and search summary) |
| Liu et al., IEEE TII 2021 (UDA) | IEEE TII 2021 | ABSTRACT/SNIPPET ONLY |
| Chang et al., KDD 2023 (HLD-MDAN) | KDD 2023 | ABSTRACT/SNIPPET ONLY |
| Yin et al., IEEE TII 2025 (UDA) | IEEE TII 2025 | ABSTRACT/SNIPPET ONLY |
| EdgeTCNformer cross-country paper, pii S0378778826006924 | Energy and Buildings 2026 | ABSTRACT/SNIPPET ONLY (HTTP 403 on publisher page) |
| Yue et al., BERT4NILM, doi:10.1145/3427771.3429390 | NILM workshop 2020 | NOT READ (paywalled; README has results as images only) |
| Rafiq et al. review, doi:10.1016/j.enbuild.2024.113890 | Energy and Buildings 2024 | NOT READ (publisher blocked) |
