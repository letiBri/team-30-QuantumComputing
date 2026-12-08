"""Load the sector configuration.

Every parameter that defines the dataset — CPC codes, keywords, the time window,
the counting rules — lives in ``config/sector.yaml``. Nothing in the analysis
hard-codes them. This module is the single place that reads that file.

Usage, from a notebook on TIP or from a script in this folder::

    from stage00_config import load_config      # with src/ on sys.path
    from src.stage00_config import load_config  # from the repository root, as main.py does

    cfg = load_config()
    print(cfg.sector_name, len(cfg.cpc_prefixes), "CPC codes")
"""

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# config/sector.yaml, found relative to this file so that the working directory
# does not matter.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "sector.yaml"

PRESENT_SCORE_INDICATORS = ("volume", "influence", "success", "globalization")
PRESENT_SCORE_METHODS = ("mean", "geo", "rrf")
PRESENT_SCORE_GROUPS = ("incumbents", "entrants")

@dataclass(frozen=True)
class PresentScoreConfig:
    """Parameters of the present score (section ``present_score`` of sector.yaml)."""

    window: tuple[int, int]            # priority years that we score
    citations_last_year: int           # last year of citations in the PATSTAT edition
    citation_window: int               # years of forward citations
    method: str                        # "mean", "geo" or "rrf"
    weights: dict                      # indicator -> weight
    n_firms: dict                      # group -> number of firms scored
    min_families: int
    n_draws: int                       # random weight draws
    n_boot: int                        # bootstrap resamples of the families
    focus_threshold: float             # share of communication titles that labels a firm
    comm_pattern: str                  # regex of communication / security vocabulary
    non_firms: tuple[str, ...]
    false_positives: tuple[str, ...]
    firm_aliases: dict                 # name variant -> canonical name


FUTURE_SCORE_CHOICES = ("prediction-based", "rule-based", "combined")
FUTURE_SCORE_AGGREGATIONS = ("mean", "sum", "top_decile", "top3")
FUTURE_SCORE_RULE_COMBINATIONS = ("mean", "rrf")
FUTURE_SCORE_INGREDIENTS = ("novelty", "science", "hot_subfields", "originality")
FUTURE_SCORE_MODEL_KINDS = ("logistic_regression", "hist_gradient_boosting")
FUTURE_SCORE_ROLES = ("train", "validation", "test", "newest")


@dataclass(frozen=True)
class FutureScoreConfig:
    """Parameters of the future score (section ``future_score`` of sector.yaml)."""

    horizon: int                       # years of forward citations for the influence target
    citations_last_year: int
    top_share: float                   # share of each priority year labelled "highly cited"
    known_until: int
    years: dict                        # role -> (first, last) priority year
    models: dict                       # target -> {"kind", "features", "params"}
    min_newest_families: int
    top_decile: float
    novelty_burn_in: int
    rule_weights: dict                 # ingredient -> weight
    rule_combination: str              # "mean" or "rrf"
    prediction_aggregation: str        # "mean", "sum", "top_decile" or "top3"
    chosen: str                        # "prediction-based", "rule-based" or "combined"
    backtest: dict                     # scored, outcome, past, min_families, n_boot, top_k, seed


@dataclass(frozen=True)
class QuadrantConfig:
    """Parameters of the Magic Quadrant (section ``quadrant`` of sector.yaml)."""

    partners: tuple[str, ...]          # large groups: partners, not targets
    restricted: tuple[str, ...]        # out of reach for the client
    labels: dict                       # harmonised name -> name on the charts


@dataclass(frozen=True)
class ClientFitConfig:
    """Parameters of the client's portfolio analysis (section ``client_fit`` of sector.yaml)."""

    owner: str
    owner_aliases: dict
    applicant_names: tuple[str, ...]
    layers: dict                       # layer -> CPC prefixes
    hardware_layers: tuple[str, ...]
    recent_years: tuple[int, int]
    min_stronghold_families: int


def _years(pair, name, year_min, year_max):
    pair = tuple(int(y) for y in pair)
    if len(pair) != 2 or not (year_min <= pair[0] <= pair[1] <= year_max):
        raise ValueError(f"{name} {pair} must be two years within {year_min}-{year_max}")
    return pair


