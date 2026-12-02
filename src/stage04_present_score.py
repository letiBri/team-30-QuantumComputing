"""Present score of the leading firms in the sector.

Scores the top firms on four indicators (volume, influence, success, globalization),
tests the robustness of the ranking (random weights, bootstrap of the families)
and draws the final figures.

The same code scores two groups of firms:
  - "incumbents": top firms of the sector
  - "entrants":   firms whose first family in the sector is in cfg.split_year or later,
                  after manual harmonisation of the names and removal of false positives

All parameters come from cfg (section `present_score` of sector.yaml, plus
cfg.year_min / year_max / split_year / ipr_type / team). Nothing is hard-coded here
except the names of the indicators and the plot style.

Entry point for main.py: present_score_analysis(...)
Nothing is executed at import time: cfg, patstat and db are always passed in.
"""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import func

from src.stage02_clean import prepare_applicants
from epo.tipdata.patstat.database.models import (
    TLS201_APPLN,
    TLS202_APPLN_TITLE,
    TLS206_PERSON,
    TLS207_PERS_APPLN,
    TLS228_DOCDB_FAM_CITN,
)

# ---------------------------------------------------------------------------
# Constants not involved in config
# ---------------------------------------------------------------------------
INDICATORS = ["volume", "influence", "success", "globalization"]
GROUPS = ("incumbents", "entrants")
COHORT = ["priority_year"]       # normalise citations within the priority year

# plot style
NAVY, ORANGE, BLUE, GREY, MID, LIGHT = "#002B49", "#EF7B00", "#4F7CA3", "#4A5A6A", "#8A9AAB", "#D9E1E8"


def set_plot_style():
    """Apply the style of the present score figures (called once, not at import)."""
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                         "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})


# ---------------------------------------------------------------------------
# Containers
# ---------------------------------------------------------------------------
@dataclass
class PresentData:
    """Data shared by both groups: computed once."""
    families: pd.DataFrame        # families in the window, with fwd, fwd_norm, offices
    family_ids: list
    clean_owners: pd.DataFrame    # family x firm
    fcit: pd.DataFrame            # family citations
    national: pd.DataFrame        # national applications of the families (no WO, no kind T)
    window: tuple


@dataclass
class PresentScore:
    """Result of the scoring of one group."""
    group: str
    firms: pd.DataFrame           # indicators, score, rank (index = firm)
    short: dict                   # firm -> short name for the charts
    fam_firm: pd.DataFrame
    mc: pd.DataFrame              # robustness: random weights
    bs: pd.DataFrame              # robustness: bootstrap of the families
    weights: dict
    method: str
    rrf_c: int
    window: tuple
    citation_window: int
    min_families: int
    n_firms: int
    env: str
    sector_name: str
    n_draws: int
    n_boot: int
    seed: int
    focus: dict = None            # entrants only: firm -> "communication / security" / "computing / other"
    split_year: int = None        # entrants only
    excluded: list = None         # entrants only

    @property
    def top(self):
        return list(self.firms.index)


# ---------------------------------------------------------------------------
# Helper functions on the data
# ---------------------------------------------------------------------------
def per_firm(fam_firm, families, column, top, how="mean"):
    """Aggregate a column of `families` over the families of each scored firm."""
    table = fam_firm.merge(families[["docdb_family_id", column]], on="docdb_family_id")
    return table.groupby("firm")[column].agg(how).reindex(top).rename(column)


def forward_citations(fcit, families, w, last_year):
    """Citations received within w years of the first publication; missing if the window is not complete."""
    counts = fcit[fcit.lag.between(0, w)].groupby("cited_family").citing_family.nunique()
    fwd = families.docdb_family_id.map(counts).fillna(0)
    complete = families.first_publn_year + w <= last_year
    return fwd.where(complete)


def normalise_by_cohort(values, families, cohort=COHORT):
    """Each family's value divided by the mean of the families with the same priority year."""
    mean_cohort = values.groupby([families[c] for c in cohort]).transform("mean")
    return (values / mean_cohort).where(mean_cohort > 0, 0.0).where(values.notna())


