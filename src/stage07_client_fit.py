"""The client's portfolio and the gap with the candidates (Step 6, data part).

  - the client's whole patent portfolio and its quantum families (AS-IS);
  - where each portfolio sits in the layers of the quantum stack;
  - overlap (cosine similarity of CPC subgroups: can the client absorb the firm?)
    and complementarity (share of the firm's families in the layers where the
    client has nothing: does the firm fill the gap?);
  - patent evidence for VRIO and for scope, size, experience, ambidexterity.

Same analysis as notebooks/STEP6_dell_portfolio_fit.ipynb. The managerial part
(AS-IS -> TO-BE, VRIO, core / non-core, form of the deal) is in
docs/step6_dell_strategy.md: it is a judgement, not code.

All parameters come from cfg.client_fit. Entry point for main.py: client_fit(...)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import func

NAVY, ORANGE, GREY, RED = "#002B49", "#EF7B00", "#4A5A6A", "#C0392B"


def set_plot_style():
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                         "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})


# ---------------------------------------------------------------------------
# Pure helpers (no PATSTAT)
# ---------------------------------------------------------------------------
def layers_of(symbol, layers):
    """Layers of the quantum stack of one blank-stripped CPC symbol (prefix match)."""
    return [name for name, codes in layers.items() if any(symbol.startswith(c) for c in codes)]


def cosine(a, b):
    """Cosine similarity of two vectors given as Series (missing entries = 0)."""
    a, b = a.align(b, fill_value=0)
    den = np.sqrt((a @ a) * (b @ b))
    return float(a @ b / den) if den else 0.0


def cpc_vector(own, sym, owner):
    """Share of the owner's families carrying each CPC subgroup."""
    f = own[own.owner == owner].docdb_family_id
    s = sym[sym.docdb_family_id.isin(f)].drop_duplicates(["docdb_family_id", "symbol"])
    return s.symbol.value_counts() / f.nunique()


def layer_profile(own, fam_layer, layers):
    """% of each owner's families in each layer."""
    n_fam = own.groupby("owner").docdb_family_id.nunique()
    return (own.merge(fam_layer[["docdb_family_id", "layer"]], on="docdb_family_id")
               .groupby(["owner", "layer"]).docdb_family_id.nunique().unstack(fill_value=0)
               .div(n_fam, axis=0).mul(100).reindex(columns=list(layers)).fillna(0))


# ---------------------------------------------------------------------------
# PATSTAT
# ---------------------------------------------------------------------------
def client_portfolio(cfg, patstat, db):
    """All the client's families (applicant names of sector.yaml, priority in the window) and their CPC subclasses."""
    from epo.tipdata.patstat.database.models import TLS201_APPLN, TLS206_PERSON, TLS207_PERS_APPLN, TLS224_APPLN_CPC

    q = (db.query(TLS201_APPLN.docdb_family_id, func.min(TLS201_APPLN.earliest_filing_year).label("year"))
         .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
         .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
         .filter(TLS207_PERS_APPLN.applt_seq_nr > 0, TLS206_PERSON.psn_name.in_(cfg.client_fit.applicant_names))
         .filter(TLS201_APPLN.earliest_filing_year.between(cfg.year_min, cfg.year_max))
         .group_by(TLS201_APPLN.docdb_family_id))
    portfolio = patstat.df(q)
    ids = q.subquery()
    sub_q = (db.query(func.left(func.replace(TLS224_APPLN_CPC.cpc_class_symbol, " ", ""), 4).label("subclass"),
                      func.count(func.distinct(TLS201_APPLN.docdb_family_id)).label("families"))
             .join(TLS201_APPLN, TLS201_APPLN.appln_id == TLS224_APPLN_CPC.appln_id)
             .filter(TLS201_APPLN.docdb_family_id.in_(db.query(ids.c.docdb_family_id)))
             .group_by("subclass"))
    subclasses = patstat.df(sub_q).sort_values("families", ascending=False)
    subclasses["% of client families"] = (100 * subclasses.families / len(portfolio)).round(1)
    return portfolio, subclasses


def family_symbols(patstat, db, family_ids, chunk=2000):
    """CPC symbols (blank-stripped) of the given families."""
    from epo.tipdata.patstat.database.models import TLS201_APPLN, TLS224_APPLN_CPC

    ids = [int(x) for x in family_ids]
    parts = [patstat.df(db.query(TLS201_APPLN.docdb_family_id, TLS224_APPLN_CPC.cpc_class_symbol)
                        .join(TLS224_APPLN_CPC, TLS224_APPLN_CPC.appln_id == TLS201_APPLN.appln_id)
                        .filter(TLS201_APPLN.docdb_family_id.in_(ids[k:k + chunk])))
             for k in range(0, len(ids), chunk)]
    sym = pd.concat(parts).drop_duplicates()
    sym["symbol"] = sym.cpc_class_symbol.str.replace(" ", "")
    return sym


