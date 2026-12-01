# Energy-journal NILM landscape 2023-2026 (scope-limited pass, 2026-12-02)

Scope note: the brief capped this pass at about 40 tool calls and 5-6 primary sources. ScienceDirect, IEEE Xplore, the Polito repository and SSRN returned HTTP 403 or no connection, so two of the four must-read papers are abstract-level only. Findings from sibling notes (01-04 in this folder) are used only as pointers and are tagged [SIBLING NOTE]; verify them against their own tags before citing.

## 1. Which journal papers are closest, and what exactly did they show?

### Takeaway
No journal paper found presents label-free discovery plus persistent identity plus a time-since-installation curve. The closest accepted journal work is label-budget transfer or active learning (Applied Energy 2023 and 2025), unsupervised category training (IEEE TII 2024), and an edge-deployable supervised cross-country model (Energy and Buildings 2026). Only one of these (Todic 2023) could be read in full.

### Cited Findings

**A. Todic, Stankovic, Stankovic, Applied Energy 341 (2023) 121078, "An active learning framework for the low-frequency NILM problem" [FULL TEXT READ, open author copy]** - [PDF](https://strathprints.strath.ac.uk/85002/7/Todic_etal_AE_2023_An_active_learning_framework_for_the_low_frequency_Non_Intrusive_Load_Monitoring_problem.pdf)
- Setting: a deep NILM model is moved to a new house; labels are queried from the householder or an expert during inference (pool-based and stream-based uncertainty sampling, a modified BatchBALD). Labels are required, from the target home, during operation.
- Data: REFIT only, resampled to 10 s, active power aggregate; appliances kettle, microwave, toaster, dishwasher; one unseen house per transfer experiment (Table 1 lists pre-training houses per appliance).
- Three experiments: (1) initial training from short time-diary labels, (2) transfer from a public pre-training set to a new unseen house, (3) large multi-house pre-training with fine-tuning.
- Headline: optimal accuracy-vs-labelling trade-off with 5%-15% of the query pool labelled; with up to 20% labelled, performance is close to the heuristic bound for all appliances ("labelling effort reduced by as much as 80%"). Table 4: improvement over initial model at maximum performance kettle 8.68%, microwave 79.23%, toaster 104.00%, dishwasher 19.42%. Fine-tuning avoids full retraining; speed-up grows with pre-training set size (Fig. 6, Eq. 7).
- Own-stated weaknesses: toaster and microwave remain near 0.6 F1 bound; toaster pre-trained model is poor in a new house because of toaster diversity.
- Noticed limits: one dataset, four short-cycle appliances, no statistical test seen in the text I read, no time-since-installation axis (the x-axis is fraction of labelled pool, not days).

**B. Pusceddu, Manca, Massidda, Applied Energy 391 (2025) 125943, "Fine-tuning NILM model through user interaction: a practical approach to appliance recognition with limited labeled data" [ABSTRACT/SNIPPET ONLY]** - [DOI](https://doi.org/10.1016/j.apenergy.2025.125943), SSRN preprint [5108158](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5108158) (not retrievable here)
- Per abstract-level summaries: transfer learning adapts pre-trained deep NILM models to deferrable appliances with short cycles (washing machine, dishwasher) using a small number of user-labelled activations and low-frequency smart-meter data; reported as high state-recognition accuracy from only a few labelled activations; cross-domain fine-tuning highlight.
- Not obtained: datasets, number of homes, baselines, numbers, label counts. Do not quote numbers for this paper.

**C. Castangia, Girmay, Camarda, Patti, IEEE TII 20(4):5440-5448 (2024), "Training Nonintrusive Load Monitoring Algorithms Without Supervision From Submeters" [ABSTRACT/SNIPPET ONLY]** - [DOI](https://doi.org/10.1109/TII.2023.3334279)
- Abstract-level: trains NILM using only whole-house aggregate, no sub-meter supervision; detection stage plus state-based disaggregation with states learned in the house; fridges, washing machines, dishwashers on a public dataset. Repository PDF returned 403 (twice). [SIBLING NOTE 02] reports the same abstract and a "double-digit improvements over submeter-trained methods" claim, also not verified in full text. Category set is fixed (not discovery of an unknown inventory).

**D. Moghadam and Roshan Fekr, Energy and Buildings 364 (2026) 117632, pii S0378778826006924, "NILM for smart residential buildings: an AI-based framework with cross-country generalization" [ABSTRACT/SNIPPET ONLY]** - [DOI](https://doi.org/10.1016/j.enbuild.2026.117632)
- Crossref confirms: Elsevier, published 2026-05-12 online, vol. 364 (Aug 2026), CC BY-NC-ND open access, 44 references, funder AGE-WELL. The full text is open access but ScienceDirect blocked every automated fetch (403), and no arXiv copy was found.
- Search-summary level only: model named EdgeTCNformer; real-time appliance-level analytics; cross-country data from USA, UK, Korea (highlights) with one section saying four international datasets (the two descriptions differ, unresolved); evaluated on a Raspberry Pi 4-class edge gateway. Accuracy figures, protocol (unseen homes or only unseen datasets), baselines: not obtained. It is a supervised model with cross-dataset generalization, not label-free; user must read it before citing.

**E. Garcia-Marrero, Petrone, Monmasson, "Lightweight and Scalable Transfer Learning Framework for Load Disaggregation" (RefQuery), arXiv:2603.04998, Mar 2026 [FULL TEXT READ via arXiv HTML; preprint, not a journal paper]** - [arXiv](https://arxiv.org/html/2603.04998)
- Source: all 20 REFIT houses (16 train, 4 val). Targets (unseen, cross-dataset): UK-DALE houses 1-2, REDD houses 1 and 3; 8 s resampling; seq2point, window 599; fridge, dishwasher, washing machine, kettle, microwave. Needs labelled target data: 7 days (main) or 1 day (limited), rest used for test.
- Baselines: SA-S2P, MA-CNN, MA-TRF. Metrics: MAE (W) and activation F1. Table II: UK-DALE-1, 7 d, avg MAE 7.35 vs MA-TRF 7.54, F1 0.682 vs 0.718; REDD-3, 7 d, MAE 27.20 vs 13.53, F1 0.418 vs 0.544 (RefQuery loses). 1 day vs 7 days (Tables IV-VII): UK-DALE-1 MAE 8.53 vs 7.35, F1 0.657 vs 0.682; REDD-1 17.77 vs 14.94, 0.611 vs 0.651. Cost (Table VIII): storage 1.18 MB vs 11.81 MB (MA-TRF); adaptation 63.2 s vs 4429.5 s.
- This is the only found amount-of-target-time comparison: two points (1 d, 7 d), labelled, one run per cell, no seeds or tests; baselines get an F1-optimal threshold while RefQuery uses 0.5; sensitivity study run on REDD-1, also a test target. No code link in the text.

**F. Sibling-note pointers, not re-read here [SIBLING NOTE]:** NILMFormer (KDD 2025), NILMBench2026 (BuildSys 2026), Ombiro 2026 (arXiv:2611.00920, unseen-home classical ML), FM4NILM (arXiv:2609.23146), LLM4NILM (arXiv:2505.06330), Chen et al. 2023 self-supervised (arXiv:2210.04176). See notes 03 and 04 for their tags. Search results also surfaced, unread, Li et al. Applied Energy 329 (2023) multi-objective transfer learning and a Applied Energy 398 (2025) review of scaling NILM (ideas.repec listing).

### Inferences
- Applied Energy's accepted pattern for "new home" is labels-from-the-user budgets (5-15% of a pool, a few activations), tested on REFIT/UK-DALE with one or few unseen houses, short-cycle appliances. A label-free paper must compare against that label budget.
- Venue fit: transfer/fine-tuning, active learning and deployment (edge) papers were accepted in Applied Energy and Energy and Buildings; I did not find an accepted discovery-plus-identity paper there.

### Gaps
- Full text of B, C, D not read (403/paywall). Items 10-15 of the "closest 10-15" list are not reached: only 4 journal papers plus 1 preprint are covered, below the requested 10-15.
- Not searched: IEEE TSG, Energy, Energy and AI, SEGAN, TII listings other than Castangia.

## 2. What do reviews and critiques say is wrong with NILM evaluation?

### Takeaway
The two reviews I read in full are weak on evaluation prescriptions: Kaselimi et al. (2022) names challenges and asks for both classification and regression metrics, normalised; Azad et al. (2023) just lists classification metrics. Concrete, quantified recommendations come from other papers already read in [SIBLING NOTE 03, section 6].

### Cited Findings
- Kaselimi, Protopapadakis, Voulodimos, Doulamis, Doulamis, "Towards trustworthy Energy Disaggregation", arXiv:2207.02009 (2022) [FULL TEXT READ; journal of publication not confirmed from the PDF] - [arXiv](https://arxiv.org/abs/2207.02009)
  - Five stated challenges: (1) reliable algorithms with good generalization ("Most state-of-the-art techniques have not been applied successfully in unseen houses... Large scale trials is a necessary step"); (2) hybrid models using user feedback and continuous learning ("Modern NILM methods should be dynamically updated... based on user's recommendations"); (3) explainability; (4) fairness, including "fair performance evaluation, that enables proper benchmarks"; (5) privacy.
  - Evaluation discussion (final section): select metrics carefully to avoid misinterpretation; normalise results so appliances are comparable; do not report per-state scores because the number of states depends on the method; "present both classification and regression metrics in their studies, regardless whether NILM has been previously formulated as a regression or classification problem."
  - Also: supervised models work on trained houses but "are not always transferable to unseen houses"; unsupervised models are "sub-optimal" but robust where no training data exist. Descriptive review; no new experiments.
- Azad, Rajabi, Estebsari, arXiv:2306.05017 (2023), "NILM using deep neural networks: a review" [FULL TEXT READ] - [arXiv](https://arxiv.org/abs/2306.05017). Compares DNN methods using accuracy, precision, recall, F1; conclusion only says methods "outperform" others. It contains no evaluation-critique recommendations; do not cite it as a critique.
- ACM CSUR 2025 doi 10.1145/3814607 (and the Brito et al. CSUR review) [ABSTRACT/SNIPPET ONLY / NOT READ]: doi.org redirects to dl.acm.org, which was not fetched; no content obtained. Cannot report recommendations.
- Evaluation pitfalls with effect sizes [SIBLING NOTE 03, section 6; sources named there: Ombiro 2026, Klemenjak et al. 2019 (arXiv:1912.06200), Klemenjak-Makonin-Elmenreich 2020 (arXiv:2001.07708) and 2021, Huber et al. 2021, NILMBench2026]:
  - Pooled vs leave-house-out on REFIT: F1 0.548 vs 0.447 (dishwasher 0.512 vs 0.224).
  - Accuracy 0.996 with F1 0 on microwave; constant predictor has lowest MAE on REFIT microwave.
  - Balanced test sets inflate F1; report test-set ratio and event ratio; real mains vs sum-of-submeter "denoised" aggregates give a performance gap.
  - Most studies test on one or a few unseen houses.

### Inferences
- Checklist a reviewer would expect: house-grouped splits stated, several unseen homes with dispersion, real mains, natural (unbalanced) test windows, normalised energy error plus minority-class F1 plus MAE, trivial-predictor reference, one common threshold policy, seeds/confidence intervals, number of activations per test split.

### Gaps
- No 2024-2026 journal critique paper read in full; CSUR 2025 unread.

## 3. Metrics accepted and preferred; application-level value

### Cited Findings
- Todic 2023: F1 on appliance state (threshold-based) with improvement and gap-to-bound percentages [FULL TEXT READ]. RefQuery: MAE (W) and F1 [FULL TEXT READ, preprint]. Kaselimi 2022: asks for both classification and regression, normalised [FULL TEXT READ]. Azad 2023: accuracy/precision/recall/F1 [FULL TEXT READ].
- Not found in these sources: SAE, NDE, energy-based F1, matching-based event metrics, per-home aggregates, and any bill attribution, savings advice or demand-response value. The only deployment-type evidence is compute cost (RefQuery Table VIII) and the E&B 2026 edge-gateway claim (abstract level).

### Gaps
- A real search for application-level value was not run beyond this; treat "nobody reports it" as unverified.

## 4. Resolution/hardware-tier study or time-since-installation learning curve as main contribution

### Cited Findings
- Two web searches (this pass and a prior researcher's, recorded in [SIBLING NOTE 04, section 6]) found no journal paper measuring accuracy vs days since installation, and none comparing 15 s P vs >=1 Hz P+Q vs kHz waveform as the main contribution.
- Nearest items: RefQuery 1 d vs 7 d labelled (above); an older field report, PNNL-24230 (24-week energy accuracy, no early-vs-late breakdown) - [PNNL](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-24230.pdf) [ABSTRACT/SNIPPET ONLY]; a vendor API flag for 30 days of data, a product convention, not accuracy - [net2grid](https://api.net2grid.com/docs/nilm-status) [SNIPPET ONLY]; a JSDEWES review statement that unsupervised methods need more time to learn [SNIPPET ONLY].

### Inferences
- The learning-curve and tier ladder look open, with moderate confidence; absence rests on a handful of searches, not an exhaustive survey.

## 5. Typical scale of accepted papers

### Cited Findings
- Todic 2023: one dataset (REFIT), four appliances, one unseen house per transfer test, no own data [FULL TEXT READ]. RefQuery: 3 datasets, 4 unseen homes, 1 run per cell, no own data [FULL TEXT READ]. Others unread.
- Unseen-home tests use few homes across the literature (Klemenjak 2019 and benchmark papers, per [SIBLING NOTE 03]). Own-collected data and statistical testing: none seen in the papers I read.

## Not covered
- Full text of Pusceddu 2025, Castangia 2024, Energy and Buildings 2026 (blocked).
- ACM CSUR 2025 (10.1145/3814607), Li et al. Applied Energy 2023, Applied Energy 2025 scaling review.
- Systematic listing of IEEE TSG, Energy, Energy and AI, SEGAN papers; application-level value search; per-paper reading of 10-15 journal papers.
