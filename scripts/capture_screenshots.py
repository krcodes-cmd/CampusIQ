"""
Capture crisp live 1440x900 screenshots of the running CampusIQ application
using local Google Chrome headless via Chrome DevTools Protocol (CDP).
"""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
SHOTS_DIR = ROOT / "docs" / "screenshots"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9229


async def cdp_send(ws, msg_id: int, method: str, params: dict | None = None) -> dict:
    payload = {"id": msg_id, "method": method, "params": params or {}}
    await ws.send(json.dumps(payload))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(f"CDP error on {method}: {data['error']}")
            return data.get("result", {})


async def wait_ready(ws, msg_id: int, delay_sec: float = 2.0) -> int:
    await asyncio.sleep(delay_sec)
    # Wait until no obvious loading spinners remain
    for _ in range(15):
        msg_id += 1
        res = await cdp_send(
            ws,
            msg_id,
            "Runtime.evaluate",
            {
                "expression": "document.readyState === 'complete' && !document.body.innerText.includes('Loading')",
                "returnByValue": True,
            },
        )
        if res.get("result", {}).get("value") is True:
            break
        await asyncio.sleep(0.5)
    await asyncio.sleep(0.7)
    return msg_id


async def capture_all() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    # Wait for backend + frontend
    for _ in range(30):
        try:
            r1 = httpx.get("http://127.0.0.1:8000/api/health", timeout=2)
            r2 = httpx.get("http://127.0.0.1:5173/", timeout=2)
            if r1.status_code == 200 and r2.status_code == 200:
                break
        except Exception:
            time.sleep(1)

    # Pre-fetch JWT tokens for roles we want to screenshot
    def get_tokens(email: str, password: str) -> dict:
        r = httpx.post("http://127.0.0.1:8000/api/auth/login", json={"email": email, "password": password}, timeout=10)
        r.raise_for_status()
        return r.json()

    tokens = {
        "super_admin": get_tokens("superadmin@campusiq.edu", "SuperAdmin@123"),
        "college_admin": get_tokens("admin@apex.edu", "Admin@123"),
        "student": get_tokens("student@apex.edu", "Student@123"),
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        proc = subprocess.Popen(
            [
                CHROME_PATH,
                "--headless=new",
                f"--remote-debugging-port={CDP_PORT}",
                f"--user-data-dir={tmpdir}",
                "--window-size=1440,900",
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
                    time.sleep(0.4)
            if not ws_url:
                raise RuntimeError("Could not connect to Chrome CDP endpoint.")

            async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
                mid = 1
                await cdp_send(ws, mid, "Page.enable")
                mid += 1
                await cdp_send(ws, mid, "Runtime.enable")
                mid += 1
                await cdp_send(
                    ws,
                    mid,
                    "Emulation.setDeviceMetricsOverride",
                    {"width": 1440, "height": 900, "deviceScaleFactor": 1.5, "mobile": False},
                )

                async def goto_and_snap(url: str, filename: str, wait_s: float = 1.8, js_after: str | None = None):
                    nonlocal mid
                    mid += 1
                    await cdp_send(ws, mid, "Page.navigate", {"url": url})
                    mid = await wait_ready(ws, mid, wait_s)
                    if js_after:
                        mid += 1
                        await cdp_send(ws, mid, "Runtime.evaluate", {"expression": js_after, "awaitPromise": True})
                        await asyncio.sleep(1.5)
                    mid += 1
                    shot = await cdp_send(ws, mid, "Page.captureScreenshot", {"format": "png"})
                    out_path = SHOTS_DIR / filename
                    out_path.write_bytes(base64.b64decode(shot["data"]))
                    print(f"[CAPTURED] {filename} ({out_path.stat().st_size // 1024} KB)")

                async def set_session(role_key: str | None, theme: str = "light"):
                    nonlocal mid
                    if role_key is None:
                        expr = (
                            f"localStorage.removeItem('campusiq_access_token');"
                            f"localStorage.removeItem('campusiq_refresh_token');"
                            f"localStorage.setItem('campusiq_theme', '{theme}');"
                        )
                    else:
                        tok = tokens[role_key]
                        expr = (
                            f"localStorage.setItem('campusiq_access_token', '{tok['access_token']}');"
                            f"localStorage.setItem('campusiq_refresh_token', '{tok['refresh_token']}');"
                            f"localStorage.setItem('campusiq_theme', '{theme}');"
                        )
                    mid += 1
                    await cdp_send(ws, mid, "Runtime.evaluate", {"expression": expr})

                # 1. Landing Page
                await goto_and_snap("http://127.0.0.1:5173/", "01_landing.png", wait_s=1.5)
                await set_session(None, "light")
                await goto_and_snap("http://127.0.0.1:5173/", "01_landing.png", wait_s=1.5)

                # 2. Super Admin Dashboard
                await set_session("super_admin", "light")
                await goto_and_snap("http://127.0.0.1:5173/dashboard", "02_super_admin_dashboard.png", wait_s=2.2)

                # 3. College Admin Dashboard
                await set_session("college_admin", "light")
                await goto_and_snap("http://127.0.0.1:5173/dashboard", "03_college_admin_dashboard.png", wait_s=2.2)

                # 4. Student Dashboard (Light & Dark)
                await set_session("student", "light")
                await goto_and_snap("http://127.0.0.1:5173/dashboard", "04_student_dashboard_light.png", wait_s=2.4)

                await set_session("student", "dark")
                await goto_and_snap("http://127.0.0.1:5173/dashboard", "05_student_dashboard_dark.png", wait_s=2.2)

                # Back to crisp light mode for remaining module views
                await set_session("student", "light")

                # 5. AI Admission Assistant (auto-click first sample prompt so live grounded response displays)
                await goto_and_snap(
                    "http://127.0.0.1:5173/admissions/assistant",
                    "06_admission_assistant.png",
                    wait_s=1.8,
                    js_after=(
                        "const btns = Array.from(document.querySelectorAll('button'));"
                        "const b = btns.find(x => x.innerText.includes('annual tuition'));"
                        "if (b) b.click();"
                    ),
                )

                # 6. ML Performance Prediction & Model Metrics tab
                await goto_and_snap("http://127.0.0.1:5173/performance-prediction", "07_ml_performance.png", wait_s=2.0)
                await goto_and_snap(
                    "http://127.0.0.1:5173/performance-prediction",
                    "07b_ml_model_metrics.png",
                    wait_s=1.8,
                    js_after=(
                        "const btns = Array.from(document.querySelectorAll('button'));"
                        "const b = btns.find(x => x.innerText.includes('Model Metrics'));"
                        "if (b) b.click();"
                    ),
                )

                # 7. AI Resume Analyzer
                await goto_and_snap("http://127.0.0.1:5173/resume-analyzer", "08_resume_analyzer.png", wait_s=2.0)

                # 8. Career Recommendation Engine
                await goto_and_snap("http://127.0.0.1:5173/career-recommendations", "09_career_engine.png", wait_s=2.0)

                # 9. Interview Prep Assistant (reveal first answer for clear demonstration)
                await goto_and_snap(
                    "http://127.0.0.1:5173/interview-prep",
                    "10_interview_prep.png",
                    wait_s=2.0,
                    js_after=(
                        "const btns = Array.from(document.querySelectorAll('button'));"
                        "const b = btns.find(x => x.innerText.includes('Reveal Sample Answer'));"
                        "if (b) b.click();"
                    ),
                )

                # 10. Swagger API Docs
                await goto_and_snap("http://127.0.0.1:8000/docs", "11_swagger_docs.png", wait_s=2.2)

        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    asyncio.run(capture_all())
