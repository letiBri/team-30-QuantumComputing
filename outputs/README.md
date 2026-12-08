# outputs/

Everything here regenerates if deleted. The first part (Steps 1-2) is produced by
the Step 1 notebook and by `main.py` (stage 03), from the run of 17 October on PROD,
with `B82Y10/00` excluded from the definition. The last part (Steps 3-6) is produced
by `main.py` (stages 04-07).

## figures/

| File | Shows | Where it belongs |
|---|---|---|
| `fig_volume.png` | Families and applications per year, with the PCT share, at both levels | Landscape slide |
| `fig_dating.png` | The same patents dated by filing, publication and priority year | Technical appendix |
| `fig_growth.png` | Sector growth against all patenting, indexed to 2000 | Landscape slide |
| `fig_applicants_countries_over_time.png` | Countries of origin of each applicant over time | Landscape slide |
| `fig_cpc_subclasses.png` | Shares of CPC subclasses over time | Landscape slide |
| `fig_fillings_at_the_ip5_offices.png` | Fillings at the IP5 offices over time | Landscape slide |
| `fig_wipo_sectors.png` | Shares across the 5 WIPO technology sectors | Landscape slide |
| `fig_applicants_active_entry_exit.png` | Applicants, entry and exit over time | Landscape slide |
| `fig_subfield_growth.png` | Map of subfield growth | Landscape slide |
| `fig_appropriability.png` | Appropriability indicators over time | Landscape slide |
| `fig_country_bubble_map.png` | Map of applicant and inventor countries | Landscape slide |
| `fig_cpc_absolute_volume.png` | Absolute number of CPC subclasses over time | Landscape slide |
| `fig_share_of_all_patents.png` | Share of Quantum Computing to all patents | Landscape slide |
| `fig_top_5_countries_abs.png` | Top 5 applicant countries over time | Landscape slide |
| `fig_blocks.png` | Each block of the definition counted separately | **Technical appendix — see below** |

`fig_blocks.png` is the one to keep. It is the evidence behind excluding
`B82Y10/00`: the blue line is nanotechnology, peaking in 2004 and collapsing by
2014, and it was the whole of the sector's apparent decline. The orange line,
`G06N10`, is quantum computing, and it never declines. Note that the figure still
counts `B82Y10/00` — that is deliberate, since the point of the decomposition is
to show what the excluded code was doing.

A figure that shows how a definition was corrected says more about the quality of
the analysis than one more growth curve does.

## tables/

| File | Contents |
|---|---|
| `tab_growth.csv` | Counts and growth for the sector and for all patenting, at both levels, from 2000 and from 2010 |
| `tab_blocks.csv` | Families per year for each block of the definition |
| `sector_definition_counts.csv` | Families caught by the CPC branch, the keyword branch, their overlap, and the union |
| `tab_cpc_subclasses.csv` | Shares of CPC subclasses|
| `tab_sector_geo_shares.csv` | Shares of countries of origin (general)|
| `tab_sector_geo_shares_with_unknown.csv` | Shares of countries of origin for both applicant and inventor countries (WITH unknown / null countries)   |
| `tab_sector_geo_shares_without_unknown.csv` | Shares of countries of origin for both applicant and inventor countries (WITHOUT unknown / null countries) |
| `tab_wipo_fields.csv` | Shares of WIPO technology fields |
| `tab_wipo_sectors.csv` | Shares of WIPO technology sectors |
| `tab_appropriability.csv` | Appropriability analysis |
| `tab_field_concentration.csv` | Concentration measures of patenting in the sector (complete years only) |
| `tab_share_of_each_years_families.csv` | Top applicants ranked by number of families, with the year of their first family in the sector and their status |
| `tab_categorised_applicants.csv` | Applicants per year divided into categories |
| `tab_incumbents_and_entrants.csv` | Summary of the 30 largest applicants: number of incumbents and entrants|
| `tab_growth_between_periods.csv` | Families per CPC subfield in the past and recent period, with growth between them (%) |
| `tab_fastest_growers.csv` | Three fastest-growing subfields |


## cache/

