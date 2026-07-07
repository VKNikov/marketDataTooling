"""REGRESSION TEST — FRED unit conversion (NCBEILQ027S).

The bug (Phase 11, July 2026):
  FRED NCBEILQ027S (Nonfinancial Corporate Business: Corporate Equities;
  Liability, Level) is denominated in **Millions** of US Dollars per FRED
  metadata, not Billions. Initially we treated it as Billions, so the
  Buffett Indicator came back as 218,139% (instead of 218.14%).

The fix:
  Divide the raw NCBEILQ027S value by 1000 before dividing by GDP.

This test:
  - Constructs a synthetic FRED response with values that match real-world
    magnitudes
  - Runs ``compute_buffett_indicator`` via the fake_fetcher
  - Asserts the resulting ratio is in the 100-300% range (current real-world
    Buffett readings), NOT the 100,000%+ range that the bug would produce
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


class TestFredUnitConversion:
    """Verify that NCBEILQ027S (Millions of USD) is converted to Billions."""

    @pytest.mark.asyncio
    async def test_ratio_is_in_realistic_range(self, fake_fetcher, monkeypatch):
        """Construct FRED-like data with realistic magnitudes and verify the
        ratio comes out in 100-300% (current real-world Buffett range)."""
        idx = pd.date_range("2020-01-01", periods=80, freq="QS")

        # Real-world magnitudes as of 2024-2026:
        #   NCBEILQ027S: ~70,000 (Millions of USD) = $70T market cap
        #   GDP: ~30,000 (Billions of USD) = $30T GDP
        # So ratio should be ~230%, NOT 23000%.
        mcap_millions = pd.Series(
            np.linspace(50_000, 70_000, len(idx)),  # $50T → $70T
            index=idx,
        )
        gdp_billions = pd.Series(
            np.linspace(28_000, 31_000, len(idx)),  # $28T → $31T
            index=idx,
        )

        fake_fetcher.add_fred("NCBEILQ027S", mcap_millions)
        fake_fetcher.add_fred("GDP", gdp_billions)

        from metrics.stock_valuation import compute_buffett_indicator
        result = await compute_buffett_indicator(period="20y")

        ratio_pct = result["latest"]["buffett_pct"]

        # The ratio must be in the realistic 100-300% range.
        assert 100 < ratio_pct < 300, (
            f"Buffett ratio = {ratio_pct}% — outside the realistic 100-300% "
            f"range. Did the Millions→Billions conversion get reverted?"
        )

    @pytest.mark.asyncio
    async def test_units_constant_is_documented(self):
        """The stock_valuation module must export a constant for the conversion
        factor so we don't sprinkle ``/ 1000`` everywhere."""
        from metrics import stock_valuation

        # Either a constant or a clearly-named function param. The simplest
        # acceptance criterion: the module must have the right behavior — see
        # the realistic-ratio test above. This test just documents the
        # convention so future contributors don't accidentally remove it.
        source = open(stock_valuation.__file__, "r", encoding="utf-8").read()
        # We expect either a constant like M_TO_B = 1000.0 or an inline /1000.
        # Both are acceptable; the important thing is that the ratio test passes.
        assert ("M_TO_B" in source) or ("/ 1000" in source) or ("/1000" in source), (
            "No evidence of Millions→Billions conversion in stock_valuation.py — "
            "if you removed it, you're reintroducing Phase 11's $69,511T market-cap bug."
        )

    def test_will5000ind_is_known_retired(self):
        """WIL5000IND is RETIRED on FRED (404). Tests should never try to
        fetch it. This is a documentation-style test: if someone removes
        NCBEILQ027S from the FRED_INDICATORS dict and substitutes it with
        WIL5000IND, this test serves as a reminder that the substitution
        will break."""
        from data.fetcher import FRED_INDICATORS
        # NCBEILQ027S must still be in the dict (the working series).
        assert "NCBEILQ027S" in FRED_INDICATORS, (
            "NCBEILQ027S was removed from FRED_INDICATORS — it's the working "
            "Buffett numerator. If you replaced it with WIL5000IND, note that "
            "WIL5000IND has been RETIRED by FRED (404)."
        )
        # And WIL5000IND must NOT be in the dict (it's retired).
        assert "WIL5000IND" not in FRED_INDICATORS
        assert "WILL5000PR" not in FRED_INDICATORS