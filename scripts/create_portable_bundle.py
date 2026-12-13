"""
Assemble a self-contained portable CampusIQ distribution:
- CampusIQ_Portable/
- CampusIQ_Portable.zip

Can be copied to any Windows 11 machine (USB / folder / zip extract) and launched
with a single double-click on run_app.bat (no admin rights, no pre-installed
PostgreSQL, no pre-installed Python, and works with or without Node.js).
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PORTABLE_DIR = ROOT_DIR / "CampusIQ_Portable"
ZIP_PATH = ROOT_DIR / "CampusIQ_Portable.zip"


def _ignore_patterns(_dir: str, names: list[str]) -> set[str]:
    skip = {"__pycache__", ".pytest_cache", "node_modules", ".vite", ".git", "uploads"}
    return {n for n in names if n in skip or n.endswith(".pyc") or n.endswith(".log")}


def build_bundle() -> None:
    if not (ROOT_DIR / "frontend" / "dist" / "index.html").exists():
        raise RuntimeError("frontend/dist/index.html missing. Run 'npm run build' inside frontend/ first.")
    if not (ROOT_DIR / ".pg_local" / "pgsql" / "bin" / "pg_ctl.exe").exists():
        raise RuntimeError("Portable PostgreSQL binaries missing in .pg_local/pgsql.")

    if PORTABLE_DIR.exists():
        shutil.rmtree(PORTABLE_DIR)
    PORTABLE_DIR.mkdir(parents=True, exist_ok=True)

    # Copy core directories
    for folder in ("backend", "frontend", "ml", "database", "scripts", "tests", "datasets", "models", "docs"):
        src = ROOT_DIR / folder
        if src.exists():
            shutil.copytree(src, PORTABLE_DIR / folder, ignore=_ignore_patterns)

    # Ensure empty storage/uploads directory exists
    (PORTABLE_DIR / "backend" / "storage" / "uploads").mkdir(parents=True, exist_ok=True)

    # Copy portable PostgreSQL 16.6 binaries (without machine-specific .pg_local/data)
    shutil.copytree(ROOT_DIR / ".pg_local" / "pgsql", PORTABLE_DIR / ".pg_local" / "pgsql")

    # Bundle uv.exe if available on this machine so target PC needs zero Python preinstall
    uv_candidates = [
        ROOT_DIR / ".tools" / "uv" / "uv.exe",
        Path.home() / ".local" / "bin" / "uv.exe",
    ]
    uv_found = next((p for p in uv_candidates if p.exists()), None)
    if uv_found:
        (PORTABLE_DIR / ".tools" / "uv").mkdir(parents=True, exist_ok=True)
        shutil.copy2(uv_found, PORTABLE_DIR / ".tools" / "uv" / "uv.exe")
        print(f"[OK] Bundled portable uv.exe from {uv_found}")

    # Copy root launcher & config files
    for fname in ("run_app.bat", "stop_app.bat", "DEMO_LOGINS.txt", ".env.example", ".gitignore", "README.md"):
        src = ROOT_DIR / fname
        if src.exists():
            shutil.copy2(src, PORTABLE_DIR / fname)

    # Write target-machine portable guide
    guide = (
        "CampusIQ Portable Edition — Quick Launch Guide (Any Windows 11 Machine)\n"
        "=======================================================================\n\n"
        "1. Extract CampusIQ_Portable.zip anywhere (e.g., Desktop or D:\\CampusIQ_Portable).\n"
        "2. Double-click run_app.bat.\n"
        "   - No Administrator privileges required.\n"
        "   - Automatically creates .venv with Python 3.11 via bundled .tools\\uv\\uv.exe\n"
        "     and installs required Python packages.\n"
        "   - Uses Node.js Vite if installed, OR automatically launches the built-in\n"
        "     portable static server (scripts\\serve_static_frontend.py) if Node.js is absent.\n"
        "   - Starts bundled PostgreSQL 16.6 with username 'postgres' & password 'postgres',\n"
        "     applies Alembic migrations, verifies all UCI & login datasets are readable,\n"
        "     seeds demo data, verifies all demo accounts, and opens http://localhost:5173.\n"
        "3. Open DEMO_LOGINS.txt (or datasets\\demo_credentials.csv / .json) for login details.\n"
        "4. Double-click stop_app.bat when finished to shut down all services cleanly.\n"
    )
    (PORTABLE_DIR / "PORTABLE_SETUP_GUIDE.txt").write_text(guide, encoding="utf-8")

    # Package zip archive
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in PORTABLE_DIR.rglob("*"):
            if file_path.is_file():
                arcname = Path("CampusIQ_Portable") / file_path.relative_to(PORTABLE_DIR)
                zf.write(file_path, arcname)

    dir_mb = sum(f.stat().st_size for f in PORTABLE_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    zip_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
    print(f"[OK] Portable directory created: {PORTABLE_DIR} ({dir_mb:.2f} MB)")
    print(f"[OK] Portable ZIP archive created: {ZIP_PATH} ({zip_mb:.2f} MB)")


if __name__ == "__main__":
    build_bundle()
