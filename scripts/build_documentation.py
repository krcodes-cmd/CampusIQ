"""
Build publication-grade CampusIQ Project Documentation (PDF & DOCX, < 10 MB)
covering all 12 jury checklist sections, visual architecture diagrams,
real evaluated ML metrics, live screenshots, and full external web references.
"""
from __future__ import annotations

import base64
import json
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
SHOTS_DIR = DOCS_DIR / "screenshots"
DIAGRAMS_DIR = DOCS_DIR / "diagrams"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

METRICS = json.loads((ROOT / "models" / "model_metrics.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "datasets" / "dataset_manifest.json").read_text(encoding="utf-8"))

MODELS_BY_KEY = {m["model_key"]: m for m in METRICS["models"]}
DS_BY_KEY = {d["key"]: d for d in MANIFEST["datasets"]}

SCREENSHOTS = [
    ("01_landing.png", "Figure 1: CampusIQ Public Landing Page — Multi-college overview, live platform stats, security guarantees, and scope notice."),
    ("03_college_admin_dashboard.png", "Figure 2: College Admin Dashboard (Apex Institute of Technology) — Department academic overview, admission funnel, and risk alerts."),
    ("04_student_dashboard_light.png", "Figure 3: Student Dashboard (Light Mode) — CGPA/attendance radial gauges, ML risk forecast, quick module cards, and subject chart."),
    ("05_student_dashboard_dark.png", "Figure 4: Student Dashboard (Dark Mode) — Seamless zero-reload dark theme toggle persisted across sessions."),
    ("06_admission_assistant.png", "Figure 5: Module 1 (AI Admission Assistant) — Grounded retrieval chatbot answering tuition & hostel fees with verified source citations."),
    ("07_ml_performance.png", "Figure 6: Module 3 (Student Performance Prediction) — Live predicted SGPA, failure/backlog probabilities, feature drivers, and advice."),
    ("07b_ml_model_metrics.png", "Figure 7: Module 3 (Model Transparency & Evaluation) — Real UCI ID 697 Random Forest & PyTorch MLP held-out test metrics and confusion matrices."),
    ("08_resume_analyzer.png", "Figure 8: Module 4 (AI Resume Analyzer) — Transparent ATS formula breakdown, quality score, extracted skills, and predefined role matching."),
    ("09_career_engine.png", "Figure 9: Module 5 (Career Recommendation Engine) — Explainable fit rationale, current-vs-required skill gaps, and recommended courses."),
    ("10_interview_prep.png", "Figure 10: Module 6 (AI Interview Preparation Assistant) — Branch/category/difficulty filters, revealable sample answers, and practice tracking."),
    ("11_swagger_docs.png", "Figure 11: Interactive FastAPI Swagger/OpenAPI Documentation (/docs) covering all 86 REST endpoints."),
]

REFERENCES = [
    ("1", "UCI Machine Learning Repository — Predict Students' Dropout and Academic Success (Dataset ID 697)",
     "Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). CC BY 4.0.",
     "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
     "https://doi.org/10.24432/C5MC89"),
    ("2", "UCI Machine Learning Repository — Student Performance Dataset (Dataset ID 320)",
     "Cortez, P. (2008). Using Data Mining to Predict Secondary School Student Performance. CC BY 4.0.",
     "https://archive.ics.uci.edu/dataset/320/student+performance",
     "https://doi.org/10.24432/C5TG7T"),
    ("3", "Hugging Face — sentence-transformers/all-MiniLM-L6-v2 Pretrained Embedding Model",
     "Reimers, N., & Gurevych, I. (Sentence-BERT, Apache 2.0 License). Used for semantic admission retrieval.",
     "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2", ""),
    ("4", "Sentence-Transformers Library",
     "UKP Lab, TU Darmstadt. Open-source Python framework for dense text embeddings.",
     "https://www.sbert.net/", ""),
    ("5", "Scikit-learn Machine Learning Library (v1.5.2)",
     "Pedregosa et al. (2011). RandomForestClassifier, GradientBoostingRegressor, TfidfVectorizer, Pipelines & metrics.",
     "https://scikit-learn.org/stable/", ""),
    ("6", "PyTorch Deep Learning Framework (v2.5.1 CPU)",
     "Paszke et al., Linux Foundation. Used for the 3-layer OutcomeMLP neural classifier.",
     "https://pytorch.org/", ""),
    ("7", "FastAPI Web Framework & Pydantic v2",
     "Ramírez, S. High-performance Python 3.11 REST API framework with automatic OpenAPI/Swagger documentation.",
     "https://fastapi.tiangolo.com/", ""),
    ("8", "PostgreSQL 16.6 Relational Database & Zonky Portable Windows Binaries",
     "PostgreSQL Global Development Group; portable non-admin Windows distribution via Maven Central.",
     "https://www.postgresql.org/",
     "https://repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-windows-amd64/16.6.0/"),
    ("9", "SQLAlchemy 2.0 ORM & Alembic Database Migrations",
     "Bayer, M. Relational object mapping, foreign-key constraints, and versioned schema migrations.",
     "https://www.sqlalchemy.org/", "https://alembic.sqlalchemy.org/"),
    ("10", "React 18, React Router v6, Vite 5, Tailwind CSS 3, Recharts & Lucide Icons",
     "Open-source frontend ecosystem powering the CampusIQ Light/Dark responsive SaaS interface.",
     "https://react.dev/", "https://tailwindcss.com/"),
    ("11", "pypdf, python-docx & ReportLab",
     "Open-source document parsers and PDF generator used for Resume ATS analysis and sample document verification.",
     "https://pypdf.readthedocs.io/", "https://python-docx.readthedocs.io/"),
    ("12", "O*NET Online & European Skills, Competences, Qualifications and Occupations (ESCO)",
     "Domain skill-taxonomy reference guiding the 20 predefined engineering job roles and 90+ technical skills.",
     "https://www.onetonline.org/", "https://esco.ec.europa.eu/"),
    ("13", "Google Fonts (Plus Jakarta Sans, Inter, JetBrains Mono)",
     "Open-source SIL Open Font License typography used in the CampusIQ UI and print documentation.",
     "https://fonts.google.com/", ""),
]


def img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    ext = path.suffix.lstrip(".").lower()
    mime = "image/svg+xml" if ext == "svg" else f"image/{ext}"
    return f"data:{mime};base64,{b64}"


def build_html() -> Path:
    rf = MODELS_BY_KEY["higher_ed_outcome_rf"]
    mlp = MODELS_BY_KEY["higher_ed_outcome_mlp"]
    reg = MODELS_BY_KEY["higher_ed_next_sem_reg"]
    att = MODELS_BY_KEY["attendance_performance_models"]
    ds697 = DS_BY_KEY["uci_dropout_success"]
    ds320 = DS_BY_KEY["uci_student_performance"]

    arch_svg = (DIAGRAMS_DIR / "architecture.svg").read_text(encoding="utf-8")
    flow_svg = (DIAGRAMS_DIR / "dataflow_ml.svg").read_text(encoding="utf-8")

    shots_html = []
    for fname, caption in SCREENSHOTS:
        p = SHOTS_DIR / fname
        if p.exists():
            shots_html.append(
                f"""
                <div class="shot-card">
                  <img src="{img_data_uri(p)}" alt="{caption}" />
                  <div class="shot-caption">{caption}</div>
                </div>
                """
            )

    refs_rows = []
    for num, title, desc, url1, url2 in REFERENCES:
        links = f'<a href="{url1}">{url1}</a>'
        if url2:
            links += f'<br/><a href="{url2}">{url2}</a>'
        refs_rows.append(
            f"<tr><td><strong>[{num}]</strong></td><td><strong>{title}</strong><br/><span class='muted'>{desc}</span></td><td class='mono-sm'>{links}</td></tr>"
        )

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>CampusIQ — Official Project Documentation</title>
<style>
  @page {{
    size: A4;
    margin: 16mm 15mm 18mm 15mm;
    @bottom-left {{ content: "CampusIQ — AI-Powered Education & Career Intelligence Platform (PS-1)"; font-size: 8.5pt; color: #64748B; font-family: Inter, Segoe UI, sans-serif; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-size: 8.5pt; color: #475569; font-family: Inter, Segoe UI, sans-serif; }}
  }}
  @page :first {{
    margin: 0;
    @bottom-left {{ content: ""; }}
    @bottom-right {{ content: ""; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: Inter, "Segoe UI", Arial, sans-serif;
    color: #1E293B;
    line-height: 1.55;
    font-size: 10pt;
    margin: 0;
  }}
  /* Cover Page */
  .cover {{
    page-break-after: always;
    height: 297mm;
    padding: 26mm 22mm;
    background: linear-gradient(145deg, #0F172A 0%, #1E1B4B 55%, #312E81 100%);
    color: #FFFFFF;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .pill {{
    display: inline-block;
    background: rgba(99, 102, 241, 0.25);
    border: 1px solid rgba(165, 180, 252, 0.45);
    color: #C7D2FE;
    padding: 5px 14px;
    border-radius: 999px;
    font-size: 9pt;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }}
  .cover h1 {{
    font-size: 36pt;
    font-weight: 800;
    margin: 18px 0 10px 0;
    line-height: 1.1;
    letter-spacing: -0.02em;
  }}
  .cover h1 span {{ color: #818CF8; }}
  .cover .subtitle {{
    font-size: 13.5pt;
    color: #CBD5E1;
    max-width: 520px;
    line-height: 1.5;
  }}
  .cover-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 28px;
  }}
  .cover-stat {{
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.14);
    border-radius: 10px;
    padding: 14px;
  }}
  .cover-stat .val {{ font-size: 18pt; font-weight: 800; color: #93C5FD; }}
  .cover-stat .lbl {{ font-size: 8.5pt; color: #CBD5E1; margin-top: 2px; }}
  .cover-footer {{
    border-top: 1px solid rgba(255,255,255,0.16);
    padding-top: 16px;
    font-size: 9.5pt;
    color: #CBD5E1;
    display: flex;
    justify-content: space-between;
  }}

  /* Sections */
  .sec-head {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 22px 0 10px 0;
    padding-bottom: 6px;
    border-bottom: 2px solid #E2E8F0;
    page-break-after: avoid;
  }}
  .badge {{
    background: linear-gradient(135deg, #2563EB, #0D9488);
    color: #FFFFFF;
    font-weight: 800;
    font-size: 9.5pt;
    padding: 4px 9px;
    border-radius: 7px;
    letter-spacing: 0.03em;
  }}
  h2 {{
    margin: 0;
    font-size: 15pt;
    font-weight: 800;
    color: #0F172A;
  }}
  h3 {{
    font-size: 11.5pt;
    font-weight: 700;
    color: #1E1B4B;
    margin: 14px 0 6px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 9px 0; }}
  ul {{ margin: 4px 0 10px 0; padding-left: 20px; }}
  li {{ margin-bottom: 4px; }}

  .callout {{
    background: #F8FAFC;
    border-left: 4px solid #4F46E5;
    border-radius: 0 8px 8px 0;
    padding: 10px 14px;
    margin: 10px 0 12px 0;
    font-size: 9.5pt;
  }}
  .callout-warn {{
    background: #FFFBEB;
    border-left: 4px solid #D97706;
    color: #78350F;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin: 10px 0;
  }}
  .card {{
    border: 1px solid #E2E8F0;
    border-radius: 9px;
    padding: 11px 13px;
    background: #FFFFFF;
    page-break-inside: avoid;
  }}
  .card h4 {{
    margin: 0 0 5px 0;
    font-size: 10.5pt;
    color: #312E81;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.6pt;
  }}
  th {{
    background: #EEF2FF;
    color: #1E1B4B;
    font-weight: 700;
    text-align: left;
    padding: 6px 8px;
    border: 1px solid #CBD5E1;
  }}
  td {{
    padding: 5.5px 8px;
    border: 1px solid #E2E8F0;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  .diagram-box {{
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 8px;
    background: #FFFFFF;
    margin: 10px 0 14px 0;
    page-break-inside: avoid;
  }}
  .diagram-box svg {{ width: 100%; height: auto; display: block; }}
  .diagram-cap {{
    text-align: center;
    font-size: 8.5pt;
    color: #475569;
    margin-top: 6px;
    font-weight: 600;
  }}
  .shot-card {{
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    overflow: hidden;
    margin: 12px 0;
    page-break-inside: avoid;
    background: #FFFFFF;
  }}
  .shot-card img {{
    width: 100%;
    height: auto;
    display: block;
    border-bottom: 1px solid #E2E8F0;
  }}
  .shot-caption {{
    padding: 7px 12px;
    font-size: 8.8pt;
    font-weight: 600;
    color: #334155;
    background: #F8FAFC;
  }}
  .toc {{
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 14px 18px;
    background: #F8FAFC;
    margin-bottom: 16px;
  }}
  .toc-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px 20px;
    font-size: 9.5pt;
  }}
  .muted {{ color: #64748B; font-size: 8.3pt; }}
  .mono-sm {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 7.5pt; word-break: break-all; color: #1D4ED8; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

<!-- COVER PAGE -->
<div class="cover">
  <div>
    <span class="pill">Official Problem Statement PS-1 • Jury Documentation</span>
    <h1>Campus<span>IQ</span></h1>
    <p class="subtitle">
      AI-Powered Multi-Tenant Education &amp; Career Intelligence Platform — unifying institutional governance,
      verified admission counseling, academic tracking, UCI-trained ML risk forecasting, ATS resume analysis, and career mapping.
    </p>
    <div class="cover-grid">
      <div class="cover-stat"><div class="val">5 Roles</div><div class="lbl">Super Admin to Student RBAC</div></div>
      <div class="cover-stat"><div class="val">6 Modules</div><div class="lbl">100% Functional Full-Stack</div></div>
      <div class="cover-stat"><div class="val">4 ML Models</div><div class="lbl">Scikit-learn &amp; PyTorch (UCI)</div></div>
      <div class="cover-stat"><div class="val">32 Tables</div><div class="lbl">PostgreSQL 16.6 + Alembic</div></div>
      <div class="cover-stat"><div class="val">86 APIs</div><div class="lbl">FastAPI + Swagger /docs</div></div>
      <div class="cover-stat"><div class="val">12 / 12</div><div class="lbl">Pytest Integration Pass</div></div>
    </div>
  </div>
  <div class="cover-footer">
    <div><strong>Execution Target:</strong> Local Windows 11 (Zero Paid APIs • 100% Open-Source)</div>
    <div><strong>One-Click Launcher:</strong> run_app.bat</div>
  </div>
</div>

<!-- TABLE OF CONTENTS -->
<div class="toc">
  <h3 style="margin-top:0;">Documentation Roadmap (All 12 Required Sections + Web References)</h3>
  <div class="toc-grid">
    <div><strong>01.</strong> Project Overview &amp; Scope</div>
    <div><strong>07.</strong> AI / ML Model Details &amp; Real Metrics</div>
    <div><strong>02.</strong> Problem Statement</div>
    <div><strong>08.</strong> Dataset Information &amp; Licenses</div>
    <div><strong>03.</strong> Proposed Solution</div>
    <div><strong>09.</strong> API Integrations (86 Endpoints)</div>
    <div><strong>04.</strong> System Architecture &amp; Visual Diagrams</div>
    <div><strong>10.</strong> Screenshots of the Live Application</div>
    <div><strong>05.</strong> Technologies and Tools Used</div>
    <div><strong>11.</strong> Challenges Faced &amp; Solutions</div>
    <div><strong>06.</strong> Implementation Methodology</div>
    <div><strong>12.</strong> Future Enhancements &amp; References</div>
  </div>
</div>

<!-- 01 -->
<div class="sec-head"><span class="badge">01</span><h2>Project Overview</h2></div>
<p>
  <strong>CampusIQ</strong> is a complete, locally executable, multi-college SaaS platform built for <strong>Official Problem Statement PS-1</strong>.
  Unlike static UI prototypes or paid-API wrappers, CampusIQ runs an end-to-end stack on Windows 11 combining a React 18 frontend,
  a FastAPI Python 3.11 backend, a normalized 32-table PostgreSQL 16.6 relational database, and locally trained open-source Machine Learning
  and NLP pipelines.
</p>
<p>
  Multiple colleges operate independently on a single deployment with strict backend and database-level tenant isolation (<code>college_id</code>).
  Every user account is centrally provisioned by the Super Admin after formal verification of college registration requests.
</p>
<div class="callout callout-warn">
  <strong>Explicit Scope Notice (Section 8 Compliance):</strong> Per project scope, <em>Personalized Learning Path Generator</em> is
  intentionally excluded from this release. No fake or placeholder route was created for it; the modular router architecture allows clean addition in future phases.
</div>

<!-- 02 -->
<div class="sec-head"><span class="badge">02</span><h2>Problem Statement</h2></div>
<p>
  Higher-education institutions routinely suffer from fragmented academic software: admission helpdesks rely on unverified manual replies,
  student attendance and marks sit in disconnected spreadsheets without early-warning risk detection, students lack objective ATS feedback
  for engineering job roles, and multi-college administrations lack unified governance without risking cross-institution data leaks.
</p>
<ul>
  <li><strong>Data Silos &amp; Multi-Tenancy Risk:</strong> Colleges require strict isolation so College A can never read College B's student records, resumes, or admission files.</li>
  <li><strong>Unexplained Predictions:</strong> Many student tools either hardcode fake numbers or omit dataset provenance, test evaluation metrics, and statistical uncertainty disclaimers.</li>
  <li><strong>Paid Cloud Dependencies:</strong> Institutions need a zero-cost, open-source AI/ML solution executable locally on standard Windows hardware.</li>
</ul>

<!-- 03 -->
<div style="page-break-inside: avoid;">
<div class="sec-head"><span class="badge">03</span><h2>Proposed Solution</h2></div>
<p>CampusIQ resolves these gaps through five strictly scoped user roles and six integrated intelligence modules:</p>
<div class="grid-2">
  <div class="card">
    <h4>Role-Based Governance &amp; Isolation</h4>
    <ul>
      <li><strong>Super Admin:</strong> Reviews college requests, activates tenants, provisions all accounts, views cross-college analytics &amp; audit logs.</li>
      <li><strong>College Admin:</strong> Manages own college KB, assigns faculty mentors, routes applications, makes final admission decisions.</li>
      <li><strong>Faculty:</strong> Manages assigned students' attendance/marks/assignments and verifies admission documents (blocked from final decisions).</li>
      <li><strong>Placement Officer:</strong> Inspects student readiness, resumes, ATS scores, career recommendations, and hiring drives.</li>
      <li><strong>Student:</strong> Accesses academics, live ML risk forecasts, AI Admission Chat, Resume ATS Analyzer, Career Engine, and Interview Bank.</li>
    </ul>
  </div>
  <div class="card">
    <h4>Six Integrated AI/ML &amp; Academic Modules</h4>
    <ul>
      <li><strong>1. AI Admission Assistant:</strong> Grounded retrieval chatbot (<code>all-MiniLM-L6-v2</code> + TF-IDF) + online application workflow.</li>
      <li><strong>2. Smart Student Management:</strong> Attendance, subject marks, SGPA/CGPA auto-calculation, assignments, and low-attendance alerts.</li>
      <li><strong>3. Performance Prediction:</strong> Scikit-learn &amp; PyTorch models trained on UCI datasets forecasting next-semester SGPA and risk.</li>
      <li><strong>4. AI Resume Analyzer:</strong> PDF/DOCX/TXT extraction, transparent 100-pt ATS breakdown, and 20 predefined role matching.</li>
      <li><strong>5. Career Recommendation Engine:</strong> Explainable 50/25/25 skill, interest, and branch matching with skill-gap bars.</li>
      <li><strong>6. Interview Prep Assistant:</strong> Structured technical, common, and HR question bank across 6 engineering branches.</li>
    </ul>
  </div>
</div>
</div>

<!-- 04 -->
<div class="sec-head page-break"><span class="badge">04</span><h2>System Architecture</h2></div>
<p>
  CampusIQ follows a clean four-tier architecture separating presentation, tenant-enforced REST APIs, open-source AI/ML inference services,
  and relational PostgreSQL storage. All ML training datasets are kept physically and logically isolated from operational institutional data.
</p>
<div class="diagram-box">
  {arch_svg}
  <div class="diagram-cap">Architecture Diagram 1: CampusIQ 4-Tier Multi-Tenant System Architecture (Client, Security/API, Open-Source AI/ML, PostgreSQL).</div>
</div>

<div class="diagram-box">
  {flow_svg}
  <div class="diagram-cap">Architecture Diagram 2: End-to-End Institutional Admission Verification Workflow &amp; UCI ML Training/Inference Pipeline.</div>
</div>

<!-- 05 -->
<div class="sec-head page-break"><span class="badge">05</span><h2>Technologies and Tools Used</h2></div>
<table>
  <thead><tr><th>Layer</th><th>Technology / Library</th><th>Exact Version / Purpose in CampusIQ</th></tr></thead>
  <tbody>
    <tr><td><strong>Frontend UI</strong></td><td>React, React Router, Tailwind CSS, Vite, Recharts, Lucide React, Axios</td><td>React 18.3, Router 6.28, Tailwind 3.4 (Light &amp; Dark theme), Recharts 2.15 analytics, Axios JWT interceptor.</td></tr>
    <tr><td><strong>Backend API</strong></td><td>Python, FastAPI, Pydantic, Uvicorn</td><td>Python 3.11.11, FastAPI 0.115.6, Pydantic 2.10.3, auto-generated Swagger/OpenAPI at <code>/docs</code>.</td></tr>
    <tr><td><strong>Database</strong></td><td>PostgreSQL, SQLAlchemy, Alembic, psycopg2-binary</td><td>PostgreSQL 16.6 (portable Windows bootstrap), SQLAlchemy 2.0.36 ORM, Alembic 1.14.0 schema migrations.</td></tr>
    <tr><td><strong>Security</strong></td><td>bcrypt, PyJWT, python-multipart</td><td>Direct <code>bcrypt</code> (12 salt rounds), HS256 JWT + server-side <code>user_sessions</code> JTI revocation, validated uploads.</td></tr>
    <tr><td><strong>AI / ML / NLP</strong></td><td>Scikit-learn, PyTorch (CPU), Sentence-Transformers, Pandas, NumPy, Joblib</td><td>Scikit-learn 1.5.2, PyTorch 2.5.1+cpu, <code>all-MiniLM-L6-v2</code> (v3.3.1), Pandas 2.2.3, Joblib 1.4.2.</td></tr>
    <tr><td><strong>Document Parsing</strong></td><td>pypdf, python-docx, ReportLab</td><td>Resume text extraction &amp; scanned-PDF detection; sample institutional/resume PDF generation during demo seeding.</td></tr>
    <tr><td><strong>Testing &amp; Automation</strong></td><td>Pytest, HTTPX, uv, run_app.bat</td><td>Pytest 8.3.4 (12 integration tests), <code>uv</code> Python 3.11 environment manager, one-click Windows 11 launcher.</td></tr>
  </tbody>
</table>

<!-- 06 -->
<div class="sec-head"><span class="badge">06</span><h2>Implementation Methodology</h2></div>
<p>CampusIQ was engineered across seven disciplined phases with continuous verification at each boundary:</p>
<ol>
  <li><strong>Environment &amp; Database Bootstrap:</strong> Provisioned isolated Python 3.11 via <code>uv</code> and created <code>scripts/setup_postgres.py</code> to detect existing PostgreSQL or initialize portable PostgreSQL 16.6 cleanly without requiring Administrator UAC elevation.</li>
  <li><strong>Normalized Multi-Tenant Schema:</strong> Designed 32 relational tables across 6 domain modules with foreign keys, check constraints, unique tenant keys, and Alembic migration <code>0001_initial_initial_schema.py</code>.</li>
  <li><strong>Public Dataset Acquisition &amp; ML Training:</strong> Downloaded UCI ID 697 and UCI ID 320 datasets, implemented median imputation and zero-leakage pipelines, trained 4 models on stratified 80/20 splits, and persisted genuine test metrics to <code>models/model_metrics.json</code>.</li>
  <li><strong>AI/ML Services &amp; Security-First APIs:</strong> Built 5 domain service modules and 12 FastAPI routers (86 endpoints) enforcing RBAC and <code>assert_college_access()</code> on every tenant resource.</li>
  <li><strong>Idempotent Fictional Demo Seeding:</strong> Populated 3 active colleges (AIT, NEC, HCE), 2 pending college requests, 21 students, distinct college admission knowledge bases, real generated PDF/DOCX resumes, and 150+ engineering interview questions.</li>
  <li><strong>SaaS Frontend &amp; Theme Engineering:</strong> Built 5 role-specific dashboards and all 6 module workspaces in React + Tailwind with zero-reload Light/Dark mode and zero dead/stub controls.</li>
  <li><strong>Automated Testing &amp; One-Click Packaging:</strong> Verified all 12 pytest integration tests, Vite production build, live HTTP/proxy checks, and bundled startup into <code>run_app.bat</code>.</li>
</ol>

<!-- 07 -->
<div class="sec-head page-break"><span class="badge">07</span><h2>AI / ML Model Details &amp; Real Evaluation Metrics</h2></div>
<p>
  Every ML metric reported below was measured on held-out 20% test splits (<code>random_state=42</code>) via <code>ml/train_models.py</code>
  and verified via <code>ml/evaluate_models.py</code>. No fabricated accuracy numbers or synthetic training rows exist anywhere in the project.
</p>
<table>
  <thead>
    <tr>
      <th>Model Key</th>
      <th>Algorithm &amp; Dataset</th>
      <th>Train / Test</th>
      <th>Measured Test Evaluation Metrics</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>higher_ed_outcome_rf</code></td>
      <td>Scikit-learn <code>RandomForestClassifier</code> (250 trees, balanced_subsample) on UCI ID 697</td>
      <td>{rf['train_samples']} / {rf['test_samples']}</td>
      <td>Accuracy: <strong>{rf['metrics']['accuracy']}</strong> | Weighted Precision: <strong>{rf['metrics']['precision_weighted']}</strong> | Recall: <strong>{rf['metrics']['recall_weighted']}</strong> | Weighted F1: <strong>{rf['metrics']['f1_weighted']}</strong> | Macro F1: {rf['metrics']['f1_macro']}</td>
    </tr>
    <tr>
      <td><code>higher_ed_outcome_mlp</code></td>
      <td>PyTorch <code>OutcomeMLP</code> (Linear 64→32→3, BatchNorm, Dropout, Adam, 60 epochs) on UCI ID 697</td>
      <td>{mlp['train_samples']} / {mlp['test_samples']}</td>
      <td>Accuracy: <strong>{mlp['metrics']['accuracy']}</strong> | Weighted Precision: <strong>{mlp['metrics']['precision_weighted']}</strong> | Recall: <strong>{mlp['metrics']['recall_weighted']}</strong> | Weighted F1: <strong>{mlp['metrics']['f1_weighted']}</strong></td>
    </tr>
    <tr>
      <td><code>higher_ed_next_sem_reg</code></td>
      <td>Scikit-learn <code>GradientBoostingRegressor</code> (180 estimators) on UCI ID 697 (<code>sem2_enrolled &gt; 0</code>)</td>
      <td>{reg['train_samples']} / {reg['test_samples']}</td>
      <td>MAE (0–20): <strong>{reg['metrics']['mae_scale_0_20']}</strong> | MAE (0–10 SGPA eq.): <strong>{reg['metrics']['mae_scale_0_10_sgpa']}</strong> | RMSE: <strong>{reg['metrics']['rmse_scale_0_20']}</strong> | R²: <strong>{reg['metrics']['r2']}</strong></td>
    </tr>
    <tr>
      <td><code>attendance_performance_models</code></td>
      <td><code>GradientBoostingRegressor</code> + <code>RandomForestClassifier</code> on UCI ID 320 (Math + Portuguese)</td>
      <td>{att['train_samples']} / {att['test_samples']}</td>
      <td>Failure Risk Acc: <strong>{att['metrics']['failure_accuracy']}</strong> | Precision: <strong>{att['metrics']['failure_precision']}</strong> | Recall: <strong>{att['metrics']['failure_recall']}</strong> | F1: <strong>{att['metrics']['failure_f1']}</strong><br/>Score MAE: <strong>{att['metrics']['score_mae_0_20']}</strong> | RMSE: <strong>{att['metrics']['score_rmse_0_20']}</strong> | R²: <strong>{att['metrics']['score_r2']}</strong></td>
    </tr>
  </tbody>
</table>

<div class="grid-2">
  <div class="card">
    <h4>Admission AI Retrieval &amp; Grounding Logic</h4>
    <p>Combines <strong>65% dense cosine similarity</strong> (<code>sentence-transformers/all-MiniLM-L6-v2</code>) with <strong>35% TF-IDF bigram similarity</strong> strictly filtered to the active tenant's <code>college_admission_information</code> and <code>courses</code>. Queries scoring below <code>0.30</code> trigger a strict non-fabrication refusal.</p>
  </div>
  <div class="card">
    <h4>Explainable Resume ATS &amp; Career Formulas</h4>
    <p><strong>ATS (100 pts):</strong> Contact/Links (15) + Section Completeness (25) + Technical Skills (25) + Action Verbs &amp; Metrics (20) + Length/Bullets (15).<br/>
    <strong>Career Fit:</strong> 50% Weighted Skill Proficiency (1–5) + 25% TF-IDF Interest Alignment + 25% Academic Stream Affinity.</p>
  </div>
</div>

<!-- 08 -->
<div class="sec-head"><span class="badge">08</span><h2>Dataset Information</h2></div>
<table>
  <thead><tr><th>Dataset</th><th>Source &amp; License</th><th>Records &amp; SHA-256</th><th>Features Used &amp; Domain Limitations</th></tr></thead>
  <tbody>
    <tr>
      <td><strong>{ds697['name']}</strong> (UCI ID 697)</td>
      <td>{ds697['license']}<br/><span class="mono-sm">{ds697['source_url']}</span></td>
      <td>{ds697['files'][0]['rows']} rows<br/><span class="mono-sm">{ds697['files'][0]['sha256'][:20]}...</span></td>
      <td>Admission grade, previous qualification grade, 1st &amp; 2nd sem enrolled/evaluated/approved units, semester grades (0–20), derived backlogs &amp; pass ratios. <em>Limitation:</em> European higher-ed grading without daily attendance.</td>
    </tr>
    <tr>
      <td><strong>{ds320['name']}</strong> (UCI ID 320)</td>
      <td>{ds320['license']}<br/><span class="mono-sm">{ds320['source_url']}</span></td>
      <td>1,044 rows (<code>student-mat.csv</code>: 395, <code>student-por.csv</code>: 649)</td>
      <td><code>G1</code>, <code>G2</code>, <code>absences</code>, <code>failures</code>, <code>studytime</code>, <code>age</code>, lifestyle factors predicting <code>G3</code> and failure risk (<code>G3 &lt; 10</code>). <em>Limitation:</em> Secondary-school benchmark used to quantify attendance &amp; study-hour effects alongside university features.</td>
    </tr>
    <tr>
      <td><strong>Predefined Engineering Taxonomy</strong></td>
      <td>Curated from O*NET &amp; ESCO</td>
      <td>20 Engineering Roles, 90+ Skills, 120+ Interview Q&amp;As</td>
      <td>Covers 13 CS/IT roles + 7 core engineering roles (Electronics, Mechanical, Civil, Electrical, Embedded, VLSI, Automation) across 6 interview branches.</td>
    </tr>
  </tbody>
</table>

<!-- 09 -->
<div class="sec-head"><span class="badge">09</span><h2>API Integrations</h2></div>
<p>
  The FastAPI backend exposes <strong>86 REST endpoints</strong> across 12 routers (interactive Swagger UI at <code>http://localhost:8000/docs</code>).
  The React frontend communicates via an Axios client (<code>frontend/src/api/client.js</code>) featuring automatic JWT Bearer injection and
  transparent access-token refresh on HTTP 401.
</p>
<table>
  <thead><tr><th>Router Prefix</th><th>Role Scope</th><th>Core Capabilities</th></tr></thead>
  <tbody>
    <tr><td><code>/api/public/*</code></td><td>Public</td><td>Health check, live landing stats, active colleges catalog, multipart college registration request.</td></tr>
    <tr><td><code>/api/auth/*</code></td><td>Authenticated</td><td>Login, server-revoked logout, token refresh, profile update, password change, forgot/reset password.</td></tr>
    <tr><td><code>/api/super-admin/*</code></td><td>Super Admin</td><td>Cross-college KPIs, college approval review, tenant activation, user provisioning, audit logs, config.</td></tr>
    <tr><td><code>/api/college-admin/*</code></td><td>College Admin</td><td>Tenant dashboard, departments/courses/subjects, faculty-student assignment, admission KB CRUD.</td></tr>
    <tr><td><code>/api/admissions/*</code></td><td>Role &amp; Tenant</td><td>AI Admission Chatbot, online application + document upload, assign to faculty, faculty verify, admin final decision.</td></tr>
    <tr><td><code>/api/academics/*</code></td><td>Role &amp; Tenant</td><td>Student directory, bulk attendance, subject marks (auto-CGPA/SGPA), assignments, reports, risk alerts.</td></tr>
    <tr><td><code>/api/predictions/*</code></td><td>Role &amp; Tenant</td><td>Live student ML inference, What-If simulator, college risk summary, real trained model metadata.</td></tr>
    <tr><td><code>/api/resumes/*</code></td><td>Student / TPO / Admin</td><td>PDF/DOCX/TXT upload, scanned-PDF detection, ATS breakdown, 20 predefined role matching, file download.</td></tr>
    <tr><td><code>/api/career/*</code></td><td>Student / TPO / Admin</td><td>Skill taxonomy, interactive skill/interest profile update, explainable career &amp; skill-gap engine.</td></tr>
    <tr><td><code>/api/interview/*</code></td><td>Authenticated</td><td>Multi-criteria question filters, paginated study bank, student practice/bookmark logging.</td></tr>
    <tr><td><code>/api/placement/*</code></td><td>TPO / Admin / Student</td><td>Placement dashboard analytics, student ATS/career readiness profiles, campus drives CRUD.</td></tr>
    <tr><td><code>/api/notifications</code> &amp; <code>/announcements</code></td><td>Authenticated</td><td>PostgreSQL-backed notification center, unread badge count, mark-read, role-targeted announcements.</td></tr>
  </tbody>
</table>

<!-- 10 -->
<div class="sec-head page-break"><span class="badge">10</span><h2>Screenshots of the Live Application</h2></div>
<p>All screenshots below were captured directly from the running CampusIQ application on <code>localhost:5173</code> and <code>localhost:8000</code>.</p>
{''.join(shots_html)}

<!-- 11 -->
<div class="sec-head page-break"><span class="badge">11</span><h2>Challenges Faced &amp; Engineering Solutions</h2></div>
<ul>
  <li><strong>Windows Non-Admin PostgreSQL Provisioning:</strong> Target Windows 11 machines without Administrator rights cannot run standard PostgreSQL installers. Built <code>scripts/setup_postgres.py</code> to detect existing PostgreSQL or extract portable PostgreSQL 16.6 binaries into <code>.pg_local/</code> cleanly without UAC prompts.</li>
  <li><strong>Python 3.15 Wheel Incompatibility &amp; PyTorch Footprint:</strong> Default system Python 3.15 lacked compiled wheels for PyTorch/Scikit-learn. Used <code>uv venv --python 3.11</code> and CPU-only PyTorch index (<code>torch==2.5.1+cpu</code>) to keep setup fast and lightweight.</li>
  <li><strong>Preventing AI Chatbot Hallucinations:</strong> Pure category keyword boosts caused out-of-scope questions containing words like "scholarships" to pass low thresholds. Refined <code>admission_ai.py</code> so category boosts apply only when base hybrid similarity exceeds <code>0.25</code> alongside a strict <code>0.30</code> retrieval floor.</li>
  <li><strong>Genuine Server-Side JWT Revocation:</strong> Stateless JWTs normally remain valid after logout until expiry. Implemented a PostgreSQL <code>user_sessions</code> table tracking each token's <code>jti</code> so <code>/api/auth/logout</code> revokes tokens immediately.</li>
  <li><strong>Safe Handling of Scanned PDFs:</strong> Image-only PDFs return near-empty text from <code>pypdf</code>. Added character/alphabetic density verification to flag scanned PDFs gracefully rather than returning misleading zero-skill evaluations.</li>
</ul>

<!-- 12 -->
<div class="sec-head"><span class="badge">12</span><h2>Future Enhancements</h2></div>
<ul>
  <li><strong>Optional OCR Support:</strong> Integrate open-source Tesseract OCR as an explicit fallback for scanned image-only PDF resumes and admission marksheets.</li>
  <li><strong>Personalized Learning Path Generator (Future Scope):</strong> Plug in a modular learning-path router leveraging existing <code>skill_gaps</code> and <code>academic_records</code> when authorized in future project phases.</li>
  <li><strong>Institutional Bulk CSV Import &amp; Timetable Module:</strong> Allow College Admins to bulk-import semester rosters and sync faculty lecture schedules with attendance sessions.</li>
  <li><strong>SMTP / Webhook Notification Channel:</strong> Optionally connect PostgreSQL notifications to institutional SMTP relays for external admission status alerts.</li>
</ul>

<!-- REFERENCES -->
<div class="sec-head page-break"><span class="badge">REF</span><h2>External Web Sources &amp; References</h2></div>
<p>Every public dataset, pretrained model, framework, library, binary source, and skill taxonomy referenced or used in CampusIQ is documented below:</p>
<table>
  <thead><tr><th style="width:40px;">#</th><th>Source &amp; Attribution</th><th>Reference URL(s)</th></tr></thead>
  <tbody>
    {''.join(refs_rows)}
  </tbody>
</table>

</body>
</html>
"""
    html_path = DOCS_DIR / "CampusIQ_Project_Documentation.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"[OK] Wrote HTML documentation: {html_path}")
    return html_path


def render_pdf(html_path: Path) -> Path:
    pdf_path = DOCS_DIR / "CampusIQ_Project_Documentation.pdf"
    with tempfile.TemporaryDirectory() as tmpdir:
        cmd = [
            CHROME_PATH,
            "--headless=new",
            f"--user-data-dir={tmpdir}",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Chrome PDF export failed: {res.stderr}")
    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    print(f"[OK] Generated PDF: {pdf_path} ({size_mb:.2f} MB)")
    return pdf_path


def _shade_cell(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        c = tbl.rows[0].cells[j]
        c.text = h
        _shade_cell(c, "EEF2FF")
        for p in c.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0x1E, 0x1B, 0x4B)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tbl.rows[i + 1].cells[j]
            c.text = str(val)
            if i % 2 == 1:
                _shade_cell(c, "F8FAFC")
            for p in c.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
    doc.add_paragraph("")


def build_docx() -> Path:
    rf = MODELS_BY_KEY["higher_ed_outcome_rf"]
    mlp = MODELS_BY_KEY["higher_ed_outcome_mlp"]
    reg = MODELS_BY_KEY["higher_ed_next_sem_reg"]
    att = MODELS_BY_KEY["attendance_performance_models"]
    ds697 = DS_BY_KEY["uci_dropout_success"]
    ds320 = DS_BY_KEY["uci_student_performance"]

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.7)
        sec.bottom_margin = Inches(0.7)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    # Cover Page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(70)
    r = p.add_run("OFFICIAL PROBLEM STATEMENT PS-1 • JURY DOCUMENTATION\n\n")
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x4F, 0x46, 0xE5)

    r2 = p.add_run("CampusIQ\n")
    r2.bold = True
    r2.font.size = Pt(36)
    r2.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    r3 = p.add_run("AI-Powered Multi-Tenant Education & Career Intelligence Platform\n\n")
    r3.font.size = Pt(15)
    r3.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    r4 = p.add_run(
        "5 Role-Based Portals • 6 Core Modules • PostgreSQL 16.6 (32 Tables)\n"
        "Scikit-learn & PyTorch Models Trained on Public UCI Datasets • 100% Local Windows 11 Stack"
    )
    r4.font.size = Pt(10.5)
    r4.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    doc.add_page_break()

    def add_sec(num: str, title: str):
        h = doc.add_heading(f"{num}. {title}", level=1)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x1E, 0x1B, 0x4B)

    # 01
    add_sec("01", "Project Overview")
    doc.add_paragraph(
        "CampusIQ is a complete, locally executable, multi-college SaaS platform built for Official Problem Statement PS-1. "
        "It combines a React 18 frontend, FastAPI Python 3.11 backend, normalized 32-table PostgreSQL 16.6 database, "
        "and open-source Machine Learning / NLP pipelines with strict backend tenant isolation (college_id)."
    )
    doc.add_paragraph(
        "Scope Notice (Section 8): Personalized Learning Path Generator is intentionally excluded from this release per project requirements. "
        "No stub or incomplete page was created; the modular router architecture supports adding it cleanly later."
    )

    # 02
    add_sec("02", "Problem Statement")
    doc.add_paragraph(
        "Colleges lack unified, multi-tenant platforms that combine verified institutional admissions, real-time academic tracking, "
        "transparent ML risk forecasting, objective ATS resume scoring, and structured interview preparation without paid API costs or cross-tenant data leakage."
    )

    # 03
    add_sec("03", "Proposed Solution")
    _add_table(
        doc,
        ["Role / Module", "Capabilities Delivered"],
        [
            ["5 User Roles", "Super Admin (approvals & all user creation), College Admin (tenant management & final admission decision), Faculty (assigned students & doc verification only), Placement Officer (readiness & drives), Student (6 core modules)."],
            ["Module 1: AI Admission Assistant", "Grounded retrieval chatbot (all-MiniLM-L6-v2 + TF-IDF) restricted to own college KB + full online application & verification workflow."],
            ["Module 2: Smart Student Management", "Attendance, subject marks, auto-computed SGPA/CGPA, assignments, reports, and low-attendance/risk alerts."],
            ["Module 3: Performance Prediction", "UCI-trained Random Forest, PyTorch MLP, and Gradient Boosting models with What-If simulator and disclaimer."],
            ["Module 4: AI Resume Analyzer", "PDF/DOCX/TXT extraction, scanned-PDF guard, transparent 100-pt ATS breakdown, and 20 predefined engineering job roles."],
            ["Module 5: Career Engine", "Explainable 50% skill proficiency + 25% interest + 25% academic branch fit with skill gaps and courses."],
            ["Module 6: Interview Prep Assistant", "150+ structured questions across 6 branches (Common, Technical, HR) with sample answers and practice tracking."],
        ],
    )

    # 04
    add_sec("04", "System Architecture")
    doc.add_paragraph(
        "CampusIQ uses a 4-tier architecture (Presentation -> FastAPI Security/RBAC Gateway -> Open-Source AI/ML Layer -> PostgreSQL & Artifact Store)."
    )
    doc.add_picture(str(DIAGRAMS_DIR / "architecture.png"), width=Inches(6.9))
    doc.add_paragraph("Diagram 1: CampusIQ Four-Tier Multi-Tenant System Architecture.")
    doc.add_picture(str(DIAGRAMS_DIR / "dataflow_ml.png"), width=Inches(6.9))
    doc.add_paragraph("Diagram 2: Institutional Onboarding, Admission Verification Workflow, and UCI ML Training/Inference Pipeline.")

    # 05
    add_sec("05", "Technologies and Tools Used")
    _add_table(
        doc,
        ["Layer", "Stack", "Purpose"],
        [
            ["Frontend", "React 18.3, Vite 5, Tailwind CSS 3.4, Recharts 2.15, Axios 1.7, Lucide Icons", "Responsive Light/Dark SaaS portals and analytics charts"],
            ["Backend", "Python 3.11.11, FastAPI 0.115.6, Pydantic 2.10, SQLAlchemy 2.0, Alembic 1.14", "86 REST endpoints, ORM, migrations, Swagger /docs"],
            ["Security", "bcrypt 4.2, PyJWT 2.10, python-multipart", "12-round password hashing, JTI revocable JWT sessions, validated uploads"],
            ["Database", "PostgreSQL 16.6 (portable Windows bootstrap via scripts/setup_postgres.py)", "32 normalized tenant-isolated tables"],
            ["AI / ML / NLP", "Scikit-learn 1.5.2, PyTorch 2.5.1+cpu, Sentence-Transformers 3.3.1, pypdf, python-docx", "UCI ML models, semantic retrieval, resume ATS & career matching"],
        ],
    )

    # 06
    add_sec("06", "Implementation Methodology")
    for item in [
        "Phase 1: Python 3.11 venv via uv + portable PostgreSQL 16.6 automation (non-admin friendly).",
        "Phase 2: 32-table normalized schema + Alembic migration 0001_initial_initial_schema.",
        "Phase 3: Genuine UCI ID 697 & ID 320 download, 80/20 stratified training, real test evaluation.",
        "Phase 4: 5 AI/ML services and 12 FastAPI routers enforcing RBAC and tenant isolation.",
        "Phase 5: Idempotent fictional demo seeding (3 colleges, 21 students, PDF/DOCX resumes, 150+ interview Q&As).",
        "Phase 6: Complete React frontend with 5 role dashboards, 6 modules, Light/Dark themes.",
        "Phase 7: 12/12 pytest integration tests passing, Vite production build, and one-click run_app.bat.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    # 07
    add_sec("07", "AI/ML Model Details")
    _add_table(
        doc,
        ["Model Key", "Algorithm & Dataset", "Split (Train/Test)", "Evaluated Test Metrics"],
        [
            ["higher_ed_outcome_rf", "RandomForestClassifier (UCI ID 697)", f"{rf['train_samples']} / {rf['test_samples']}",
             f"Acc {rf['metrics']['accuracy']}, W-Prec {rf['metrics']['precision_weighted']}, W-Rec {rf['metrics']['recall_weighted']}, W-F1 {rf['metrics']['f1_weighted']}"],
            ["higher_ed_outcome_mlp", "PyTorch OutcomeMLP (UCI ID 697)", f"{mlp['train_samples']} / {mlp['test_samples']}",
             f"Acc {mlp['metrics']['accuracy']}, W-Prec {mlp['metrics']['precision_weighted']}, W-Rec {mlp['metrics']['recall_weighted']}, W-F1 {mlp['metrics']['f1_weighted']}"],
            ["higher_ed_next_sem_reg", "GradientBoostingRegressor (UCI ID 697)", f"{reg['train_samples']} / {reg['test_samples']}",
             f"MAE (0-20) {reg['metrics']['mae_scale_0_20']}, SGPA MAE {reg['metrics']['mae_scale_0_10_sgpa']}, RMSE {reg['metrics']['rmse_scale_0_20']}, R² {reg['metrics']['r2']}"],
            ["attendance_performance_models", "GBR + RandomForestClassifier (UCI ID 320)", f"{att['train_samples']} / {att['test_samples']}",
             f"Fail Acc {att['metrics']['failure_accuracy']}, F1 {att['metrics']['failure_f1']}; Score MAE {att['metrics']['score_mae_0_20']}, R² {att['metrics']['score_r2']}"],
        ],
    )

    # 08
    add_sec("08", "Dataset Information")
    _add_table(
        doc,
        ["Dataset", "License & Source", "Records", "Scope & Honest Limitations"],
        [
            [ds697["name"], ds697["license"] + " — " + ds697["source_url"], str(ds697["files"][0]["rows"]),
             "Admission & semester grades (0-20), units enrolled/approved. No daily attendance; supplemented by UCI ID 320."],
            [ds320["name"], ds320["license"] + " — " + ds320["source_url"], "1,044 (Math + Por)",
             "Models absences, prior failures, studytime, G1/G2 -> G3 & failure risk (<10/20). Secondary-school calibration noted."],
        ],
    )

    # 09
    add_sec("09", "API Integrations")
    doc.add_paragraph(
        "CampusIQ exposes 86 REST endpoints across 12 FastAPI routers (/api/public, /api/auth, /api/super-admin, /api/college-admin, "
        "/api/admissions, /api/academics, /api/predictions, /api/resumes, /api/career, /api/interview, /api/placement, /api/notifications) "
        "documented interactively at http://localhost:8000/docs."
    )

    # 10
    add_sec("10", "Screenshots of the Application")
    for fname, caption in SCREENSHOTS:
        p = SHOTS_DIR / fname
        if p.exists():
            doc.add_picture(str(p), width=Inches(6.6))
            cap_p = doc.add_paragraph(caption)
            cap_p.runs[0].italic = True
            cap_p.runs[0].font.size = Pt(9)

    # 11
    add_sec("11", "Challenges Faced")
    for ch in [
        "Non-Admin PostgreSQL on Windows 11: Solved via automated portable PostgreSQL 16.6 bootstrap in scripts/setup_postgres.py.",
        "Python 3.15 Compatibility: Solved by provisioning Python 3.11 via uv with CPU-only PyTorch wheels.",
        "Admission Chatbot Anti-Hallucination: Guarded category keyword boosts behind a minimum semantic base threshold (>=0.25) and 0.30 total cutoff.",
        "Immediate JWT Logout Revocation: Tracked token JTI in PostgreSQL user_sessions to reject logged-out tokens immediately.",
        "Scanned Image PDF Detection: Added readable-text & alpha-count validation before ATS scoring.",
    ]:
        doc.add_paragraph(ch, style="List Bullet")

    # 12
    add_sec("12", "Future Enhancements")
    for fut in [
        "Optional Tesseract OCR fallback for scanned image-only admission documents and resumes.",
        "Modular addition of Personalized Learning Path Generator when scoped in future phases.",
        "Institutional bulk CSV student/marks importer and automated timetable-attendance integration.",
        "Optional SMTP/webhook relay for external email notifications.",
    ]:
        doc.add_paragraph(fut, style="List Bullet")

    # References
    add_sec("13", "External Web Sources & References")
    _add_table(
        doc,
        ["#", "Resource / Attribution", "URL(s)"],
        [[f"[{num}]", f"{title}\n{desc}", f"{u1}" + (f"\n{u2}" if u2 else "")] for num, title, desc, u1, u2 in REFERENCES],
    )

    docx_path = DOCS_DIR / "CampusIQ_Project_Documentation.docx"
    doc.save(str(docx_path))
    size_mb = docx_path.stat().st_size / (1024 * 1024)
    print(f"[OK] Generated DOCX: {docx_path} ({size_mb:.2f} MB)")
    return docx_path


def main() -> None:
    html_path = build_html()
    pdf_path = render_pdf(html_path)
    docx_path = build_docx()
    assert pdf_path.stat().st_size < 10 * 1024 * 1024, "PDF exceeds 10 MB limit!"
    assert docx_path.stat().st_size < 10 * 1024 * 1024, "DOCX exceeds 10 MB limit!"
    print("[PASS] Both PDF and DOCX documentation files generated cleanly under 10 MB.")


if __name__ == "__main__":
    main()
