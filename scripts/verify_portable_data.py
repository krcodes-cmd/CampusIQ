"""
CampusIQ Pre-Flight Portability & Dataset Readability Verifier.

Executed automatically by run_app.bat on every launch to guarantee:
1. All public UCI datasets and demo login datasets (JSON/CSV/TXT) exist and are readable.
2. All 4 trained ML/PyTorch models exist and load cleanly (auto-retrains if missing).
3. PostgreSQL connects using configured postgres:postgres credentials, demo DB is seeded,
   and every demo login account in datasets/demo_credentials.json verifies cleanly.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

DATASETS_DIR = ROOT_DIR / "datasets"
MODELS_DIR = ROOT_DIR / "models"


def ensure_readable_permissions(path: Path) -> None:
    if path.exists():
        try:
            os.chmod(path, 0o666)
        except OSError:
            pass


def verify_datasets_readable() -> list[dict]:
    required_uci = [
        DATASETS_DIR / "uci_dropout_success" / "data.csv",
        DATASETS_DIR / "uci_student_performance" / "student-mat.csv",
        DATASETS_DIR / "uci_student_performance" / "student-por.csv",
        DATASETS_DIR / "dataset_manifest.json",
    ]
    if any(not p.exists() or p.stat().st_size == 0 for p in required_uci):
        print("[INFO] One or more UCI dataset files missing; restoring via ml/download_datasets.py...")
        subprocess.run([sys.executable, str(ROOT_DIR / "ml" / "download_datasets.py")], check=True)

    for p in required_uci:
        ensure_readable_permissions(p)
        with p.open("r", encoding="utf-8", errors="replace") as f:
            header = f.readline()
            if not header.strip():
                raise RuntimeError(f"Dataset file is empty or unreadable: {p}")

    # Verify login datasets (JSON + CSV + TXT)
    json_creds = DATASETS_DIR / "demo_credentials.json"
    csv_creds = DATASETS_DIR / "demo_credentials.csv"
    txt_creds = ROOT_DIR / "DEMO_LOGINS.txt"

    for p in (json_creds, csv_creds, txt_creds):
        if not p.exists():
            raise FileNotFoundError(f"Required login reference file missing: {p}")
        ensure_readable_permissions(p)

    creds = json.loads(json_creds.read_text(encoding="utf-8"))
    if not isinstance(creds, list) or len(creds) == 0:
        raise RuntimeError("datasets/demo_credentials.json is invalid or empty.")

    with csv_creds.open("r", encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
        if len(csv_rows) == 0:
            raise RuntimeError("datasets/demo_credentials.csv has no rows.")

    _ = txt_creds.read_text(encoding="utf-8")

    # Quick line count check on UCI CSVs
    u697_rows = sum(1 for _ in (DATASETS_DIR / "uci_dropout_success" / "data.csv").open("rb")) - 1
    u320_mat = sum(1 for _ in (DATASETS_DIR / "uci_student_performance" / "student-mat.csv").open("rb")) - 1
    u320_por = sum(1 for _ in (DATASETS_DIR / "uci_student_performance" / "student-por.csv").open("rb")) - 1

    print(
        f"[OK] Datasets verified readable: UCI-697 ({u697_rows} rows), "
        f"UCI-320 ({u320_mat + u320_por} rows), Login Dataset ({len(creds)} accounts)."
    )
    return creds


def verify_ml_models() -> None:
    required_artifacts = [
        MODELS_DIR / "higher_ed_outcome_rf.joblib",
        MODELS_DIR / "higher_ed_outcome_mlp.pt",
        MODELS_DIR / "higher_ed_outcome_mlp_scaler.joblib",
        MODELS_DIR / "higher_ed_next_sem_reg.joblib",
        MODELS_DIR / "attendance_performance_models.joblib",
        MODELS_DIR / "model_metrics.json",
    ]
    if any(not p.exists() for p in required_artifacts):
        print("[INFO] Trained ML artifacts missing; running ml/train_models.py...")
        subprocess.run([sys.executable, str(ROOT_DIR / "ml" / "train_models.py")], check=True)

    sys.path.insert(0, str(ROOT_DIR / "ml"))
    from evaluate_models import evaluate_all  # noqa: E402

    evaluate_all()
    print("[OK] All 4 Scikit-learn & PyTorch model artifacts loaded and verified.")


def verify_database_and_logins(creds: list[dict]) -> None:
    from app.core.database import SessionLocal  # noqa: E402
    from app.core.security import hash_password, verify_password  # noqa: E402
    from app.models import College, User  # noqa: E402
    from database.seed_demo import seed_demo  # noqa: E402

    # Ensure idempotent demo seeding
    seed_demo()

    db = SessionLocal()
    try:
        verified = 0
        repaired = 0
        for entry in creds:
            email = entry["email"].strip().lower()
            pwd = entry["password"]
            user = db.query(User).filter(User.email == email).first()
            if user is None:
                raise RuntimeError(f"Demo login account missing from PostgreSQL: {email}")

            changed = False
            if not user.is_active:
                user.is_active = True
                changed = True
            if not verify_password(pwd, user.password_hash):
                user.password_hash = hash_password(pwd)
                changed = True
            if user.college_id is not None:
                col = db.query(College).filter(College.id == user.college_id).first()
                if col and not col.is_active:
                    col.is_active = True
                    changed = True

            if changed:
                repaired += 1
            verified += 1

        if repaired:
            db.commit()
            print(f"[INFO] Repaired/re-activated {repaired} demo login account(s) in PostgreSQL.")
        print(f"[OK] Verified {verified}/{len(creds)} demo login accounts in PostgreSQL.")
    finally:
        db.close()


def main() -> int:
    creds = verify_datasets_readable()
    verify_ml_models()
    verify_database_and_logins(creds)
    print("[PASS] CampusIQ portable data, ML models, and demo logins are verified ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
