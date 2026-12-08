"""Tests for the future score, the Magic Quadrant and the client fit (stages 05-07).

Like test_config.py they run anywhere, with no PATSTAT connection: they test the
pure functions that turn families into firm scores, and the config sections
these stages read.

    pytest tests/
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from stage00_config import load_config  # noqa: E402
from stage05_future_score import aggregate, precision_at, ratio_mean, role_of, rrf, spearman  # noqa: E402
from stage06_quadrant import deal_tag, quadrant  # noqa: E402
from stage07_client_fit import cosine, layers_of  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load_config()


# ----------------------------------------------------------------- config

def test_future_score_roles_follow_each_other(cfg):
    """Train, validation, test and newest must not overlap: otherwise the test leaks."""
    y = cfg.future_score.years
    assert y["train"][1] < y["validation"][0] <= y["validation"][1] < y["test"][0] <= y["test"][1] < y["newest"][0]
    assert y["newest"][1] == cfg.year_max


def test_influence_target_is_complete_for_the_newest_years(cfg):
    """The influence label needs `horizon` years of citations after the last newest year."""
    fs = cfg.future_score
    assert fs.years["newest"][1] + fs.horizon <= fs.citations_last_year


def test_backtest_does_not_look_into_the_future(cfg):
    """At the standpoint we only know the scored window, and the validation model is trained before it."""
    fs = cfg.future_score
    assert fs.backtest["scored"][1] < fs.backtest["outcome"][0]
    assert fs.years["train"][1] < fs.backtest["scored"][0]


def test_rule_weights_sum_to_one(cfg):
    assert sum(cfg.future_score.rule_weights.values()) == pytest.approx(1.0)


def test_partners_and_restricted_are_disjoint(cfg):
    assert not set(cfg.quadrant.partners) & set(cfg.quadrant.restricted)


def test_hardware_layers_are_layers(cfg):
    assert set(cfg.client_fit.hardware_layers) <= set(cfg.client_fit.layers)


# ----------------------------------------------------------------- future score

def test_role_of():
    years = {"train": (2000, 2015), "validation": (2016, 2017), "test": (2018, 2018), "newest": (2019, 2022)}
    assert role_of(2000, years) == "train"
    assert role_of(2017, years) == "validation"
    assert role_of(2018, years) == "test"
    assert role_of(2022, years) == "newest"
    assert role_of(1999, years) == "history"


def test_aggregate():
    t = pd.DataFrame({"firm": ["a"] * 4 + ["b"] * 2, "p": [0.9, 0.8, 0.1, 0.2, 0.5, 0.6]})
    agg = aggregate(t, "p", decile_threshold=0.75)
    assert agg.loc["a", "families"] == 4
    assert agg.loc["a", "sum"] == pytest.approx(2.0)
    assert agg.loc["a", "top_decile"] == pytest.approx(0.5)
    assert agg.loc["a", "top3"] == pytest.approx((0.9 + 0.8 + 0.2) / 3)
    assert agg.loc["b", "top_decile"] == 0


def test_rrf_first_everywhere_is_100():
    t = pd.DataFrame({"x": [3, 2, 1], "y": [30, 20, 10]}, index=["a", "b", "c"])
    s = rrf(t, {"x": 0.5, "y": 0.5})
    assert s["a"] == pytest.approx(100)
    assert s["a"] > s["b"] > s["c"]


def test_ratio_mean_average_firm_is_100():
    t = pd.DataFrame({"x": [1.0, 2.0, 3.0]}, index=["a", "b", "c"])
    s = ratio_mean(t, {"x": 1})
    assert s["b"] == pytest.approx(100)
    assert s.mean() == pytest.approx(100)


def test_spearman_and_precision():
    a = pd.Series([1, 2, 3, 4], index=list("abcd"))
    assert spearman(a, a) == pytest.approx(1)
    assert spearman(a, -a) == pytest.approx(-1)
    assert precision_at(a, a, k=2) == 1
    assert precision_at(a, -a, k=2) == 0


# ----------------------------------------------------------------- quadrant and client fit

def test_quadrant():
    assert quadrant(2, 2, 1, 1) == "Leaders"
    assert quadrant(0, 2, 1, 1) == "Challengers"
    assert quadrant(2, 0, 1, 1) == "Visionaries"
    assert quadrant(0, 0, 1, 1) == "Niche players"
    assert quadrant(1, 1, 1, 1) == "Leaders"            # on the medians: counted above


def test_deal_tag():
    assert deal_tag("IBM", {"IBM"}, {"X"}) == "partner"
    assert deal_tag("X", {"IBM"}, {"X"}) == "restricted"
    assert deal_tag("IONQ", {"IBM"}, {"X"}) == "candidate"


def test_layers_of(cfg):
    layers = cfg.client_fit.layers
    assert layers_of("G06N10/80", layers) == ["software & algorithms"]
    assert layers_of("H04L9/0852", layers) == ["quantum communication"]
    assert layers_of("G06N10/40", layers) == []          # deliberately in no layer


def test_cosine():
    a = pd.Series({"x": 1.0, "y": 0.0})
    b = pd.Series({"y": 1.0})
    assert cosine(a, a) == pytest.approx(1)
    assert cosine(a, b) == pytest.approx(0)
    assert cosine(a, pd.Series(dtype=float)) == 0
    assert np.isfinite(cosine(pd.Series({"x": 1.0, "z": 2.0}), pd.Series({"x": 3.0})))