def combine(table, weights, method, c=None):
    """One score per firm, higher = better.
    'mean' and 'geo': 100 = average firm. 'rrf': 100 = first everywhere (c = constant of RRF)."""
    w = pd.Series(weights, dtype=float)
    w = w / w.sum()
    t = table[w.index]
    if method == "mean":
        return 100 * (t / t.mean() * w).sum(axis=1)
    if method == "geo":
        ratio = (t / t.mean()).clip(lower=1e-3)                  # the product needs positive values
        return 100 * np.exp((np.log(ratio) * w).sum(axis=1))
    if method == "rrf":
        if c is None:
            raise ValueError("method 'rrf' needs the constant c")
        pos = t.rank(ascending=False, method="min")              # 1 = best on each indicator
        return 100 * (w * (c + 1) / (c + pos)).sum(axis=1)
    raise ValueError("method must be 'mean', 'geo' or 'rrf'")


def final_rank(scores):
    """From scores to the ranking: 1 = best firm."""
    return scores.rank(ascending=False, method="min").astype(int)


# ---------------------------------------------------------------------------
# Data loading (shared by incumbents and entrants)
# ---------------------------------------------------------------------------
def load_present_data(db, patstat, cfg, sector_ids):
    """Families of the sector in the window, their owners, citations and national applications."""
    ps = cfg.present_score
    year_min, year_max, ipr_type = cfg.year_min, cfg.year_max, cfg.ipr_type
    in_sector = TLS201_APPLN.docdb_family_id.in_(sector_ids.subquery().select())

    # families: priority year and first publication year
    q_apps = (
        db.query(TLS201_APPLN.appln_id, TLS201_APPLN.docdb_family_id,
                 TLS201_APPLN.earliest_filing_year, TLS201_APPLN.earliest_publn_year,
                 TLS201_APPLN.granted)
        .filter(in_sector)
        .filter(TLS201_APPLN.earliest_filing_year.between(year_min, year_max))
        .filter(TLS201_APPLN.ipr_type == ipr_type)
    )
    apps_all = patstat.df(q_apps).drop_duplicates("appln_id")
    families_all = (
        apps_all.groupby("docdb_family_id")
                .agg(priority_year=("earliest_filing_year", "min"),
                     first_publn_year=("earliest_publn_year", "min"))
                .reset_index()
    )
    families = families_all[families_all.priority_year.between(*ps.window)].copy()
    family_ids = [int(f) for f in families.docdb_family_id]

    # owners of the families
    family_year = func.min(TLS201_APPLN.earliest_filing_year)
    families_sql = (
        db.query(TLS201_APPLN.docdb_family_id.label("unit_id"), family_year.label("year"))
        .filter(TLS201_APPLN.ipr_type == ipr_type, in_sector)
        .group_by(TLS201_APPLN.docdb_family_id)
        .having(family_year.between(year_min, year_max))
        .subquery()
    )
    q_sector = (
        db.query(families_sql.c.unit_id, families_sql.c.year,
                 TLS206_PERSON.psn_id, TLS206_PERSON.psn_name, TLS206_PERSON.psn_sector,
                 func.trim(TLS206_PERSON.person_ctry_code).label("ctry"))
        .select_from(families_sql)
        .join(TLS201_APPLN, TLS201_APPLN.docdb_family_id == families_sql.c.unit_id)
        .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
        .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
        .filter(TLS207_PERS_APPLN.applt_seq_nr > 0)
        .distinct()
    )
    raw_sector = patstat.df(q_sector)
    clean_owners = prepare_applicants(raw_sector, use_aliases=True, link=True)
    clean_owners = clean_owners.rename(columns={"unit_id": "docdb_family_id", "applicant": "firm"})
    clean_owners = clean_owners[clean_owners["type"] == "firm"].copy()      # only firms

    # citations between families
    fcit = get_family_citations(db, patstat, family_ids, families)
    families["fwd"] = forward_citations(fcit, families, ps.citation_window, ps.citations_last_year)
    families["fwd_norm"] = normalise_by_cohort(families["fwd"], families)

    # national applications: exclude PCT requests (WO) and translations of EP patents (kind T)
    q = (
        db.query(TLS201_APPLN.appln_id, TLS201_APPLN.docdb_family_id, TLS201_APPLN.appln_auth,
                 TLS201_APPLN.appln_kind, TLS201_APPLN.granted)
        .filter(TLS201_APPLN.docdb_family_id.in_(family_ids))
        .filter(TLS201_APPLN.ipr_type == ipr_type)
    )
    members = patstat.df(q).drop_duplicates("appln_id")
    national = members[(members.appln_auth != "WO") & (members.appln_kind != "T")]
    families["offices"] = (families.docdb_family_id
                           .map(national.groupby("docdb_family_id").appln_auth.nunique()).fillna(1))

    return PresentData(families=families, family_ids=family_ids, clean_owners=clean_owners,
                       fcit=fcit, national=national, window=ps.window)