`.pkl` files are the aggregates behind the
figures. Each is a few kilobytes and each stands in for a PROD query of several
minutes, so they are committed: a teammate can re-run the analysis without
paying for the queries again.

They are derived data, not source. **If the sector definition changes, delete
them** — `cached()` will otherwise hand back results computed under the old
definition, with nothing to warn you. That is exactly what had to be done when
`B82Y10/00` was removed.

## Steps 3-6: written by `main.py` (stages 04-07)

The tables and figures below come from the pipeline in `src/`, not from the
notebooks. The notebooks of Steps 3-6 write the same results to
`notebooks/outputs/step3 … step6/`; the two were checked against each other on PROD.

### figures/

| File | Shows | Where it belongs |
|---|---|---|
| `fig_leaderboard_incumbents.png`, `fig_leaderboard_entrants.png` | Position of each firm on each present-score indicator | Technical appendix |
| `fig_rank_uncertainty_incumbents.png`, `fig_rank_uncertainty_entrants.png` | Robustness of the present ranking (random weights, bootstrap) | Technical appendix |
| `fig_present_score_incumbents.png`, `fig_present_score_entrants.png`, `fig_present_score_joint.png` | Present score of each group, and of the 21 firms on one scale | Present score slide |
| `fig_future_score.png` | Future score of the 21 firms (rule-based recipe, 100 = average firm) | Future score slide |
| `fig_future_score_backtest.png` | Backtest at the end of 2018: every score against the baselines | Future score slide ("does it work?") |
| `fig_magic_quadrant.png` | The Magic Quadrant, with the deal tags for the client | Magic Quadrant slide |
| `fig_magic_quadrant_robustness.png` | The quadrant redrawn under the six combinations of present and future score | Technical appendix |
| `fig_stack_layers.png` | Where each portfolio, the client's included, sits in the layers of the quantum stack | Step 6 slide (AS-IS) |
| `fig_client_gap.png` | Overlap with the client against complementarity, for every firm of the quadrant | Step 6 slide (choice) |

### tables/

| File | Contents |
|---|---|
| `present_score_incumbents.csv`, `present_score_entrants.csv` | Indicators, score and rank of each group |
| `present_score_robustness_*.csv`, `present_score_design_*.json` | Robustness of the present ranking and the design of the analysis |
| `present_score_joint.csv`, `present_score_design_joint.json` | The 21 firms on one scale, with and without volume: the y axis of the quadrant |
| `future_score.csv` | Prediction-based, rule-based and combined future scores of the 21 firms, the chosen one, and the ingredients behind them: the x axis of the quadrant |
| `future_score_backtest.csv` | Spearman (with bootstrap interval) and precision@10 of every score and baseline |
| `future_score_design.json` | Windows, models, weights and choices of the future score |
| `magic_quadrant.csv` | One row per firm: scores, quadrant, deal tag, robustness counts |
| `magic_quadrant_positions.csv` | Quadrant of each firm in the six maps |
| `magic_quadrant_shortlist.csv` | Candidates and partners, ordered for Step 6 |
| `magic_quadrant_design.json` | Axes, medians, deal tags of the quadrant |
| `client_portfolio_subclasses.csv` | The client's whole portfolio by CPC subclass |
| `client_quantum_families.csv` | The client's families in the sector, with their titles |
| `client_stack_layers.csv` | % of each firm's families in each layer of the quantum stack |
| `client_gap.csv` | Overlap and complementarity of every firm with the client |
| `candidates_strongholds.csv` | Rarity: the CPC subgroups where each candidate holds the largest share |
| `candidates_capabilities.csv` | Scope, size, experience, ambidexterity of each candidate |

### models/

Written by stage 05: for each target (`influence`, `success`) the validation model
(trained on priority years up to 2015) and the production model (up to 2018) as
`.joblib`, with `model_info.json`. The family-level tables used by the firm-level
score (`family_features.parquet`, `family_cpc.parquet`, `family_owner.parquet`,
`*/family_scores.parquet`) are `.parquet`, so they are **not committed**: running
`main.py` regenerates them.
