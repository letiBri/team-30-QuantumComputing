# src/

The pipeline, as it is lifted out of the notebooks.

The project brief asks for a repository that reproduces the analysis end to end,
from the sector query to the Magic Quadrant, with configuration kept out of the
code. Every step of the analysis, from the sector query to the client's portfolio,
now has its module here.

## What is here

| File | Does | Step | State |
|---|---|---|---|
| `stage00_config.py` | Reads `config/sector.yaml` and exposes it as a frozen object, with validation of every section (present score, future score, quadrant, client fit). Runs anywhere. | all | **Working / done** |
| `stage01_extract.py` | Builds the sector query and reports the contribution of each branch. Runs on TIP. | 0 | **Working / done** |
| `stage02_clean.py` | Prepares data obtained from query for the analysis. Harmonisation.| 0-2 | **Working / done** |
| `stage03_landscape.py` | Steps 1–2: volume, growth, technology mix, geography, concentration, entry. Main analysis. Competitive landscape.| 1-2 | **Working / done** |
| `stage04_present_score.py` | Present score of incumbents and entrants (volume, influence, success, globalization), robustness, joint ranking — the quadrant's vertical axis. | 3 | **Working / done** |
| `stage05_future_score.py` | Family table (features and targets), the two final models with the frozen configurations of `sector.yaml`, prediction-based and rule-based firm scores, backtest at the end of 2018 — the quadrant's horizontal axis. | 4 | **Working / done** |
| `stage06_quadrant.py` | Magic Quadrant: present vs future, deal tags for the client, robustness on six maps, shortlist. No PATSTAT query, runs anywhere. | 5 | **Working / done** |
| `stage07_client_fit.py` | The client's portfolio (AS-IS), layers of the quantum stack, overlap and complementarity with the candidates, patent evidence for VRIO. | 6 (data part) | **Working / done** |

`main.py` runs them in this order. Each stage returns what the next one needs
(`present_joint` → `future_score` → `magic_quadrant` → `client_fit`), and saves its tables
to `outputs/tables/`, its figures to `outputs/figures/`, and (stage 05) the models and the
family-level tables to `outputs/models/`. The `.parquet` files there are not committed.

Every parameter is in `config/sector.yaml`: the windows, the weights, the frozen model
configurations, the choices made in the backtest, the deal tags of the quadrant and
the client's applicant names. Changing one of them is a one-file edit.

The notebooks are where each step was explored and argued; the modules are the
final, reproducible version of the same analysis. They were checked against each
other on PROD: stage 04 gives the same joint present score as the Step 3 notebooks,
and stages 05-07 the same future score, quadrant and client gap as the Step 4-6
notebooks (see "Changes done").

What stays in the notebooks only:

- the **model search** of Step 4 (`STEP4_future_score_influence.ipynb`, section 5): it is
  exploration, and its result is frozen in `sector.yaml` (`future_score.models`);
- the **SHAP explanations** of the two models (section 8 of the same notebook);
- the **managerial part of Step 6** (`docs/step6_dell_strategy.md`): VRIO, core and
  non-core, form of the deal. It is a judgement, not code.

## One refactor worth doing early

`sector_family_ids()` returns a SQLAlchemy *query*, not a result. Every time it
is used to restrict a later query, PATSTAT re-derives the whole union — including
the text scan over titles and abstracts. For Step 1 this is tolerable; by Step 3,
with per-firm indicators, it will not be.

`stage02_clean.py` should execute the union **once**, persist the family ids, and hand
that frozen set to everything downstream. That is also what makes the pipeline
reproducible in the sense the brief asks for: a later step consumes a dataset,
not a query that might resolve differently on a different PATSTAT edition.

`ALT_BASE_YEAR` is defined manually but can be added to config file


## Changes done
- file names were changed from e.g. `02_clean.py` to `stage02_clean.py` to allow importing modules into main.py, as Python does not accept module names starting with numbers in regular import statements
- exploring (Landscape analysis etc.) is now optional to define in the configurtion file
- to avoid multiimporting `cfg` variable is now an argument in every function requiring any global varaible defined in configuration file


## Info
- if any global variable is missing import it from config
- if any variable is missing in config add it to config yaml file
- to visualise (not only save) plots and tables uncomment appropriate code lines in `stage03_landscape.py`
- `cached` function was not used in `stage03_landscape.py` for steps §8 and §9, however the running time is still short (if needed can be added later)
- `ALT_BASE_YEAR` is defined manually
- some functions differs between notebooks and `src` files, however as notebooks are for exploring, the final versions of functions are the ones in `src` folder and `main.py`
- stages 05-07 added on 8 December: future score, Magic Quadrant and client fit, lifted out of the Step 4-6 notebooks; their parameters are the new sections `future_score`, `quadrant` and `client_fit` of `sector.yaml`, read and validated by `stage00_config.py`
- in stages 05-07 the PATSTAT tables are imported inside the functions that query, so the pure scoring functions can be imported and tested without TIP (`tests/test_future_quadrant.py`)
- tables written by stages 05-07 are named after the step (`future_score*.csv`, `magic_quadrant*.csv`, `client_*.csv`, `candidates_*.csv`), next to those of stage 04 in `outputs/tables/`
