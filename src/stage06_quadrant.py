"""Magic Quadrant (Step 5).

Present score (joint scale of stage04) on the y axis, future score (stage05) on
the x axis, medians of the firms as the split, bubbles sized by the families of
the present-score window. On top of the map, the client's question: can a deal
be done with this firm? (partners / restricted / candidates, from sector.yaml).
The map is redrawn with every reasonable choice of Steps 3 and 4 to check which
positions are robust.

Same analysis as notebooks/STEP5_magic_quadrant.ipynb. No PATSTAT query: this
module only needs the two tables, so it runs anywhere.

Entry point for main.py: magic_quadrant(...)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PRESENTS = ["present", "present, no volume"]
FUTURES = ["future, prediction-based", "future, rule-based", "future, combined"]
QUADRANT_ORDER = {"Leaders": 0, "Visionaries": 1, "Challengers": 2, "Niche players": 3}

NAVY, ORANGE, GREY, MID, RED = "#002B49", "#EF7B00", "#4A5A6A", "#8A9AAB", "#C0392B"


def set_plot_style():
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                         "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})


def quadrant(x, y, x_med, y_med):
    """Gartner's four quadrants: y = ability to execute, x = completeness of vision."""
    if y >= y_med:
        return "Leaders" if x >= x_med else "Challengers"
    return "Visionaries" if x >= x_med else "Niche players"


def deal_tag(firm, partners, restricted):
    """partner (large group: ally, do not buy) / restricted (out of reach) / candidate."""
    if firm in partners:
        return "partner"
    if firm in restricted:
        return "restricted"
    return "candidate"


def build_quadrant_table(cfg, present_joint, future):
    """One row per firm: scores, families, deal tag and quadrant of the main map."""
    q = cfg.quadrant
    labels = {**present_joint.short_name.to_dict(), **q.labels}
    mq = pd.DataFrame({
        "name": pd.Series(labels),
        "group": present_joint.group,
        "families": present_joint.families,
        "present": present_joint["joint score"],
        "present, no volume": present_joint["joint score, no volume"],
        "future": future["future score"],
        "future, prediction-based": future["prediction-based"],
        "future, rule-based": future["rule-based"],
        "future, combined": future["combined"],
        "newest families": future["newest families"],
    }).reindex(present_joint.sort_values("joint rank").index)
    mq["deal"] = [deal_tag(f, q.partners, q.restricted) for f in mq.index]
    mq["quadrant"] = [quadrant(x, y, mq.future.median(), mq.present.median()) for x, y in zip(mq.future, mq.present)]
    return mq


def robustness(mq):
    """Quadrant of each firm in the 2 x 3 maps, and how often it is a Leader / above the future median."""
    positions = pd.DataFrame(index=mq.index)
    for p in PRESENTS:
        for f in FUTURES:
            positions[f"{p} | {f.split(', ')[1]}"] = [quadrant(x, y, mq[f].median(), mq[p].median())
                                                        for x, y in zip(mq[f], mq[p])]
    n = positions.shape[1]
    robust = pd.DataFrame({
        "name": mq.name, "deal": mq.deal, "quadrant (main map)": mq.quadrant,
        "Leader in": (positions == "Leaders").sum(axis=1).astype(str) + f" / {n}",
        "vision above median in": positions.isin(["Leaders", "Visionaries"]).sum(axis=1).astype(str) + f" / {n}",
        "newest families": mq["newest families"].astype(int),
    })
    return positions, robust


def shortlist(mq, robust):
    """Candidates first, then partners; within each, by quadrant and future score."""
    s = robust[robust.deal != "restricted"].join(mq[["present", "future", "families"]].round(1))
    s = s.assign(_q=s["quadrant (main map)"].map(QUADRANT_ORDER), _d=(s.deal != "candidate").astype(int))
    return s.sort_values(["_d", "_q", "future"], ascending=[True, True, False]).drop(columns=["_q", "_d"])


def draw_quadrant(t, x="future", y="present", title=None, ax=None, label_all=True, nudge=None):
    """Bubble chart: x = future score, y = present score, size = families, colour = group, red ring = candidate."""
    nudge = nudge or {}
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 8))
    x_med, y_med = t[x].median(), t[y].median()
    size = 40 + 9 * t.families
    colour = np.where(t.group == "incumbent", NAVY, ORANGE)
    edge = [RED if d == "candidate" else ("white" if d == "partner" else MID) for d in t.deal]
    alpha = np.where(t.deal == "restricted", 0.35, 0.85)
    for (f, r), s, c, e, a in zip(t.iterrows(), size, colour, edge, alpha):
        ax.scatter(r[x], r[y], s=s, color=c, alpha=a, edgecolor=e, linewidth=2 if e == RED else 1, zorder=3)
        if label_all or r.deal == "candidate":
            side, dy = nudge.get(f, ("right", 0))
            gap = np.sqrt(s) / 2 + 3                       # bubble radius in points, plus a little space
            ax.annotate(r["name"], (r[x], r[y]), xytext=(gap if side == "right" else -gap, dy),
                        textcoords="offset points", fontsize=8.5, va="center",
                        ha="left" if side == "right" else "right",
                        color=NAVY if r.deal != "restricted" else MID,
                        fontweight="bold" if r.deal == "candidate" else "normal", zorder=4)
    ax.axvline(x_med, color=GREY, ls="--", lw=1, zorder=1)
    ax.axhline(y_med, color=GREY, ls="--", lw=1, zorder=1)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    for text, xx, yy, ha, va in [("LEADERS", x1, y1, "right", "top"), ("CHALLENGERS", x0, y1, "left", "top"),
                                 ("VISIONARIES", x1, y0, "right", "bottom"), ("NICHE PLAYERS", x0, y0, "left", "bottom")]:
        ax.text(xx, yy, text, ha=ha, va=va, fontsize=10, color=MID, fontweight="bold", alpha=0.8)
    ax.set_xlabel(f"future score: completeness of vision ({x})")
    ax.set_ylabel(f"present score: ability to execute ({y})")
    if title:
        ax.set_title(title)
    return ax


