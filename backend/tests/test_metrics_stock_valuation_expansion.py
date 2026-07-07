"""
Tests for the Session 36 valuation indicator expansion:
- Tobin's Q regime classifier
- Shiller CAPE regime classifier
- Trailing PE regime classifier
- Equity Earnings Yield endpoint contract

We test the pure-functional regime classifiers (no FRED/network needed) here.
The async compute_tobins_q / compute_shiller_cape / compute_trailing_pe
require live FRED data and are smoke-tested via /api/macro/tobins-q etc.
on a running backend (covered by manual smoke tests, not pytest).
"""
import pytest
from metrics.stock_valuation import (
    TOBINS_Q_THRESHOLDS,
    SHILLER_CAPE_THRESHOLDS,
    TRAILING_PE_THRESHOLDS,
    classify_tobins_q_regime,
    classify_shiller_cape_regime,
    classify_pe_regime,
    classify_regime,  # existing Buffett (sanity check that we haven't broken it)
)


# ---------------------------------------------------------------------------
# Threshold table sanity
# ---------------------------------------------------------------------------

def test_tobins_q_thresholds_are_contiguous():
    """Each bucket's lower bound equals the previous bucket's upper bound."""
    rows = sorted(TOBINS_Q_THRESHOLDS, key=lambda r: r[0])
    for prev, nxt in zip(rows, rows[1:]):
        assert abs(prev[1] - nxt[0]) < 1e-9, (
            f"Gap or overlap in Tobin's Q thresholds: {prev} then {nxt}"
        )


def test_shiller_cape_thresholds_are_contiguous():
    """SHILLER_CAPE thresholds cover all positive values without gaps."""
    rows = sorted(SHILLER_CAPE_THRESHOLDS, key=lambda r: r[0])
    for prev, nxt in zip(rows, rows[1:]):
        assert abs(prev[1] - nxt[0]) < 1e-9


def test_trailing_pe_thresholds_are_contiguous():
    """TRAILING_PE thresholds cover all positive values without gaps."""
    rows = sorted(TRAILING_PE_THRESHOLDS, key=lambda r: r[0])
    for prev, nxt in zip(rows, rows[1:]):
        assert abs(prev[1] - nxt[0]) < 1e-9


# ---------------------------------------------------------------------------
# Tobin's Q classifier
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value,expected_cat", [
    (0.10, "deep_value"),
    (0.25, "deep_value"),            # upper-exclusive
    (0.30, "undervalued"),
    (0.55, "fair_value_low"),
    (0.75, "fair_value_high"),      # near long-run mean
    (1.00, "modestly_overvalued"),
    (1.20, "significantly_overvalued"),
    (1.50, "extreme_overvalued"),   # dot-com peak
])
def test_classify_tobins_q_regime(value, expected_cat):
    assert classify_tobins_q_regime(value)["category"] == expected_cat


def test_classify_tobins_q_regime_returns_required_keys():
    """Defensive: every classifier output has category, label, color."""
    res = classify_tobins_q_regime(0.75)
    assert set(res.keys()) >= {"category", "label", "color"}


# ---------------------------------------------------------------------------
# Shiller CAPE classifier
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value,expected_cat", [
    (5.0,  "deep_value"),
    (9.0,  "deep_value"),
    (12.0, "undervalued"),
    (18.0, "fair_value_low"),       # long-run mean ~17
    (22.0, "fair_value_high"),
    (27.0, "modestly_overvalued"),
    (35.0, "significantly_overvalued"),
    (42.0, "extreme_overvalued"),   # 2024-26 territory
])
def test_classify_shiller_cape_regime(value, expected_cat):
    assert classify_shiller_cape_regime(value)["category"] == expected_cat


def test_classify_shiller_cape_regime_dot_com():
    """Dot-com 2000 CAPE ~45 historically was the worst overvaluation signal."""
    res = classify_shiller_cape_regime(44.0)
    assert res["category"] == "extreme_overvalued"


# ---------------------------------------------------------------------------
# Trailing PE classifier
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value,expected_cat", [
    (8.0,  "deep_value"),
    (12.0, "undervalued"),
    (16.0, "fair_value_low"),
    (22.0, "fair_value_high"),
    (28.0, "modestly_overvalued"),
    (38.0, "significantly_overvalued"),
    (50.0, "extreme_overvalued"),
])
def test_classify_pe_regime(value, expected_cat):
    assert classify_pe_regime(value)["category"] == expected_cat


# ---------------------------------------------------------------------------
# Sanity: existing Buffett classifier untouched
# ---------------------------------------------------------------------------

def test_buffett_classifier_still_works():
    """Session 36 changes must not regress Phase 11."""
    assert classify_regime(45.0)["category"] == "deep_value"
    assert classify_regime(130.0)["category"] == "modestly_overvalued"
    assert classify_regime(220.0)["category"] == "extreme_overvalued"


# ---------------------------------------------------------------------------
# Equity Earnings Yield / implicit P/E (Session 36 live endpoint)
# ---------------------------------------------------------------------------

def test_pe_classifier_rejects_extreme_low_pe():
    """P/E < 5 still bucketed as deep_value (the lowest bucket is inclusive)."""
    assert classify_pe_regime(2.0)["category"] == "deep_value"


def test_pe_classifier_normal_tech_pe_is_modestly_overvalued():
    """Tech P/E of 30 should classify as modestly_overvalued."""
    assert classify_pe_regime(30.0)["category"] == "modestly_overvalued"


def test_pe_classifier_peak_at_45_is_significantly_high():
    """1999/2024 P/E ~45 bucketed as significantly_overvalued (bucket 32-45 inclusive upper)."""
    assert classify_pe_regime(44.0)["category"] == "significantly_overvalued"


def test_pe_classifier_extreme_threshold_at_46_or_above():
    """P/E above 45 (the threshold) is extreme (1929/1999/2024+ territory)."""
    assert classify_pe_regime(45.01)["category"] == "extreme_overvalued"
    assert classify_pe_regime(46.0)["category"] == "extreme_overvalued"
    assert classify_pe_regime(50.0)["category"] == "extreme_overvalued"
    assert classify_pe_regime(60.0)["category"] == "extreme_overvalued"
