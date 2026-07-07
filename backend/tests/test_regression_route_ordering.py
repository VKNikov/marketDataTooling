"""REGRESSION TEST - FastAPI route precedence.

The bug (Phase 11, July 2026):
  Adding a literal route like ``@app.get("/api/macro/buffett-indicator")``
  AFTER the catch-all ``@app.get("/api/macro/{indicator}")`` made the
  literal route unreachable - Starlette matches routes in declaration
  order, not lexically, so the catch-all stole the literal request and
  returned ``"Unknown indicator 'buffett-indicator'"``.

The fix:
  Always declare literal routes BEFORE their catch-all siblings.

This test:
  - Calls a few literal endpoints we care about
  - Verifies the literal response is returned (not "Unknown indicator ...")
  - If this test ever fails, someone re-declared a route in the wrong order.
"""

from __future__ import annotations

import pytest


# These are the literal macro endpoints that MUST be reachable.
LITERAL_MACRO_ENDPOINTS = [
    "/api/macro/buffett-indicator",
    # Add more literal macro endpoints here as the project grows.
]


class TestLiteralMacroRoutesAreReachable:
    """Literal /api/macro/<name> routes must not be swallowed by /api/macro/{indicator}."""

    @pytest.mark.parametrize("path", LITERAL_MACRO_ENDPOINTS)
    def test_endpoint_not_shadowed_by_catchall(self, client, path):
        """A GET to the literal path should return 200, not 'Unknown indicator ...'."""
        r = client.get(path, params={"period": "20y"})
        assert r.status_code == 200, f"{path} returned {r.status_code}: {r.text}"
        body = r.json()
        # Must NOT be a generic catch-all response.
        assert "Unknown indicator" not in str(body), (
            f"{path} returned the catch-all's 'Unknown indicator' response - "
            "the literal route was declared AFTER /api/macro/{{indicator}}."
        )

    def test_catchall_still_works_for_unknown_indicator(self, client):
        """Sanity: the catch-all route SHOULD still work for genuinely-unknown names."""
        r = client.get("/api/macro/totally_made_up_indicator_xyz")
        # Either 404 (we tightened it) or 200 with "Unknown indicator" - both OK.
        # The important thing is we don't crash and we don't return data.
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            body = r.json()
            assert "Unknown indicator" in str(body) or body == {}


class TestLiteralRouteOrderingInSource:
    """Static analysis: literal routes must be declared BEFORE their catch-all."""

    def test_buffett_endpoint_declared_before_catchall(self):
        """Grep main.py and verify the literal 'buffett-indicator' line number
        is less than the catch-all '{indicator}' line number."""
        from pathlib import Path
        main_path = Path(__file__).resolve().parent.parent / "main.py"
        text = main_path.read_text(encoding="utf-8")

        # Find all @app.get("/api/macro/<literal>") line numbers.
        literal_lines = []
        for i, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("@app.get(") and "/api/macro/" in stripped and "{indicator}" not in stripped:
                # Match /api/macro/<word-chars> but NOT /api/macro/{indicator}
                import re
                m = re.search(r'/api/macro/([A-Za-z0-9_\-]+)', stripped)
                if m and m.group(1) != "{indicator}":
                    literal_lines.append((i, m.group(1)))

        # Find catch-all lines (must start with @app.get, not a comment).
        catchall_lines = [
            i for i, line in enumerate(text.splitlines(), start=1)
            if "/api/macro/{indicator}" in line and not line.strip().startswith("#")
        ]  
        assert catchall_lines, "No catch-all /api/macro/{indicator} route found"

        first_catchall = catchall_lines[0]
        for line_no, name in literal_lines:
            assert line_no < first_catchall, (
                f"Literal macro route '/api/macro/{name}' on line {line_no} is "
                f"declared AFTER catch-all /api/macro/{{indicator}} on line {first_catchall}. "
                f"Move the literal route BEFORE the catch-all."
            )