def _finish_figure(fig, path, show):
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


# label positions chosen after looking at the drawing (side of the bubble, vertical shift in points)
NUDGE = {"IBM": ("left", 0), "D-WAVE SYSTEMS": ("left", 0), "GOOGLE": ("left", 0), "BULL": ("left", 0),
         "ORIGIN QUANTUM": ("right", -6), "ZHEJIANG QUANTUM TECHNOLOGY": ("left", -4),
         "JIANGSU HENGTONG WENTIAN QUANTUM INFORMATION RESEARCH INSTITUTE": ("right", 4),
         "ZHEJIANG SHENZHOU QUANTUM NETWORK TECHNOLOGY": ("right", -10), "RUBAN QUANTUM TECHNOLOGY": ("right", 3)}


def plot_quadrant(cfg, mq, fig_dir, show):
    fig, ax = plt.subplots(figsize=(11, 8))
    draw_quadrant(mq, ax=ax, nudge=NUDGE,
                  title=f"Magic Quadrant of {cfg.sector_name.lower()}: {len(mq)} firms, present vs future")
    handles = [plt.scatter([], [], s=120, color=NAVY), plt.scatter([], [], s=120, color=ORANGE),
               plt.scatter([], [], s=120, color="white", edgecolor=RED, linewidth=2),
               plt.scatter([], [], s=120, color=MID, alpha=0.35)]
    ax.legend(handles, ["incumbent", "entrant", f"candidate for {cfg.client} (red ring)", "restricted"],
              frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    _finish_figure(fig, Path(fig_dir) / "fig_magic_quadrant.png", show)


def plot_robustness(mq, fig_dir, show):
    fig, axes = plt.subplots(len(PRESENTS), len(FUTURES), figsize=(16, 10))
    for i, p in enumerate(PRESENTS):
        for j, f in enumerate(FUTURES):
            draw_quadrant(mq, x=f, y=p, ax=axes[i, j], label_all=False, title=f"{p} × {f.split(', ')[1]}")
            axes[i, j].xaxis.label.set_size(8)
            axes[i, j].yaxis.label.set_size(8)
    fig.suptitle("Robustness: the quadrant under the six combinations of present and future score",
                 x=0.01, ha="left", fontweight="bold")
    _finish_figure(fig, Path(fig_dir) / "fig_magic_quadrant_robustness.png", show)


def magic_quadrant(cfg, present_joint, future, show_plots_and_tables):
    """Build, check and save the Magic Quadrant.

    present_joint: joint present score of stage04; future: FutureResult.future of stage05.
    Saves tables to <output>/tables and figures to <output>/figures.
    Returns (mq, positions, shortlist).
    """
    output_dir = Path(cfg.output)
    tables_dir, fig_dir = output_dir / "tables", output_dir / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    set_plot_style()

    mq = build_quadrant_table(cfg, present_joint, future)
    positions, robust = robustness(mq)
    short = shortlist(mq, robust)

    mq.join(robust[["Leader in", "vision above median in"]]).to_csv(tables_dir / "magic_quadrant.csv")
    positions.rename(index=mq.name.to_dict()).to_csv(tables_dir / "magic_quadrant_positions.csv")
    short.to_csv(tables_dir / "magic_quadrant_shortlist.csv")
    (tables_dir / "magic_quadrant_design.json").write_text(json.dumps({
        "x": f"future score ({cfg.future_score.chosen}), 100 = average firm",
        "y": "joint present score", "split": "medians of the firms",
        "medians": {"present": float(mq.present.median()), "future": float(mq.future.median())},
        "bubble": f"families in the present-score window {list(cfg.present_score.window)}",
        "partners": list(cfg.quadrant.partners), "restricted": list(cfg.quadrant.restricted),
        "robustness": {"present": PRESENTS, "future": FUTURES},
    }, indent=2))

    plot_quadrant(cfg, mq, fig_dir, show_plots_and_tables)
    plot_robustness(mq, fig_dir, show_plots_and_tables)

    print("-" * 42)
    print("Magic Quadrant data and plots saved to", output_dir.resolve())
    print("-" * 42)
    return mq, positions, short