def get_family_citations(db, patstat, family_ids, families):
    """Citations received by the families, with the lag in years between the two first publications."""
    q = db.query(
        TLS228_DOCDB_FAM_CITN.docdb_family_id.label("citing_family"),
        TLS228_DOCDB_FAM_CITN.cited_docdb_family_id.label("cited_family"),
    ).filter(TLS228_DOCDB_FAM_CITN.cited_docdb_family_id.in_(family_ids))
    fcit = patstat.df(q)
    fcit = fcit[fcit.citing_family != fcit.cited_family]

    q_cit = (
        db.query(TLS201_APPLN.docdb_family_id, func.min(TLS201_APPLN.earliest_publn_year).label("year"))
        .filter(TLS201_APPLN.docdb_family_id.in_([int(f) for f in fcit.citing_family.unique()]))
        .filter(TLS201_APPLN.earliest_publn_year < 9999)
        .group_by(TLS201_APPLN.docdb_family_id)
    )
    fcit["citing_year"] = fcit.citing_family.map(patstat.df(q_cit).set_index("docdb_family_id").year)
    fcit["cited_year"] = fcit.cited_family.map(families.set_index("docdb_family_id").first_publn_year)
    fcit["lag"] = fcit.citing_year - fcit.cited_year
    return fcit


# ---------------------------------------------------------------------------
# Selection of the firms
# ---------------------------------------------------------------------------
def harmonise_entrant_owners(clean_owners, ps):
    """Remove non-firms and false positives, merge the manual name variants (ps = cfg.present_score)."""
    drop = set(ps.non_firms) | set(ps.false_positives)
    owners = clean_owners[~clean_owners["firm"].isin(drop)].copy()
    owners["firm"] = owners["firm"].replace(ps.firm_aliases)
    return owners


def firm_status(clean_owners, split_year):
    """First/last year in the sector of each firm and incumbent vs entrant status."""
    by_firm = clean_owners.groupby("firm")
    history = pd.DataFrame({
        "first year in the sector": by_firm["year"].min(),
        "last year in the sector": by_firm["year"].max(),
        "families in the sector": by_firm["docdb_family_id"].nunique(),
    })
    history["status"] = np.where(history["first year in the sector"] < split_year, "incumbent", "entrant")
    return history


def select_top_firms(fam_firm, n_firms, min_families, only_firms=None):
    """Top firms by number of families. Returns (n_families, top, short names)."""
    sub = fam_firm if only_firms is None else fam_firm[fam_firm["firm"].isin(only_firms)]
    n_families = sub.groupby("firm")["docdb_family_id"].nunique().sort_values(ascending=False)
    top = list(n_families[n_families >= min_families].head(n_firms).index)
    short = {f: (f.title()[:28] if len(f) > 5 else f) for f in top}
    return n_families, top, short


def classify_focus(db, patstat, fam_firm, top, threshold, pattern):
    """Label each firm 'communication / security' or 'computing / other' from the titles of its families."""
    ids = [int(f) for f in fam_firm[fam_firm.firm.isin(top)].docdb_family_id.unique()]
    q = (db.query(TLS201_APPLN.docdb_family_id, TLS202_APPLN_TITLE.appln_title)
           .join(TLS202_APPLN_TITLE, TLS202_APPLN_TITLE.appln_id == TLS201_APPLN.appln_id)
           .filter(TLS201_APPLN.docdb_family_id.in_(ids)))
    t = patstat.df(q).drop_duplicates("docdb_family_id").merge(
        fam_firm[["docdb_family_id", "firm"]].drop_duplicates(), on="docdb_family_id")
    t = t[t.firm.isin(top)]
    t["communication"] = t.appln_title.str.contains(pattern, case=False, na=False)
    share_comm = t.groupby("firm").communication.mean()
    return {f: ("communication / security" if share_comm.get(f, 0) >= threshold else "computing / other")
            for f in top}