def _load_future_score(raw: dict, year_min: int, year_max: int) -> FutureScoreConfig:
    """Read and validate the ``future_score`` section."""
    fs = raw["future_score"]

    years = {r: _years(fs["years"][r], f"future_score.years.{r}", year_min, year_max) for r in FUTURE_SCORE_ROLES}
    order = [years[r] for r in FUTURE_SCORE_ROLES]
    if any(a[1] >= b[0] for a, b in zip(order, order[1:])):
        raise ValueError("future_score.years: train, validation, test and newest must follow each other")

    models = {}
    for target in ("influence", "success"):
        m = fs["models"][target]
        if m["kind"] not in FUTURE_SCORE_MODEL_KINDS:
            raise ValueError(f"future_score.models.{target}.kind must be one of {FUTURE_SCORE_MODEL_KINDS}")
        models[target] = {"kind": m["kind"], "features": list(m["features"]), "params": dict(m["params"])}

    weights = {k: float(v) for k, v in fs["rule_weights"].items()}
    if set(weights) != set(FUTURE_SCORE_INGREDIENTS):
        raise ValueError(f"future_score.rule_weights must have exactly {FUTURE_SCORE_INGREDIENTS}")

    for key, allowed in [("rule_combination", FUTURE_SCORE_RULE_COMBINATIONS),
                         ("prediction_aggregation", FUTURE_SCORE_AGGREGATIONS),
                         ("chosen", FUTURE_SCORE_CHOICES)]:
        if fs[key] not in allowed:
            raise ValueError(f"future_score.{key} must be one of {allowed}, got {fs[key]!r}")

    bt = fs["backtest"]
    backtest = {
        "scored": _years(bt["scored"], "future_score.backtest.scored", year_min, year_max),
        "outcome": _years(bt["outcome"], "future_score.backtest.outcome", year_min, year_max),
        "past": _years(bt["past"], "future_score.backtest.past", year_min, year_max),
        "min_families": int(bt["min_families"]),
        "n_boot": int(bt["n_boot"]),
        "top_k": int(bt["top_k"]),
        "seed": int(bt["seed"]),
    }
    if backtest["scored"][1] >= backtest["outcome"][0]:
        raise ValueError("future_score.backtest: the scored window must end before the outcome window")

    return FutureScoreConfig(
        horizon=int(fs["horizon"]),
        citations_last_year=int(fs["citations_last_year"]),
        top_share=float(fs["top_share"]),
        known_until=int(fs["known_until"]),
        years=years,
        models=models,
        min_newest_families=int(fs["min_newest_families"]),
        top_decile=float(fs["top_decile"]),
        novelty_burn_in=int(fs["novelty_burn_in"]),
        rule_weights=weights,
        rule_combination=fs["rule_combination"],
        prediction_aggregation=fs["prediction_aggregation"],
        chosen=fs["chosen"],
        backtest=backtest,
    )


def _load_quadrant(raw: dict) -> QuadrantConfig:
    """Read and validate the ``quadrant`` section."""
    q = raw["quadrant"]
    partners, restricted = tuple(q.get("partners") or ()), tuple(q.get("restricted") or ())
    both = set(partners) & set(restricted)
    if both:
        raise ValueError(f"quadrant: firms both partner and restricted: {sorted(both)}")
    return QuadrantConfig(partners=partners, restricted=restricted, labels=dict(q.get("labels") or {}))


def _load_client_fit(raw: dict, year_min: int, year_max: int) -> ClientFitConfig:
    """Read and validate the ``client_fit`` section."""
    c = raw["client_fit"]
    layers = {k: tuple(v) for k, v in c["layers"].items()}
    hardware = tuple(c["hardware_layers"])
    unknown = set(hardware) - set(layers)
    if unknown:
        raise ValueError(f"client_fit.hardware_layers: unknown layers {sorted(unknown)}")
    return ClientFitConfig(
        owner=str(c["owner"]),
        owner_aliases=dict(c.get("owner_aliases") or {}),
        applicant_names=tuple(c["applicant_names"]),
        layers=layers,
        hardware_layers=hardware,
        recent_years=_years(c["recent_years"], "client_fit.recent_years", year_min, year_max),
        min_stronghold_families=int(c["min_stronghold_families"]),
    )