def titles(patstat, db, family_ids):
    """One English title per family."""
    from epo.tipdata.patstat.database.models import TLS201_APPLN, TLS202_APPLN_TITLE

    t = patstat.df(db.query(TLS201_APPLN.docdb_family_id, TLS202_APPLN_TITLE.appln_title)
                   .join(TLS202_APPLN_TITLE, TLS202_APPLN_TITLE.appln_id == TLS201_APPLN.appln_id)
                   .filter(TLS201_APPLN.docdb_family_id.in_([int(x) for x in family_ids]),
                           TLS202_APPLN_TITLE.appln_title_lg == "en"))
    return t.drop_duplicates("docdb_family_id").set_index("docdb_family_id").appln_title.str.capitalize()


def inventors_of(patstat, db, family_ids):
    from epo.tipdata.patstat.database.models import TLS201_APPLN, TLS207_PERS_APPLN

    q = (db.query(TLS201_APPLN.docdb_family_id, TLS207_PERS_APPLN.person_id)
         .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
         .filter(TLS207_PERS_APPLN.invt_seq_nr > 0,
                 TLS201_APPLN.docdb_family_id.in_([int(x) for x in family_ids])))
    return patstat.df(q).drop_duplicates()


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def gap_table(cf, mq, own, sym, fam_layer, profile):
    """Overlap and complementarity of every firm of the quadrant with the client."""
    firms = list(mq.index)
    client_vec = cpc_vector(own, sym, cf.owner)
    hardware = set(fam_layer[fam_layer.layer.isin(cf.hardware_layers)].docdb_family_id)
    return pd.DataFrame({
        "name": mq.name, "deal": mq.deal, "quadrant": mq.quadrant,
        "overlap with client": [cosine(client_vec, cpc_vector(own, sym, f)) for f in firms],
        "complementarity (% hardware families)": [100 * own[own.owner == f].docdb_family_id.isin(hardware).mean()
                                                  for f in firms],
        "software & algorithms (%)": profile.reindex(firms).get("software & algorithms"),
        "future": mq.future, "present": mq.present,
    }, index=firms)


def strongholds(cf, mq, own, sym, names):
    """Rarity / imitability: for each candidate, the subgroups (with enough of its families) where it holds
    the largest share of the families of the quadrant's firms."""
    cand = list(mq[mq.deal == "candidate"].index)
    fam_sym = sym.drop_duplicates(["docdb_family_id", "symbol"]).merge(own[["docdb_family_id", "owner"]],
                                                                       on="docdb_family_id")
    fam_sym = fam_sym[fam_sym.owner != cf.owner]
    by_group = fam_sym.groupby("symbol").agg(families_21=("docdb_family_id", "nunique"),
                                             firms_21=("owner", "nunique"))
    rows = []
    for f in cand:
        mine = fam_sym[fam_sym.owner == f].groupby("symbol").docdb_family_id.nunique()
        t = by_group.loc[mine.index].assign(firm_families=mine)
        t["share"] = 100 * t.firm_families / t.families_21
        for g, r in t[t.firm_families >= cf.min_stronghold_families].sort_values("share", ascending=False).head(3).iterrows():
            rows.append({"firm": names[f], "CPC subgroup": g, "firm's families": int(r.firm_families),
                         "firms of the quadrant filing there": int(r.firms_21),
                         "firm's share of the quadrant's families there (%)": round(r.share, 1)})
    return pd.DataFrame(rows)


def capabilities(cf, mq, own, sym, profile, rules, inventors, names):
    """Scope, size, experience, ambidexterity of each candidate."""
    rows = []
    a, b = cf.recent_years
    for f in mq[mq.deal == "candidate"].index:
        mine = own[own.owner == f]
        recent = mine[mine.year.between(a, b)].docdb_family_id
        s = sym[sym.docdb_family_id.isin(mine.docdb_family_id)]
        rows.append({
            "firm": names[f],
            "scope: CPC subclasses": s.symbol.str[:4].nunique(),
            "scope: stack layers with >= 10% of families": int((profile.loc[f] >= 10).sum()),
            f"size: families per year {a}-{b}": round(len(recent) / (b - a + 1), 1),
            f"size: inventors {a}-{b}": inventors[inventors.docdb_family_id.isin(recent)].person_id.nunique(),
            "experience: first priority year": int(mine.year.min()),
            "ambidexterity: present": round(mq.loc[f, "present"], 1),
            "ambidexterity: future": round(mq.loc[f, "future"], 1),
            "ambidexterity: % newest families with a new CPC pair": round(100 * rules.loc[f, "novelty"], 1),
        })
    return pd.DataFrame(rows).set_index("firm")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _finish_figure(fig, path, show):
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def plot_layers(cf, profile, n_fam, order, names, fig_dir, show):
    fig, ax = plt.subplots(figsize=(9, 0.38 * len(order) + 1.6))
    values = profile.reindex(order).fillna(0)
    im = ax.imshow(values.values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(cf.layers)), [l.replace(" & ", " &\n") for l in cf.layers], fontsize=8.5)
    ax.set_yticks(range(len(order)), [f"{names[f]}  ({n_fam.get(f, 0)})" for f in order], fontsize=8.5)
    for i in range(len(order)):
        for j in range(len(cf.layers)):
            v = values.iloc[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5, color="white" if v > 55 else NAVY)
    ax.axhline(0.5, color=ORANGE, lw=2)
    ax.spines[:].set_visible(False)
    ax.set_title("Where each portfolio sits in the quantum stack (% of the firm's families, all years)")
    plt.colorbar(im, ax=ax, fraction=0.03, label="% of families")
    _finish_figure(fig, Path(fig_dir) / "fig_stack_layers.png", show)