# ---------------------------------------------------------------------------
# Indicators, score, robustness
# ---------------------------------------------------------------------------
def compute_indicators(data, fam_firm, n_families, top):
    """Table firms x [families, volume, influence, success, globalization]."""
    fam_firm_top = fam_firm[fam_firm.firm.isin(top)]
    volume = (n_families / len(data.family_ids)).reindex(top).rename("volume")
    influence = per_firm(fam_firm_top, data.families, "fwd_norm", top).rename("influence")
    globalization = per_firm(fam_firm_top, data.families, "offices", top).rename("globalization")

    global_apps = data.national.merge(fam_firm_top, on="docdb_family_id")
    success = (global_apps.groupby("firm").granted.apply(lambda s: (s == "Y").mean())
               .reindex(top).rename("success"))

    return pd.concat([n_families.reindex(top).rename("families"),
                      volume, influence, success, globalization], axis=1)


def random_weight_robustness(firms, method, rrf_c, rng, n_draws):
    """Rank of each firm under random weights (Dirichlet draws)."""
    draws = rng.dirichlet(np.ones(len(INDICATORS)), size=n_draws)
    mc_ranks = pd.DataFrame([final_rank(combine(firms, dict(zip(INDICATORS, d)), method, rrf_c))
                             for d in draws])
    return pd.DataFrame({
        "our rank": firms["rank"],
        "median rank": mc_ranks.median(),
        "rank 5%": mc_ranks.quantile(0.05),
        "rank 95%": mc_ranks.quantile(0.95),
        "P(first)": (mc_ranks == 1).mean(),
        "P(top 3)": (mc_ranks <= 3).mean(),
    }).sort_values("our rank")


def bootstrap_robustness(firms, data, fam_firm, weights, method, rrf_c, rng, n_boot):
    """Rank of each firm when its families are resampled with replacement."""
    top = list(firms.index)
    fam_stats = data.families.set_index("docdb_family_id")[["fwd_norm", "offices"]]
    app_stats = (data.national.assign(g=(data.national.granted == "Y").astype(int))
                     .groupby("docdb_family_id").agg(apps=("appln_id", "size"), granted=("g", "sum")))
    per = (fam_firm[fam_firm.firm.isin(top)][["docdb_family_id", "firm"]]
           .join(fam_stats, on="docdb_family_id").join(app_stats, on="docdb_family_id"))
    per[["apps", "granted"]] = per[["apps", "granted"]].fillna(0)

    boot = {"influence": [], "globalization": [], "success": []}
    for f in top:                                          # columns in the order of `top`, like the rows of `firms`
        g = per[per.firm == f]
        idx = rng.integers(0, len(g), size=(n_boot, len(g)))
        boot["influence"].append(np.nanmean(g.fwd_norm.values[idx], axis=1))
        boot["globalization"].append(g.offices.values[idx].mean(axis=1))
        boot["success"].append(g.granted.values[idx].sum(axis=1) / np.maximum(g.apps.values[idx].sum(axis=1), 1))
    boot = {k: np.column_stack(v) for k, v in boot.items()}   # each: n_boot x firms

    boot_ranks = []
    for b in range(n_boot):
        table = firms[INDICATORS].copy()
        for k in boot:
            table[k] = boot[k][b]
        boot_ranks.append(final_rank(combine(table, weights, method, rrf_c)))
    boot_ranks = pd.DataFrame(boot_ranks)

    return pd.DataFrame({
        "our rank": firms["rank"],
        "median rank": boot_ranks.median(),
        "rank 5%": boot_ranks.quantile(0.05),
        "rank 95%": boot_ranks.quantile(0.95),
        "P(top 3)": (boot_ranks <= 3).mean(),
    }).sort_values("our rank")


