"""Future score of the firms of the Magic Quadrant (Step 4).

Two parts, as in the notebooks:

  1. patent level (notebooks/STEP4_future_score_influence.ipynb):
     the feature table of every family of the sector, the two targets
     (highly cited within `horizon` years, granted) and the two final models,
     trained with the frozen configurations of sector.yaml. The model search of
     the notebook is not repeated here: it is exploration, its result is the config.
  2. firm level (notebooks/STEP4_future_score_firms.ipynb):
     the prediction-based score (probabilities aggregated per firm), the
     rule-based recipe, the backtest at the end of 2018 against simple baselines,
     and the future score used on the x axis of the quadrant.

All parameters come from cfg.future_score (and cfg.present_score for the
harmonisation of the firm names). Nothing is executed at import time, and the
PATSTAT models are imported inside the functions that query, so the pure scoring
functions can be imported and tested anywhere.

Entry point for main.py: future_score(...)
"""
from dataclasses import dataclass, field
from itertools import combinations
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import func

# ---------------------------------------------------------------------------
# Constants not involved in config
# ---------------------------------------------------------------------------
TARGETS = {"influence": "y_influence", "success": "y_success"}
AGGREGATIONS = ["mean", "sum", "top_decile", "top3"]
INGREDIENTS = ["novelty", "science", "hot_subfields", "originality"]
OUTCOME = "OUTCOME: share highly cited"
ACADEMIC = "UNIVERSITY|GOV NON-PROFIT"     # psn_sector values that mark an academic applicant

NAVY, ORANGE, BLUE, GREY, MID, LIGHT = "#002B49", "#EF7B00", "#4F7CA3", "#4A5A6A", "#8A9AAB", "#D9E1E8"


def set_plot_style():
    """Same style as the present score figures."""
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                         "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})


