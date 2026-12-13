"""Render SVG architecture diagrams into high-DPI crisp PNGs using headless Chrome CDP."""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS_DIR = ROOT / "docs" / "diagrams"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9231


async def cdp_send(ws, msg_id: int, method: str, params: dict | None = None) -> dict:
    await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        data = json.loads(await ws.recv())
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(data["error"])
            return data.get("result", {})


async def render_svgs() -> None:
    targets = [
        ("architecture.svg", "architecture.png", 1200, 780),
        ("dataflow_ml.svg", "dataflow_ml.png", 1200, 500),
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        proc = subprocess.Popen(
            [
                CHROME_PATH,
                "--headless=new",
                f"--remote-debugging-port={CDP_PORT}",
                f"--user-data-dir={tmpdir}",
                "--hide-scrollbars",
                "--disable-gpu",
                "--no-first-run",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            ws_url = None
            for _ in range(30):
                try:
                    tabs = httpx.get(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=2).json()
                    page_tab = next((t for t in tabs if t.get("type") == "page"), None)
                    if page_tab:
                        ws_url = page_tab["webSocketDebuggerUrl"]
                        break
                except Exception:
                    time.sleep(0.3)
            if not ws_url:
                raise RuntimeError("Could not connect to Chrome CDP for SVG rendering.")

            async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
                mid = 1
                await cdp_send(ws, mid, "Page.enable")
                for svg_name, png_name, w, h in targets:
                    svg_path = (DIAGRAMS_DIR / svg_name).resolve().as_uri()
                    mid += 1
                    await cdp_send(
                        ws,
                        mid,
                        "Emulation.setDeviceMetricsOverride",
                        {"width": w, "height": h, "deviceScaleFactor": 2, "mobile": False},
                    )
                    mid += 1
                    await cdp_send(ws, mid, "Page.navigate", {"url": svg_path})
                    await asyncio.sleep(0.8)
                    mid += 1
                    shot = await cdp_send(ws, mid, "Page.captureScreenshot", {"format": "png"})
                    out_png = DIAGRAMS_DIR / png_name
                    out_png.write_bytes(base64.b64decode(shot["data"]))
                    print(f"[RENDERED] {png_name} ({out_png.stat().st_size // 1024} KB)")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    asyncio.run(render_svgs())