def compute_present_score(cfg, data, group):
    """Score one group of firms ('incumbents' or 'entrants'). Returns a PresentScore."""
    if group not in GROUPS:
        raise ValueError(f"group must be one of {GROUPS}")
    ps = cfg.present_score
    n_firms = ps.n_firms[group]

    if group == "entrants":
        owners = harmonise_entrant_owners(data.clean_owners, ps)
        history = firm_status(owners, cfg.split_year)
        only_firms = history.index[history["status"] == "entrant"]
    else:
        owners, only_firms = data.clean_owners, None

    fam_firm = owners[owners.docdb_family_id.isin(data.family_ids)].copy()
    n_families, top, short = select_top_firms(fam_firm, n_firms, ps.min_families, only_firms)

    firms = compute_indicators(data, fam_firm, n_families, top)
    rrf_c = len(top)                                    # the constant c of RRF: the number of firms
    firms["score"] = combine(firms, ps.weights, ps.method, rrf_c)
    firms["rank"] = final_rank(firms.score)

    seed = cfg.team                                     # fixed seed (team number): the result is reproducible
    rng = np.random.default_rng(seed)
    mc = random_weight_robustness(firms, ps.method, rrf_c, rng, ps.n_draws)
    bs = bootstrap_robustness(firms, data, fam_firm, ps.weights, ps.method, rrf_c, rng, ps.n_boot)

    return PresentScore(
        group=group, firms=firms, short=short, fam_firm=fam_firm, mc=mc, bs=bs,
        weights=ps.weights, method=ps.method, rrf_c=rrf_c, window=data.window,
        citation_window=ps.citation_window, min_families=ps.min_families, n_firms=n_firms,
        env=cfg.env, sector_name=cfg.sector_name,
        n_draws=ps.n_draws, n_boot=ps.n_boot, seed=seed,
        split_year=cfg.split_year if group == "entrants" else None,
        excluded=sorted(set(ps.non_firms) | set(ps.false_positives)) if group == "entrants" else None,
    )


def combine_present_scores(inc, ent):
    """Score incumbents and entrants together (with and without the volume indicator)."""
    joint = pd.concat([
        inc.firms[["families"] + INDICATORS].assign(short_name=[inc.short[f] for f in inc.firms.index], group="incumbent"),
        ent.firms[["families"] + INDICATORS].assign(short_name=[ent.short[f] for f in ent.firms.index], group="entrant"),
    ])
    c_joint = len(joint)
    no_volume = {k: v for k, v in inc.weights.items() if k != "volume"}

    joint["joint score"] = combine(joint, inc.weights, inc.method, c_joint)
    joint["joint rank"] = final_rank(joint["joint score"])
    joint["joint score, no volume"] = combine(joint, no_volume, inc.method, c_joint)
    joint["joint rank, no volume"] = final_rank(joint["joint score, no volume"])
    joint["rank in own group"] = pd.concat([inc.firms["rank"], ent.firms["rank"]])
    return joint, c_joint


# ---------------------------------------------------------------------------
# Saving tables
# ---------------------------------------------------------------------------
def save_present_score(res, tables_dir):
    """Save the score table, the robustness table and the design of the analysis."""
    tables_dir = Path(tables_dir)

    present = res.firms.copy()
    present.insert(0, "short_name", [res.short[f] for f in present.index])
    if res.focus is not None:
        present.insert(1, "focus", pd.Series(res.focus))
    present.sort_values("rank").to_csv(tables_dir / f"present_score_{res.group}.csv")

    robustness = pd.concat([res.mc.add_prefix("weights: "),
                            res.bs.drop(columns="our rank").add_prefix("families: ")], axis=1)
    robustness.sort_values("weights: our rank").to_csv(tables_dir / f"present_score_robustness_{res.group}.csv")

    design = {"env": res.env, "window": list(res.window), "n_firms": res.n_firms,
              "min_families": res.min_families,
              "indicators": {"volume": "share of the sector's families in the window",
                             "influence": f"forward citations within {res.citation_window} years / mean of the same priority year",
                             "success": "granted / national applications (no WO, no kind T), all offices",
                             "globalization": "mean distinct offices per family (no WO, no kind T)"},
              "weights": res.weights, "method": res.method, "rrf_c": res.rrf_c,
              "robustness": {"random_weight_draws": res.n_draws, "bootstrap_resamples": res.n_boot,
                             "seed": res.seed}}
    if res.group == "entrants":
        design = {"population": f"entrants: first family in the sector in {res.split_year} or later",
                  **design, "excluded": res.excluded}
    (tables_dir / f"present_score_design_{res.group}.json").write_text(json.dumps(design, indent=2))


