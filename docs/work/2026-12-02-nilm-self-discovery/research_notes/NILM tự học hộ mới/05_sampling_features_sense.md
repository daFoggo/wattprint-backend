# Sampling rate, feature richness, cheap metering and Sense-class products for self-learning residential NILM

Scope note: the budget was capped (about 40 tool calls, 5-6 primary sources). Read in full or in the relevant sections: Dinar 2025, Mayhorn 2023 (PNNL), WaveNILM, US9057746B1, Huchtkoetter 2019, plus the Sense help text captured earlier. Everything else is in "Not covered". Source tags: [FULL TEXT READ] = body text read by me this session; [PARTIAL] = relevant sections only; [SNIPPET ONLY] = search snippet / unverified lead. Tables of the PNNL paper are partly images (Figure 7 MR heatmap not readable as text).

## Q1. Controlled comparisons of sampling rate and feature sets on the same homes/data

### Takeaway
I found only one controlled sampling-rate study that I could read fully (Huchtkoetter and Reinhardt, event detection on one BLUED home, 12 kHz down to ~375 Hz), and it does NOT reach the 1 Hz / 15 s regime that matters here. No controlled comparison of tier A vs B vs C on identical homes for self-discovery was obtained, so the tier decision cannot yet be made from controlled evidence in this note.

