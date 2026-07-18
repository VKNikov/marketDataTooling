#!/usr/bin/env python3
"""Reusable Edge headless CDP capture library.

One async session, one Edge process, one websocket. Designed for the
regression-test framework but useful for ad-hoc debugging too.

Public API:
    async with EdgeCaptureSession(url) as s:
        await s.click_tab("Overview")
        state = await s.wait_for_stable(expected_data_tests=["buffett-indicator-section"])
        png = await s.fullpage()
        png, bbox = await s.section("buffett-indicator-section")
        errors = s.errors  # accumulated since session start

The session auto-cleans the Edge process and temp user-data-dir on exit
(including on exception via ``__aexit__``).

Tested against Edge 125+ on Windows 10/11 with --remote-debugging-port.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Iterable

import websockets

EDGE_WIN = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
EDGE_LINUX = "/usr/bin/microsoft-edge"
EDGE_MAC = "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"


def find_edge() -> str:
    """Pick the first Edge binary that exists on the host."""
    for candidate in (EDGE_WIN, EDGE_LINUX, EDGE_MAC):
        if Path(candidate).exists():
            return candidate
    # Fall back to PATH
    import shutil as _sh
    found = _sh.which("msedge") or _sh.which("microsoft-edge") or _sh.which("edge")
    if found:
        return found
    raise FileNotFoundError(
        "Microsoft Edge not found. Set EDGE_PATH env var or install Edge."
    )


class EdgeCaptureError(RuntimeError):
    """Raised when Edge fails to start or a CDP call fails."""


class EdgeCaptureSession:
    """Async context manager that owns one Edge headless session.

    Captures the FIRST page target (a vanilla about:blank page that Edge
    auto-creates in headless mode), then navigates it to ``url``.

    All CDP calls go through this session's ``send()`` method, which uses
    a single consumer task to dispatch incoming frames (responses vs
    events) so no message is ever lost.

    Errors are aggregated on:
        - ``self.errors``            - Runtime.exceptionThrown details
        - ``self.console_errors``    - Log.entryAdded with level=error
        - ``self.api_failures``      - Network.responseReceived 4xx/5xx on /api/*

    The caller reads these AFTER calling ``click_tab`` + ``wait_for_stable``
    to detect render failures, JS exceptions, and backend errors.
    """

    DEFAULT_WINDOW_SIZE = "1400,2400"
    DEFAULT_DEBUG_PORT = 9224
    DEFAULT_LOAD_WAIT = 3.5  # seconds; gives initial paint time before polling for stability
    DEFAULT_STABILITY_TIMEOUT = 20  # seconds; max wait for bodyLen to converge
    STABILITY_WINDOW = 3  # consecutive equal bodyLen reads to consider "stable"

    def __init__(
        self,
        url: str,
        *,
        debug_port: int | None = None,
        window_size: str | None = None,
        load_wait: float | None = None,
        stability_timeout: float | None = None,
        user_data_dir: Path | None = None,
        extra_chrome_flags: Iterable[str] = (),
    ) -> None:
        self.url = url
        self.debug_port = debug_port or int(os.environ.get("EDGE_DEBUG_PORT", self.DEFAULT_DEBUG_PORT))
        self.window_size = window_size or self.DEFAULT_WINDOW_SIZE
        self.load_wait = load_wait if load_wait is not None else self.DEFAULT_LOAD_WAIT
        self.stability_timeout = (
            stability_timeout if stability_timeout is not None else self.DEFAULT_STABILITY_TIMEOUT
        )
        self.user_data_dir = user_data_dir or (Path(os.environ.get("TEMP", "/tmp")) / f"edge-cdp-{self.debug_port}")
        self.extra_chrome_flags = list(extra_chrome_flags)

        self._proc: subprocess.Popen | None = None
        self._ws = None  # type: ignore[var-annotated]
        self._ws_url: str | None = None
        self._session_id: str | None = None
        self._mid = 0
        self._pending: dict[int, asyncio.Future] = {}
        self._consumer_task: asyncio.Task | None = None

        # Public error accumulators (read after each interaction)
        self.errors: list[dict] = []
        self.console_errors: list[dict] = []
        self.api_failures: list[dict] = []

    # ----- lifecycle ------------------------------------------------------

    async def __aenter__(self) -> "EdgeCaptureSession":
        await self._launch()
        await self._connect()
        # Start consumer FIRST so responses to subsequent sends are
        # dispatched correctly. Without this, events would queue in
        # the websocket buffer and responses would never arrive.
        await self._start_consumer()
        await self._attach_to_first_page()
        await self._navigate_and_initial_wait()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self._cleanup()

    # ----- internal helpers ----------------------------------------------

    def _edge_args(self) -> list[str]:
        user_data = Path(self.user_data_dir)
        args = [
            find_edge(),
            f"--remote-debugging-port={self.debug_port}",
            f"--user-data-dir={user_data}",
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=Translate,BackForwardCache,msEdgeAutoProfile",
            f"--window-size={self.window_size}",
        ]
        args.extend(self.extra_chrome_flags)
        args.append("about:blank")
        return args

    async def _launch(self) -> None:
        # Clean any stale user-data-dir from a previous run
        if self.user_data_dir.exists():
            shutil.rmtree(self.user_data_dir, ignore_errors=True)
        args = self._edge_args()
        try:
            self._proc = subprocess.Popen(
                args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError as e:
            raise EdgeCaptureError(f"Edge binary not found: {args[0]}") from e

        # Wait for /json/version to respond (max 10s)
        for _ in range(40):
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.debug_port}/json/version", timeout=1
                ) as r:
                    payload = json.loads(r.read())
                    self._ws_url = payload["webSocketDebuggerUrl"]
                    return
            except Exception:
                await asyncio.sleep(0.25)
        self._proc.terminate()
        self._proc.wait(timeout=2)
        raise EdgeCaptureError(
            f"Edge did not open debug port {self.debug_port} within 10s"
        )

    async def _connect(self) -> None:
        self._ws = await websockets.connect(self._ws_url, max_size=20_000_000)

    async def _enable(self) -> None:
        """Deprecated - domains are now enabled in _attach_to_first_page.
        Kept as no-op for backward compatibility with older call sites."""
        return

    async def _attach_to_first_page(self) -> None:
        # In headless=new Edge creates one page target on about:blank.
        ts = await self.send("Target.getTargets")
        pages = [t for t in ts["result"]["targetInfos"] if t["type"] == "page"]
        if not pages:
            raise EdgeCaptureError("Edge started but no page targets found")
        at = await self.send(
            "Target.attachToTarget",
            {"targetId": pages[0]["targetId"], "flatten": True},
        )
        self._session_id = at["result"]["sessionId"]
        # Enable all needed domains on the attached page session.
        # (Browser-level enable of Page/Runtime/Network/Log is not
        # supported in current Edge versions — must be per-session.)
        for domain in ("Page.enable", "Runtime.enable", "Network.enable", "Log.enable"):
            await self.send(domain, sid=self._session_id)

    async def _start_consumer(self) -> None:
        self._consumer_task = asyncio.create_task(self._consume_loop())

    async def _consume_loop(self) -> None:
        """Single consumer of the websocket. Dispatches responses vs events."""
        try:
            async for raw in self._ws:
                msg = json.loads(raw)
                if msg.get("id") is not None:
                    fut = self._pending.pop(msg["id"], None)
                    if fut and not fut.done():
                        fut.set_result(msg)
                else:
                    self._handle_event(msg)
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    def _handle_event(self, msg: dict) -> None:
        method = msg.get("method", "")
        params = msg.get("params") or {}
        if method == "Runtime.exceptionThrown":
            details = params.get("exceptionDetails", {}) or {}
            exc = details.get("exception", {}) or {}
            self.errors.append(
                {
                    "kind": "exception",
                    "text": details.get("text", ""),
                    "description": exc.get("description", ""),
                    "url": details.get("url", ""),
                }
            )
        elif method == "Log.entryAdded":
            entry = params.get("entry", {}) or {}
            if entry.get("level") == "error":
                self.console_errors.append(
                    {"source": entry.get("source"), "text": entry.get("text", "")}
                )
        elif method == "Network.responseReceived":
            resp = params.get("response", {}) or {}
            status = resp.get("status", 200)
            url = resp.get("url", "")
            if 400 <= status < 600 and "/api/" in url:
                self.api_failures.append(
                    {"status": status, "url": url, "method": "GET"}
                )

    async def _navigate_and_initial_wait(self) -> None:
        await self.send("Page.navigate", {"url": self.url}, sid=self._session_id)
        if self.load_wait > 0:
            await asyncio.sleep(self.load_wait)

    async def _cleanup(self) -> None:
        try:
            if self._consumer_task:
                self._consumer_task.cancel()
                try:
                    await asyncio.wait_for(self._consumer_task, timeout=2)
                except (asyncio.CancelledError, asyncio.TimeoutError, Exception):
                    pass
            if self._ws:
                try:
                    await self._ws.close()
                except Exception:
                    pass
        finally:
            if self._proc:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            if self.user_data_dir.exists():
                shutil.rmtree(self.user_data_dir, ignore_errors=True)

    # ----- public API -----------------------------------------------------

    async def send(self, method: str, params: dict | None = None, sid: str | None = None) -> dict:
        """Send one CDP command and return the response result dict.

        Raises EdgeCaptureError on CDP-level error or timeout.
        """
        self._mid += 1
        msg = {"id": self._mid, "method": method}
        if params:
            msg["params"] = params
        if sid or self._session_id:
            msg["sessionId"] = sid or self._session_id

        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self._pending[self._mid] = fut

        await self._ws.send(json.dumps(msg))
        try:
            response = await asyncio.wait_for(fut, timeout=30)
        except asyncio.TimeoutError:
            self._pending.pop(self._mid, None)
            raise EdgeCaptureError(f"CDP call {method} timed out after 30s")

        if "error" in response:
            raise EdgeCaptureError(f"CDP {method}: {response['error']}")
        return response

    async def evaluate(self, expression: str) -> dict:
        """Convenience: Runtime.evaluate that returns the deserialized value."""
        r = await self.send(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": True,
            },
            sid=self._session_id,
        )
        result = r.get("result", {}).get("result", {})
        value = result.get("value")
        return {"value": value, "_exception": result.get("exceptionDetails")}

    async def click_tab(self, label: str) -> bool:
        """Click the first nav button whose text matches ``label`` exactly.

        Returns True if found and clicked, False otherwise.
        """
        js = f"""
        (() => {{
            const target = {label!r};
            const candidates = document.querySelectorAll("nav button, [role=tab], button");
            const btn = Array.from(candidates).find(b => b.textContent.trim() === target);
            if (btn) {{ btn.click(); return true; }}
            return false;
        }})()
        """
        r = await self.evaluate(js)
        return bool(r["value"])

    async def get_dom_state(self) -> dict:
        """Return a dict describing the current DOM state of the page."""
        js = """
        (() => {
            const dataTests = new Set();
            document.querySelectorAll("[data-test]").forEach(e => dataTests.add(e.getAttribute("data-test")));
            return JSON.stringify({
                title: document.title,
                bodyLen: document.body ? document.body.innerHTML.length : 0,
                visibleTextLen: document.body ? document.body.innerText.length : 0,
                h2: Array.from(document.querySelectorAll("h2,h3")).slice(0, 5)
                    .map(h => h.textContent.trim().substring(0, 80)),
                dataTests: Array.from(dataTests),
                url: location.href,
                hasErrorBoundary: document.body && document.body.innerText.includes("Runtime error caught"),
            });
        })()
        """
        raw = (await self.evaluate(js))["value"]
        try:
            return json.loads(raw) if isinstance(raw, str) else {}
        except json.JSONDecodeError:
            return {}

    async def wait_for_stable(
        self,
        *,
        expected_data_tests: Iterable[str] = (),
        timeout: float | None = None,
        poll_interval: float = 0.4,
        min_body_len: int = 1000,
    ) -> dict | None:
        """Poll until bodyLen is equal across STABILITY_WINDOW reads AND
        every ``expected_data_tests`` selector is present in the DOM.

        Returns the final DOM state dict on success, None on timeout.
        """
        deadline = time.monotonic() + (timeout if timeout is not None else self.stability_timeout)
        last_body_len = None
        same_count = 0
        expected = list(expected_data_tests)
        while time.monotonic() < deadline:
            await asyncio.sleep(poll_interval)
            try:
                state = await self.get_dom_state()
            except Exception:
                continue
            body_len = state.get("bodyLen", 0)
            if body_len < min_body_len:
                same_count = 0
                last_body_len = body_len
                continue
            if body_len == last_body_len:
                same_count += 1
            else:
                same_count = 0
                last_body_len = body_len
            tests_ok = all(t in state.get("dataTests", []) for t in expected)
            if same_count >= self.STABILITY_WINDOW and tests_ok:
                return state
        return None

    async def fullpage(self) -> bytes:
        """Capture the entire scrollable page as PNG bytes."""
        r = await self.send(
            "Page.captureScreenshot",
            {"format": "png", "captureBeyondViewport": True},
            sid=self._session_id,
        )
        return base64.b64decode(r["result"]["data"])

    async def section(self, data_test: str) -> tuple[bytes | None, dict | None]:
        """Capture the element matching ``[data-test=...]`` as PNG bytes.

        Returns ``(None, None)`` if no such element is in the DOM.
        Otherwise returns ``(png_bytes, {x, y, w, h})``.
        """
        js = f"""
        (() => {{
            const el = document.querySelector('[data-test="{data_test}"]');
            if (!el) return null;
            el.scrollIntoView({{block: 'start'}});
            const r = el.getBoundingClientRect();
            return JSON.stringify({{
                x: Math.round(r.x),
                y: Math.round(window.scrollY + r.y),
                w: Math.round(r.width),
                h: Math.round(r.height),
            }});
        }})()
        """
        bbox_raw = (await self.evaluate(js))["value"]
        if not bbox_raw:
            return None, None
        bbox = json.loads(bbox_raw) if isinstance(bbox_raw, str) else bbox_raw
        r = await self.send(
            "Page.captureScreenshot",
            {
                "format": "png",
                "clip": {
                    "x": bbox["x"], "y": bbox["y"],
                    "width": bbox["w"], "height": bbox["h"],
                    "scale": 1,
                },
            },
            sid=self._session_id,
        )
        return base64.b64decode(r["result"]["data"]), bbox


# ----- CLI smoke test ---------------------------------------------------

async def _smoke():
    """Run a minimal smoke test against http://127.0.0.1:3000/.

    Usage:  python cdp_capture.py  (with servers running)
    """
    url = os.environ.get("SMOKE_URL", "http://127.0.0.1:3000/")
    out = Path("_cdp_smoke")
    out.mkdir(parents=True, exist_ok=True)
    async with EdgeCaptureSession(url, load_wait=4.0) as s:
        state = await s.wait_for_stable(expected_data_tests=[])
        print(f"DOM state: title={state.get('title')!r} bodyLen={state.get('bodyLen')}")
        print(f"dataTests: {state.get('dataTests')}")
        png = await s.fullpage()
        (out / "smoke_fullpage.png").write_bytes(png)
        print(f"fullpage: {len(png)} bytes -> {out/'smoke_fullpage.png'}")

        # Try clicking through every tab
        for label in ("Overview", "Compare", "Portfolio", "Macro",
                      "Simulate", "Cycles", "BTC Cycles", "Equity Valuations"):
            ok = await s.click_tab(label)
            print(f"click {label!r}: {'ok' if ok else 'NOT FOUND'}")
            # give page a tick to react
            await asyncio.sleep(0.3)

        # Now try clicking Equity Valuations and grab a section screenshot
        ok = await s.click_tab("Equity Valuations")
        print(f"click Equity Valuations: {'ok' if ok else 'NOT FOUND'}")
        await s.wait_for_stable(expected_data_tests=["buffett-indicator-section"], timeout=10)
        png, bbox = await s.section("buffett-indicator-section")
        if png:
            (out / "smoke_buffett_section.png").write_bytes(png)
            print(f"buffett section: {len(png)} bytes bbox={bbox}")
        else:
            print("buffett section: NOT FOUND (Element vanished)")

        print(f"errors: {len(s.errors)} console: {len(s.console_errors)} api: {len(s.api_failures)}")
        if s.errors:
            for e in s.errors[:5]:
                print(f"  [exception] {e['text']}: {e['description'][:120]}")
        if s.console_errors:
            for e in s.console_errors[:5]:
                print(f"  [console] {e['text'][:120]}")
        if s.api_failures:
            for e in s.api_failures[:5]:
                print(f"  [api {e['status']}] {e['url']}")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.run(_smoke())
    else:
        asyncio.run(_smoke())