def save_joint_score(joint, c_joint, res, tables_dir):
    tables_dir = Path(tables_dir)
    joint.to_csv(tables_dir / "present_score_joint.csv")
    design = {"weights": res.weights,
              "weights_no_volume": {k: v for k, v in res.weights.items() if k != "volume"},
              "method": res.method, "rrf_c_joint": c_joint}
    (tables_dir / "present_score_design_joint.json").write_text(json.dumps(design, indent=2))


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _finish_figure(fig, path, show):
    """Layout, save and show (or close) a figure."""
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def plot_leaderboard(res, fig_dir, show_plots_and_tables):
    """Position of each firm on each indicator."""
    top = res.top
    shown = res.firms[INDICATORS].rank(ascending=False, method="first")   # ties split only for the drawing
    colour = {f: plt.cm.tab20(2 * k % 20 + 1) for k, f in enumerate(top)}

    fig, ax = plt.subplots(figsize=(11, 0.5 * len(top) + 1.2))
    for f in top:
        ax.plot(range(len(INDICATORS)), shown.loc[f, INDICATORS], color=colour[f], lw=1.2, alpha=0.7, zorder=1)
        for j, k in enumerate(INDICATORS):
            ax.text(j, shown.loc[f, k], res.short[f], ha="center", va="center", fontsize=8.5, color=NAVY,
                    zorder=2, bbox=dict(boxstyle="round,pad=0.3", fc=colour[f], ec="none"))
    ax.set_xlim(-0.6, len(INDICATORS) - 0.4)
    ax.set_ylim(len(top) + 0.6, 0.4)
    ax.set_xticks(range(len(INDICATORS)), [k.capitalize() for k in INDICATORS], fontsize=11)
    ax.xaxis.tick_top()
    ax.set_yticks(range(1, len(top) + 1))
    ax.set_ylabel("position (1 = best)")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Leaderboard: the position of each firm on each indicator", pad=28)
    _finish_figure(fig, Path(fig_dir) / f"fig_leaderboard_{res.group}.png", show_plots_and_tables)


def plot_rank_uncertainty(res, fig_dir, show_plots_and_tables):
    """5th-95th percentile of the rank of each firm under random weights and resampled families."""
    order = res.firms.sort_values("rank").index
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(order) + 1.4))
    for y, f in enumerate(order):
        ax.plot([res.mc.loc[f, "rank 5%"], res.mc.loc[f, "rank 95%"]], [y - 0.13] * 2, color=ORANGE, lw=5,
                alpha=0.8, solid_capstyle="round", label="random weights" if y == 0 else None)
        ax.plot([res.bs.loc[f, "rank 5%"], res.bs.loc[f, "rank 95%"]], [y + 0.13] * 2, color=BLUE, lw=5,
                alpha=0.8, solid_capstyle="round", label="resampled families" if y == 0 else None)
        ax.scatter(res.firms.loc[f, "rank"], y, color=NAVY, zorder=3, s=45, label="our rank" if y == 0 else None)
    ax.set_yticks(range(len(order)), [res.short[f] for f in order])
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.set_xticks(range(1, len(res.top) + 1))
    ax.set_xlabel("rank (1 = best); bars from the 5th to the 95th percentile")
    ax.legend(frameon=False, fontsize=9, loc="center left", bbox_to_anchor=(1.0, 0.5))
    ax.set_title("How certain is each position?")
    _finish_figure(fig, Path(fig_dir) / f"fig_rank_uncertainty_{res.group}.png", show_plots_and_tables)


