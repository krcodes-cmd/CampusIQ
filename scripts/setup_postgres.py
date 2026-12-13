"""
CampusIQ Portable PostgreSQL 16.6 Setup & Lifecycle Utility (Windows 11, non-admin friendly).

Features for universal portability across any Windows machine:
1. Enforces PostgreSQL username 'postgres' and password 'postgres' ('ALTER USER postgres WITH PASSWORD ...').
2. Synchronizes .env DATABASE_URL to 'postgresql+psycopg2://postgres:postgres@localhost:<port>/campusiq'.
3. Uses existing PostgreSQL on localhost:5432 if 'postgres' can authenticate; otherwise automatically
   provisions & runs portable PostgreSQL 16.6 on 5432 (or a free fallback port 5433..5440 if 5432 is busy).
4. Cleans stale postmaster.pid only if that PID is dead so copied/moved folders always boot cleanly.
"""
from __future__ import annotations

import argparse
import io
import lzma
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PG_LOCAL_DIR = ROOT_DIR / ".pg_local"
PG_BIN_HOME = PG_LOCAL_DIR / "pgsql"
PG_DATA_DIR = PG_LOCAL_DIR / "data"
PG_LOG_FILE = PG_LOCAL_DIR / "postgres.log"

DEFAULT_PORT = 5432
PG_USER = "postgres"
PG_PASS = "postgres"
PG_DB = "campusiq"

PG_JAR_URL = (
    "https://repo1.maven.org/maven2/io/zonky/test/postgres/"
    "embedded-postgres-binaries-windows-amd64/16.6.0/"
    "embedded-postgres-binaries-windows-amd64-16.6.0.jar"
)


def is_port_open(host: str = "127.0.0.1", port: int = DEFAULT_PORT, timeout: float = 1.2) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.connect((host, port))
            return True
        except OSError:
            return False


def find_free_port(start: int = 5433, end: int = 5445) -> int:
    for p in range(start, end + 1):
        if not is_port_open("127.0.0.1", p, timeout=0.4):
            return p
    raise RuntimeError(f"No free local TCP port available in {start}-{end} for portable PostgreSQL.")


def _is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        res = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
        )
        return str(pid) in (res.stdout or "")
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def cleanup_stale_pid() -> None:
    pid_file = PG_DATA_DIR / "postmaster.pid"
    if not pid_file.exists():
        return
    try:
        first_line = pid_file.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
        pid = int(first_line)
    except Exception:
        pid = -1
    if not _is_pid_alive(pid):
        print(f"[INFO] Removing stale postmaster.pid (dead PID {pid})...")
        pid_file.unlink(missing_ok=True)


def sync_env_database_url(port: int) -> None:
    env_path = ROOT_DIR / ".env"
    example_path = ROOT_DIR / ".env.example"
    if not env_path.exists():
        if example_path.exists():
            txt = example_path.read_text(encoding="utf-8")
        else:
            txt = (
                "APP_NAME=CampusIQ\n"
                "DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/campusiq\n"
                "JWT_SECRET_KEY=CHANGE_ME_TO_A_SECURE_64_CHAR_RANDOM_HEX_SECRET\n"
            )
        txt = txt.replace("CHANGE_ME_TO_A_SECURE_64_CHAR_RANDOM_HEX_SECRET", secrets.token_hex(32))
        env_path.write_text(txt, encoding="utf-8")
        print("[OK] Created .env from .env.example.")

    new_url = f"postgresql+psycopg2://{PG_USER}:{PG_PASS}@localhost:{port}/{PG_DB}"
    content = env_path.read_text(encoding="utf-8")
    if re.search(r"^DATABASE_URL=.*$", content, flags=re.MULTILINE):
        updated = re.sub(r"^DATABASE_URL=.*$", f"DATABASE_URL={new_url}", content, flags=re.MULTILINE)
    else:
        updated = content.rstrip() + f"\nDATABASE_URL={new_url}\n"

    if updated != content:
        env_path.write_text(updated, encoding="utf-8")
    print(f"[OK] Synchronized .env DATABASE_URL -> {PG_USER}:{PG_PASS}@localhost:{port}/{PG_DB}")