# ---------------------------------------------------------------------------
# Containers
# ---------------------------------------------------------------------------
@dataclass
class FutureResult:
    """Everything the next stages need."""
    feat: pd.DataFrame                 # one row per family: features, targets, role
    fam_cpc: pd.DataFrame              # family x CPC main group
    scores: dict                       # target -> family scores (p_validation, p_production)
    fam_firm: pd.DataFrame             # family x harmonised firm, with priority year
    future: pd.DataFrame               # one row per firm of the quadrant
    backtest: pd.DataFrame             # one row per score
    rules: pd.DataFrame = field(default=None)
    agg_influence: pd.DataFrame = field(default=None)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def query_in_chunks(patstat, make_query, ids, size=20000):
    """Run a query with a long IN (...) list in chunks and concatenate the results."""
    parts = [patstat.df(make_query(ids[i:i + size])) for i in range(0, len(ids), size)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def role_of(year, years):
    """train / validation / test / newest from the priority year, 'history' otherwise."""
    for name in ("train", "validation", "test", "newest"):
        a, b = years[name]
        if a <= year <= b:
            return name
    return "history"


def applicant_history(owner, feat, col, lag, known_until=None):
    """Mean of `col` over EARLIER families of the same applicant, and their number.

    A past family counts if it was filed at least `lag` years before this one
    (and, with known_until, if its outcome was known by then).
    """
    fa = owner.copy()
    fa["year"] = fa.docdb_family_id.map(feat.priority_year)
    fa["val"] = fa.docdb_family_id.map(feat[col])
    m = fa.merge(fa, on="key", suffixes=("", "_past"))
    m = m[m.year_past + lag <= m.year]
    if known_until is not None:
        m = m[m.year_past + lag <= known_until]
    g = m.groupby("docdb_family_id")
    return g.val_past.mean(), g.size()


# ---------------------------------------------------------------------------
# 1. Patent level: the family table
# ---------------------------------------------------------------------------
def build_family_table(cfg, patstat, db, scopes):
    """Features and targets of every family of the sector (influence notebook, sections 3-4).

    scopes: the list returned by stage02_clean.calculate_scopes (scopes[1] = sector
    families, scopes[3] = sector applications).
    Returns (feat, fam_cpc).
    """
    from epo.tipdata.patstat.database.models import (
        TLS201_APPLN, TLS206_PERSON, TLS207_PERS_APPLN, TLS211_PAT_PUBLN, TLS212_CITATION,
        TLS224_APPLN_CPC, TLS228_DOCDB_FAM_CITN,
    )
    fs = cfg.future_score
    H = fs.horizon

    df = pd.read_sql(db.query(scopes[1].sq).statement, db.bind)
    feat = df.set_index("unit_id").rename(columns={"year": "priority_year"}).copy()
    df_apps = pd.read_sql(db.query(scopes[3].sq).statement, db.bind)
    df_apps = df_apps[df_apps.docdb_family_id.isin(feat.index)]
    families = [int(f) for f in df.unit_id]
    family_of = df_apps.set_index("unit_id").docdb_family_id
    sample = [int(a) for a in df_apps.unit_id]

    feat["role"] = feat.priority_year.map(lambda y: role_of(y, fs.years))
    feat["complete"] = feat.priority_year + H <= fs.citations_last_year

    # ----- target 1: highly cited within H years -----
    q = (db.query(TLS228_DOCDB_FAM_CITN.docdb_family_id.label("citing_family"),
                  TLS228_DOCDB_FAM_CITN.cited_docdb_family_id.label("cited_family"))
         .filter(TLS228_DOCDB_FAM_CITN.cited_docdb_family_id.in_(families)))
    fcit = patstat.df(q)
    fcit = fcit[fcit.citing_family != fcit.cited_family]
    q = (db.query(TLS201_APPLN.docdb_family_id, func.min(TLS201_APPLN.earliest_publn_year).label("year"))
         .filter(TLS201_APPLN.docdb_family_id.in_([int(f) for f in fcit.citing_family.unique()]))
         .filter(TLS201_APPLN.earliest_publn_year < 9999)
         .group_by(TLS201_APPLN.docdb_family_id))
    fcit["citing_year"] = fcit.citing_family.map(patstat.df(q).set_index("docdb_family_id").year)
    fcit["lag"] = fcit.citing_year - fcit.cited_family.map(feat.priority_year)

    feat["fwd_t1"] = fcit[fcit.lag.between(0, H)].groupby("cited_family").citing_family.nunique()
    feat["fwd_t1"] = feat.fwd_t1.fillna(0).where(feat.complete)
    threshold = feat.groupby("priority_year").fwd_t1.transform(lambda s: s.quantile(1 - fs.top_share))
    feat["y_influence"] = ((feat.fwd_t1 > threshold) & (feat.fwd_t1 > 0)).astype(float).where(feat.complete)

    # ----- target 2: granted -----
    q = (db.query(TLS201_APPLN.docdb_family_id)
         .filter(TLS201_APPLN.docdb_family_id.in_(families), TLS201_APPLN.granted == "Y").distinct())
    granted = set(patstat.df(q).docdb_family_id)
    feat["y_success"] = pd.Series(feat.index.isin(granted), index=feat.index).astype(float).where(feat.complete)

    # ----- people: n_inventors, academic, applicant_ctry_known -----
    q = (db.query(TLS207_PERS_APPLN.appln_id, TLS207_PERS_APPLN.person_id, TLS207_PERS_APPLN.applt_seq_nr,
                  TLS207_PERS_APPLN.invt_seq_nr, TLS206_PERSON.psn_name, TLS206_PERSON.psn_sector,
                  TLS206_PERSON.person_ctry_code)
         .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
         .filter(TLS207_PERS_APPLN.appln_id.in_(sample)))
    people = patstat.df(q)
    people["psn_name"] = people.psn_name.str.strip()
    people["docdb_family_id"] = people.appln_id.map(family_of)
    applicants = people[people.applt_seq_nr > 0]
    inventors = people[people.invt_seq_nr > 0]

    feat["n_inventors"] = inventors.groupby("docdb_family_id").person_id.nunique()
    is_academic = applicants.psn_sector.fillna("").str.contains(ACADEMIC)
    feat["academic"] = applicants[is_academic].groupby("docdb_family_id").size().gt(0).astype(int)
    ctry = applicants.person_ctry_code.fillna("").str.strip()
    feat["applicant_ctry_known"] = feat.index.isin(applicants[ctry != ""].docdb_family_id.unique()).astype(float)

    # ----- backward citations: backward_npl, originality, originality_known -----
    q = db.query(TLS211_PAT_PUBLN.pat_publn_id, TLS211_PAT_PUBLN.appln_id).filter(TLS211_PAT_PUBLN.appln_id.in_(sample))
    pubs = patstat.df(q)
    q = (db.query(TLS212_CITATION.pat_publn_id, TLS212_CITATION.citn_origin, TLS212_CITATION.cited_pat_publn_id,
                  TLS212_CITATION.cited_npl_publn_id)
         .filter(TLS212_CITATION.pat_publn_id.in_([int(p) for p in pubs.pat_publn_id])))
    bw = patstat.df(q)
    bw = bw[~bw.citn_origin.isin(["EXA", "OPP"])]                         # what exists at publication
    bw["docdb_family_id"] = bw.pat_publn_id.map(pubs.set_index("pat_publn_id").appln_id).map(family_of)
    bw_pat = bw[bw.cited_pat_publn_id > 0]
    bw_npl = bw[bw.cited_npl_publn_id.astype(str) != "0"]
    feat["backward_npl"] = bw_npl.groupby("docdb_family_id").cited_npl_publn_id.nunique()
    feat["backward_npl"] = feat.backward_npl.fillna(0)

    def cited_cpc_query(chunk):
        return (db.query(TLS211_PAT_PUBLN.pat_publn_id.label("cited_pat_publn_id"),
                         TLS224_APPLN_CPC.cpc_class_symbol.label("cpc"))
                .join(TLS224_APPLN_CPC, TLS224_APPLN_CPC.appln_id == TLS211_PAT_PUBLN.appln_id)
                .filter(TLS211_PAT_PUBLN.pat_publn_id.in_(chunk)))

    cited_cpc = query_in_chunks(patstat, cited_cpc_query, [int(p) for p in bw_pat.cited_pat_publn_id.unique()])
    cited_cpc["subclass"] = cited_cpc.cpc.str.replace(" ", "").str[:4]
    cited_cpc = cited_cpc[["cited_pat_publn_id", "subclass"]].drop_duplicates()
    cited_cpc["weight"] = 1 / cited_cpc.groupby("cited_pat_publn_id").subclass.transform("size")
    links = bw_pat[["docdb_family_id", "cited_pat_publn_id"]].drop_duplicates().merge(cited_cpc, on="cited_pat_publn_id")
    n_cited = links.groupby("docdb_family_id").cited_pat_publn_id.nunique()
    s = links.groupby(["docdb_family_id", "subclass"]).weight.sum() / n_cited
    feat["originality"] = (1 - (s ** 2).groupby(level=0).sum()).where(n_cited >= 2)
    feat["originality_known"] = feat.originality.notna().astype(float)
    feat["originality"] = feat.originality.fillna(feat.loc[feat.role == "train", "originality"].mean())

    # ----- members: family_size_pub, first_us -----
    q = (db.query(TLS201_APPLN.appln_id, TLS201_APPLN.docdb_family_id, TLS201_APPLN.appln_auth,
                  TLS201_APPLN.appln_filing_date, TLS201_APPLN.earliest_publn_date)
         .filter(TLS201_APPLN.docdb_family_id.in_(families)))
    members = patstat.df(q).drop_duplicates("appln_id")
    for col in ["appln_filing_date", "earliest_publn_date"]:
        members[col] = pd.to_datetime(members[col], errors="coerce")
    members["t0_date"] = members.docdb_family_id.map(members.groupby("docdb_family_id").earliest_publn_date.min())
    at_t0 = members[members.appln_filing_date <= members.t0_date]
    feat["family_size_pub"] = at_t0[at_t0.appln_auth != "WO"].groupby("docdb_family_id").appln_auth.nunique()
    feat["family_size_pub"] = feat.family_size_pub.fillna(0)
    first_auth = (members.sort_values("appln_filing_date").drop_duplicates("docdb_family_id")
                  .set_index("docdb_family_id").appln_auth)
    feat["first_us"] = first_auth.eq("US").reindex(feat.index).astype(float)

    # ----- applicant history: has_hist, new_applicant -----
    owner = (applicants[["docdb_family_id", "psn_name"]].dropna().drop_duplicates()
             .rename(columns={"psn_name": "key"}))
    hist, _ = applicant_history(owner, feat, "y_influence", H)
    feat["has_hist"] = hist.reindex(feat.index).notna().astype(float)
    _, n_earlier = applicant_history(owner, feat, "y_influence", 1)
    n_earlier = n_earlier.reindex(feat.index).fillna(0)
    feat["experience"] = np.log1p(n_earlier)
    feat["new_applicant"] = (n_earlier == 0).astype(float)

    # ----- CPC: cpc_heat_rank, and the main groups for novelty in recombination -----
    q = (db.query(TLS224_APPLN_CPC.appln_id, TLS224_APPLN_CPC.cpc_class_symbol.label("symbol"))
         .filter(TLS224_APPLN_CPC.appln_id.in_(sample)))
    cpc = patstat.df(q)
    cpc["docdb_family_id"] = cpc.appln_id.map(family_of)
    cpc["maingroup"] = cpc.symbol.str.replace(" ", "").str.split("/").str[0]
    fam_cpc = cpc[["docdb_family_id", "maingroup"]].dropna().drop_duplicates()

    fsg = fam_cpc.copy()
    fsg["year"] = fsg.docdb_family_id.map(feat.priority_year)
    cnt = fsg.groupby(["maingroup", "year"]).size().rename("n").reset_index()

    def families_k_years_before(k):
        t = cnt.copy()
        t["year"] = t.year + k
        return fsg.merge(t, on=["maingroup", "year"], how="left").n.fillna(0).values

    fsg["heat"] = np.log1p(families_k_years_before(2)) - np.log1p(families_k_years_before(4))
    feat["cpc_heat"] = fsg.groupby("docdb_family_id").heat.mean()
    feat["cpc_heat_rank"] = feat.groupby("priority_year").cpc_heat.rank(pct=True)

    return feat, fam_cpc


# ---------------------------------------------------------------------------
# 1. Patent level: the two final models
# ---------------------------------------------------------------------------
def build_model(spec):
    """A fresh, unfitted model from its frozen configuration."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if spec["kind"] == "logistic_regression":
        return make_pipeline(StandardScaler(), LogisticRegression(**spec["params"], solver="liblinear", max_iter=2000))
    return HistGradientBoostingClassifier(**spec["params"], random_state=0)


def train_models(cfg, feat, models_dir):
    """Validation model (train years only) and production model (train + validation + test) for each target.

    Saves the models, their description and the probabilities of every family.
    Returns {target: DataFrame with p_validation, p_production}.
    """
    fs = cfg.future_score
    scores = {}
    for target, label in TARGETS.items():
        spec = fs.models[target]
        cols = spec["features"]
        out = Path(models_dir) / target
        out.mkdir(parents=True, exist_ok=True)

        fitted = {}
        for name, roles in [("model_validation", ["train"]), ("model_production", ["train", "validation", "test"])]:
            d = feat[feat.role.isin(roles) & feat[label].notna()]
            model = build_model(spec).fit(d[cols].fillna(0), d[label].astype(int))
            fitted[name] = (model, d)
            joblib.dump({"model": model, "features": cols, "params": spec["params"],
                         "train_years": (int(d.priority_year.min()), int(d.priority_year.max())),
                         "n_train": int(len(d)), "missing_values": "fillna(0) before scoring"},
                        out / f"{name}.joblib")

        X_all = feat[cols].fillna(0)
        s = feat[["priority_year", "role", label]].copy()
        s["p_validation"] = fitted["model_validation"][0].predict_proba(X_all)[:, 1]
        s["p_production"] = fitted["model_production"][0].predict_proba(X_all)[:, 1]
        s.to_parquet(out / "family_scores.parquet")
        (out / "model_info.json").write_text(json.dumps({
            "features": cols, "params": spec["params"],
            "validation_model_train_years": [int(fitted["model_validation"][1].priority_year.min()),
                                             int(fitted["model_validation"][1].priority_year.max())],
            "production_model_train_years": [int(fitted["model_production"][1].priority_year.min()),
                                             int(fitted["model_production"][1].priority_year.max())],
        }, indent=2))
        scores[target] = s
    return scores


# ---------------------------------------------------------------------------
# 2. Firm level
# ---------------------------------------------------------------------------
def firm_families(cfg, raw_sector):
    """Harmonised firm of each family (family x firm, with the priority year), as in Steps 3 and 4."""
    from src.stage02_clean import prepare_applicants

    ps = cfg.present_score
    owners = (prepare_applicants(raw_sector, use_aliases=True, link=True)
              .rename(columns={"unit_id": "docdb_family_id", "applicant": "firm"}))
    owners = owners[(owners["type"] == "firm")
                    & ~owners.firm.isin(set(ps.non_firms) | set(ps.false_positives))].copy()
    owners["firm"] = owners.firm.replace(ps.firm_aliases)
    return owners[["docdb_family_id", "firm", "year"]].drop_duplicates(["docdb_family_id", "firm"])


def aggregate(table, col, decile_threshold):
    """Firm-level aggregations of a family-level probability."""
    g = table.groupby("firm")[col]
    return pd.DataFrame({
        "families": g.size(),
        "mean": g.mean(),
        "sum": g.sum(),
        "top_decile": g.apply(lambda s: (s >= decile_threshold).mean()),
        "top3": g.apply(lambda s: s.nlargest(3).mean()),
    })


def add_rule_ingredients(feat, fam_cpc, burn_in):
    """Family-level ingredients of the rule-based recipe (in place): new_pair, new_pair_far,
    cites_science, originality_defined."""
    tech = fam_cpc.copy()
    tech["number"] = pd.to_numeric(tech.maingroup.str[4:], errors="coerce")
    tech = tech[tech.number < 2000]                                      # no indexing codes
    tech["section"] = tech.maingroup.str[0]
    tech["year"] = tech.docdb_family_id.map(feat.priority_year)
    tech = tech.dropna(subset=["year"])

    groups = tech.drop_duplicates(["docdb_family_id", "maingroup"]).groupby("docdb_family_id")[["maingroup", "section"]]
    pairs = pd.DataFrame([(f, a[0], b[0], a[1] != b[1]) for f, g in groups for a, b in
                          combinations(sorted(zip(g.maingroup, g.section)), 2)],
                         columns=["docdb_family_id", "a", "b", "far"])
    pairs["year"] = pairs.docdb_family_id.map(feat.priority_year)
    pairs["first_year"] = pairs.groupby(["a", "b"]).year.transform("min")
    new_pairs = pairs[(pairs.year == pairs.first_year) & (pairs.year >= burn_in)]

    feat["new_pair"] = feat.index.isin(new_pairs.docdb_family_id).astype(float)
    feat["new_pair_far"] = feat.index.isin(new_pairs[new_pairs.far].docdb_family_id).astype(float)
    feat["cites_science"] = (feat.backward_npl > 0).astype(float)
    feat["originality_defined"] = feat.originality.where(feat.originality_known == 1)
    return feat


def rule_table(feat, fam_owner, years):
    """Rule-based ingredients for each firm, on its families with priority in `years`."""
    t = fam_owner[fam_owner.year.between(*years)].merge(
        feat[["new_pair", "cites_science", "cpc_heat_rank", "originality_defined"]],
        left_on="docdb_family_id", right_index=True)
    g = t.groupby("firm")
    return pd.DataFrame({"families": g.size(), "novelty": g.new_pair.mean(), "science": g.cites_science.mean(),
                         "hot_subfields": g.cpc_heat_rank.mean(), "originality": g.originality_defined.mean()})


def rrf(table, weights, c=None):
    """Reciprocal Rank Fusion, as in Step 3: 100 = first on every ingredient."""
    w = pd.Series(weights, dtype=float)
    w = w / w.sum()
    c = len(table) if c is None else c
    pos = table[w.index].rank(ascending=False, method="min")
    return 100 * (w * (c + 1) / (c + pos)).fillna(0).sum(axis=1)


def ratio_mean(table, weights):
    """Weighted mean of the ratios to the average firm (Tutorial 5, 5.2): 100 = average firm."""
    w = pd.Series(weights, dtype=float)
    w = w / w.sum()
    t = table[w.index]
    return 100 * (t / t.mean()).fillna(0).mul(w).sum(axis=1)


def combine_rules(table, weights, how):
    """The rule-based score with the combination chosen in sector.yaml."""
    return ratio_mean(table, weights) if how == "mean" else rrf(table.fillna(0), weights)


def spearman(a, b):
    return pd.Series(a).rank().corr(pd.Series(b).rank())


def precision_at(score, outcome, k=10):
    """Share of the k firms with the best score that are among the k with the best outcome."""
    top_s = set(score.sort_values(ascending=False).index[:k])
    top_o = set(outcome.sort_values(ascending=False).index[:k])
    return len(top_s & top_o) / k


def evaluate(score, outcome, rng, n_boot=1000, k=10):
    """Spearman with a bootstrap interval over firms, and precision@k."""
    d = pd.DataFrame({"s": score, "o": outcome}).dropna()
    rho, p_k = spearman(d.s, d.o), precision_at(d.s, d.o, k)
    boots = []
    for _ in range(n_boot):
        b = d.iloc[rng.integers(0, len(d), len(d))]
        boots.append(spearman(b.s.values, b.o.values))
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    return {"firms": len(d), "Spearman": rho, "95% CI": f"[{lo:.2f}, {hi:.2f}]", f"precision@{k}": p_k}


def run_backtest(cfg, feat, fam_firm, scores):
    """Every score computed at the end of the scored window, against what happened in the outcome window.

    Firms: all the firms of the sector with at least `min_families` families in both windows.
    Returns (backtest table, firm-level table of the backtest).
    """
    fs = cfg.future_score
    bt_cfg = fs.backtest
    scored, outcome, past = bt_cfg["scored"], bt_cfg["outcome"], bt_cfg["past"]
    k, n_min = bt_cfg["top_k"], bt_cfg["min_families"]

    own = fam_firm[fam_firm.docdb_family_id.isin(feat.index)].copy()
    n_s = own[own.year.between(*scored)].groupby("firm").docdb_family_id.nunique()
    n_o = own[own.year.between(*outcome)].groupby("firm").docdb_family_id.nunique()
    bt_firms = sorted(set(n_s[n_s >= n_min].index) & set(n_o[n_o >= n_min].index))

    own = own.join(feat[["y_influence"]], on="docdb_family_id")
    pv = pd.DataFrame({"p_influence": scores["influence"].p_validation, "p_success": scores["success"].p_validation})
    own = own.join(pv, on="docdb_family_id")

    at_t = own[own.firm.isin(bt_firms) & own.year.between(*scored)]
    thr_t = pv[feat.reindex(pv.index).priority_year.between(*scored)].quantile(fs.top_decile)

    bt = pd.DataFrame(index=bt_firms)
    inf_t = aggregate(at_t, "p_influence", thr_t.p_influence)
    for a in AGGREGATIONS:
        bt[f"pred: {a}"] = inf_t[a]
    bt["pred: success mean"] = at_t.groupby("firm").p_success.mean()
    rules_t = rule_table(feat, own[own.firm.isin(bt_firms)], scored)
    bt["rule (RRF)"] = rrf(rules_t.fillna(0), fs.rule_weights)
    bt["rule (mean)"] = ratio_mean(rules_t, fs.rule_weights)
    bt["baseline: patent count"] = n_s.reindex(bt_firms)
    bt["baseline: past influence"] = own[own.year.between(*past)].groupby("firm").y_influence.mean().reindex(bt_firms)

    later = own[own.firm.isin(bt_firms) & own.year.between(*outcome)].groupby("firm")
    bt[OUTCOME] = later.y_influence.mean()
    bt["OUTCOME: highly cited families"] = later.y_influence.sum()

    rng = np.random.default_rng(bt_cfg["seed"])
    score_cols = [c for c in bt.columns if not c.startswith("OUTCOME")]
    rows = {c: evaluate(bt[c], bt[OUTCOME], rng, bt_cfg["n_boot"], k) for c in score_cols}
    rand = [precision_at(pd.Series(rng.permutation(len(bt)), index=bt.index), bt[OUTCOME], k) for _ in range(2000)]
    rows["baseline: random"] = {"firms": len(bt), "Spearman": 0.0, "95% CI": "-", f"precision@{k}": float(np.mean(rand))}
    backtest = pd.DataFrame(rows).T
    backtest["Spearman"] = backtest.Spearman.astype(float).round(2)
    backtest[f"precision@{k}"] = backtest[f"precision@{k}"].astype(float).round(2)
    return backtest, bt


def compute_future_score(cfg, feat, fam_firm, scores, present_joint):
    """Prediction-based, rule-based and combined future scores of the firms of the quadrant.

    Returns (future, rules, agg_influence, agg_success); future has one row per firm
    of present_joint, 100 = average firm.
    """
    fs = cfg.future_score
    new_years = fs.years["newest"]
    top = list(present_joint.sort_values("joint rank").index)

    newest = fam_firm[fam_firm.firm.isin(top) & fam_firm.year.between(*new_years)]
    newest = newest[newest.docdb_family_id.isin(feat.index)]
    n_new = newest.groupby("firm").docdb_family_id.nunique().reindex(top).fillna(0).astype(int)

    p = pd.DataFrame({"p_influence": scores["influence"].p_production, "p_success": scores["success"].p_production})
    thr = p[feat.reindex(p.index).priority_year.between(*new_years)].quantile(fs.top_decile)
    scored_new = newest.merge(p, left_on="docdb_family_id", right_index=True)
    agg_inf = aggregate(scored_new, "p_influence", thr.p_influence).reindex(top)
    agg_suc = aggregate(scored_new, "p_success", thr.p_success).reindex(top)

    rules = rule_table(feat, newest, new_years).reindex(top)
    rules["rule (RRF)"] = rrf(rules.fillna(0), fs.rule_weights)
    rules["rule (mean)"] = ratio_mean(rules, fs.rule_weights)
    chosen_rule = "rule (mean)" if fs.rule_combination == "mean" else "rule (RRF)"

    pred = agg_inf[fs.prediction_aggregation]
    future = pd.DataFrame({
        "newest families": n_new,
        "prediction-based": 100 * pred / pred.mean(),
        "rule-based": 100 * rules[chosen_rule] / rules[chosen_rule].mean(),
    }).reindex(top)
    future["combined"] = (future["prediction-based"] + future["rule-based"]) / 2
    future["future score"] = future[fs.chosen]
    future["few newest families"] = np.where(future["newest families"] < fs.min_newest_families, "yes", "")
    return future, rules, agg_inf, agg_suc


# ---------------------------------------------------------------------------
# Saving and figures
# ---------------------------------------------------------------------------
def save_future_score(cfg, res, present_joint, agg_suc, tables_dir):
    """future_score.csv, future_score_backtest.csv, future_score_design.json."""
    fs = cfg.future_score
    tables_dir = Path(tables_dir)
    out = (res.future.join(res.agg_influence.add_prefix("p_influence "), how="left")
           .join(agg_suc[["mean"]].rename(columns={"mean": "p_success mean"}))
           .join(res.rules[INGREDIENTS]))
    out.insert(0, "short_name", present_joint.short_name.reindex(out.index))
    out.insert(1, "group", present_joint.group.reindex(out.index))
    out.to_csv(tables_dir / "future_score.csv")
    res.backtest.to_csv(tables_dir / "future_score_backtest.csv")
    design = {
        "env": cfg.env, "firms": len(out), "newest_years": list(fs.years["newest"]),
        "min_newest_families": fs.min_newest_families,
        "prediction_based": {"target": f"top {fs.top_share:.0%} forward citations within {fs.horizon} years",
                             "model": fs.models["influence"], "aggregation": fs.prediction_aggregation},
        "rule_based": {"weights": fs.rule_weights, "combination": fs.rule_combination},
        "chosen_future_score": fs.chosen,
        "backtest": {k: (list(v) if isinstance(v, tuple) else v) for k, v in fs.backtest.items()},
    }
    (tables_dir / "future_score_design.json").write_text(json.dumps(design, indent=2))


def _finish_figure(fig, path, show):
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def plot_backtest(backtest, fig_dir, show):
    """Spearman of every score with its bootstrap interval; dashed line = best baseline."""
    res = backtest.drop("baseline: random").copy()
    ci = res["95% CI"].str.strip("[]").str.split(", ", expand=True).astype(float)
    res = res.assign(lo=ci[0], hi=ci[1]).sort_values("Spearman")
    best_base = res.loc[res.index.str.startswith("baseline"), "Spearman"].max()

    fig, ax = plt.subplots(figsize=(10, 0.42 * len(res) + 1.4))
    colours = [GREY if i.startswith("baseline") else (ORANGE if i.startswith("rule") else NAVY) for i in res.index]
    ax.barh(res.index, res.Spearman, color=colours, xerr=[res.Spearman - res.lo, res.hi - res.Spearman],
            error_kw=dict(ecolor=MID, lw=1))
    ax.axvline(best_base, color=GREY, ls="--", lw=1)
    ax.axvline(0, color=GREY, lw=0.8)
    ax.set_xlabel("Spearman correlation with the realized share of highly cited families")
    ax.set_title("Backtest: which score anticipates the firms that mattered?")
    _finish_figure(fig, Path(fig_dir) / "fig_future_score_backtest.png", show)


def plot_future_score(future, present_joint, chosen, fig_dir, show):
    """Future score of the firms of the quadrant, coloured by group."""
    f_sorted = future.sort_values("future score")
    short = present_joint.short_name.to_dict()
    group = present_joint.group.to_dict()
    fig, ax = plt.subplots(figsize=(10, 0.42 * len(f_sorted) + 1.4))
    ax.barh([short[f] for f in f_sorted.index], f_sorted["future score"],
            color=[NAVY if group[f] == "incumbent" else ORANGE for f in f_sorted.index])
    for y, f in enumerate(f_sorted.index):
        ax.text(f_sorted.loc[f, "future score"], y, f"  {int(f_sorted.loc[f, 'newest families'])} newest families",
                va="center", fontsize=8.5, color=GREY)
    ax.axvline(100, color=GREY, ls=":", lw=1)
    ax.set_xlim(0, f_sorted["future score"].max() * 1.35)
    ax.set_xlabel(f"future score ({chosen}; 100 = average firm of the quadrant)")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=NAVY), plt.Rectangle((0, 0), 1, 1, color=ORANGE)],
              labels=["incumbent", "entrant"], frameon=False, loc="lower right")
    ax.set_title("Future score of the firms of the quadrant, newest filings")
    _finish_figure(fig, Path(fig_dir) / "fig_future_score.png", show)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def future_score(cfg, patstat, db, scopes, raw_sector, present_joint, show_plots_and_tables):
    """Run the whole future score: family table, models, firm-level scores, backtest.

    present_joint: the joint present score of stage04 (index = firm, with
    "joint rank", "short_name", "group"): it fixes the firms of the quadrant.
    Saves tables to <output>/tables, figures to <output>/figures, models and the
    family-level tables to <output>/models (the .parquet files are not committed).
    Returns a FutureResult.
    """
    output_dir = Path(cfg.output)
    tables_dir, fig_dir, models_dir = output_dir / "tables", output_dir / "figures", output_dir / "models"
    for d in (tables_dir, fig_dir, models_dir):
        d.mkdir(parents=True, exist_ok=True)
    set_plot_style()

    feat, fam_cpc = build_family_table(cfg, patstat, db, scopes)
    scores = train_models(cfg, feat, models_dir)
    add_rule_ingredients(feat, fam_cpc, cfg.future_score.novelty_burn_in)
    feat.to_parquet(models_dir / "family_features.parquet")
    fam_cpc.to_parquet(models_dir / "family_cpc.parquet")

    fam_firm = firm_families(cfg, raw_sector)
    fam_firm.to_parquet(models_dir / "family_owner.parquet")

    future, rules, agg_inf, agg_suc = compute_future_score(cfg, feat, fam_firm, scores, present_joint)
    backtest, _ = run_backtest(cfg, feat, fam_firm, scores)
    res = FutureResult(feat=feat, fam_cpc=fam_cpc, scores=scores, fam_firm=fam_firm, future=future,
                       backtest=backtest, rules=rules, agg_influence=agg_inf)

    save_future_score(cfg, res, present_joint, agg_suc, tables_dir)
    plot_backtest(backtest, fig_dir, show_plots_and_tables)
    plot_future_score(future, present_joint, cfg.future_score.chosen, fig_dir, show_plots_and_tables)

    print("-" * 42)
    print("Future score data and plots saved to", output_dir.resolve())
    print("-" * 42)
    return res