def plot_present_score(res, fig_dir, show_plots_and_tables):
    """Final present score of the firms of one group (entrants are coloured by focus)."""
    final = res.firms.sort_values("score")
    if res.focus is not None:
        colors = [NAVY if res.focus[f].startswith("computing") else MID for f in final.index]
    else:
        colors = NAVY

    fig, ax = plt.subplots(figsize=(10, 0.45 * len(final) + 1.4))
    ax.barh([res.short[f] for f in final.index], final.score, color=colors)
    for y, f in enumerate(final.index):
        ax.text(final.loc[f, "score"], y,
                f"  #{final.loc[f, 'rank']}  (90% of resamples: "
                f"#{res.bs.loc[f, 'rank 5%']:.0f}-#{res.bs.loc[f, 'rank 95%']:.0f})",
                va="center", fontsize=9, color=GREY)
    ax.set_xlim(0, final.score.max() * 1.45)
    ax.set_xlabel(f"present score ({res.method})")
    if res.focus is not None:
        ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=NAVY), plt.Rectangle((0, 0), 1, 1, color=MID)],
                  labels=["computing / other", "communication / security"], frameon=False, loc="lower right")
    ax.set_title(f"Present score of the top {len(final)} {res.group}, "
                 f"{res.sector_name} {res.window[0]}-{res.window[1]}")
    _finish_figure(fig, Path(fig_dir) / f"fig_present_score_{res.group}.png", show_plots_and_tables)


def plot_joint_score(joint, c_joint, method, fig_dir, show_plots_and_tables):
    """Incumbents and entrants together: with our weights and without volume."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 0.36 * len(joint) + 1.6))
    for ax, col, title in [(axes[0], "joint score", "with our weights"),
                           (axes[1], "joint score, no volume", "without volume")]:
        s = joint.sort_values(col)
        ax.barh(s.short_name, s[col], color=[NAVY if g == "incumbent" else ORANGE for g in s.group])
        for y, x in enumerate(s[col]):
            ax.text(x, y, f" {x:.0f}", va="center", fontsize=8, color=GREY)
        ax.set_xlim(0, joint[col].max() * 1.12)
        ax.set_xlabel(f"joint present score ({method}, c = {c_joint})")
        ax.set_title(f"Entrants and incumbents together, {title}")
    axes[1].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=NAVY), plt.Rectangle((0, 0), 1, 1, color=ORANGE)],
                   labels=["incumbent", "entrant"], frameon=False, loc="lower right")
    _finish_figure(fig, Path(fig_dir) / "fig_present_score_joint.png", show_plots_and_tables)


# ---------------------------------------------------------------------------
# main present score function
# ---------------------------------------------------------------------------
def present_score(cfg, patstat, db, sector_ids, show_plots_and_tables):
    """Run the whole present score: incumbents, entrants and the joint ranking.

    Saves tables to <output>/tables and figures to <output>/figures.
    Returns (results, joint) where results = {"incumbents": PresentScore, "entrants": PresentScore}.
    """
    ps = cfg.present_score
    output_dir = Path(cfg.output)
    tables_dir, fig_dir = output_dir / "tables", output_dir / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    set_plot_style()

    data = load_present_data(db, patstat, cfg, sector_ids)

    results = {}
    for group in GROUPS:
        res = compute_present_score(cfg, data, group)
        if group == "entrants":
            res.focus = classify_focus(db, patstat, res.fam_firm, res.top, ps.focus_threshold, ps.comm_pattern)
        save_present_score(res, tables_dir)
        plot_leaderboard(res, fig_dir, show_plots_and_tables)
        plot_rank_uncertainty(res, fig_dir, show_plots_and_tables)
        plot_present_score(res, fig_dir, show_plots_and_tables)
        results[group] = res

    joint, c_joint = combine_present_scores(results["incumbents"], results["entrants"])
    save_joint_score(joint, c_joint, results["incumbents"], tables_dir)
    plot_joint_score(joint, c_joint, ps.method, fig_dir, show_plots_and_tables)

    print("-" * 42)
    print("Present score data and plots saved to", output_dir.resolve())
    print("-" * 42)
    
    return results, joint