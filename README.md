# CampusIQ — AI-Powered Education & Career Intelligence Platform

**CampusIQ** is a complete, locally executable, multi-college SaaS platform built for **Official Problem Statement PS-1** on Windows 11. It unifies multi-tenant institutional governance, AI-assisted admission counseling, academic record management, UCI-trained machine learning student performance prediction, open-source NLP resume ATS analysis, explainable career recommendations, and branch-structured engineering interview preparation.

---

## Key Capabilities & Scope

### Implemented Roles
1. **Super Admin** — Platform-wide authority: reviews and approves/rejects public college registration requests, manages active/inactive institutions, provisions **all** user accounts (`College Admin`, `Faculty`, `Placement Officer`, `Student`), compares cross-college analytics, views audit/activity logs, and manages system configuration.
2. **College Admin** — Scoped strictly to their own college tenant: views institutional dashboard, manages verified admission knowledge base, assigns faculty mentors, assigns admission applications to faculty verifiers, makes final admission approval/rejection decisions, monitors student records & risk alerts, and publishes announcements.
3. **Faculty** — Scoped strictly to assigned students and assigned admission applications: marks attendance, updates subject-wise internal/external marks, creates/grades assignments, verifies admission documents with feedback (**cannot** issue final admission approve/reject), views ML predictions, and publishes student announcements.
4. **Placement Officer** — Scoped to their own college: monitors placement readiness, views student profiles, resumes, ATS scores, and career recommendations, and manages campus placement drives.
5. **Student** — Views personal academics, attendance, SGPA/CGPA, live ML performance predictions, and notifications; uses the college-specific AI Admission Assistant; submits admission applications; uploads PDF/DOCX/TXT resumes for ATS & predefined role matching; runs career skill-gap recommendations; and practices engineering interview questions.

### Six Implemented Core Modules
1. **Module 1: AI Admission Assistant** (`backend/app/services/admission_ai.py`, `backend/app/routers/admissions.py`)
   - Retrieval chatbot powered by open-source `sentence-transformers/all-MiniLM-L6-v2` + Scikit-learn TF-IDF cosine similarity grounded strictly on `college_admission_information` and `courses` for the user's `college_id`.
   - Strict guardrail: returns an explicit *"not available in verified admission records"* response when similarity falls below threshold—never fabricates rules or fees.
   - Complete admission workflow: Student Application + Document Upload -> College Admin Assign -> Faculty Verification Feedback -> College Admin Final Approve/Reject -> PostgreSQL Notifications.
2. **Module 2: Smart Student Management** (`backend/app/routers/academics.py`)
   - Normalized tracking for departments, courses, subjects, attendance, internal/external marks, assignments, submissions, semester SGPA/CGPA, and automated low-attendance (<75%) / low-performance alerts.
3. **Module 3: Student Performance Prediction (Real ML & PyTorch)** (`ml/train_models.py`, `backend/app/services/performance_ml.py`)
   - Trained exclusively on two public **UCI Machine Learning Repository** datasets (CC BY 4.0) with no fabricated training rows.
   - Combines **Scikit-learn** and **PyTorch** models to forecast next-semester SGPA, failure risk probability, backlog/delay risk, and low-performance risk with feature drivers, improvement recommendations, and a statistical-estimate disclaimer.
4. **Module 4: AI Resume Analyzer** (`backend/app/services/resume_analyzer.py`, `backend/app/routers/resumes.py`)
   - Parses **PDF** (`pypdf`), **DOCX** (`python-docx`), and **TXT** files; detects scanned/unreadable PDFs gracefully and rejects invalid/oversized files.
   - Extracts technical skills, education, projects, experience, and certifications; checks grammar & formatting; computes transparent ATS and Quality scores with formula breakdown.
   - Benchmarks resumes **only against 20 predefined engineering job roles** (13 CS/IT + 7 Other Engineering)—no manual job description input field.
5. **Module 5: Career Recommendation Engine** (`backend/app/services/career_engine.py`, `backend/app/routers/career.py`)
   - Explainable hybrid scoring (50% skill overlap & proficiency 1–5, 25% TF-IDF interest alignment, 25% educational branch affinity) returning ranked career paths, rationale, current vs required skill gaps, courses, and certifications.
6. **Module 6: AI Interview Preparation Assistant** (`backend/app/routers/interview.py`)
   - Curated text-based study bank across 6 branches (`Computer Science / IT`, `Electronics`, `Mechanical`, `Civil`, `Electrical`, `Other Engineering`) organized by Category (`Common`, `Technical`, `HR`), Subject, Topic, Difficulty (`Easy`, `Medium`, `Hard`), and Job Role with sample answers and student practice/bookmark tracking. (No voice interviews or AI mock interview evaluation.)

### Excluded Module Notice
- **Personalized Learning Path Generator** is **intentionally excluded** from the current implementation scope as specified in Section 8 of the project requirements. No fake or stub page/route is included; the backend/frontend architecture remains modular if it is added in a future phase.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, JavaScript, Vite 5, Tailwind CSS 3 (Light & Dark mode), React Router v6, Axios, Recharts, Lucide React |
| **Backend** | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Bcrypt, PyJWT, Swagger/OpenAPI (`/docs`) |
| **Database** | PostgreSQL 16.6 (portable local bootstrap via `scripts/setup_postgres.py` or existing local PostgreSQL) |
| **AI / ML / NLP** | Scikit-learn, PyTorch (CPU), Hugging Face `sentence-transformers/all-MiniLM-L6-v2`, Pandas, NumPy, Joblib, `pypdf`, `python-docx` |

---

## Public Datasets & Evaluated ML Model Metrics

