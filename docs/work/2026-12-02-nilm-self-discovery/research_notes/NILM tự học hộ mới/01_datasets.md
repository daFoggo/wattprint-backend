# 01 — Public residential NILM datasets with whole-home aggregate + appliance ground truth (tier B / tier C) and >=1 Hz P-only controls

Retrieval date for every source: 2026-12-01/02. Source tags: **[FULL TEXT READ]** = the document body (or the whole README/page) was read; **[FULL TEXT READ – targeted]** = full text was downloaded and the dataset-relevant sections/tables were read, the rest was not; **[ABSTRACT/SNIPPET ONLY]** = only an abstract, a search-engine summary, or another paper's description was seen. Tier B = aggregate >=1 Hz with active AND reactive power (or quantities from which Q follows); tier C = kHz V/I waveform; "control" = >=1 Hz but no usable Q.

Sources used (tag, URL):
- ENERTALK — Shin et al., Scientific Data 6:193 (2019) [FULL TEXT READ, incl. Table 2] https://www.nature.com/articles/s41597-019-0212-5 ; house table https://www.nature.com/articles/s41597-019-0212-5/tables/3 ; data https://doi.org/10.6084/m9.figshare.c.4502780.v1 ; code https://github.com/ch-shin/ENERTALK-dataset
- DEDDIAG — Wenninger, Maier, Schmidt, Scientific Data 8:176 (2021) [FULL TEXT READ – targeted, Table 1 read in full] https://www.nature.com/articles/s41597-021-00963-2 ; https://www.nature.com/articles/s41597-021-00963-2/tables/2 ; figshare record https://doi.org/10.6084/m9.figshare.13615073
- UK-DALE — Kelly & Knottenbelt, Scientific Data 2:150007 (2015) [FULL TEXT READ – targeted: Methods, Known issues, Data Records, Table 1] https://www.nature.com/articles/sdata20157 ; author page (April 2017 release) [FULL TEXT READ – targeted] https://jack-kelly.com/data/ ; archive listing https://data.ukedc.rl.ac.uk/browse/edc/efficiency/residential/EnergyConsumption/Domestic/UK-DALE-2017/ ; metadata https://github.com/JackKelly/UK-DALE_metadata
- FIRED — dataset README [FULL TEXT READ] https://github.com/voelkerb/FIRED_dataset_helper ; Völker et al., "A Framework to Generate and Label Datasets for NILM", Energies 14(1):75 (2021) [FULL TEXT READ – targeted] https://www.mdpi.com/1996-1073/14/1/75 ; original Völker et al., BuildSys 2020 [ABSTRACT/SNIPPET ONLY, ACM page not fetched] https://dl.acm.org/doi/10.1145/3408308.3427623
- RAE — Makonin, Wang, Tumpach, Data 3(1):8 (2018) [FULL TEXT READ – targeted] https://www.mdpi.com/2306-5729/3/1/8
- ECO — Beckel et al., BuildSys 2014 [FULL TEXT READ – targeted, Section 5 read in full] https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf (the dataset page https://vs.inf.ethz.ch/res/show.html?what=eco-data returned HTTP 500)
- IDEAL — Pullinger et al., Scientific Data 8:146 (2021) [FULL TEXT READ – targeted] https://www.nature.com/articles/s41597-021-00921-y
- SustDataED2 — Pereira, Costa, Ribeiro, Scientific Data 9:134 (2022) [FULL TEXT READ – targeted, Tables 2-4] https://www.nature.com/articles/s41597-022-01252-2
- iAWE — official page (v1.0.0) [FULL TEXT READ – targeted, first third of page] https://iawe.github.io/ ; original Batra et al., BuildSys 2013 not retrieved
- EMBED — official page [FULL TEXT READ] http://embed-dataset.org/ ; paper Jazizadeh et al., ACM e-Energy 2018 (doi 10.1145/3208903.3208939) [ABSTRACT/SNIPPET ONLY, paywalled, no author copy found]
- Dinar, Paris, Busvelle, Sensors 25(15):4601 (2025) [FULL TEXT READ – targeted] https://www.mdpi.com/1424-8220/25/15/4601 ; repository README [FULL TEXT READ] https://github.com/fariddinar/nilm-dataset
- Pecan Street — blog "Getting Started with Pecan Street's Free Residential Electricity Datasets" (24 Jul 2025) [FULL TEXT READ – targeted] https://www.pecanstreet.org/2025/07/public-data/ ; Data Sheet April 2026 [FULL TEXT READ, PDF text is column-scrambled] https://www.pecanstreet.org/wp-content/uploads/2026/04/Pecan-Street-Data-Sheet-April-2026.pdf
- Smart* — UMass trace page [FULL TEXT READ – targeted] https://traces.cs.umass.edu/docs/traces/smartstar/ ; original Barker et al. 2012 paper not retrieved
- DRED — Uttama Nambi et al., "LocED", BuildSys 2015 [FULL TEXT READ – targeted] https://sps.ewi.tudelft.nl/Education/courses/ee4c03/assignments/energy_prediction/loced.pdf (dataset site https://www.st.ewi.tudelft.nl/~akshay/dred/ did not respond)
- GREEND — Monacchi et al., arXiv:1405.3100 (2014) [FULL TEXT READ – targeted] https://arxiv.org/abs/1405.3100
- NILMTK converter metadata (appliance lists, meter quantities), master branch [FULL TEXT READ, parsed programmatically] https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters
- GeLaP — repository README [FULL TEXT READ – targeted] https://mygit.th-deg.de/tcg/gelap ; paper Wilhelm et al. 2021 (doi 10.1007/978-981-16-2377-6_5) [ABSTRACT/SNIPPET ONLY]
- SmartNIALMeter — Zenodo record v. 2024-04-12 [FULL TEXT READ – record description] https://zenodo.org/records/10875988 ; Data in Brief article [ABSTRACT/SNIPPET ONLY]
- Plegma — Athanasoulias et al., Scientific Data (2024) [FULL TEXT READ – targeted] https://www.nature.com/articles/s41597-024-03208-0
- HEMStoEC — Ruano et al., Scientific Data (2024) [FULL TEXT READ – targeted, weak coverage] https://www.nature.com/articles/s41597-024-03184-5
- HOMESENSE — Zenodo record [FULL TEXT READ – record description] https://zenodo.org/records/21687970
- Sci. Data 2026 lab dataset s41597-026-08322-9 [ABSTRACT/SNIPPET ONLY] https://www.nature.com/articles/s41597-026-08322-9
- Vietnam system paper, ETASR 2025 [FULL TEXT READ – targeted] https://etasr.com/index.php/ETASR/article/download/14702/5956
- Surveys: Springer Electrical Engineering 2025 [full text retrieved, only keyword-scanned for dataset names — treat as ABSTRACT/SNIPPET ONLY] https://link.springer.com/article/10.1007/s00202-025-03476-y ; arXiv 2009.08192 = Himeur et al., "Building power consumption datasets: Survey, taxonomy and future directions" [PDF retrieved, not read — ABSTRACT/SNIPPET ONLY] https://arxiv.org/abs/2009.08192 ; ACM CSUR doi 10.1145/3814607 [NOT ACCESSIBLE, HTTP 403; no preprint searched] https://dl.acm.org/doi/10.1145/3814607
- REDD (Kolter & Johnson 2011) and BLUED (Anderson et al. 2012): original PDFs could not be retrieved (dead host / 404 / archive rate-limit). Everything on them below is second-hand [ABSTRACT/SNIPPET ONLY].

## KQ1 — Per-dataset fact sheet: country, homes, rates, quantities, true mains vs sum

### Takeaway
Only ENERTALK (22 Korean homes, 15 Hz P+Q on both mains and plugs) is a multi-home tier-B dataset with real plug ground truth; every other tier-B/tier-C set has 1-6 homes. Several popular "1 Hz" sets are not tier B: IDEAL, REDD and DRED give apparent power only at 1 Hz, DEDDIAG/GREEND/Pecan-free give active power only.

### Cited Findings
Tier B (aggregate >=1 Hz with P and Q) and tier C (waveform):
- **ENERTALK** — South Korea, 22 houses, "active and reactive power drawn by the entire house and individual appliances at every 1/15 of a second" (15 Hz, down-sampled in the device from 7.8125 kHz metering-IC accumulation). Aggregate is a true mains measurement (ENERTALK CT device in the fuse box); appliances via ENERTALK PLUG. Files: one Parquet per day per device with timestamp (ms), active_power (W), reactive_power (VAR). No V/I, no per-phase. Devices "calibrated to guarantee the error rate of one percent or below". Occupants were mainly Encored employees/acquaintances. — [Shin et al. 2019](https://www.nature.com/articles/s41597-019-0212-5)
- **ECO** — Switzerland, 6 households, June 2012 - January 2013 (8 months). Aggregate: off-the-shelf smart meter at 1 Hz; "each of the measurements contains - for each of the three phases in the household - information on voltage, current, and phase shift between voltage and current", i.e. per-phase P and Q derivable; true mains. Plugs: 6-10 smart plugs per household, 45 plugs in total, 1 Hz, real power only (NILMTK metadata: plug = active power; smart_meter = active power, current, voltage, phase angle). — [Beckel et al. 2014](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf); [NILMTK eco metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **UK-DALE** — UK, 5 houses. All houses: whole-house apparent power (CurrentCost CT, VA) and appliance active power (EDF IAM plugs, W) every 6 s. Houses 1, 2 and 5 only: sound-card meter sampling mains V and I at 44.1 kHz, stored down-sampled at 16 kHz (24-bit FLAC), plus a 1 s file (mains.dat) with exactly three quantities: active power (W), apparent power (VA), RMS voltage. The paper also states "Houses 1, 2 and 5 had the sound card power meter system installed to measure whole-house active and reactive power and voltage", but the 1 s CSV has no reactive column (|Q| must be derived from S and P, sign lost, or recomputed from the 16 kHz waveform). True mains measurement. Single-phase. — [Kelly & Knottenbelt 2015](https://www.nature.com/articles/sdata20157); [Table 1](https://www.nature.com/articles/sdata20157/tables/2)
- **FIRED** — Germany, 1 three-room apartment (79 m2). Aggregate: custom smart meter, three-phase V/I at 8 kHz (true mains). Appliances: 21 plug-level meters, V/I at 2 kHz. Summaries at 50 Hz and 1 Hz "with derived active, reactive and apparent power"; the loader returns measures ['p','q','s'] per plug and per mains phase (L1, L2, L3). Extra: room temperature/humidity, lighting states, event labels. Stove is not individually metered (blank meter column). — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper); [Völker et al. 2021](https://www.mdpi.com/1996-1073/14/1/75)
- **iAWE** — India (New Delhi), 1 three-storey home, 73-day deployment in 2013, "12 meters in the electricity archive" (smart meter on mains, CTs on circuits, plug meters on appliances). NILMTK metadata lists for both the mains meter (EM6400) and the plugs (jPlug): active, apparent, reactive power, frequency, voltage, current, power factor. — [iAWE page](https://iawe.github.io/); [NILMTK iawe metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters). Rate conflict: NILMTK metadata gives sample_period 60 s for the EM6400 and 1 s for jPlug, whereas ENERTALK's comparison table says "1 Hz (aggregate), 1 Hz or 6 sec. (appliance)" — [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2). Not resolved (original paper not read).
- **SustDataED2** — Portugal, 1 house (3 residents), 96 days (2016-10-06 to 2017-01-09). Aggregate V and I waveforms at 12.8 kHz (LabJack U6, one-hour files, true mains); derived active power, reactive power, V RMS, I RMS "made available at 50 Hz and 1 Hz". 18 appliances via Plugwise at 0.5 Hz, plus ON/OFF transition timestamps. — [Pereira et al. 2022](https://www.nature.com/articles/s41597-022-01252-2)
- **EMBED** — USA (Los Angeles), 3 apartment units. V and I at 12 kHz; "Power resolution 60 Hz"; power metrics Real (P), Reactive (Q); harmonic content up to the 9th; plug-load ground truth at 1-2 Hz; labelled appliance event timestamps. — [EMBED page](http://embed-dataset.org/)
- **RAE** — Canada, 2 houses, 1 Hz. Up to 24 breaker-level sub-meters (DENT PowerScout 24), each with 11 quantities (voltage, current, frequency, power factor, real/reactive/apparent power and energy). The power/energy files hold real power for mains and sub-meters. Mains is not always an independent meter: "If value calc is given, then mains is calculated by a summation of all sub-meters. Else, listed are sub-meters that monitored the mains" (e.g. sub1 on L1 + sub2 on L2). A utility smart-meter stream via in-home display is included at ~8-15 s. — [Makonin et al. 2018](https://www.mdpi.com/2306-5729/3/1/8)
- **Dinar et al. (Sensors 2025)** — France (Université de Toulon). It is a measurement-system paper with a small demonstration dataset, not a household campaign: "4 nodes with 3 phases each (12 total channels)" built on the ATM90E36A metering IC + ESP32; CSV columns time, irms, vrms, power_factor, p_apparente, p_active, h1-h32 (current harmonics from the IC's DFT engine, IC sampling 8 kHz, 0.5 s window = 4000 samples). One channel is labelled "Aggregate"; the others are single appliances (hair dryer, electric water heater, hair straightener, fridge, iron, screen, laptop charger, lamp). No raw waveform is stored and no explicit reactive-power column (Q follows from P, S, PF). — [repo README](https://github.com/fariddinar/nilm-dataset); [Dinar et al. 2025](https://www.mdpi.com/1424-8220/25/15/4601)
- **REDD** (second-hand) — USA, 6 houses, 3-19 days, 10-24 channels per house; "15 kHz (aggregate only), 1 Hz (aggregate), 1/3 Hz (appliance)". NILMTK metadata: whole-house meter 1 s apparent power, circuit meters 3 s active power. So the low-frequency release is S-only on mains. — [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2); [NILMTK redd metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **BLUED** (second-hand) — USA, 1 single-family home, V/I at 12 kHz, "seven consecutive days" (SustDataED2 paper) or "8 days" (ENERTALK table); ground truth is event labels ("43 (on-off tag)"), not per-appliance power. — [Pereira et al. 2022](https://www.nature.com/articles/s41597-022-01252-2); [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2)
- **HEMStoEC** — Portugal (south), 4 houses, January 2020 - February 2023; raw data at 1 s and 1 min, synchronised 5-min set; device-level operation data exist "in one of the four houses". A search summary of a 2026 paper's table lists 1 S/s and V, I, P, Q, S, and smart plugs sampled at one second (max 4 plugs in house TH1) — these last details were not verified in the passages read. — [Ruano et al. 2024](https://www.nature.com/articles/s41597-024-03184-5)

Controls (>=1 Hz, no usable Q) and near-misses:
- **DEDDIAG** — Germany, 15 homes, 50 appliances, 1 Hz active power, stored as value changes (at least one reading per hour). Whole-house mains only in house 8: three phase channels plus a total (ABB B23 112-100 MID-certified meter, Modbus). Appliance meters read 2-4 % lower than the mains meter in a lab test. — [Wenninger et al. 2021](https://www.nature.com/articles/s41597-021-00963-2)
- **IDEAL** — UK (Edinburgh region), 255 homes; 39 "enhanced" homes carry appliance ground truth. All homes: whole-home **apparent** power at 1 Hz computed from RMS current of two CT clamps "assuming the supply was at the standard UK voltage of 230 V" (no voltage measurement, hence no P or Q at 1 Hz). Enhanced homes add: Open Energy Monitor real power "at 5 second intervals" for mains and up to four sub-circuits (e.g. electric shower, oven), and up to 8 Z-Wave plug monitors reporting power changes (min 1 W, at least 1 s apart). — [Pullinger et al. 2021](https://www.nature.com/articles/s41597-021-00921-y)
- **DRED** — Netherlands, 1 household. Mains: Landis+Gyr E350 smart meter read through Plugwise Smile; appliances: Plugwise Circle plugs; "energy consumption at 1 Hz sampling frequency". NILMTK metadata labels both mains and plugs as apparent power at 1 s, dataset timeframe 2015-07-05 to 2015-12-05; the paper text says "We currently release over 2 months of data". A web-search summary reported one source claiming 1-min appliance sampling. — [LocED paper](https://sps.ewi.tudelft.nl/Education/courses/ee4c03/assignments/energy_prediction/loced.pdf); [NILMTK dred metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **GREEND** — Austria/Italy, 9 households in the paper's own table (8 buildings in NILMTK), 9 plug sensors per house, active power P at 1 Hz, "1 year (3-6 months completed)". No dedicated whole-home meter is listed; NILMTK flags site meters only in buildings 6 and 8. ENERTALK's table calls it "1 Hz (aggregate and appliance)" — conflict; treat the aggregate as absent for most houses. — [Monacchi et al. 2014](https://arxiv.org/abs/1405.3100); [NILMTK greend metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **Pecan Street Dataport** — USA. Free university tier: "Real Power for up to 75 homes across multiple geographic regions (Austin, New York, California)", "1-minute and 1-second resolution", circuits incl. EV chargers, water heaters, dishwashers, freezers, lighting, solar inverters, HVAC. Paid circuit-level product lists Real Power, Apparent Power, Phase Angle, Current RMS, Current THD; since 2025 "2kHz sampled waveform captures, up to 1.5s in duration" for part of the homes. Up to 24 circuits per home including total use (eGauge; whole-home is measured, not summed). — [Pecan Street blog 2025](https://www.pecanstreet.org/2025/07/public-data/); [Data Sheet April 2026](https://www.pecanstreet.org/wp-content/uploads/2026/04/Pecan-Street-Data-Sheet-April-2026.pdf)
- **GeLaP** — Germany, 20 private households, September 2019 - July 2020; total consumption from "conventionally available smart meters with a resolution of about 1Hz" plus 10 individually metered devices per household (chosen because their load indicates direct human interaction). — [GeLaP README](https://mygit.th-deg.de/tcg/gelap). A search summary gives Sep 2019 - Apr 2020, per-line-conductor mains and device meters "up to 7 Hz" [SNIPPET, unverified].
- **Smart*** — USA; 2017 release has Homes A-D... with "aggregated and individual circuits" files (24-28 MB per home) and a 114-apartment aggregate-only set. The page does not state the sampling rate in the part read; NILMTK metadata for the smart converter gives sample_period 1800 s, ENERTALK's table says "3 months, 3 houses, 1 Hz (aggregate and appliance)" for the 2012 release — conflict, unresolved. — [UMass page](https://traces.cs.umass.edu/docs/traces/smartstar/)
- **AMPds2** — Canada, 1 house, 2 years, 21 channels, 1-min (V, I, f, PF, P, Q, S per NILMTK metadata). Has Q but is 60x too slow for tier B. — [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2); [NILMTK ampds metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **SmartNIALMeter** (2024) — Switzerland, "20 buildings with a total of 100 electrical appliances for a period of up to two years at a sampling interval of five seconds"; total from smart meters, every appliance with a dedicated sensor, per-phase columns (L1-L3), includes heat pumps and an EV charging station. The Data-in-Brief abstract (snippet) says active, reactive and apparent power were computed for all sensors. 5 s, so not tier B. — [Zenodo record](https://zenodo.org/records/10875988)
- **Plegma** (2024) — Greece, 13 households, about one year from July 2022, aggregate + 62 appliance plugs at **10 s**. (A search summary claimed 1 Hz P/Q/V/I; the paper text read says 10-second intervals.) — [Athanasoulias et al. 2024](https://www.nature.com/articles/s41597-024-03208-0)
- **REFIT** — UK, 20 houses, active power only, ~8 s (NILMTK sample_period 7 s). Tier-A-like control. — [NILMTK refit metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- **HOMESENSE** (2026) — Netherlands, 11 social-rental dwellings, 366 days, appliance-level electricity + grid import/export, published on a common 10-minute grid. Too coarse. — [Zenodo record](https://zenodo.org/records/21687970)
- **Sci. Data 2026 lab set (s41597-026-08322-9)** — 12 appliances, V/I at 20 kS/s, harmonics to the 50th, power at 200 ms, radar occupancy; a laboratory recording, not a home. — [abstract](https://www.nature.com/articles/s41597-026-08322-9)
- **Vietnam (ETASR 2025)** — describes a hybrid acquisition system (6.99 kHz waveform node + ~1 Hz PZEM-004T/ESP32 plug nodes, NTP sync) aimed at "the first" Vietnamese NILM dataset; the passages read contain no released multi-home data. — [ETASR paper](https://etasr.com/index.php/ETASR/article/download/14702/5956)
- **DSUALM10H** (Spain, 2023) — 10 appliances + aggregate with harmonics; sources disagree on harmonic order (150 vs 50) and meter count [SNIPPET ONLY]. — [repo](https://github.com/crn565/DSUAL)

### Inferences
- "Aggregate at 1 Hz" in survey tables hides three different things: P+Q (ECO, ENERTALK, FIRED, SustDataED2, EMBED, iAWE), P+S+V (UK-DALE 1 s), S only (REDD, IDEAL, DRED per NILMTK), P only (DEDDIAG, Pecan free tier, GeLaP presumably). A tier-B study must check the column list, not the table.
- In ECO and FIRED the aggregate is three-phase; a per-phase model sees fewer simultaneous appliances than a single-phase Korean/UK home, which matters when comparing discovery rates across datasets.
- Asia is covered by ENERTALK (Korea, 22 homes) and iAWE (India, 1 home) only; no public Japanese, Chinese or Vietnamese whole-home tier-B/C dataset was found.

### Gaps
- REDD, BLUED, iAWE, Smart*, EMBED and GeLaP original papers were not read; facts are from official pages, NILMTK metadata or other papers' tables. Which REDD houses have the 15 kHz files was not verified.
- HEMStoEC measured quantities and plug coverage, GeLaP measured quantities, and Smart* sampling rate remain unverified.
- The three surveys named in the brief were not actually read (ACM blocked; the other two only retrieved). A dataset listed only there could have been missed.

## KQ2 — Joint aggregate + appliance coverage per home; homes with >= 6 continuous weeks; gaps, sync, unmetered energy

### Takeaway
By calendar span, 20 of 22 ENERTALK houses reach 6 weeks and 17 reach 8 weeks, but these are spans, not verified gap-free joint coverage. Outside ENERTALK, tier-B homes with >= 6 weeks number roughly 5 (ECO, minus household 3 plug problems) + 3 (UK-DALE 1, 2, 5) + 1 each for FIRED, iAWE, SustDataED2, plus 2 RAE houses; EMBED and REDD have none.

### Cited Findings
- ENERTALK per-house span in days (start-end from Table 2): 00: 91; 01: 122; 02: 30; 03: 122; 04: 90; 05: 58; 06: 44; 07: 61; 08: 61; 09: 122; 10: 122; 11: 29; 12: 122; 13: 90; 14: 111; 15: 46; 16: 75; 17: 89; 18: 48; 19: 60; 20: 60; 21: 61. All between 2016-09-01 and 2017-04-30; no summer, no cooling. — [ENERTALK Table 2](https://www.nature.com/articles/s41597-019-0212-5/tables/3)
- ENERTALK data quality: "acquired with nearly perfect observation ratios for most days" but with days of no collection (Fig. 11) and per-device failures, e.g. in house 00 "the refrigerator data collection for the first one month completely failed" (Fig. 13). Aggregate and plug timestamps are not aligned at millisecond level; authors bin into 15 slots per second. Authors interpolate gaps < 30 s and drop longer ones. Unknown load = aggregate minus sum of plugs exists in every house ("even though we tried to measure as many appliances as possible"); heating (gas), cooling and lighting are not sub-metered; no percentage is given. — [Shin et al. 2019](https://www.nature.com/articles/s41597-019-0212-5)
- ECO: 8 months for all six; "In household 3 ... the coverage of measurements is low for most of the appliances" (radio blocked by a concrete ceiling) and the authors drop it. Plug coverage of energy: "In household 2, roughly 80% of the electricity consumption is covered by the smart plugs. Households 3 and 5 exhibit a particularly high proportion of non-attributed consumption with more than 80%" (night water boiler in 3, unmetered 500 W pool pump in 5). Plug read-out frequency "varies". Days per plug are in the dataset documentation, not the paper. — [Beckel et al. 2014](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf)
- UK-DALE (January 2015 release), houses 1-5: total duration 786 / 234 / 39 / 205 / 137 days; mains-meter uptime 655 / 140 / 36 / 155 / 131 days; uptime proportion 0.83 / 0.60 / 0.93 / 0.75 / 0.96; proportion of energy sub-metered 0.80 / 0.68 / 0.19 / 0.28 / 0.79; correlation of sum of sub-meters with mains 0.96 / 0.86 / 0.47 / 0.55 / 0.90; mean dropout rate 0.02. House 1 only reached its full meter set on 2013-04-12; House 5 had some meters removed on 2014-09-06. The April 2017 release extends House 1 to 4.3 years (2012-11-09 to 2017-04-26). House 1's 52 plug monitors themselves draw ~50 W that no sub-meter sees. — [UK-DALE Table 1](https://www.nature.com/articles/sdata20157/tables/2); [jack-kelly.com](https://jack-kelly.com/data/)
- FIRED: 101 days (version 2), "99.96% data availability (missing data filled with zeros)"; 1 Hz example shows 8,726,400 samples = 101.0 days starting 2020-06-13 (timestamp 1592085600). Known issues: mains current L3 "corrupt every now and then after 08/30/2020 14:00"; the fridge failed on 17-18 June, a temporary fridge ran from 21 June, the replacement arrived 19 July. Mean mains use 6.06 kWh/day. — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper); [Völker et al. 2021](https://www.mdpi.com/1996-1073/14/1/75)
- RAE: House 1 = 72 days in two blocks (9 days + 63 days), House 2 = 59 days. House 1: utility meter 1982 kWh vs 1971 kWh summed over 24 sub-meters; House 2: 478 kWh vs 497 kWh over 21 sub-meters — i.e. the panel is fully sub-metered, with "Plugs & Lights" as a large lumped category (531 kWh in House 1). — [Makonin et al. 2018](https://www.mdpi.com/2306-5729/3/1/8)
- SustDataED2: 96 days; several plugs stop early (hand mixer to 2016-12-13, microwave to 2016-12-09, two laptops to late November, one TV 2016-10-23 to 2016-11-26). One-hour waveform files are used because of clock drift between DAQ and PC. — [SustDataED2 Table 2](https://www.nature.com/articles/s41597-022-01252-2/tables/2)
- EMBED: 14, 21 and 27 days — no apartment reaches 6 weeks. — [EMBED page](http://embed-dataset.org/)
- iAWE: 73 days, one home; the page mentions "intermittent power and water supply, changes in voltage and gaps in network connectivity" and that the two mains must be aligned by the user. — [iAWE page](https://iawe.github.io/)
- DEDDIAG house 8 (the only one with mains): mains total 2017-09-12 to 2018-07-28 (318 days, 13.97 % missing in gaps > 1 h 5 s, 13.58 % in gaps > 1 day); phases 1/2/3: 325 days with 0.28 / 1.83 / 9.71 % missing; appliances washing machine (416 d), dishwasher, coffee machine, office desk (404 d), refrigerator (369 d), each ~1 % missing. — [DEDDIAG Table 1](https://www.nature.com/articles/s41597-021-00963-2/tables/2)
- IDEAL enhanced homes: full enhanced system installed "for between 23 and 175 days (mean 80 days, median 74 days)". — [Pullinger et al. 2021](https://www.nature.com/articles/s41597-021-00921-y)
- Dinar et al.: the repository holds 16 session folders named by date and length (05-12 8h ... 06-24 8h), each 5-8 hours — no multi-day continuous record. — [repo listing](https://github.com/fariddinar/nilm-dataset)
- REDD: 3-19 days per house (second-hand). — [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2)

### Inferences
- ENERTALK span thresholds (my count from Table 2): >= 42 days: 20 houses (all but 02 and 11); >= 56 days: 17 houses; >= 84 days: 10 houses (00, 01, 03, 04, 09, 10, 12, 13, 14, 17). A "21 learning days + >= 21 scoring days" design therefore has at most 20 homes, "21 + 35" has 17, before removing gap days.
- UK-DALE houses 1, 2, 5 all exceed 6 weeks of mains uptime (655, 140, 131 days), but house 2's uptime is only 60 %, so "continuous" must be checked on the data.
- Median 74 days in IDEAL implies that well over half of the 39 enhanced homes exceed 6 weeks, but the exact count is not stated.
- Number of tier-B homes with >= 6 weeks, excluding ENERTALK: at most 6 (ECO) + 3 (UK-DALE) + 1 (FIRED) + 1 (iAWE) + 1 (SustDataED2) + 2 (RAE) = 14, in six countries, with four different mains formats.

### Gaps
- No source gives gap-free joint aggregate+plug day counts per home for ENERTALK, ECO, IDEAL or GeLaP; they must be computed from the data (ENERTALK Fig. 11 is only a heat map).
- Share of energy not covered by plugs is documented only for UK-DALE (table), ECO (three households, approximate) and RAE (full panel). Not documented for ENERTALK, FIRED (only "base power" mentioned), iAWE, SustDataED2, EMBED.
- Per-home duration of the Pecan Street free 1-second sample was not found in the pages read.

## KQ3 — Sub-metered appliance classes per home; classes present in >= 3 tier-B datasets

### Takeaway
Across tier-B datasets only fridge, TV, washing machine, kettle, microwave, coffee machine and oven/stove appear in three or more datasets; rice cooker, dishwasher, air conditioner, heat pump and water heater do not reach three. The home counts are dominated by ENERTALK.

### Cited Findings
- ENERTALK (O = metered), per house — fridge: 00, 02, 04, 05, 06, 09, 10, 12, 14-20 (15 houses); kimchi fridge: 00, 01, 03, 05, 06, 07, 08, 10, 12, 13, 17, 18, 20, 21 (14); rice cooker: 00, 01, 02, 04, 05, 08, 09, 11, 12, 13, 17, 20, 21 (13); washing machine: 00-06, 08, 12, 17, 18, 21 (12); TV: 00, 01, 02, 04-09, 11, 12, 13, 15, 17, 18, 19, 21 (17); microwave: 00, 09 (2); water purifier: 00, 06 (2). 1-7 plugs per house. — [ENERTALK Table 2](https://www.nature.com/articles/s41597-019-0212-5/tables/3)
- ECO (paper list): H1 fridge, dryer, coffee machine, kettle, washing machine, PC, freezer; H2 tablet, dishwasher, stove, fridge, TV, stereo, freezer, kettle, lamp, laptops; H3 tablet, freezer, coffee machine, PC, fridge, kettle, entertainment; H4 fridge, kitchen appliances, lamp, stereo & laptop, freezer, tablet, entertainment, microwave; H5 tablet, coffee machine, kettle, microwave, fridge, entertainment, PC/router/printer, fountain; H6 lamp, laptop & printer, routers, coffee machine, entertainment, fridge, kettle. — [Beckel et al. 2014](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf). Conflict: NILMTK metadata labels H1's "dryer" as "hair dryer" and lists 12 appliances (incl. an air handling unit) for H2. — [NILMTK eco metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- UK-DALE (metadata): H1 (54 channels) boiler, solar thermal pump, washer dryer x2, dishwasher, TV, 16 light circuits, kettle, toaster, fridge freezer, microwave, breadmaker, oven, immersion heater, vacuum, hair dryer, iron, coffee maker, computers, routers, etc.; H2 laptop x2, monitor, kettle, rice cooker, running machine, washing machine, dishwasher, fridge, microwave, toaster, games console, cooker, router/modem; H3 kettle, electric space heater, laptop, projector; H4 TV, DVD, set-top box, light, kettle, radio, boiler, freezer, washing machine, microwave, breadmaker; H5 TV, kettle, fridge freezer, electric oven, electric stove, dishwasher, microwave, washer dryer, vacuum, coffee maker, toaster, computers, etc. — [UK-DALE metadata](https://github.com/JackKelly/UK-DALE_metadata)
- FIRED (21 plugs): fridge, kettle, espresso machine, coffee grinder, oven, fume extractor, television, hi-fi + subwoofer, office PC + speakers, media PC + display, printer, hairdryer, baby heat lamp, smart speaker, kitchen spot light, chargers, routers, and one shared socket (meter 11) for a rotating set of small appliances (toaster, iron, vacuum, mixers, laptops). No washing machine or dishwasher in the list. — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper)
- iAWE (NILMTK): fridge, air conditioner x2, washing machine, computer, clothes iron, television, wet appliance, unknown. — [NILMTK iawe metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- SustDataED2 (first 13 of 18): coffee machine, fridge-freezer, freezer, hand mixer, hair dryer + straightener, kettle, three laptops, microwave, stove + oven, two TVs. — [SustDataED2 Table 2](https://www.nature.com/articles/s41597-022-01252-2/tables/2)
- RAE: 24 breaker circuits in House 1 incl. HVAC & heat pump, rental suite sub-panel, clothes dryer, furnace, oven, fridge, "Plugs & Lights". — [Makonin et al. 2018](https://www.mdpi.com/2306-5729/3/1/8)
- Controls, for context — IDEAL enhanced homes in NILMTK (39 buildings): fridge 32, microwave 27, kettle 26, washing machine 23, toaster 21, dishwasher 20, tumble dryer 11, television 0. REFIT (20 buildings): washing machine/washer dryer 19, television 19, fridge or fridge freezer 18, microwave 16, dishwasher 15, kettle 14, toaster 10, tumble dryer 8. DEDDIAG house 8: fridge, dishwasher, washing machine, coffee machine, office desk. DRED: TV, fan, fridge, laptop, electric heating element, oven, washing machine, microwave, toaster, cooker, sockets. REDD (6 houses, circuit level): fridge, dishwasher, microwave, washer dryer, stove/oven, furnace, air conditioner (2 houses), lights, sockets. — [NILMTK metadata](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters) (counts are my regex counts over the building YAML files)

### Inferences
My tally over the tier-B sets with verified appliance lists (ENERTALK 22 homes, ECO 6, UK-DALE houses 1/2/5, FIRED 1, iAWE 1, SustDataED2 1, RAE house 1; EMBED and HEMStoEC lists not verified, Dinar is a bench set):

| Class | Tier-B datasets | Homes (sum) | Breakdown |
|---|---|---|---|
| Fridge / fridge-freezer | 7 | ~28 | ENERTALK 15, ECO 6, UK-DALE 3, FIRED 1, iAWE 1, SustDataED2 1, RAE 1 |
| Television | 6 | 23 | ENERTALK 17, ECO 1 (H2; "entertainment" elsewhere not counted), UK-DALE 2, FIRED 1, iAWE 1, SustDataED2 1 |
| Washing machine / washer-dryer | 4 | 17 | ENERTALK 12, ECO 1, UK-DALE 3, iAWE 1 |
| Kettle | 4 | 10 | ECO 5, UK-DALE 3, FIRED 1, SustDataED2 1 |
| Microwave | 4 | 8 | ENERTALK 2, ECO 2, UK-DALE 3, SustDataED2 1 |
| Coffee machine | 4 | 8 | ECO 4, UK-DALE 2, FIRED 1, SustDataED2 1 |
| Oven / stove / cooker | 5 | 7 | ECO 1, UK-DALE 3, FIRED 1, SustDataED2 1, RAE 1 |
| Rice cooker | 2 | 14 | ENERTALK 13, UK-DALE house 2 |
| Kimchi fridge | 1 | 14 | ENERTALK |
| Separate freezer | 2 | 5 | ECO 4, SustDataED2 1 |
| Dishwasher | 2 | 4 | ECO 1, UK-DALE 3 |
| Air conditioner | 1 | 1 | iAWE (2 units) |
| Heat pump | 1 | 1 | RAE house 1 |
| Electric water heater | 0-1 verified | - | UK-DALE house 1 immersion heater only; EMBED "hot water heater circuit" is snippet-only; Dinar bench channel |

- Dishwasher, tumble dryer, electric shower/water heater, AC and heat pump can only be studied on controls (IDEAL, REFIT, Pecan, SmartNIALMeter, DEDDIAG, REDD), i.e. without reactive power at >= 1 Hz.
- A cross-dataset "major appliance" list that is honest for tier B is: fridge, TV, washing machine, kettle, microwave (+ rice cooker and kimchi fridge as Korean-only classes).

### Gaps
- EMBED, HEMStoEC, GeLaP, Smart* 2017 and Pecan per-home appliance tables were not obtained; SustDataED2 appliances 14-18 were cut off in my extraction.
- ECO "entertainment" plugs probably include a TV but are not labelled as such.

## KQ4 — Specifics: UK-DALE 16 kHz, FIRED 52 vs 101 days and summaries, ENERTALK per-house table

### Takeaway
UK-DALE's 16 kHz V/I stream exists only for houses 1, 2 and 5 and is multi-terabyte (4 TB in the paper, 7.6 TB per the 2017 author page, 9.9 TB shown by the archive browser). FIRED was 52 days in the first release and is 101 days in version 2, with P, Q, S at both 1 Hz and 50 Hz. ENERTALK's per-house table is reproduced under KQ2/KQ3.

### Cited Findings
- UK-DALE houses with 16 kHz: "Sample rate of mains meters": House 1, 2, 5 = "16 kHz & 1 Hz & 6 s"; House 3, 4 = "6 s". — [UK-DALE Table 1](https://www.nature.com/articles/sdata20157/tables/2)
- UK-DALE recording windows (Jan 2015 release): House 1 2012-11-09 to 2015-01-05; House 2 2013-02-17 to 2013-10-10; House 5 2014-06-29 to 2014-11-13. April 2017 release: House 1 to 2017-04-26; FLAC files re-organised as house_1/2015/wk04; a bug-fix note says House-1 16 kHz files "recorded from house_1 during 2015, weeks 34-41" had been misfiled under house_5, and five house_5 files are listed as known-bad. — [UK-DALE Table 1](https://www.nature.com/articles/sdata20157/tables/2); [jack-kelly.com](https://jack-kelly.com/data/)
- UK-DALE size: paper — "The complete set of 16 kHz files requires 4 TBytes of storage ... a set of 200 MByte files. Each file records 1 h of data", ~4.8 GB/day after FLAC. Author page — "The complete April 2017 version of the 16kHz dataset occupies 7.6 TBytes"; Jan 2015 changelog says "6 TBytes" compressed in total; the page also corrects the paper (uncompressed is 8.3 GB/day, not 28.8). The CEDA/UKERC browser for UK-DALE-2017 shows two sub-directories, 9.9 TB and 3.9 GB. Low-rate bundle ukdale.zip is 3.5 GB; an HDF5 (1 s + 6 s) for NILMTK is also hosted. DOIs: 10.5286/UKERC.EDC.000003 (16 kHz, 2017) and 10.5286/UKERC.EDC.000004 (disaggregated, 2017). — [Kelly & Knottenbelt 2015](https://www.nature.com/articles/sdata20157); [jack-kelly.com](https://jack-kelly.com/data/); [CEDA listing](https://data.ukedc.rl.ac.uk/browse/edc/efficiency/residential/EnergyConsumption/Domestic/UK-DALE-2017/)
- UK-DALE 16 kHz format and defects: stereo FLAC, one channel voltage, one current, file name = UNIX start time; conversion needs per-house calibration.cfg; "There remain some missing samples in the 16 kHz data due to buffer overflow errors during recording". — [jack-kelly.com](https://jack-kelly.com/data/); [Kelly & Knottenbelt 2015](https://www.nature.com/articles/sdata20157)
- UK-DALE 1 s stream: mains.dat in house_1, house_2, house_5 with timestamp, active power, apparent power, RMS voltage. — [Kelly & Knottenbelt 2015](https://www.nature.com/articles/sdata20157)
- FIRED duration: README "101 days of recording"; Energies paper "Version 2 of the FIRED dataset extends its time period to 101 days". The 52-day figure is the original BuildSys 2020 release (search summary only). — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper); [Völker et al. 2021](https://www.mdpi.com/1996-1073/14/1/75); [BuildSys 2020 entry](https://dl.acm.org/doi/10.1145/3408308.3427623)
- FIRED summaries: "50Hz and 1Hz data summary with derived active, reactive and apparent power readings available"; loader output measures ['p','q','s'] for every plug meter and separately for smartmeter001 L1, L2, L3. Sizes: full set 3.2 TB, summaries (50 Hz + 1 Hz) 80 GB, 1 Hz only 1.7 GB. High-rate files are WavPack streams in Matroska containers and can be loaded on the fly over HTTP. — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper)
- ENERTALK per-house duration and appliance table: see KQ2 (durations) and KQ3 (appliance matrix). — [ENERTALK Table 2](https://www.nature.com/articles/s41597-019-0212-5/tables/3)

### Inferences
- If the sound-card meter ran for the whole mains uptime, the 16 kHz span is about 655+ days (house 1, to Jan 2015; longer in the 2017 release), 140 days (house 2) and 131 days (house 5); at ~4.8 GB/day that is consistent with the multi-TB totals. The exact first/last 16 kHz file per house was not verified.
- The 7.6 TB vs 9.9 TB difference is unexplained (unit convention, or extra files); budget ~10 TB to mirror everything, or fetch single weeks.
- For a resolution ladder, FIRED's 1.7 GB 1 Hz summary and UK-DALE's 3.5 GB zip are enough for the 1 Hz -> 15 s rungs; the waveform rungs cost 80 GB-3.2 TB (FIRED) and TBs (UK-DALE).

### Gaps
- Exact per-house 16 kHz start/end dates in UK-DALE and whether house 1's waveform covers the full 4.3 years.
- FIRED original paper not read; whether the 50 Hz/1 Hz summaries also include voltage/current RMS was not checked.

## KQ5 — License, access, size, NILMTK support

### Takeaway
All the tier-B/C sets except Pecan Street are free downloads; ENERTALK (CC0, ~37 GB), UK-DALE (CC BY 4.0), DEDDIAG, iAWE, Smart* and SmartNIALMeter (CC BY 4.0) have explicit open licences, GeLaP is non-commercial share-alike, Pecan Street 1-second data with apparent power/phase angle is a paid licence.

### Cited Findings
| Dataset | Licence | Access | Size | NILMTK |
|---|---|---|---|---|
| ENERTALK | CC0 (figshare item checked: house 18) | open figshare collection, one item per house | 22 figshare items, 36.6 GB in total (22 items returned a size); e.g. house 18 = 1.24 GB | converter + metadata generator in the authors' repo, not in nilmtk master |
| ECO | not verified (page down) | ETH Zurich dataset page | not verified | converter in nilmtk master |
| UK-DALE | CC BY 4.0 | open, UKERC EDC / CEDA | 3.5 GB zip (6 s + 1 s); 16 kHz 4-9.9 TB (see KQ4) | converter in nilmtk master; ready HDF5 |
| FIRED | not stated in README | wget from Uni Freiburg server with a public user/password printed in the README | 3.2 TB / 80 GB / 1.7 GB | none; own Python helper |
| iAWE | CC BY 4.0 (v1.0.0) | open, Zenodo | electricity CSV 439 MB; legacy NILMTK HDF5 428 MB | converter in nilmtk master |
| SustDataED2 | not verified | open, OSF doi 10.17605/OSF.IO/JCN2Q | not verified | none in nilmtk master (authors' dsCleaner tool cited) |
| EMBED | not stated on page | open direct links | power files ~70 GB (21 parts of 2.3-3.5 GB) + plug files 92 MB | none |
| RAE | CC-BY | open, Harvard Dataverse doi 10.7910/DVN/ZJW4LC | 11.3 million readings | none in nilmtk master |
| Dinar et al. | not checked | open GitHub | 16 session folders | none |
| DEDDIAG | CC BY 4.0 | open figshare | 15.3 GB (paper: 14 GB compressed, ~140 GB in PostgreSQL) | converter in nilmtk master; DEDDIAG-loader |
| IDEAL | not verified | Edinburgh DataShare doi 10.7488/ds/2836 | not verified | converter in nilmtk master (39 buildings) |
| DRED | not verified | TU Delft page (unreachable 2026-12-01) | not verified | converter in nilmtk master |
| GREEND | not verified | not verified | not verified | converter in nilmtk master |
| GeLaP | CC BY-NC-SA 4.0 | open GitLab (TH Deggendorf) | not verified | none |
| SmartNIALMeter | CC BY 4.0 | open Zenodo | raw 10.15 GB + preprocessed 16.98 GB (7z) | HDF5, NILM-metadata naming; no nilmtk-master converter |
| Smart* | CC BY 4.0 | open UMass trace repository | 24-28 MB per home | converter in nilmtk master |
| Pecan Street | proprietary terms | free tier on application for staff/students of four-year academic institutions, non-commercial; otherwise paid | n/a | dataport converter in nilmtk master (1-min eGauge active power) |
- Sources for the table: [figshare ENERTALK](https://doi.org/10.6084/m9.figshare.c.4502780.v1); [jack-kelly.com](https://jack-kelly.com/data/); [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper); [iAWE page](https://iawe.github.io/); [SustDataED2 paper](https://www.nature.com/articles/s41597-022-01252-2); [EMBED page](http://embed-dataset.org/); [RAE paper](https://www.mdpi.com/2306-5729/3/1/8); [DEDDIAG figshare](https://doi.org/10.6084/m9.figshare.13615073) and [paper](https://www.nature.com/articles/s41597-021-00963-2); [IDEAL paper](https://www.nature.com/articles/s41597-021-00921-y); [GeLaP README](https://mygit.th-deg.de/tcg/gelap); [SmartNIALMeter Zenodo](https://zenodo.org/records/10875988); [Smart* page](https://traces.cs.umass.edu/docs/traces/smartstar/); [Pecan blog](https://www.pecanstreet.org/2025/07/public-data/); [nilmtk converters](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- nilmtk master contains converters for exactly: ampds, caxe, combed, dataport, deddiag, dred, eco, greend, hes, hipe, iawe, ideal, redd, refit, smart, ukdale. — [nilmtk converters](https://github.com/nilmtk/nilmtk/tree/master/nilmtk/dataset_converters)
- Pecan Street price sheet (April 2026): circuit-level data sold per home/month/measurement at 1-second, 1-minute and 15-minute intervals (figures $1,200, $250 and $200 appear; the PDF text is scrambled so the price-to-interval mapping is uncertain), annual licence fees of $125,000-$150,000 and perpetual $375,000-$400,000, "$5,000 minimum order". — [Data Sheet April 2026](https://www.pecanstreet.org/wp-content/uploads/2026/04/Pecan-Street-Data-Sheet-April-2026.pdf)

### Inferences
- NILMTK converters usually keep only the first-listed power type; the ENERTALK and ECO converters should be checked to confirm reactive power survives conversion before relying on them for a P+Q study.
- GeLaP's NC-SA licence and Pecan's terms are the only ones that could constrain a journal data-availability statement.

### Gaps
- Licences of ECO, FIRED, SustDataED2, EMBED, IDEAL, DRED, GREEND and the Dinar repository were not verified.
- Total sizes of ECO, IDEAL, SustDataED2, GeLaP not verified.

## KQ6 — Is there a tier-C dataset with many homes (>= 5)?

### Takeaway
No. I found no public dataset that records whole-home V/I waveforms together with appliance-level ground truth in five or more homes; the maximum is three (UK-DALE houses 1, 2, 5; EMBED apartments 1-3).

### Cited Findings
- UK-DALE: waveform in 3 of 5 houses. — [UK-DALE Table 1](https://www.nature.com/articles/sdata20157/tables/2)
- EMBED: 3 apartments, 12 kHz, 14-27 days. — [EMBED page](http://embed-dataset.org/)
- FIRED: 1 apartment, 8 kHz mains / 2 kHz plugs, 101 days. — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper)
- SustDataED2: 1 house, 12.8 kHz, 96 days. — [Pereira et al. 2022](https://www.nature.com/articles/s41597-022-01252-2)
- BLUED: 1 home, 12 kHz, about a week, event labels only (second-hand). — [Pereira et al. 2022](https://www.nature.com/articles/s41597-022-01252-2)
- REDD: 6 houses, but 15 kHz is "aggregate only" and for a subset of short recordings (3-19 days) (second-hand). — [ENERTALK Table 1](https://www.nature.com/articles/s41597-019-0212-5/tables/2)
- Plegma's authors make the same point: high-frequency sets such as REDD, BLUED and SustDataED2 "are recorded only for a few weeks and include a very limited amount of houses". — [Athanasoulias et al. 2024](https://www.nature.com/articles/s41597-024-03208-0)
- Pecan Street began in 2025 capturing 2 kHz waveform "snapshots" up to 1.5 s long for part of its homes — commercial, not continuous. — [Data Sheet April 2026](https://www.pecanstreet.org/wp-content/uploads/2026/04/Pecan-Street-Data-Sheet-April-2026.pdf)
- 2024-2026 high-frequency releases found are appliance-level or laboratory sets (lab set s41597-026-08322-9 at 20 kS/s; Dinar et al. bench sessions with harmonics). — [Sci. Data 2026 abstract](https://www.nature.com/articles/s41597-026-08322-9); [Dinar repo](https://github.com/fariddinar/nilm-dataset)

### Inferences
- The closest thing to "many homes above 1 Hz" is ENERTALK at 15 Hz P+Q (22 homes): sub-cycle waveform features are gone, but transients over a few hundred ms survive. Any tier-C claim in a paper will rest on at most 3 + 3 + 1 + 1 homes from four different acquisition chains.

### Gaps
- Not searched exhaustively: Chinese-language repositories, AI-Hub Korea, IEEE DataPort listings. The three surveys named in the brief were not read, so this "no" is based on primary dataset sources and web search, not on a survey table.

## Recommendation — which datasets support (a) the per-day learning curve and (b) the resolution ladder

### Takeaway
(a) ENERTALK is the only tier-B set with enough homes for a held-out-home learning curve (17 houses with >= 8 weeks span); UK-DALE 1/2/5, ECO, FIRED, SustDataED2, iAWE and RAE can add 1-6 homes each as out-of-distribution checks, and IDEAL/REFIT/DEDDIAG/GeLaP serve only as P- or S-only controls. (b) A true same-home ladder from waveform to 15 s P is possible only on UK-DALE houses 1/2/5, FIRED, SustDataED2 and (too short) EMBED; a 15 Hz P+Q -> 15 s P ladder is possible on all 22 ENERTALK homes and a 1 Hz P+Q -> 15 s P ladder on ECO.

### Cited Findings
- ENERTALK: 22 homes, 15 Hz P+Q on mains and plugs, spans 29-122 days. — [Shin et al. 2019](https://www.nature.com/articles/s41597-019-0212-5)
- UK-DALE houses 1/2/5: 16 kHz V/I + 1 s P/S/V + 6 s plug P, mains uptime 655/140/131 days, 80/68/79 % of energy sub-metered. — [UK-DALE Table 1](https://www.nature.com/articles/sdata20157/tables/2)
- FIRED: 101 days, 8 kHz three-phase + P/Q/S at 50 Hz and 1 Hz, 21 plugs. — [FIRED README](https://github.com/voelkerb/FIRED_dataset_helper)
- SustDataED2: 96 days, 12.8 kHz + P/Q at 50 Hz and 1 Hz, 18 plugs at 0.5 Hz. — [Pereira et al. 2022](https://www.nature.com/articles/s41597-022-01252-2)
- ECO: 6 homes, 8 months, per-phase V/I/phase at 1 Hz, plugs 1 Hz. — [Beckel et al. 2014](https://vs.inf.ethz.ch/publ/papers/beckel-2014-nilm.pdf)
- EMBED: 14/21/27 days. — [EMBED page](http://embed-dataset.org/)
- IDEAL: 39 enhanced homes, median 74 days, 1 Hz apparent + 5 s real mains. — [Pullinger et al. 2021](https://www.nature.com/articles/s41597-021-00921-y)

### Inferences
- (a) Learning curve, 21 learning days + later scoring weeks, held-out homes. Primary: ENERTALK (>= 56-day span: 17 homes; >= 84-day: 10). Caveats to state in the paper: Korean appliance mix (kimchi fridge, rice cooker), 1-7 plugs per home so most energy is unlabelled (precision of "discovered" appliances can only be scored for the plugged classes), autumn-spring only, volunteer homes linked to the vendor, gaps and plug failures. Secondary long single homes for a per-day curve: UK-DALE house 1 (years), FIRED (101 d), SustDataED2 (96 d), iAWE (73 d), RAE house 1 (63-day block), ECO (about 8 months each, plug coverage to be checked). EMBED (max 27 days) and REDD cannot support "3 weeks + later weeks".
- (a) If the shared prior is trained on public data and tested on unseen homes, the only clean split with tier-B data in both parts is inside ENERTALK (e.g. leave-houses-out) or ENERTALK -> ECO/UK-DALE cross-dataset; class overlap for the latter is fridge, TV, washing machine, microwave only.
- (b) Resolution ladder. Full ladder (kHz waveform -> 50/60 Hz P+Q -> 1 Hz P+Q -> 15 s P) on the same homes: UK-DALE 1/2/5 (plug truth only at 6 s P), FIRED (plug truth at 2 kHz), SustDataED2 (plug truth 0.5 Hz) — five homes in total, plus EMBED's three short apartments. Tier B -> tier A ladder with many homes: ENERTALK (15 Hz -> 1 Hz -> 15 s, with and without Q) and ECO (1 Hz P+Q -> 15 s P). Tier A with Q as an extra rung is available only in SmartNIALMeter (5 s, 20 buildings) and AMPds2 (1 min, 1 home).
- Controls for "does Q matter at >= 1 Hz": run the P-only arm on the same ENERTALK/ECO homes (drop Q) and, for external P-only homes, DEDDIAG house 8 (318 days), GeLaP (20 homes, if per-home duration suffices), Pecan free 1-second tier (application needed), IDEAL (apparent power only, so a third variant, S-only).
- For an applied-energy venue, the honest framing is: one multi-home tier-B benchmark from one country, a handful of single homes elsewhere, and no multi-home tier-C benchmark.

### Gaps
- Gap-free joint coverage per ENERTALK house, ECO plug-days and GeLaP durations must be computed from the downloaded data before fixing the protocol.
- Whether the Pecan Street free academic 1-second sample is long enough (>= 6 weeks per home) was not confirmed.