### Cited Findings
- Huchtkoetter and Reinhardt, "A study on the impact of data sampling rates on load signature event detection", Energy Informatics 2019 (open access) [FULL TEXT READ, sections Methods/Results/Conclusions]. [Link](https://energyinformatics.springeropen.com/articles/10.1186/s42162-019-0096-9)
  - Setting: no labels needed for event detection itself (chi-square and Hart threshold detectors, no training); evaluated on BLUED (one home, phases A and B), full resolution reduced by integer factors up to 32.
  - Result: F1 stays almost unchanged until reduction factor 13 (~925 Hz-1.2 kHz); starts to fall at factor 14 (857 Hz) and events are not recognizable at factor 32 for chi-square. Best F1 at full resolution and factors 4, 13, 14 (3 kHz, 923 Hz, 857 Hz) on phase A. Threshold method: best F1 0.636 at full resolution on phase A, ~0.475 afterwards; phase B only ~0.07.
  - Authors' conclusion: the information value is not monotonic in temporal resolution; "most event occurrences can be correctly determined at approximately 1 kHz, with only minimal improvements through higher rates" (abstract).
  - Limits (mine): one home, event detection only (no appliance identification, no energy), absolute F1 is very low on phase B (0.07-0.09), lowest rate tested is ~375 Hz so it says nothing about 1 Hz, 15 s or 1 min.
- Rodriguez-Navarro et al., Inventions 2025, 10(3), 43 [PARTIAL: abstract and conclusions only]. [Link](https://www.mdpi.com/2411-5134/10/3/43). Compares Mean, CO, Hart85, FHMM under several sampling rates (table starts at 250 ms), harmonic content and filters, but deep models (DAE, RNN, Seq2Point, Seq2Seq, WindowGRU) were run ONLY at 1 s with harmonics and no filter, so it is not a controlled comparison across rates for deep NILM. Authors state data are available only on request. I did not extract the traditional-method numbers.
- Second-hand (PNNL paper citing an earlier field study, its ref. [5]): "the best results were derived from 10 s resolution data inputs compared to 1 min, 15 min and 1 h data" for commercial products on 30 homes (5 min data, 6 months, manual relabeling needed) — [Mayhorn 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10575275/) [FULL TEXT READ of the citing paper only; primary study not read].
- Dinar et al. (see Q3) abstract claims harmonics improve accuracy over "traditional methods", but the evaluation section I read contains no P-only vs P+harmonics ablation (see Q3).

### Inferences
- The oft-quoted "kHz is needed" and "1 Hz is enough" statements are both unsupported by a same-home, multi-rate, appliance-level, unseen-home study in what I read. Event detection saturates near 1 kHz on BLUED, which says only that tier C above ~1 kHz buys little for event detection.
- For the paper, a new controlled downsampling experiment (same homes, same discovery algorithm, 15 s vs 1 Hz P vs 1 Hz P+Q vs kHz) is probably an original contribution rather than something to cite.

### Gaps
- Not read: any study downsampling UK-DALE / REDD / ENERTALK / FIRED / ECO appliance-level; Barker et al. / Kelly and Knottenbelt sampling studies; Petralia 2023 (arXiv 2305.10352); eNILM (RWTH 2026) — the local lead claims FIRED 2/8 kHz to DARCK 1 Hz with P only gave macro F1 below 15 percent; [SNIPPET ONLY / UNVERIFIED lead], must be checked at https://www.comsys.rwth-aachen.de/publication/2026/2026_breyer_enilm/2026_breyer_enilm.pdf before use.
- No unsupervised/self-discovery study with a rate comparison was found.

## Q2. What reactive power adds at 1 Hz / 1 min

### Takeaway
The only ablation I read (WaveNILM, AMPds2, 1 min, one house) shows that adding Q gives most of the gain over P-only for a supervised CNN (82.6 percent to 87.5 percent all loads), but it is a single house with a random 90/10 split, so it does not show generalization to new homes or to unsupervised discovery.

### Cited Findings
- Harell, Makonin, Bajic, "WaveNILM: A causal neural network for power disaggregation from the complex power signal", ICASSP 2019, arXiv 1902.08736 [FULL TEXT READ of Sections 3-5]. [Link](https://arxiv.org/abs/1902.08736)
  - Setting: fully supervised (sub-metered labels of the same home); AMPds2, one Canadian house, 2 years, 1 min sampling, inputs I, P, Q, S; training on 90 percent and testing on remaining 10 percent of the data (same house, same period); metric Estimated Accuracy.
  - Table 1 (noisy case, real aggregate input; as extracted from PDF text, column order I, P, Q, S, P+Q, all 4 with output P, all 4 with output I): all 20 loads 85.6, 82.6, 91.1, 86.7, 87.5, 88.4, 90.2 percent; deferrable loads (HVAC, heat pump, wall oven, dryer, dishwasher) 92.0, 90.9, 94.4, 88.9, 93.9, 94.2, 95.0 percent. Conflict to note: Q alone beats P alone and also P+Q in this table; I did not verify the column mapping against the rendered PDF table.
  - Authors: "the main benefit is achieved when introducing reactive power Q as an input, with subsequent additions providing marginal improvement"; convergence is faster with more inputs. Q as sole input is useful for accuracy but not for billing-relevant output.
  - Comparison with SSHMM (AMPds first year, 10-fold CV, output I): noisy case WaveNILM 92.3 (I only) and 94.7 (I,P,Q,S) vs SSHMM 94.0 percent; denoised 99.0 vs 99.1 vs 99.0 percent.
  - Limits (mine): single house, same-home random split (temporal leakage possible), supervised, 1 min data (not 1 Hz), AMPds2 has few electronics.
- Dinar et al. note that conventional approaches relying on low-resolution active and reactive power "face significant challenges in distinguishing between appliances" (introduction, citing their ref. [1]) — an assertion, not a measurement [FULL TEXT READ]. [Link](https://pmc.ncbi.nlm.nih.gov/articles/PMC12349275/)

### Inferences
- Q likely helps separate resistive from inductive/electronic loads at the same P step; whether this transfers to unseen homes is untested here.

### Gaps
- Not read: ENERTALK and ECO P vs P+Q studies, Exploiting the reactive power in deep neural models for NILM (Kim et al. 2018 lead only), event-based P+Q (Hart-style) comparisons, any ablation at 1 Hz on UK-DALE/REDD.

## Q3. Cheap metering ICs and Dinar et al. (Sensors 2025, 25(15), 4601)

### Takeaway
An ATM90E36A (about 8 kHz internal ADC, hardware DFT) on an ESP32 can deliver V, I, P, S, PF, frequency and current-harmonic magnitudes h1-h32 about every 2 s per channel, but without harmonic phase and without sub-second transients; the paper's NILM experiment shows no P-only vs harmonic ablation, so its "harmonics improve accuracy" claim is not demonstrated in the evaluation section.

### Cited Findings
- Dinar et al., "Capturing High-Frequency Harmonic Signatures for NILM: Building a Dataset for Load Disaggregation", Sensors 2025, 25(15), 4601 [FULL TEXT READ]. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12349275/), [MDPI](https://www.mdpi.com/1424-8220/25/15/4601), code/data [GitHub](https://github.com/fariddinar/nilm-dataset)
  - Hardware: commercial DitroniX ATM90E36A board + ESP32, 3 CT inputs per node, 100 A:50 mA split-core CTs, voltage reference from a 12 V AC transformer; 4 nodes, 12 channels. IC does 8 kHz sampling, hardware DFT up to 32nd harmonic; window 0.5 s (N=4000, 2 Hz resolution); a record (V, I, P, S, PF and h1-h32 = 38 floats) every ~2 s (about 1.5 s of that is formatting/sending). Calibrated against a Fluke 1738.
  - Stated IC limits: 8 kHz "may not capture the fastest transient events"; DFT gives harmonic magnitudes, "not their phase angles"; accurate per-node calibration needed. Claims 0.2S-class accuracy as low as +/-0.2 percent for the metering class (quoted, not measured by the authors). Table 2 lists IC outputs including active/reactive power, THD, phase angle, PF, frequency; however the released CSV columns are only time, irms, vrms, power_factor, p_apparente, p_active, h1-h32 (reactive power not in the dataset files).
  - Authors say (citing own ref. [15]) odd harmonics up to the 15th suffice for most devices; going higher does not help any classifier. Not re-verified.
  - Dataset: a few seconds-level sessions, 8 h each; about 40 h train (5 sessions), one 8 h unseen session as test; same lab, same appliances (hair dryer, iron, electric water heater, hair straightener target; also fridge, lamp, screen, laptop charger). Not a home with realistic appliance mix; one fridge is a small fridge with continuous consumption.
  - Model: Seq2Point with RF, SVR and 5-layer CNN. Table 3 (test MAE/MRE): hair dryer RF 0.42/0.033, SVM 4.63/0.701, CNN 13.16/0.162; iron RF 1.88/0.521, SVM 16.46/0.221, CNN 10.50/2.559; water heater RF 0.46/0.037, SVM 5.41/2.104, CNN 69.05/3.247; hair straightener RF 0.27/0.113, SVM 7.77/3.426, CNN 1.73/0.661. Units of MAE not stated in text I read (likely W).
  - Key observation: the experiments compare models, not feature sets. No P-only or P+Q baseline appears in Section 5, although the abstract says "high-frequency features improve disaggregation accuracy when compared with traditional methods" and the discussion asserts benefits "across different classification algorithms". The comparison to the authors' earlier work (ref. [3]) is by reference only.
  - Authors' stated limitation: the system "did not allow us to characterize transient phases at a time scale of less than one second"; a transient-capable system would need continuous sampling of at least 2 kHz (691.2 MB/day/channel single precision vs 6.26 MB/day for their approach); about 130 MB/day for 12 channels.
  - Additional limits (mine): supervised target-appliance labels from the same lab setup, tiny appliance set, random forest at 2 s resolution with all features, no aggregate of a realistic home, no cross-home test, single 8 h test day, no per-seed variance except in one figure (3 sigma over 10 runs).
- Datasheet claim (local lead, from search snippet only [SNIPPET ONLY]): M90E36A datasheet states 8 kHz sampling, DFT orders 2-32, and a snippet suggested reactive energy is not decomposed into fundamental and harmonic parts. Verify at the Microchip datasheet before use.

### Inferences
- Tier B hardware (P, Q, PF at about 1 Hz) is certainly available from the ATM90E36A class; tier "B+" with 15-odd harmonic magnitudes every 2 s is also available at low cost. This is a middle option between tiers B and C that the task description does not name; it avoids raw waveforms but loses transient and harmonic-phase information.

### Gaps
- Not covered: ADE7953, ADE9000 datasheets (rate of P/Q/PF and harmonic outputs), commodity monitors (Shelly, Emporia, IoTaWatt) real report rates and accuracy, independent accuracy tests of such ICs at low load (relevant for standby and small loads).

## Q4. What Sense states about its method, sampling, time to detect, and undetectable devices

### Takeaway
Sense's own patent describes waveform-level sampling and an explicit design for fast first-pass vs slower richer-feature scoring; official help pages describe slow staged learning with user naming, and a newer (October 2025) parallel model for variable-speed heat pumps, EVs and solar that needs about 24 h of data. No official detection-accuracy numbers were found.

### Cited Findings
- US9057746B1, "Determining information about devices in a building using different sets of features", inventors Ryan T. Houlette, Michael S. Phillips, Jeffrey N. Marcus, Christopher M. Micali; assignee Sense Labs Inc; priority/filing 2014-11-26 (US14/554,962), published 2015-06-16 [FULL TEXT READ of abstract, claims 1-5, description sampling sections]. [Google Patents](https://patents.google.com/patent/US9057746B1/en)
  - Abstract: real-time information uses a smaller feature set available quickly; historical information uses a larger set for accuracy; the device computes both with different feature sets.
  - Claim 1: receive an electrical signal (voltage, current, power or reactive power); identify an electrical event; compute a first feature from a first portion of the signal and a second feature from a longer portion; first processing scores with the first feature only; second processing scores with both features and may revise the device/state-change choice. Event output may occur within 20 ms; longer-term events several seconds after.
  - Sampling example: "power monitor 120 may sample the voltage signal of each main ... such as at 10 MHz, and the current signal ... at 10 kHz" (an example, not a product spec); derived values include real power, reactive power, power factor, power quality, apparent power, phase between V and I; real-time power per device may be reported at ten-second, three-second, one-second or sub-second intervals.
  - The patent describes event scoring against device models; the section I read does not describe unsupervised discovery of new devices or time to first detection (those may sit in related Houlette/Phillips filings US9739813B2, US9443195B2, not read).
- Sense help: "Understanding Device Detection Stages in Sense" (updated 2026-04-07, text captured by an earlier researcher; direct re-fetch blocked by Cloudflare this session) [PARTIAL, text from scratchpad]: "Device detection in your home happens gradually"; four stages (1 Inventory, 2 Identified historical, 3 Tracking historical with daily estimates computed overnight, 4 Real time); a device may stay gray for a long time if signature is hard to isolate "possibly due to infrequent use, overlapping activity from other appliances, or subtle energy patterns"; same-type devices are first grouped (e.g. "Fridges: 2 units"); smart-plug or Dedicated Circuit Monitoring devices are excluded from ML detection; October 2025 update: "parallel method of device detection" using "data-driven models" for solar generation, variable speed heat pumps and EV Levels 1-2, "needs about 24 hours of data", currently for Sense Home Energy Monitors, tracked "by type" as one combined device. [help.sense.com](https://help.sense.com/hc/en-us/articles/35377658948627-Understanding-Device-Detection-Stages-in-Sense)
- Sense technology page: devices have "a unique electrical signature" and Sense uses machine learning; no sampling rate, accuracy or time-to-detect numbers on the page [FULL TEXT READ]. [sense.com/technology](https://sense.com/technology)

### Inferences
- Sense publicly relies on user naming/confirmation ("your input is essential"), consistent with the task's note that naming is a later step. Whether Sense's discovery uses waveform features at 1 MHz in the shipping product is a claim of the vendor/patent examples; the independent paper (Q5) repeats 1 MHz for Product A but does not name the vendor.

### Gaps
- Not obtained: help page "devices Sense cannot detect", "How Sense updates your devices list", blog "What to expect when you are expecting (detections)" (Cloudflare or not reached); typical days-to-first-detection claims; the claim of ~500 features per event (local lead, unverified).
- Not read: the other Sense patents; any Sense data-science publication.

## Q5. Independent evaluations of commercial NILM

### Takeaway
The one independent, peer-reviewed field test of a 1 MHz clamp-on product (Product A, vendor unnamed) in eight homes found good accuracy only for electric water heaters, fair for refrigerators, dryers and air conditioners, poor for the rest, and typically 2 or more major appliances undetected per home.

### Cited Findings
- Mayhorn, Butzbaugh, Meier, "A Field Study of Nonintrusive Load Monitoring Devices and Implications for Load Disaggregation", Sensors 2023, 23(19), 8253 (PNNL; OSTI 2192971) [FULL TEXT READ]. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10575275/), [DOI](https://doi.org/10.3390/s23198253), [OSTI](https://www.osti.gov/pages/biblio/2192971-field-study-nonintrusive-load-monitoring-devices-implications-load-disaggregation). Note: this IS the "Sensors 2023 Product A" study; the two must-read items are the same paper.
  - Setting: 12 vendors were questioned, 8 responded, 3 products (A, B, C) chosen; 8 homes near Portland, Oregon (195-325 m2), June 2018-December 2020; ground truth 15-channel eGauge submeters on dedicated circuits; 8 end uses (refrigerator, dryer, dishwasher, cooking, furnace fan, AC, water heater, washer). Products A and C could only be in 4 homes each (panel connection); B (optical pulse reader, 15 s) in all 8.
  - Product A: two current sensors at the mains, voltage and current sampled at 1 MHz, cloud disaggregation. The paper does not name the vendor and does not mention Sense. Product A is the only product with results in the paper's Section 5.
  - Metric: match rate MR = sum min(E, E_hat) / sum max(E, E_hat); good >= 70 percent, fair 50-70, poor < 50; also mean bias error.
  - Results: good for electric water heaters (resistance and heat pump); fair for refrigerators, dryers, AC; poor for cooking, furnace fan, washer, dishwasher. "Typically, two or more appliances were not detected in a home"; at least two dryers, furnace fans and AC units went undetected across eight homes; dishwasher detected in all homes where present. Overall mean bias error (Table 1, kWh per interval unit as in the paper): refrigerator -0.76, dryer -0.67, dishwasher -0.23, cooking -0.48, furnace fan -1.25, AC -0.14, water heater -1.41, washer -0.07; underestimation in all but three end uses. Per-home MR values are in Figure 7 (image, not read).
  - Examples of failure modes: labels do not match ground truth (a ductless heat pump labeled "motor" gives 0 percent vs 59 percent if relabeled; cooking: stove found, oven missed, MR 42 percent); standby of furnace fan assigned to "Always On" (about 75 percent underestimate).
  - Limits stated/noticed: small sample, convenience sampling, vendor not named, no information on training period or time to detection, first year had product malfunctions and connectivity issues, products B and C not reported in the body I read.
  - Authors' recommendation: sub-second inputs, complementary technologies (self-reporting devices, USB-PD, Matter); NILM is better as a complement.
- Prior field studies summarized in the same paper (second-hand): smart-meter NILM on 15 min data, 264 homes, 12 months: 30-45 percent average error in monthly energy of four appliances; 70 percent daily-energy accuracy for ON/OFF loads for the best of three products across 30 homes (5 min data, manual relabeling); best of four products 74-88 percent accuracy for EVs, pool pumps, refrigerators (White and Esser). Products best on large ON/OFF loads and struggled with washers, refrigerators, freezers, cooking, dishwashers; tendency to underestimate.

### Inferences
- Even a 1 MHz product, in field conditions, finds the large resistive and cyclic loads and misses many motor/electronic loads, so waveform richness alone does not guarantee discovery; it also matters that the study measured match rate on 8 big loads only.

### Gaps
- Not obtained: any independent test explicitly naming Sense, EPRI or utility pilots with per-appliance numbers, time to detection per device, number of devices found by Sense in a test (only forum anecdotes in local leads, unverified), results of Product B (15 s optical) and C.

## Q6. Continuously variable loads (inverter AC, heat pumps, variable-speed motors)

### Takeaway
From the sources read, there is little direct evidence: PNNL reports a heat-pump water heater scored above average and a ductless heat pump was labeled "motor", and Sense added a dedicated by-type model for variable-speed heat pumps in October 2025; no method comparison by tier was read.

### Cited Findings
- PNNL: a heat-pump water heater in Home 5 was disaggregated well above the average; a ductless heat pump was mislabeled as a motor (0 percent as DHP, 59 percent if relabeled); AC fair, with at least two AC units undetected across eight homes (Q5 source above) [FULL TEXT READ].
- Sense October 2025 update adds "data-driven models" for variable speed heat pumps, EVs and solar, needing about 24 h of data, reported as one combined device per type [help.sense.com](https://help.sense.com/hc/en-us/articles/35377658948627-Understanding-Device-Detection-Stages-in-Sense) [PARTIAL].
- Dinar et al.: motor-driven appliances show characteristic harmonic changes at start-up; resistive loads have very low harmonic distortion [FULL TEXT READ] (qualitative, on a hair dryer and iron only).

### Inferences
- Inverter loads break the ON/OFF step model that tier A event pairing relies on; they are more naturally handled as a "by-type" continuous regression (as Sense now does) than as discrete state machines. This is my inference, not a sourced finding.

### Gaps
- Not covered at all: literature on inverter AC / heat pump NILM at 1 Hz-15 s (e.g. ECO, REFIT, Pecan Street heat-pump studies), variable-speed motors, methods such as continuous-state HMMs, trend/subtractive tracking, deep regression; V-I trajectory at kHz for inverters.

## Not covered (budget)
- Controlled P vs P+Q vs harmonics vs V-I vs EMI comparisons on UK-DALE, REDD, ENERTALK, FIRED, ECO, BLUED (appliance-level classification and energy); V-I trajectory studies (e.g. Gao et al. PLAID work, WRG); EMI/high-frequency noise signatures (Gulati, Patel); eNILM 2026; Petralia 2023; Tanoni incremental learning.
- ADE7953 / ADE9000 / commodity monitors specifications and independent accuracy tests.
- Other Sense patents (US9739813B2, US9443195B2) and Sense help pages blocked by Cloudflare; EPRI/utility pilots; Smappee, Bidgely, Informetis, Generac PWRview vendor material (only listed as URLs in local lead files, unverified).
- Variable-speed loads literature.

## Conflicts and cautions for the report writer
- Dinar abstract/discussion claim harmonic benefit; the evaluation section read shows model comparisons only (no feature ablation).
- WaveNILM Table 1: Q alone (91.1) scores above P+Q (87.5) and all-four with output P (88.4), so "P+Q" is not best; column mapping read from PDF text.
- PNNL Product A: 1 MHz stated, vendor unnamed; do not attribute results to Sense. The patent's 10 MHz/10 kHz is an example, not specification.
- Local lead files (Vietnamese notes) were used only for pointers; none of their numbers are used as findings.