All models are trained and evaluated on untouched 80/20 stratified train/test splits (`random_state=42`):

| Model Key | Algorithm | Public Dataset (CC BY 4.0) | Real Test Evaluation Metrics |
| :--- | :--- | :--- | :--- |
| `higher_ed_outcome_rf` | Scikit-learn `RandomForestClassifier` (250 trees) | [UCI ID 697 — Predict Students' Dropout and Academic Success](https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success) (4,424 rows: 3,539 train / 885 test) | Accuracy: **0.7537**, Weighted Precision: **0.7611**, Recall: **0.7537**, F1: **0.7564**, Macro F1: **0.7009** |
| `higher_ed_outcome_mlp` | PyTorch `OutcomeMLP` (64→32→3, BatchNorm, Dropout, Adam, 60 epochs) | UCI ID 697 (3,539 train / 885 test) | Accuracy: **0.7220**, Weighted Precision: **0.7660**, Recall: **0.7220**, F1: **0.7361** |
| `higher_ed_next_sem_reg` | Scikit-learn `GradientBoostingRegressor` | UCI ID 697 (`sem2_enrolled > 0` subset) | MAE (0–20): **1.4225** (0–10 SGPA MAE: **0.7113**), RMSE: **2.6042**, R²: **0.7452** |
| `attendance_performance_models` | `GradientBoostingRegressor` + `RandomForestClassifier` | [UCI ID 320 — Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance) (Math + Portuguese, 1,044 rows) | Failure Classification Accuracy: **0.9234**, Precision: **0.8000**, Recall: **0.8696**, F1: **0.8333**; Final Score MAE: **0.7378**, RMSE: **1.1018**, R²: **0.9211** |

Full manifest and citation details are in [`datasets/DATASET_SOURCES.md`](datasets/DATASET_SOURCES.md) and [`models/model_metrics.json`](models/model_metrics.json).

---

## Demo Login Credentials (Fictional Demo Data)

| Role | Institution | Email | Password |
| :--- | :--- | :--- | :--- |
| **Super Admin** | Platform-Wide | `superadmin@campusiq.edu` | `SuperAdmin@123` |
| **College Admin** | Apex Institute of Technology (AIT) | `admin@apex.edu` | `Admin@123` |
| **Faculty** | Apex Institute of Technology (AIT) | `faculty@apex.edu` | `Faculty@123` |
| **Placement Officer** | Apex Institute of Technology (AIT) | `placement@apex.edu` | `Placement@123` |
| **Student** | Apex Institute of Technology (AIT) | `student@apex.edu` | `Student@123` |
| **College Admin** | National Engineering College (NEC) | `admin@nec.edu` | `Admin@123` |
| **Student** | National Engineering College (NEC) | `student@nec.edu` | `Student@123` |
| **College Admin** | Horizon College of Engineering (HCE) | `admin@horizon.edu` | `Admin@123` |

*(Additional demo students `student2@apex.edu` through `student7@apex.edu` use password `Student@123`.)*

---

## How to Run Locally on Windows 11

### Option 1: One-Click Launcher (`run_app.bat`)
Double-click **`run_app.bat`** (or run `.\run_app.bat` from terminal). It automatically:
1. Checks/creates the Python 3.11 `.venv` and installs backend + AI/ML packages.
2. Installs frontend `node_modules` if needed.
3. Creates `.env` from `.env.example` with a generated `JWT_SECRET_KEY`.
4. Bootstraps local PostgreSQL 16.6 (`scripts/setup_postgres.py`) and creates database `campusiq`.
5. Applies Alembic migrations (`alembic upgrade head`).
6. Downloads UCI datasets and trains ML/PyTorch models if `models/model_metrics.json` is absent.
7. Seeds the fictional demo database (`database/seed_demo.py`).
8. Starts the FastAPI backend (`http://localhost:8000`) and React Vite frontend (`http://localhost:5173`) and opens your browser.

### Option 2: Manual Commands
```powershell
# 1. Start PostgreSQL & create 'campusiq' DB
.venv\Scripts\python.exe scripts\setup_postgres.py

# 2. Apply migrations
Push-Location backend; ..\.venv\Scripts\alembic.exe upgrade head; Pop-Location

# 3. Train ML/PyTorch models (if not already trained)
.venv\Scripts\python.exe ml\train_models.py

# 4. Seed demo database
.venv\Scripts\python.exe database\seed_demo.py

# 5. Start Backend (Terminal 1)
Push-Location backend; ..\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000; Pop-Location

# 6. Start Frontend (Terminal 2)
Push-Location frontend; npm.cmd run dev -- --port 5173; Pop-Location
```

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Swagger API Docs**: http://localhost:8000/docs

---

## Running Tests

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
.venv\Scripts\python.exe ml\evaluate_models.py
```

---

## Honest Limitations
- **Dataset Domain Shift**: UCI ID 697 uses European higher-education 0–20 grading without daily attendance, while UCI ID 320 comes from secondary-school Math/Portuguese cohorts. CampusIQ maps institutional 0–10 SGPA/CGPA and attendance percentages onto these trained estimators and clearly labels predictions as statistical estimates rather than guarantees.
- **Scanned PDF Resumes**: Scanned image-only PDFs without an embedded text layer cannot be OCR'd (no external OCR binary is bundled); the analyzer detects them safely and prompts the student to upload a text-selectable PDF, DOCX, or TXT file.
- **Email Delivery**: Password reset tokens are returned in the local API response / workflow rather than emailed via SMTP, as email notifications are not required per specification.
- **Offline Embeddings**: If Hugging Face Hub is unreachable on first run, `admission_ai.py` falls back gracefully to Scikit-learn TF-IDF bigram cosine similarity.
