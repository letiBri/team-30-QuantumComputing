# Step 4 · The future score

**Project Work · Innovation Management · A.Y. 2026/27 · Team 30 · Quantum computing for Dell**

This file summarises Step 4 for the deck and the technical appendix. The work is in two notebooks, to be run in this order:

1. `notebooks/STEP4_future_score_influence.ipynb`: patent-level models (will a family be highly cited? will it be granted?);
2. `notebooks/STEP4_future_score_firms.ipynb`: from patents to firms, the rule-based recipe, the backtest and the score used in the quadrant.

The second notebook reads `.parquet` files written by the first one (`outputs/step4/family_features.parquet`, `family_cpc.parquet`, `models/*/family_scores.parquet`). They are not committed, so after a fresh clone the influence notebook must be run first.

---

## 1. Patent level: two models

| | Influence | Success |
|---|---|---|
| Target | the family is among the 20% most cited of its priority year within 3 years | the family is granted |
| Train / validation / test | priority 2000-2015 / 2016-2017 / 2018 | same |
| Final model | logistic regression, 8 features | gradient boosting, 8 features |
| Test (2018) | AUC 0.67, AP 0.35 (base rate 0.20) | AUC 0.81, AP 0.94 (base rate 0.81) |
| Main features (SHAP) | originality known, academic applicant (negative), inventors, new applicant (negative), PCT | science citations, inventors, new applicant (negative), originality known |

**Correction made on 8 December.** In the first version the influence model was saved with the features of the success search (the variable `best` was overwritten in 5.2). The test of 6.1 was already right; the saved model, its SHAP explanation and the scores used downstream were not. Section 7.1 now uses the same features as 6.1, and the comment of 8.1 has been rewritten.

---

## 2. From patents to firms

The 21 firms of the joint present score (Step 3) are scored on their **newest families, priority 2019-2022**. Two ways, as in the lecture:

- **prediction-based**: the influence probabilities of the production model, aggregated per firm (`mean`, `sum`, `top_decile`, `top3`);
- **rule-based**: a recipe for quantum computing, measured on the same families, with weights chosen for a sector that is both science-based and still without a dominant design:

| Ingredient | Weight | Why |
|---|---|---|
| novelty: share of families with a never-seen pair of CPC main groups | 0.25 | new architectures come from new combinations |
| science: share of families citing non-patent literature | 0.25 | the hardware still comes out of physics labs |
| hot subfields: growth of the family's CPC groups before filing | 0.30 | being early where the sector is moving |
| originality: mean originality where defined | 0.20 | a varied recipe of prior art |

---

## 3. Does it work? Backtest at the end of 2018

Each score was computed with what was known at the end of 2018 (families 2016-2018, validation models trained up to 2015) and compared with what happened next: the firm's share of highly cited families in 2019-2022. 45 firms (at least 5 families in both windows), bootstrap over firms.

| Score | Spearman | 95% CI | precision@10 |
|---|---:|---|---:|
| **rule-based, weighted mean of ratios** | **0.25** | [-0.06, 0.53] | 0.30 |
| rule-based, RRF | 0.14 | [-0.19, 0.46] | 0.30 |
| baseline: patent count | 0.13 | [-0.15, 0.38] | 0.10 |
| baseline: past influence (23 firms) | 0.13 | [-0.33, 0.55] | 0.50 |
| prediction-based, sum | 0.10 | [-0.20, 0.37] | 0.20 |
| prediction-based, top decile | 0.05 | [-0.24, 0.36] | 0.30 |
| prediction-based, mean | -0.04 | [-0.32, 0.28] | 0.20 |
| random | 0.00 | | 0.22 |

**What we conclude.** At firm level no score is significantly better than the baselines: every interval includes zero. The rule-based recipe is the best point estimate. The model works at patent level (AUC 0.67 on 2016-2018 families, 0.60 on 2019-2022) but not once aggregated: with 5-20 families per firm the shares are very noisy (the same firm's share in two consecutive windows correlates only 0.26), and a model that ranks patents inside a firm does not necessarily rank firms.

So the future score of the quadrant is the **rule-based recipe (weighted mean of ratios, 100 = average firm)**, presented as a transparent judgement on the newest filings, not as a forecast. The prediction-based score (`top_decile`, the best size-neutral aggregation) and the average of the two are kept for the robustness of Step 5.

---

## 4. Result

| Firm | Future score | Newest families |
|---|---:|---:|
| 1QBit | 155 | 16 |
| Intel | 129 | 66 |
| PsiQuantum | 126 | 37 |
| Northrop Grumman | 126 | 15 |
| D-Wave | 123 | 49 |
| IBM | 123 | 439 |
| Microsoft | 111 | 126 |
| Toshiba | 109 | 65 |
| IonQ | 107 | 109 |
| Google | 107 | 95 |
| Origin Quantum | 103 | 590 |
| Bull | 102 | 19 |
| State Grid | 99 | 69 |
| Rigetti | 85 | 32 |
| Wells Fargo | 85 | 48 |
| the other Chinese quantum-communication firms | 61-79 | 1-138 |

Zhejiang Shenzhou Quantum Network has a single newest family and is flagged everywhere.

**Limits.** Small portfolios make firm-level shares noisy; 2022 is partly truncated (science citations, new pairs); the model's probabilities are not calibrated (`class_weight='balanced'`) and are only used to rank.

Outputs: `notebooks/outputs/step4/future_score.csv`, `future_score_backtest.csv`, `future_score_design.json`, `fig_backtest.png`, `fig_future_score.png`.
