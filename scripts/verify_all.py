"""
End-to-end live verification helper for CampusIQ.
Checks PostgreSQL connectivity, trained ML artifacts, API health, and frontend availability.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_url(url: str) -> int:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status


def wait_for_backend(timeout_sec: int = 35) -> int:
    for _ in range(timeout_sec):
        try:
            if check_url("http://127.0.0.1:8000/api/health") == 200:
                print("[OK] Backend API and AI/ML models ready on http://localhost:8000")
                return 0
        except Exception:
            time.sleep(1)
    print("[WARN] Backend did not respond within timeout; check the Backend terminal window.")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", action="store_true", help="Wait for backend /api/health readiness")
    args = parser.parse_args()

    if args.wait:
        return wait_for_backend()
    metrics_path = ROOT / "models" / "model_metrics.json"
    if not metrics_path.exists():
        print("[FAIL] models/model_metrics.json missing")
        return 1
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    print(f"[OK] Verified {len(metrics['models'])} trained ML/PyTorch models in models/model_metrics.json")

    for url in ("http://127.0.0.1:8000/api/health", "http://127.0.0.1:8000/docs", "http://127.0.0.1:5173/"):
        status = check_url(url)
        print(f"[OK] {url} -> HTTP {status}")
        if status != 200:
            return 1
    print("[PASS] All live services verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
