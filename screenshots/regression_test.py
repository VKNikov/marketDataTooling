#!/usr/bin/env python3
"""End-to-end regression test for the crypto-risk-dashboard frontend.

Spawns one headless Edge instance, walks every main tab, checks for
render / network / runtime errors, asserts structural DOM expectations
(every expected ``data-test`` selector must be present), and writes a
markdown report with screenshots.

Phase C deliverable. Pixel-diff vs baselines is implemented in Phase D
(regression_baseline.py); for now we only compare DOM structure and
``bodyLen`` to a baselines file if present.

Exit codes:
    0   all tabs PASS
    1   one or more tabs FAIL (render error, missing selector, etc)
    2   setup error (backend not reachable, Edge didn't start)

Usage:
    python screenshots/regression_test.py
    python screenshots/regression_test.py --tabs overview macro
    python screenshots/regression_test.py --url http://localhost:5173
    python screenshots/regression_test.py --no-screenshots       # DOM-only fast pass
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

try:
    import numpy as np
    from PIL import Image, ImageChops
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Allow running this script directly from the screenshots/ folder
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cdp_capture import EdgeCaptureSession, EdgeCaptureError  # noqa: E402

# Project root (one level up from screenshots/)
PROJECT_ROOT = HERE.parent
BACKEND_URL = "http://127.0.0.1:8002"
DEFAULT_FRONTEND_URL = "http://127.0.0.1:3000"
BASELINES_PATH = HERE / "baselines.json"
PIXEL_BASELINES_DIR = HERE / "pixel_baselines"


def load_baselines(specs: list[TabSpec]) -> list[TabSpec]:
    """Apply body_len_baseline from baselines.json to each spec by tab.key.

    Falls back to the in-source defaults if no baselines file exists.
    Returns a new list so the module-level TAB_SPECS is not mutated.
    """
    if not BASELINES_PATH.exists():
        return list(specs)
    try:
        data = json.loads(BASELINES_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return list(specs)
    by_key = {s.key: s for s in specs}
    for entry in data.get("tabs", []):
        key = entry.get("key")
        if key in by_key and entry.get("body_len"):
            existing = by_key[key]
            by_key[key] = TabSpec(
                key=existing.key,
                label=existing.label,
                expected_data_tests=existing.expected_data_tests,
                min_body_len=existing.min_body_len,
                body_len_baseline=entry["body_len"],
                body_len_tolerance_pct=entry.get("tolerance_pct", existing.body_len_tolerance_pct),
            )
    return list(by_key.values())


def save_baselines(results: list) -> Path:
    """Persist current bodyLen values from each TabResult as new baselines.

    Called by ``regression_test.py --update-baselines``. Writes
    ``screenshots/baselines.json`` in the repo so future runs compare
    against these numbers.
    """
    payload = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "tabs": [
            {
                "key": r.key,
                "label": r.label,
                "body_len": r.state.get("bodyLen"),
                "tolerance_pct": 20,
            }
            for r in results if r.state.get("bodyLen")
        ],
    }
    BASELINES_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return BASELINES_PATH


def save_pixel_baselines(results: list) -> Path:
    """Copy each tab's current screenshot into pixel_baselines/<key>.png.

    Called by ``regression_test.py --update-pixel-baselines``. Skips any
    tab that did not capture a screenshot.
    """
    PIXEL_BASELINES_DIR.mkdir(parents=True, exist_ok=True)
    for r in results:
        if r.screenshot_path:
            src = PROJECT_ROOT / r.screenshot_path
            if src.exists():
                dst = PIXEL_BASELINES_DIR / f"{r.key}.png"
                dst.write_bytes(src.read_bytes())
    return PIXEL_BASELINES_DIR


def pixel_diff(
    baseline_path: Path,
    current_path: Path,
    diff_visual_path: Path,
    threshold: int = 30,
    tolerance_pct: float = 2.0,
) -> dict:
    """Compare two PNGs pixel-by-pixel using max-channel diff threshold.

    Returns dict with: matched (bool), diff_pixels, total_pixels, diff_pct,
    actual_pct. A diff is counted if the max channel diff > threshold.
    Saves a side-by-side visualization to diff_visual_path on mismatch.

    Pillow + numpy are required. Returns ``{"matched": None, "skipped": True,
    "reason": "..."}`` when either input is missing or libs unavailable.
    """
    if not HAS_PIL:
        return {"matched": None, "skipped": True, "reason": "Pillow/numpy not installed"}
    if not baseline_path.exists():
        return {"matched": None, "skipped": True, "reason": "baseline not found"}
    if not current_path.exists():
        return {"matched": None, "skipped": True, "reason": "current screenshot not found"}

    try:
        a = np.array(Image.open(baseline_path).convert("RGB"))
        b = np.array(Image.open(current_path).convert("RGB"))
    except Exception as e:
        return {"matched": None, "skipped": True, "reason": f"image open failed: {e}"}

    if a.shape != b.shape:
        # Resize current to baseline size so we can compare proportions
        b_img = Image.open(current_path).convert("RGB").resize(
            (a.shape[1], a.shape[0])
        )
        b = np.array(b_img)

    # Max channel difference per pixel
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    diff_pixels = int((diff > threshold).sum())
    total_pixels = int(diff.size)
    diff_pct = diff_pixels / total_pixels * 100 if total_pixels else 0.0
    matched = diff_pct <= tolerance_pct

    # Save diff visualization only when meaningful (some diff)
    if not matched and diff_pixels > 0:
        try:
            # Build a small overlay image: red where diff > threshold
            overlay = np.zeros_like(a)
            mask = diff > threshold
            overlay[mask] = [255, 0, 0]  # red
            # Blend original current with overlay
            blended = (a.astype(np.float32) * 0.6 + overlay.astype(np.float32) * 0.4)
            blended = blended.clip(0, 255).astype(np.uint8)
            Image.fromarray(blended).save(diff_visual_path)
        except Exception:
            pass

    return {
        "matched": matched,
        "diff_pixels": diff_pixels,
        "total_pixels": total_pixels,
        "diff_pct": round(diff_pct, 3),
        "tolerance_pct": tolerance_pct,
    }


@dataclass
class TabSpec:
    """Definition of one tab to regression-test."""
    key: str
    label: str  # exact text of the nav button
    expected_data_tests: tuple[str, ...] = ()  # selectors that MUST be present
    min_body_len: int = 5000  # DOM must have at least this many chars
    body_len_baseline: Optional[int] = None  # known-good bodyLen (filled at baseline-update time)
    body_len_tolerance_pct: int = 20  # ±% tolerance when body_len_baseline is set


# 8 main tabs — order matches the nav order in App.tsx
TAB_SPECS: list[TabSpec] = [
    TabSpec("overview", "Overview",
            expected_data_tests=("tab-overview",),
            min_body_len=3000,
            ),
    TabSpec("compare", "Compare",
            expected_data_tests=("tab-compare",),
            min_body_len=8000,
            ),
    TabSpec("portfolio", "Portfolio",
            expected_data_tests=("tab-portfolio", "risk-parity-section"),
            min_body_len=10000,
            ),
    TabSpec("macro", "Macro",
            expected_data_tests=("tab-macro",),
            min_body_len=10000,
            ),
    TabSpec("simulate", "Simulate",
            expected_data_tests=("tab-simulate",),
            min_body_len=8000,
            ),
    TabSpec("cycles", "Cycles",
            expected_data_tests=("tab-cycles",),
            min_body_len=12000,
            ),
    TabSpec("btc_cycles", "BTC Cycles",
            expected_data_tests=("tab-btc-cycles",),
            min_body_len=12000,
            ),
    TabSpec("equity_valuations", "Equity Valuations",
            expected_data_tests=("tab-equity-valuations", "buffett-indicator-section"),
            min_body_len=18000,
            ),
]


@dataclass
class TabResult:
    """Result of regression-testing one tab."""
    key: str
    label: str
    started_at: float
    finished_at: float
    screenshot_path: Optional[str] = None
    state: dict = field(default_factory=dict)
    missing_data_tests: list[str] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    console_errors: list[dict] = field(default_factory=list)
    api_failures: list[dict] = field(default_factory=list)
    body_len_status: str = "unknown"  # "ok" | "below_min" | "above_baseline_tolerance"
    body_len_deviation_pct: Optional[float] = None
    passed: bool = False
    failure_reasons: list[str] = field(default_factory=list)
    pixel_diff: Optional[dict] = None  # populated only when --pixel-diff is set
    diff_visual_path: Optional[str] = None  # path to diff overlay image (when above tolerance)


def check_backend(url: str = BACKEND_URL, timeout: float = 3.0) -> tuple[bool, str]:
    """Verify the backend is reachable. Returns (ok, message)."""
    try:
        t0 = time.time()
        with urllib.request.urlopen(f"{url}/api/assets", timeout=timeout) as r:
            elapsed = time.time() - t0
            return r.status == 200, f"HTTP {r.status} in {elapsed:.2f}s"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


async def test_one_tab(
    session: EdgeCaptureSession,
    spec: TabSpec,
    out_dir: Path,
    capture_screenshots: bool,
    pixel_diff_enabled: bool = False,
) -> TabResult:
    """Drive one tab through the regression checks."""
    started = time.time()
    result = TabResult(key=spec.key, label=spec.label, started_at=started, finished_at=started)

    # 1. click the tab
    if not await session.click_tab(spec.label):
        result.failure_reasons.append(f"Tab button {spec.label!r} not found in nav")
        result.finished_at = time.time()
        return result

    # 2. wait for DOM to stabilize AND all expected selectors to appear
    state = await session.wait_for_stable(
        expected_data_tests=spec.expected_data_tests,
        timeout=45,
        min_body_len=spec.min_body_len // 2,
    )
    if not state:
        # Fallback: still take what we have
        state = await session.get_dom_state()
    result.state = state

    # 3. capture screenshot
    if capture_screenshots:
        png = await session.fullpage()
        png_path = out_dir / f"{spec.key}.png"
        png_path.write_bytes(png)
        result.screenshot_path = str(png_path.relative_to(PROJECT_ROOT))

    # 4. structural checks
    body_len = state.get("bodyLen", 0)
    has_eb = state.get("hasErrorBoundary", False)
    if has_eb:
        result.failure_reasons.append("ErrorBoundary caught a render error (visible 'Runtime error caught')")
    if body_len < spec.min_body_len:
        result.body_len_status = "below_min"
        result.failure_reasons.append(
            f"bodyLen {body_len} below minimum {spec.min_body_len}"
        )
    if spec.body_len_baseline:
        dev = abs(body_len - spec.body_len_baseline) / spec.body_len_baseline * 100
        result.body_len_deviation_pct = round(dev, 1)
        if dev > spec.body_len_tolerance_pct:
            result.body_len_status = "above_baseline_tolerance"
            result.failure_reasons.append(
                f"bodyLen {body_len} deviates {dev:.1f}% from baseline "
                f"{spec.body_len_baseline} (tolerance ±{spec.body_len_tolerance_pct}%)"
            )
        else:
            result.body_len_status = "ok"
    else:
        result.body_len_status = "ok" if body_len >= spec.min_body_len else "below_min"

    # 5. selector presence
    present = set(state.get("dataTests", []))
    missing = [t for t in spec.expected_data_tests if t not in present]
    if missing:
        result.missing_data_tests = missing
        result.failure_reasons.append(
            f"Missing expected data-test selectors: {missing}"
        )

    # 6. error / network-failure checks
    result.errors = list(session.errors)
    result.console_errors = list(session.console_errors)
    result.api_failures = list(session.api_failures)
    if result.errors:
        result.failure_reasons.append(
            f"{len(result.errors)} Runtime.exceptionThrown events: "
            f"{[e['text'] for e in result.errors][:3]}"
        )
    # Console errors are tolerated (browser logs us harmless warnings), but
    # cumulative count > 0 of NETWORK-related console errors is suspicious
    api_console_errors = [c for c in result.console_errors if "fetch" in c.get("text", "").lower()]
    if api_console_errors:
        result.failure_reasons.append(
            f"{len(api_console_errors)} fetch/network console errors"
        )
    if result.api_failures:
        result.failure_reasons.append(
            f"{len(result.api_failures)} /api/* 4xx/5xx responses: "
            f"{[(f['status'], f['url']) for f in result.api_failures][:3]}"
        )

    result.passed = not result.failure_reasons
    result.finished_at = time.time()

    # 7. pixel diff (optional, off by default — DOM checks are primary)
    if pixel_diff_enabled and HAS_PIL:
        baseline = PIXEL_BASELINES_DIR / f"{spec.key}.png"
        current = PROJECT_ROOT / result.screenshot_path if result.screenshot_path else None
        diff_visual = out_dir / f"{spec.key}-pixel-diff.png"
        if current and current.exists():
            pd = pixel_diff(baseline, current, diff_visual)
            result.pixel_diff = pd
            if pd.get("matched") is False:
                result.failure_reasons.append(
                    f"Pixel diff {pd['diff_pct']:.2f}% exceeds tolerance "
                    f"{pd['tolerance_pct']}% "
                    f"({pd['diff_pixels']:,} of {pd['total_pixels']:,} pixels)"
                )
                result.diff_visual_path = str(diff_visual.relative_to(PROJECT_ROOT))
                result.passed = False
            elif pd.get("matched") is True:
                # matched
                pass

    # Reset per-tab accumulators on the session so each tab is independent
    session.errors.clear()
    session.console_errors.clear()
    session.api_failures.clear()
    return result


def write_report(results: list[TabResult], out_dir: Path, all_passed: bool) -> Path:
    """Write a markdown report of the regression run."""
    report_path = out_dir / "report.md"
    lines = [
        f"# Regression Test Report — {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"**Result**: {'✅ PASS' if all_passed else '❌ FAIL'}  ",
        f"**Tabs tested**: {len(results)}  ",
        f"**Tabs passed**: {sum(1 for r in results if r.passed)} / {len(results)}",
        "",
        "## Summary",
        "",
        "| Tab | Status | bodyLen | Δ% | Errors | API |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in results:
        status = "✅" if r.passed else "❌"
        body = r.state.get("bodyLen", 0)
        dev = f"{r.body_len_deviation_pct}%" if r.body_len_deviation_pct is not None else "—"
        nerr = len(r.errors) + len(r.console_errors)
        napi = len(r.api_failures)
        lines.append(f"| {r.label} | {status} | {body} | {dev} | {nerr} | {napi} |")

    lines.extend(["", "## Per-tab details", ""])
    for r in results:
        lines.append(f"### {r.label}")
        lines.append("")
        lines.append(f"- **Status**: {'PASS' if r.passed else 'FAIL'}")
        lines.append(f"- **Duration**: {r.finished_at - r.started_at:.2f}s")
        lines.append(f"- **bodyLen**: {r.state.get('bodyLen', '?')}")
        lines.append(f"- **H2/H3 headers**: {r.state.get('h2', [])[:3]}")
        lines.append(f"- **data-tests present**: {r.state.get('dataTests', [])}")
        lines.append(f"- **data-tests missing**: {r.missing_data_tests}")
        if r.screenshot_path:
            lines.append(f"- **Screenshot**: [{Path(r.screenshot_path).name}]({r.screenshot_path})")
        if r.errors:
            lines.append(f"- **Runtime errors**:")
            for e in r.errors[:5]:
                lines.append(f"  - `{e['text']}: {e['description'][:140]}`")
        if r.api_failures:
            lines.append(f"- **/api/* failures**:")
            for e in r.api_failures[:5]:
                lines.append(f"  - `{e['status']} {e['url']}`")
        if r.failure_reasons:
            lines.append(f"- **Failure reasons**:")
            for reason in r.failure_reasons:
                lines.append(f"  - {reason}")
        lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


async def run(
    frontend_url: str,
    tabs: list[TabSpec],
    out_dir: Path,
    capture_screenshots: bool,
    update_baselines: bool = False,
    update_pixel_baselines: bool = False,
    pixel_diff_enabled: bool = False,
) -> int:
    # Pre-flight: backend reachable?
    ok, msg = check_backend()
    print(f"Backend pre-flight: {msg}")
    if not ok:
        print("[FAIL] Backend is not reachable. Start uvicorn on :8002 first.")
        return 2

    print(f"Frontend URL:        {frontend_url}")
    print(f"Output dir:          {out_dir}")
    print(f"Tabs to test:        {[t.key for t in tabs]}")
    print(f"Capture screenshots: {capture_screenshots}")
    print(f"Update baselines:    {update_baselines}")
    print(f"Update pixel baseline: {update_pixel_baselines}")
    print(f"Pixel diff enabled:  {pixel_diff_enabled}")
    print()

    out_dir.mkdir(parents=True, exist_ok=True)

    results: list[TabResult] = []
    try:
        async with EdgeCaptureSession(frontend_url, load_wait=5.0) as session:
            for spec in tabs:
                print(f"--- {spec.label} ---")
                result = await test_one_tab(
                    session, spec, out_dir, capture_screenshots, pixel_diff_enabled,
                )
                results.append(result)
                body = result.state.get("bodyLen", "?")
                status = "PASS" if result.passed else "FAIL"
                extras = []
                if result.missing_data_tests:
                    extras.append(f"missing={result.missing_data_tests}")
                if result.errors:
                    extras.append(f"err={len(result.errors)}")
                if result.api_failures:
                    extras.append(f"api={len(result.api_failures)}")
                extra_str = f"  ({'; '.join(extras)})" if extras else ""
                print(f"  {status}  bodyLen={body}  ({result.finished_at - result.started_at:.2f}s){extra_str}")
                if not result.passed:
                    for reason in result.failure_reasons:
                        print(f"     - {reason}")
                print()
    except EdgeCaptureError as e:
        print(f"[FAIL] Edge/CDP error: {e}", file=sys.stderr)
        return 2

    all_passed = all(r.passed for r in results)
    report_path = write_report(results, out_dir, all_passed)
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(
        {"all_passed": all_passed, "results": [asdict(r) for r in results]},
        indent=2,
        default=str,
    ), encoding="utf-8")
    print(f"\nReport:  {report_path.relative_to(PROJECT_ROOT)}")
    print(f"Summary: {summary_path.relative_to(PROJECT_ROOT)}")
    print(f"Result: {'PASS' if all_passed else 'FAIL'} — "
          f"{sum(1 for r in results if r.passed)}/{len(results)} tabs OK")
    if update_baselines:
        bl = save_baselines(results)
        print(f"Baselines updated: {bl.relative_to(PROJECT_ROOT)}")
    if update_pixel_baselines:
        pdir = save_pixel_baselines(results)
        print(f"Pixel baselines updated: {pdir.relative_to(PROJECT_ROOT)}/")
        return 0  # explicit success after baseline update
    return 0 if all_passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_FRONTEND_URL, help="Frontend URL")
    parser.add_argument("--tabs", nargs="*", help="Subset of tab keys to test (default: all)")
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="Skip screenshot capture (DOM checks only, much faster)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory (default: screenshots/regression_runs/<timestamp>)",
    )
    parser.add_argument(
        "--update-baselines",
        action="store_true",
        help="Record current bodyLen values as new baselines and exit "
             "(writes to screenshots/baselines.json)",
    )
    parser.add_argument(
        "--update-pixel-baselines",
        action="store_true",
        help="Copy each tab's current screenshot into pixel_baselines/<key>.png "
             "as the new visual baseline and exit",
    )
    parser.add_argument(
        "--pixel-diff",
        action="store_true",
        help="Compare each tab's screenshot against pixel_baselines/<key>.png "
             "after capturing. Fails tab if >2%% of pixels differ. Slower.",
    )
    args = parser.parse_args()
    selected = load_baselines(TAB_SPECS)
    if args.tabs:
        wanted = set(args.tabs)
        missing = wanted - {t.key for t in selected}
        if missing:
            print(f"Unknown tab keys: {missing}", file=sys.stderr)
            print(f"Valid keys: {[t.key for t in TAB_SPECS]}", file=sys.stderr)
            return 2
        selected = [t for t in selected if t.key in wanted]

    out_dir = args.out_dir or (HERE / "regression_runs" / time.strftime("%Y%m%d-%H%M%S"))
    return asyncio.run(run(
        args.url,
        selected,
        out_dir,
        not args.no_screenshots,
        args.update_baselines,
        args.update_pixel_baselines,
        args.pixel_diff,
    ))


if __name__ == "__main__":
    sys.exit(main())