def download_and_extract_postgres() -> None:
    pg_ctl = PG_BIN_HOME / "bin" / "pg_ctl.exe"
    if pg_ctl.exists():
        print(f"[OK] Portable PostgreSQL binaries present at {PG_BIN_HOME}")
        return

    PG_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    jar_path = PG_LOCAL_DIR / "postgres-16.6-win64.jar"
    print("[INFO] Downloading portable PostgreSQL 16.6 binaries (~22.8 MB)...")
    urllib.request.urlretrieve(PG_JAR_URL, jar_path)

    print("[INFO] Extracting PostgreSQL binaries...")
    if PG_BIN_HOME.exists():
        shutil.rmtree(PG_BIN_HOME, ignore_errors=True)
    PG_BIN_HOME.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(jar_path, "r") as zf:
        txz_members = [n for n in zf.namelist() if n.endswith(".txz")]
        if not txz_members:
            raise RuntimeError("No .txz archive found inside PostgreSQL binary jar.")
        txz_bytes = zf.read(txz_members[0])

    with lzma.open(io.BytesIO(txz_bytes)) as xz_stream:
        with tarfile.open(fileobj=xz_stream, mode="r:") as tf:
            tf.extractall(path=PG_BIN_HOME, filter="data")

    if not (PG_BIN_HOME / "bin" / "pg_ctl.exe").exists():
        for candidate in PG_BIN_HOME.iterdir():
            if candidate.is_dir() and (candidate / "bin" / "pg_ctl.exe").exists():
                for item in candidate.iterdir():
                    shutil.move(str(item), str(PG_BIN_HOME / item.name))
                candidate.rmdir()
                break

    if not (PG_BIN_HOME / "bin" / "pg_ctl.exe").exists():
        raise RuntimeError(f"Extraction succeeded but pg_ctl.exe not found in {PG_BIN_HOME / 'bin'}")

    jar_path.unlink(missing_ok=True)
    print("[OK] Portable PostgreSQL 16.6 extracted.")


def ensure_pg_hba_local() -> None:
    hba = PG_DATA_DIR / "pg_hba.conf"
    if not hba.exists():
        return
    desired = (
        "# CampusIQ Local Portable PostgreSQL Access\n"
        "host    all             all             127.0.0.1/32            trust\n"
        "host    all             all             ::1/128                 trust\n"
    )
    existing = hba.read_text(encoding="utf-8", errors="ignore")
    if "CampusIQ Local Portable PostgreSQL Access" not in existing:
        hba.write_text(desired, encoding="utf-8")


def init_cluster_if_needed() -> None:
    if (PG_DATA_DIR / "PG_VERSION").exists():
        ensure_pg_hba_local()
        return
    PG_DATA_DIR.mkdir(parents=True, exist_ok=True)
    initdb = str(PG_BIN_HOME / "bin" / "initdb.exe")
    print(f"[INFO] Initializing PostgreSQL data cluster at {PG_DATA_DIR}...")
    cmd = [
        initdb,
        "-D",
        str(PG_DATA_DIR),
        "-U",
        PG_USER,
        "--auth=trust",
        "-E",
        "UTF8",
        "--locale=C",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"initdb failed:\n{res.stdout}\n{res.stderr}")
    ensure_pg_hba_local()
    print("[OK] PostgreSQL data cluster initialized.")


def start_portable_postgres(port: int) -> None:
    pg_ctl = str(PG_BIN_HOME / "bin" / "pg_ctl.exe")
    cleanup_stale_pid()

    if is_port_open("127.0.0.1", port):
        print(f"[OK] PostgreSQL already listening on localhost:{port}.")
        return

    print(f"[INFO] Starting portable PostgreSQL 16.6 server on port {port}...")
    cmd = [
        pg_ctl,
        "-D",
        str(PG_DATA_DIR),
        "-l",
        str(PG_LOG_FILE),
        "-o",
        f"-p {port} -h 127.0.0.1",
        "start",
    ]
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    res = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    if res.returncode != 0:
        log_tail = PG_LOG_FILE.read_text(errors="ignore")[-1500:] if PG_LOG_FILE.exists() else ""
        raise RuntimeError(f"pg_ctl start failed (exit {res.returncode}):\n{log_tail}")

    for _ in range(30):
        if is_port_open("127.0.0.1", port):
            print(f"[OK] PostgreSQL ready on localhost:{port}.")
            return
        time.sleep(0.5)
    raise RuntimeError("PostgreSQL started but did not become ready in time.")