def plot_gap(cfg, gap, mq, fig_dir, show):
    fig, ax = plt.subplots(figsize=(11, 7.5))
    for f, r in gap.iterrows():
        colour = NAVY if mq.loc[f, "group"] == "incumbent" else ORANGE
        ax.scatter(r["overlap with client"], r["complementarity (% hardware families)"], s=4 * r.future + 20,
                   color=colour, alpha=0.3 if r.deal == "restricted" else 0.85,
                   edgecolor=RED if r.deal == "candidate" else "white",
                   linewidth=2 if r.deal == "candidate" else 1, zorder=3)
        if r.deal != "restricted":
            gap_pt = np.sqrt(4 * r.future + 20) / 2 + 3
            left = r["name"] in ("Google", "Intel")
            ax.annotate(r["name"], (r["overlap with client"], r["complementarity (% hardware families)"]),
                        xytext=(-gap_pt if left else gap_pt, 0), textcoords="offset points", fontsize=8.5,
                        va="center", ha="right" if left else "left",
                        fontweight="bold" if r.deal == "candidate" else "normal", color=NAVY)
    ax.set_xlabel(f"overlap with {cfg.client}'s quantum portfolio (cosine similarity of CPC subgroups)")
    ax.set_ylabel("complementarity: % of families in " + ", ".join(cfg.client_fit.hardware_layers))
    ax.set_title(f"What each firm would add to {cfg.client}, and how much {cfg.client} could absorb it")
    _finish_figure(fig, Path(fig_dir) / "fig_client_gap.png", show)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def client_fit(cfg, patstat, db, fam_firm, mq, rules, show_plots_and_tables):
    """Run the data part of Step 6.

    fam_firm: family x harmonised firm (FutureResult.fam_firm of stage05);
    mq: the table of stage06; rules: FutureResult.rules of stage05 (rule-based ingredients per firm).
    Saves tables to <output>/tables and figures to <output>/figures. Returns the gap table.
    """
    cf = cfg.client_fit
    output_dir = Path(cfg.output)
    tables_dir, fig_dir = output_dir / "tables", output_dir / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    set_plot_style()

    # ----- AS-IS: the whole portfolio and the quantum families -----
    portfolio, subclasses = client_portfolio(cfg, patstat, db)
    fam = fam_firm.assign(owner=fam_firm.firm.replace(cf.owner_aliases))
    client_fams = fam[fam.owner == cf.owner].drop_duplicates("docdb_family_id")
    client_fams = client_fams.assign(title=client_fams.docdb_family_id.map(titles(patstat, db, client_fams.docdb_family_id)))
    print(f"{cfg.client}: {len(portfolio):,} families, {len(client_fams)} in the sector "
          f"({100 * len(client_fams) / max(len(portfolio), 1):.2f}%)")

    # ----- layers of the quantum stack -----
    firms = list(mq.index)
    own = fam[fam.owner.isin(firms + [cf.owner])].drop_duplicates(["docdb_family_id", "owner"])
    sym = family_symbols(patstat, db, own.docdb_family_id.unique())
    sym["layer"] = sym.symbol.map(lambda s: layers_of(s, cf.layers))
    fam_layer = sym.explode("layer").dropna(subset=["layer"]).drop_duplicates(["docdb_family_id", "layer"])
    profile = layer_profile(own, fam_layer, cf.layers)
    names = {**mq.name.to_dict(), cf.owner: cfg.client.upper()}

    # ----- gap, rarity, capabilities -----
    gap = gap_table(cf, mq, own, sym, fam_layer, profile)
    rarity = strongholds(cf, mq, own, sym, names)
    cand_ids = own[own.owner.isin(mq[mq.deal == "candidate"].index)].docdb_family_id
    caps = capabilities(cf, mq, own, sym, profile, rules, inventors_of(patstat, db, cand_ids), names)

    # ----- saving -----
    subclasses.to_csv(tables_dir / "client_portfolio_subclasses.csv", index=False)
    client_fams.to_csv(tables_dir / "client_quantum_families.csv", index=False)
    profile.rename(index=names).round(1).to_csv(tables_dir / "client_stack_layers.csv")
    gap.to_csv(tables_dir / "client_gap.csv")
    rarity.to_csv(tables_dir / "candidates_strongholds.csv", index=False)
    caps.to_csv(tables_dir / "candidates_capabilities.csv")

    n_fam = own.groupby("owner").docdb_family_id.nunique()
    plot_layers(cf, profile, n_fam, [cf.owner] + firms, names, fig_dir, show_plots_and_tables)
    plot_gap(cfg, gap, mq, fig_dir, show_plots_and_tables)

    print("-" * 42)
    print("Client fit data and plots saved to", output_dir.resolve())
    print("-" * 42)
    return gap
