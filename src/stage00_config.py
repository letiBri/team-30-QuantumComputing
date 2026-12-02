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
    )