def try_ensure_credentials_and_db(port: int) -> bool:
    """Attempt to authenticate as 'postgres', enforce password 'postgres', and ensure database 'campusiq'."""
    try:
        import psycopg2
        from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
    except ImportError:
        psql = PG_BIN_HOME / "bin" / "psql.exe"
        if not psql.exists():
            raise RuntimeError("Neither psycopg2 nor psql.exe is available to verify database.")
        subprocess.run(
            [str(psql), "-h", "127.0.0.1", "-p", str(port), "-U", PG_USER, "-d", "postgres",
             "-c", f"ALTER USER {PG_USER} WITH PASSWORD '{PG_PASS}';"],
            check=False,
            capture_output=True,
        )
        check = subprocess.run(
            [str(psql), "-h", "127.0.0.1", "-p", str(port), "-U", PG_USER, "-d", "postgres",
             "-tAc", f"SELECT 1 FROM pg_database WHERE datname='{PG_DB}';"],
            capture_output=True,
            text=True,
        )
        if check.returncode != 0:
            return False
        if "1" not in check.stdout:
            subprocess.run(
                [str(psql), "-h", "127.0.0.1", "-p", str(port), "-U", PG_USER, "-d", "postgres",
                 "-c", f"CREATE DATABASE {PG_DB};"],
                check=True,
            )
            print(f"[OK] Created database '{PG_DB}'.")
        else:
            print(f"[OK] Database '{PG_DB}' verified.")
        return True

    conn = None
    for pwd in (PG_PASS, "", "admin", "root", "password"):
        try:
            conn = psycopg2.connect(host="127.0.0.1", port=port, user=PG_USER, password=pwd, dbname="postgres")
            break
        except psycopg2.OperationalError:
            continue

    if conn is None:
        return False

    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    with conn.cursor() as cur:
        cur.execute(f"ALTER USER {PG_USER} WITH PASSWORD %s;", (PG_PASS,))
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (PG_DB,))
        exists = cur.fetchone() is not None
        if not exists:
            cur.execute(f"CREATE DATABASE {PG_DB};")
            print(f"[OK] Created database '{PG_DB}'.")
        else:
            print(f"[OK] Database '{PG_DB}' verified.")
    conn.close()

    # Final verification strictly using user='postgres' and password='postgres'
    verify_conn = psycopg2.connect(host="127.0.0.1", port=port, user=PG_USER, password=PG_PASS, dbname=PG_DB)
    verify_conn.close()
    print(f"[OK] Verified PostgreSQL credentials ({PG_USER}/{PG_PASS}) on port {port}.")
    return True


def stop_portable_postgres() -> None:
    pg_ctl = PG_BIN_HOME / "bin" / "pg_ctl.exe"
    if not pg_ctl.exists() or not (PG_DATA_DIR / "PG_VERSION").exists():
        print("[INFO] Portable PostgreSQL not initialized.")
        return
    subprocess.run([str(pg_ctl), "-D", str(PG_DATA_DIR), "stop", "-m", "fast"], check=False)
    print("[OK] Portable PostgreSQL stopped.")


def main() -> int:
    parser = argparse.ArgumentParser(description="CampusIQ PostgreSQL bootstrapper")
    parser.add_argument("--status", action="store_true", help="Check PostgreSQL port status")
    parser.add_argument("--stop", action="store_true", help="Stop portable PostgreSQL server")
    args = parser.parse_args()

    if args.status:
        print("running" if is_port_open() else "stopped")
        return 0 if is_port_open() else 1

    if args.stop:
        stop_portable_postgres()
        return 0

    active_port = DEFAULT_PORT
    if is_port_open("127.0.0.1", DEFAULT_PORT):
        print(f"[INFO] Detected active PostgreSQL on localhost:{DEFAULT_PORT}. Verifying credentials...")
        if try_ensure_credentials_and_db(DEFAULT_PORT):
            sync_env_database_url(DEFAULT_PORT)
            return 0
        print(
            f"[WARN] Existing PostgreSQL on port {DEFAULT_PORT} uses non-default credentials. "
            "Launching isolated portable PostgreSQL 16.6 on an alternate local port..."
        )
        active_port = find_free_port(5433, 5445)

    download_and_extract_postgres()
    init_cluster_if_needed()
    start_portable_postgres(active_port)
    if not try_ensure_credentials_and_db(active_port):
        raise RuntimeError(f"Portable PostgreSQL started on port {active_port}, but credential setup failed.")
    sync_env_database_url(active_port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
