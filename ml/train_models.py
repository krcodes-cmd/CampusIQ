"""
CampusIQ Machine Learning Training & Evaluation Pipeline.

Trains genuine Scikit-learn and PyTorch models solely on downloaded UCI public datasets:
1. higher_ed_outcome_rf: RandomForestClassifier on UCI ID 697 (Dropout / Enrolled / Graduate)
2. higher_ed_outcome_mlp: PyTorch MLP Classifier on UCI ID 697 (validates deep learning path)
3. higher_ed_next_sem_reg: GradientBoostingRegressor on UCI ID 697 (predicts 2nd-sem grade from 1st-sem record)
4. attendance_performance_models: GradientBoostingRegressor + RandomForestClassifier on UCI ID 320
   (models absences/attendance, studytime, prior failures, prior marks -> final performance & failure risk)

Saves serialized models in models/ and genuine test metrics in models/model_metrics.json.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

from download_datasets import download_all

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASETS_DIR = ROOT_DIR / "datasets"
MODELS_DIR = ROOT_DIR / "models"

RANDOM_STATE = 42


class OutcomeMLP(nn.Module):
    def __init__(self, in_features: int, num_classes: int = 3):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.20),
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Dropout(0.15),
            nn.Linear(32, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().replace("\ufeff", "") for c in df.columns]
    return df


def find_col(df: pd.DataFrame, candidates: List[str]) -> str:
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    raise KeyError(f"None of {candidates} found in columns: {list(df.columns)}")


def train_uci_697_models() -> dict:
    csv_path = DATASETS_DIR / "uci_dropout_success" / "data.csv"
    df = clean_columns(pd.read_csv(csv_path, sep=";"))
    if len(df.columns) == 1:
        df = clean_columns(pd.read_csv(csv_path, sep=","))

    # Resolve exact column names safely
    col_prev_qual = find_col(df, ["Previous qualification (grade)"])
    col_adm_grade = find_col(df, ["Admission grade"])
    col_age = find_col(df, ["Age at enrollment"])
    col_s1_enrolled = find_col(df, ["Curricular units 1st sem (enrolled)"])
    col_s1_eval = find_col(df, ["Curricular units 1st sem (evaluations)"])
    col_s1_approved = find_col(df, ["Curricular units 1st sem (approved)"])
    col_s1_grade = find_col(df, ["Curricular units 1st sem (grade)"])
    col_s1_wo_eval = find_col(df, ["Curricular units 1st sem (without evaluations)"])
    col_s2_enrolled = find_col(df, ["Curricular units 2nd sem (enrolled)"])
    col_s2_eval = find_col(df, ["Curricular units 2nd sem (evaluations)"])
    col_s2_approved = find_col(df, ["Curricular units 2nd sem (approved)"])
    col_s2_grade = find_col(df, ["Curricular units 2nd sem (grade)"])
    col_s2_wo_eval = find_col(df, ["Curricular units 2nd sem (without evaluations)"])
    col_scholarship = find_col(df, ["Scholarship holder"])
    col_debtor = find_col(df, ["Debtor"])
    col_tuition = find_col(df, ["Tuition fees up to date"])
    col_target = find_col(df, ["Target"])

    # Standardize clean feature names mapped directly from dataset columns
    work = pd.DataFrame(
        {
            "prev_qual_grade": pd.to_numeric(df[col_prev_qual], errors="coerce"),
            "admission_grade": pd.to_numeric(df[col_adm_grade], errors="coerce"),
            "age_at_enrollment": pd.to_numeric(df[col_age], errors="coerce"),
            "sem1_enrolled": pd.to_numeric(df[col_s1_enrolled], errors="coerce"),
            "sem1_evaluations": pd.to_numeric(df[col_s1_eval], errors="coerce"),
            "sem1_approved": pd.to_numeric(df[col_s1_approved], errors="coerce"),
            "sem1_grade": pd.to_numeric(df[col_s1_grade], errors="coerce"),
            "sem1_without_eval": pd.to_numeric(df[col_s1_wo_eval], errors="coerce"),
            "sem2_enrolled": pd.to_numeric(df[col_s2_enrolled], errors="coerce"),
            "sem2_evaluations": pd.to_numeric(df[col_s2_eval], errors="coerce"),
            "sem2_approved": pd.to_numeric(df[col_s2_approved], errors="coerce"),
            "sem2_grade": pd.to_numeric(df[col_s2_grade], errors="coerce"),
            "sem2_without_eval": pd.to_numeric(df[col_s2_wo_eval], errors="coerce"),
            "scholarship_holder": pd.to_numeric(df[col_scholarship], errors="coerce"),
            "debtor": pd.to_numeric(df[col_debtor], errors="coerce"),
            "tuition_up_to_date": pd.to_numeric(df[col_tuition], errors="coerce"),
            "target": df[col_target].astype(str).str.strip(),
        }
    ).dropna(subset=["target"])

    # Derived genuine academic ratios (backlogs = enrolled - approved)
    work["sem1_backlogs"] = (work["sem1_enrolled"] - work["sem1_approved"]).clip(lower=0)
    work["sem2_backlogs"] = (work["sem2_enrolled"] - work["sem2_approved"]).clip(lower=0)
    work["sem1_pass_ratio"] = np.where(
        work["sem1_enrolled"] > 0, work["sem1_approved"] / work["sem1_enrolled"], 1.0
    )
    work["sem2_pass_ratio"] = np.where(
        work["sem2_enrolled"] > 0, work["sem2_approved"] / work["sem2_enrolled"], 1.0
    )

    label_order = ["Dropout", "Enrolled", "Graduate"]
    label_to_idx = {name: i for i, name in enumerate(label_order)}
    work = work[work["target"].isin(label_order)].copy()
    y = work["target"].map(label_to_idx).values

    feature_cols = [
        "prev_qual_grade",
        "admission_grade",
        "age_at_enrollment",
        "sem1_enrolled",
        "sem1_evaluations",
        "sem1_approved",
        "sem1_grade",
        "sem1_without_eval",
        "sem2_enrolled",
        "sem2_evaluations",
        "sem2_approved",
        "sem2_grade",
        "sem2_without_eval",
        "scholarship_holder",
        "debtor",
        "tuition_up_to_date",
        "sem1_backlogs",
        "sem2_backlogs",
        "sem1_pass_ratio",
        "sem2_pass_ratio",
    ]
    X = work[feature_cols]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )

    # 1. RandomForestClassifier Pipeline
    rf_pre = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median"))]),
                feature_cols,
            )
        ]
    )
    rf_pipeline = Pipeline(
        steps=[
            ("preprocess", rf_pre),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=250,
                    max_depth=14,
                    min_samples_leaf=3,
                    class_weight="balanced_subsample",
                    random_state=RANDOM_STATE,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)

    rf_cm = confusion_matrix(y_test, rf_pred).tolist()
    rf_importances = rf_pipeline.named_steps["clf"].feature_importances_
    top_features = sorted(
        [{"feature": f, "importance": round(float(imp), 4)} for f, imp in zip(feature_cols, rf_importances)],
        key=lambda item: item["importance"],
        reverse=True,
    )[:10]

    rf_artifact = {
        "pipeline": rf_pipeline,
        "feature_cols": feature_cols,
        "label_order": label_order,
    }
    joblib.dump(rf_artifact, MODELS_DIR / "higher_ed_outcome_rf.joblib")

    rf_meta = {
        "model_key": "higher_ed_outcome_rf",
        "model_name": "Higher-Ed Academic Outcome & Backlog Risk Classifier (Random Forest)",
        "algorithm": "Scikit-learn RandomForestClassifier (250 trees, balanced_subsample)",
        "dataset_name": "UCI Predict Students' Dropout and Academic Success (ID 697)",
        "dataset_source_url": "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
        "dataset_license": "CC BY 4.0",
        "features_used": feature_cols,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, rf_pred)), 4),
            "precision_weighted": round(float(precision_score(y_test, rf_pred, average="weighted", zero_division=0)), 4),
            "recall_weighted": round(float(recall_score(y_test, rf_pred, average="weighted", zero_division=0)), 4),
            "f1_weighted": round(float(f1_score(y_test, rf_pred, average="weighted", zero_division=0)), 4),
            "precision_macro": round(float(precision_score(y_test, rf_pred, average="macro", zero_division=0)), 4),
            "recall_macro": round(float(recall_score(y_test, rf_pred, average="macro", zero_division=0)), 4),
            "f1_macro": round(float(f1_score(y_test, rf_pred, average="macro", zero_division=0)), 4),
            "top_feature_importances": top_features,
        },
        "confusion_matrix": {"labels": label_order, "matrix": rf_cm},
        "limitations": (
            "Trained on 4,424 European higher-education records (0-20 grade scale). "
            "Does not contain daily attendance percentages; attendance impact is modeled separately via UCI ID 320."
        ),
        "artifact_path": "models/higher_ed_outcome_rf.joblib",
    }

    # 2. PyTorch MLP Classifier on exact same split
    torch.manual_seed(RANDOM_STATE)
    np.random.seed(RANDOM_STATE)

    mlp_scaler = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
    X_train_scaled = mlp_scaler.fit_transform(X_train).astype(np.float32)
    X_test_scaled = mlp_scaler.transform(X_test).astype(np.float32)

    train_ds = TensorDataset(torch.from_numpy(X_train_scaled), torch.from_numpy(y_train.astype(np.int64)))
    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True)

    # Inverse-frequency class weights for balanced learning
    class_counts = np.bincount(y_train, minlength=len(label_order)).astype(np.float32)
    class_weights = torch.tensor(class_counts.sum() / (len(label_order) * np.maximum(class_counts, 1.0)), dtype=torch.float32)

    mlp_model = OutcomeMLP(in_features=len(feature_cols), num_classes=len(label_order))
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = torch.optim.Adam(mlp_model.parameters(), lr=1e-3, weight_decay=1e-4)

    mlp_model.train()
    for _epoch in range(60):
        for bx, by in train_loader:
            optimizer.zero_grad()
            out = mlp_model(bx)
            loss = criterion(out, by)
            loss.backward()
            optimizer.step()

    mlp_model.eval()
    with torch.no_grad():
        logits = mlp_model(torch.from_numpy(X_test_scaled))
        mlp_pred = logits.argmax(dim=1).numpy()

    mlp_cm = confusion_matrix(y_test, mlp_pred).tolist()
    torch.save(
        {
            "state_dict": mlp_model.state_dict(),
            "in_features": len(feature_cols),
            "num_classes": len(label_order),
            "feature_cols": feature_cols,
            "label_order": label_order,
        },
        MODELS_DIR / "higher_ed_outcome_mlp.pt",
    )
    joblib.dump(mlp_scaler, MODELS_DIR / "higher_ed_outcome_mlp_scaler.joblib")

    mlp_meta = {
        "model_key": "higher_ed_outcome_mlp",
        "model_name": "Higher-Ed Academic Outcome Neural Network (PyTorch MLP)",
        "algorithm": "PyTorch Multi-Layer Perceptron (64->32->3, BatchNorm, Dropout, Adam, 60 epochs)",
        "dataset_name": "UCI Predict Students' Dropout and Academic Success (ID 697)",
        "dataset_source_url": "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
        "dataset_license": "CC BY 4.0",
        "features_used": feature_cols,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, mlp_pred)), 4),
            "precision_weighted": round(float(precision_score(y_test, mlp_pred, average="weighted", zero_division=0)), 4),
            "recall_weighted": round(float(recall_score(y_test, mlp_pred, average="weighted", zero_division=0)), 4),
            "f1_weighted": round(float(f1_score(y_test, mlp_pred, average="weighted", zero_division=0)), 4),
        },
        "confusion_matrix": {"labels": label_order, "matrix": mlp_cm},
        "limitations": (
            "Evaluated on the same held-out 20% test split of UCI ID 697 as the Random Forest model. "
            "Requires numerical imputation and StandardScaler preprocessing before inference."
        ),
        "artifact_path": "models/higher_ed_outcome_mlp.pt",
    }

    # 3. Next-Semester Grade Regressor (predicts sem2_grade from sem1 & prior record)
    reg_features = [
        "prev_qual_grade",
        "admission_grade",
        "age_at_enrollment",
        "sem1_enrolled",
        "sem1_evaluations",
        "sem1_approved",
        "sem1_grade",
        "sem1_without_eval",
        "sem1_backlogs",
        "sem1_pass_ratio",
        "scholarship_holder",
        "debtor",
        "tuition_up_to_date",
    ]
    reg_df = work[work["sem2_enrolled"] > 0].copy()
    Xr = reg_df[reg_features]
    yr = reg_df["sem2_grade"].values

    Xr_train, Xr_test, yr_train, yr_test = train_test_split(
        Xr, yr, test_size=0.20, random_state=RANDOM_STATE
    )
    reg_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            (
                "reg",
                GradientBoostingRegressor(
                    n_estimators=180, max_depth=4, learning_rate=0.06, random_state=RANDOM_STATE
                ),
            ),
        ]
    )
    reg_pipeline.fit(Xr_train, yr_train)
    yr_pred = np.clip(reg_pipeline.predict(Xr_test), 0.0, 20.0)

    joblib.dump(
        {"pipeline": reg_pipeline, "feature_cols": reg_features},
        MODELS_DIR / "higher_ed_next_sem_reg.joblib",
    )

    reg_meta = {
        "model_key": "higher_ed_next_sem_reg",
        "model_name": "Next-Semester Academic Score Regressor (Gradient Boosting)",
        "algorithm": "Scikit-learn GradientBoostingRegressor",
        "dataset_name": "UCI Predict Students' Dropout and Academic Success (ID 697)",
        "dataset_source_url": "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
        "dataset_license": "CC BY 4.0",
        "features_used": reg_features,
        "train_samples": int(len(Xr_train)),
        "test_samples": int(len(Xr_test)),
        "metrics": {
            "mae_scale_0_20": round(float(mean_absolute_error(yr_test, yr_pred)), 4),
            "rmse_scale_0_20": round(float(root_mean_squared_error(yr_test, yr_pred)), 4),
            "mae_scale_0_10_sgpa": round(float(mean_absolute_error(yr_test, yr_pred) / 2.0), 4),
            "r2": round(float(r2_score(yr_test, yr_pred)), 4),
        },
        "confusion_matrix": None,
        "limitations": (
            "Predicts 2nd-semester average grade (0-20 scale, mapped to 0-10 SGPA) from 1st-semester indicators. "
            "Sudden non-academic disruptions or zero-grade dropouts create variance."
        ),
        "artifact_path": "models/higher_ed_next_sem_reg.joblib",
    }

    return {
        "rf": rf_meta,
        "mlp": mlp_meta,
        "reg": reg_meta,
    }


def train_uci_320_models() -> dict:
    base = DATASETS_DIR / "uci_student_performance"
    mat = pd.read_csv(base / "student-mat.csv", sep=";")
    por = pd.read_csv(base / "student-por.csv", sep=";")
    mat["subject_group"] = 1
    por["subject_group"] = 0
    df = pd.concat([mat, por], ignore_index=True)

    feature_cols = [
        "G1",
        "G2",
        "absences",
        "failures",
        "studytime",
        "age",
        "goout",
        "Walc",
        "Dalc",
        "health",
        "subject_group",
    ]
    X = df[feature_cols].copy()
    y_score = pd.to_numeric(df["G3"], errors="coerce").values
    # Low-performance / failure risk threshold in Portuguese 0-20 grading: G3 < 10 is fail, G3 < 12 is low performance
    y_fail = (y_score < 10).astype(int)

    X_train, X_test, y_score_train, y_score_test, y_fail_train, y_fail_test = train_test_split(
        X, y_score, y_fail, test_size=0.20, stratify=y_fail, random_state=RANDOM_STATE
    )

    score_reg = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("reg", GradientBoostingRegressor(n_estimators=150, max_depth=3, learning_rate=0.06, random_state=RANDOM_STATE)),
        ]
    )
    score_reg.fit(X_train, y_score_train)
    score_pred = np.clip(score_reg.predict(X_test), 0.0, 20.0)

    fail_clf = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=200, max_depth=10, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1
                ),
            ),
        ]
    )
    fail_clf.fit(X_train, y_fail_train)
    fail_pred = fail_clf.predict(X_test)
    fail_cm = confusion_matrix(y_fail_test, fail_pred).tolist()

    joblib.dump(
        {
            "score_reg": score_reg,
            "fail_clf": fail_clf,
            "feature_cols": feature_cols,
        },
        MODELS_DIR / "attendance_performance_models.joblib",
    )

    meta = {
        "model_key": "attendance_performance_models",
        "model_name": "Attendance, Study Hours & Failure Risk Model (UCI Student Performance)",
        "algorithm": "GradientBoostingRegressor (score) + RandomForestClassifier (failure risk)",
        "dataset_name": "UCI Student Performance Dataset (ID 320 — Math + Portuguese)",
        "dataset_source_url": "https://archive.ics.uci.edu/dataset/320/student+performance",
        "dataset_license": "CC BY 4.0",
        "features_used": feature_cols,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "metrics": {
            "failure_accuracy": round(float(accuracy_score(y_fail_test, fail_pred)), 4),
            "failure_precision": round(float(precision_score(y_fail_test, fail_pred, zero_division=0)), 4),
            "failure_recall": round(float(recall_score(y_fail_test, fail_pred, zero_division=0)), 4),
            "failure_f1": round(float(f1_score(y_fail_test, fail_pred, zero_division=0)), 4),
            "score_mae_0_20": round(float(mean_absolute_error(y_score_test, score_pred)), 4),
            "score_rmse_0_20": round(float(root_mean_squared_error(y_score_test, score_pred)), 4),
            "score_r2": round(float(r2_score(y_score_test, score_pred)), 4),
        },
        "confusion_matrix": {"labels": ["Pass (>=10/20)", "Fail (<10/20)"], "matrix": fail_cm},
        "limitations": (
            "Trained on 1,044 secondary-education records (Math + Portuguese). Used in CampusIQ specifically to quantify "
            "the empirical effect of attendance absences, prior failures, and weekly study hours alongside university features."
        ),
        "artifact_path": "models/attendance_performance_models.joblib",
    }
    return meta


def main() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    download_all()
    print("[INFO] Training ML & PyTorch models on UCI datasets...")

    u697 = train_uci_697_models()
    u320 = train_uci_320_models()

    report = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "models": [u697["rf"], u697["mlp"], u697["reg"], u320],
    }
    metrics_path = MODELS_DIR / "model_metrics.json"
    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n=== REAL MODEL EVALUATION SUMMARY ===")
    for m in report["models"]:
        print(f"- {m['model_key']}: {m['metrics']}")
    print(f"[OK] Saved metrics report to {metrics_path}")
    return report


if __name__ == "__main__":
    main()