@dataclass(frozen=True)
class SectorConfig:
    """The sector definition, as read from sector.yaml."""

    sector_name: str
    client: str
    team: int

    cpc_core: tuple[str, ...]
    cpc_hardware: tuple[str, ...]
    cpc_communication: tuple[str, ...]
    cpc_legacy: tuple[str, ...]
    cpc_excluded: tuple[str, ...]
    keywords: tuple[str, ...]
    keyword_exclusions: tuple[str, ...]

    year_min: int
    year_max: int
    last_complete_year: int
    family_time_column: str
    appln_time_column: str
    split_year: int

    ipr_type: str
    ip5_offices: tuple[str, ...]
    top_n: int
    env: str

    output: str

    show_plots_and_tables: bool
    do_exploring: bool

    present_score: PresentScoreConfig
    future_score: FutureScoreConfig
    quadrant: QuadrantConfig
    client_fit: ClientFitConfig

    raw: dict = field(repr=False, default_factory=dict)

    @property
    def cpc_prefixes(self) -> tuple[str, ...]:
        """The CPC codes actually used to select the sector.

        Legacy codes are left out: they belong to the pre-2019 scheme, and the
        diagnostic in docs/methodology.md section 7 found that group empty.
        Excluded codes are left out by decision, with the evidence recorded in
        sector.yaml and in docs/methodology.md section 8.
        """
        return self.cpc_core + self.cpc_hardware + self.cpc_communication

    @property
    def cpc_computing_only(self) -> tuple[str, ...]:
        """The sector without the quantum-communication classes.

        Used for the sensitivity analysis that settles the scope boundary
        (docs/methodology.md, section 6).
        """
        return self.cpc_core + self.cpc_hardware


def _load_present_score(raw: dict, year_min: int, year_max: int) -> PresentScoreConfig:
    """Read and validate the ``present_score`` section."""
    ps = raw["present_score"]

    method = ps["method"]
    if method not in PRESENT_SCORE_METHODS:
        raise ValueError(f"present_score.method must be one of {PRESENT_SCORE_METHODS}, got {method!r}")

    weights = {k: float(v) for k, v in ps["weights"].items()}
    unknown = set(weights) - set(PRESENT_SCORE_INDICATORS)
    if unknown:
        raise ValueError(f"present_score.weights: unknown indicators {sorted(unknown)}")

    n_firms = {k: int(v) for k, v in ps["n_firms"].items()}
    missing = set(PRESENT_SCORE_GROUPS) - set(n_firms)
    if missing:
        raise ValueError(f"present_score.n_firms: missing groups {sorted(missing)}")

    window = tuple(int(y) for y in ps["window"])
    if not (year_min <= window[0] <= window[1] <= year_max):
        raise ValueError(f"present_score.window {window} must lie within {year_min}-{year_max}")

    return PresentScoreConfig(
        window=window,
        citations_last_year=int(ps["citations_last_year"]),
        citation_window=int(ps["citation_window"]),
        method=method,
        weights=weights,
        n_firms=n_firms,
        min_families=int(ps["min_families"]),
        n_draws=int(ps["n_draws"]),
        n_boot=int(ps["n_boot"]),
        focus_threshold=float(ps["focus_threshold"]),
        comm_pattern=str(ps["comm_pattern"]),
        non_firms=tuple(ps.get("non_firms") or ()),
        false_positives=tuple(ps.get("false_positives") or ()),
        firm_aliases=dict(ps.get("firm_aliases") or {}),
    )


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> SectorConfig:
    """Read sector.yaml and return it as a frozen SectorConfig."""
    path = Path(path)
    with path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    cpc = raw["cpc"]
    time = raw["time"]
    counting = raw["counting"]


    return SectorConfig(
        sector_name=raw["sector"]["name"],
        client=raw["sector"]["client"],
        team=int(raw["sector"]["team"]),
        cpc_core=tuple(cpc["core"]),
        cpc_hardware=tuple(cpc.get("hardware") or ()),
        cpc_communication=tuple(cpc["communication"]),
        cpc_legacy=tuple(cpc.get("legacy", ())),
        cpc_excluded=tuple(cpc.get("excluded", ())),
        keywords=tuple(raw["keywords"]),
        keyword_exclusions=tuple(raw.get("keyword_exclusions") or ()),
        year_min=int(time["year_min"]),
        year_max=int(time["year_max"]),
        last_complete_year=int(time["last_complete_year"]),
        family_time_column=time["family_time_column"],
        appln_time_column=time["appln_time_column"],
        split_year=int(time["split_year"]),
        ipr_type=counting["ipr_type"],
        ip5_offices=tuple(counting["ip5_offices"]),
        top_n=int(counting["top_n"]),
        env=raw["patstat"]["env"],
        raw=raw,
        output=str(raw["output"]['directory']),
        show_plots_and_tables=bool(raw["additions"]["show_plots_and_tables"]),
        do_exploring=bool(raw["additions"]["do_exploring"]),
        present_score=_load_present_score(raw, int(time["year_min"]), int(time["year_max"])),
        future_score=_load_future_score(raw, int(time["year_min"]), int(time["year_max"])),
        quadrant=_load_quadrant(raw),
        client_fit=_load_client_fit(raw, int(time["year_min"]), int(time["year_max"])),
    )
