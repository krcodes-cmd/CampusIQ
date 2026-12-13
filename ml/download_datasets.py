"""
Download genuine public datasets from the UCI Machine Learning Repository.

Datasets:
1. UCI Student Performance (ID 320, CC BY 4.0)
   https://archive.ics.uci.edu/dataset/320/student+performance
2. UCI Predict Students' Dropout and Academic Success (ID 697, CC BY 4.0)
   https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASETS_DIR = ROOT_DIR / "datasets"

SOURCES = [
    {
        "key": "uci_student_performance",
        "dataset_id": 320,
        "name": "UCI Student Performance Dataset",
        "url": "https://archive.ics.uci.edu/static/public/320/student+performance.zip",
        "info_url": "https://archive.ics.uci.edu/dataset/320/student+performance",
        "license": "CC BY 4.0",
        "citation": "Cortez, P. (2008). Student Performance [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5TG7T",
        "target_dir": DATASETS_DIR / "uci_student_performance",
    },
    {
        "key": "uci_dropout_success",
        "dataset_id": 697,
        "name": "UCI Predict Students' Dropout and Academic Success",
        "url": "https://archive.ics.uci.edu/static/public/697/predict+students+dropout+and+academic+success.zip",
        "info_url": "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
        "license": "CC BY 4.0",
        "citation": "Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). Predict Students' Dropout and Academic Success [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89",
        "target_dir": DATASETS_DIR / "uci_dropout_success",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_recursive_zips(target_dir: Path) -> None:
    """UCI ID 320 packs student.zip inside the outer zip; extract any nested zip files."""
    for inner_zip in list(target_dir.glob("*.zip")):
        with zipfile.ZipFile(inner_zip, "r") as zf:
            zf.extractall(target_dir)
        inner_zip.unlink(missing_ok=True)


def download_all() -> dict:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "datasets": [],
    }

    for src in SOURCES:
        target_dir: Path = src["target_dir"]
        target_dir.mkdir(parents=True, exist_ok=True)
        existing_csvs = list(target_dir.glob("*.csv"))

        if not existing_csvs:
            zip_path = DATASETS_DIR / f"{src['key']}.zip"
            print(f"[INFO] Downloading {src['name']} from {src['url']}...")
            urllib.request.urlretrieve(src["url"], zip_path)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(target_dir)
            zip_path.unlink(missing_ok=True)
            extract_recursive_zips(target_dir)
            existing_csvs = list(target_dir.glob("*.csv"))
        else:
            print(f"[OK] {src['name']} CSV files already present in {target_dir}")

        files_meta = []
        for csv_path in sorted(existing_csvs):
            line_count = sum(1 for _ in csv_path.open("rb")) - 1
            files_meta.append(
                {
                    "filename": csv_path.name,
                    "relative_path": csv_path.relative_to(ROOT_DIR).as_posix(),
                    "rows": max(line_count, 0),
                    "size_bytes": csv_path.stat().st_size,
                    "sha256": sha256_file(csv_path),
                }
            )

        manifest["datasets"].append(
            {
                "key": src["key"],
                "dataset_id": src["dataset_id"],
                "name": src["name"],
                "source_url": src["info_url"],
                "download_url": src["url"],
                "license": src["license"],
                "citation": src["citation"],
                "files": files_meta,
            }
        )

    manifest_path = DATASETS_DIR / "dataset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    md_lines = [
        "# CampusIQ Public Dataset Sources & Licenses",
        "",
        "All ML models in CampusIQ are trained exclusively on verified public open-source datasets. No synthetic or fabricated training rows are used.",
        "",
    ]
    for ds in manifest["datasets"]:
        md_lines.extend(
            [
                f"## {ds['name']} (UCI ID {ds['dataset_id']})",
                f"- **Official Page**: {ds['source_url']}",
                f"- **Download URL**: {ds['download_url']}",
                f"- **License**: {ds['license']}",
                f"- **Citation**: {ds['citation']}",
                "- **Files**:",
            ]
        )
        for fm in ds["files"]:
            md_lines.append(
                f"  - `{fm['relative_path']}` — {fm['rows']} records ({fm['size_bytes']} bytes, SHA-256: `{fm['sha256'][:16]}...`)"
            )
        md_lines.append("")

    md_lines.extend(
        [
            "## Feature & Domain Limitations",
            "- **UCI ID 697** originates from a European higher-education institution (grades on a 0–20 scale, converted proportionally to 0–10 CGPA/SGPA and 0–100% equivalents). It captures admission grades, prior qualification grades, and 1st/2nd semester enrolled/approved units (backlogs), but does not include daily attendance logs.",
            "- **UCI ID 320** captures secondary-school Mathematics and Portuguese student records (grades 0–20, `absences`, `failures`, `studytime`). It provides empirical signal for how attendance absences, prior failures, and weekly study hours correlate with academic performance and failure risk, though absolute thresholds are calibrated when applied to university courses.",
            "- Predictions generated by CampusIQ are statistical risk estimates derived from these public benchmarks and must not be treated as guaranteed academic outcomes.",
        ]
    )
    (DATASETS_DIR / "DATASET_SOURCES.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(f"[OK] Saved dataset manifest to {manifest_path}")
    return manifest


if __name__ == "__main__":
    download_all()
