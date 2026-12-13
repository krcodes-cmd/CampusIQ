import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Building2,
  CheckCircle2,
  Compass,
  FileText,
  GraduationCap,
  Lock,
  MessageSquareCode,
  Moon,
  ShieldCheck,
  Sun,
  TrendingUp
} from "lucide-react";
import api from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { useTheme } from "../context/ThemeContext";
import { useAuth } from "../context/AuthContext";

const MODULES = [
  {
    icon: Bot,
    title: "AI Admission Assistant",
    desc: "Tenant-isolated retrieval chatbot grounded strictly on verified college records, plus end-to-end online admission workflow."
  },
  {
    icon: GraduationCap,
    title: "Smart Student Management",
    desc: "Normalized attendance tracking, subject marks, assignments, SGPA/CGPA computation, and automated low-performance alerts."
  },
  {
    icon: TrendingUp,
    title: "ML Performance Prediction",
    desc: "Scikit-learn & PyTorch models trained on UCI public datasets predicting academic trajectory, backlog risk, and failure probability."
  },
  {
    icon: FileText,
    title: "AI Resume Analyzer",
    desc: "PDF/DOCX/TXT parser with transparent ATS score breakdown, grammar/format audit, and matching against 20 engineering job roles."
  },
  {
    icon: Compass,
    title: "Career Recommendation Engine",
    desc: "Explainable skill-gap analysis comparing current vs required proficiency, career fit rationale, and curated certifications."
  },
  {
    icon: MessageSquareCode,
    title: "Interview Prep Assistant",
    desc: "Structured technical, common, and HR question bank across 6 engineering branches with sample answers and practice tracking."
  }
];

export function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();
  const [stats, setStats] = useState({ active_colleges: 3, total_students: 21, total_courses: 9, modules_enabled: 6 });

  useEffect(() => {
    api
      .get("/api/public/stats")
      .then((res) => setStats(res.data))
      .catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-[#090D16]">
      {/* Navbar */}
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-[#0E1422]/90">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <BrandLogo subtitle="Education & Career Intelligence" />
          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link to="/register-college" className="ciq-btn-secondary hidden sm:inline-flex">
              Register Institution
            </Link>
            <Link to={user ? "/dashboard" : "/login"} className="ciq-btn-primary">
              {user ? "Open Dashboard" : "Sign In"}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 lg:pt-20">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3.5 py-1 text-xs font-semibold text-indigo-700 dark:border-indigo-800/70 dark:bg-indigo-950/60 dark:text-indigo-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Multi-College SaaS Architecture • Open-Source ML/NLP
            </div>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-tight text-slate-900 sm:text-5xl dark:text-white">
              Intelligent Academic &amp; Career Governance for Modern Colleges
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-600 dark:text-slate-300">
              CampusIQ unifies multi-tenant institutional workflows—from verified admission counseling and document
              verification to UCI-trained academic risk prediction, ATS resume scoring, career mapping, and engineering
              interview preparation.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={user ? "/dashboard" : "/login"} className="ciq-btn-primary px-6 py-3 text-base">
                {user ? "Launch Workspace" : "Access Platform"}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/register-college" className="ciq-btn-secondary px-6 py-3 text-base">
                <Building2 className="h-4 w-4" />
                Submit College Registration
              </Link>
            </div>

            <div className="mt-10 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {[
                { label: "Active Colleges", val: stats.active_colleges },
                { label: "Enrolled Students", val: stats.total_students },
                { label: "Degree Programs", val: stats.total_courses },
                { label: "AI/ML Modules", val: stats.modules_enabled }
              ].map((item) => (
                <div key={item.label} className="ciq-card px-4 py-3">
                  <div className="font-display text-2xl font-bold text-indigo-600 dark:text-indigo-400">{item.val}</div>
                  <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{item.label}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="ciq-card p-6">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4 dark:border-slate-800">
                <span className="font-display text-sm font-bold text-slate-900 dark:text-white">
                  Platform Security &amp; Governance Guarantees
                </span>
                <Lock className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              </div>
              <ul className="mt-4 space-y-3.5 text-sm text-slate-600 dark:text-slate-300">
                {[
                  "Strict tenant data isolation enforced across API & PostgreSQL queries",
                  "Super Admin institutional vetting before college activation",
                  "Centralized Super Admin user provisioning with bcrypt & revocable JWT sessions",
                  "Role-based access across Super Admin, College Admin, Faculty, Placement Officer & Student",
                  "100% open-source ML/NLP (Scikit-learn, PyTorch, Hugging Face) with real evaluated metrics"
                ].map((pt) => (
                  <li key={pt} className="flex items-start gap-2.5">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                    <span>{pt}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400">
                <strong className="text-slate-700 dark:text-slate-200">Scope Notice:</strong> Six core modules are
                implemented in full. <em>Personalized Learning Path Generator</em> is intentionally excluded from this
                release per PS-1 scope.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Modules Grid */}
      <section className="border-t border-slate-200/80 bg-white py-16 dark:border-slate-800 dark:bg-[#0E1422]">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="max-w-2xl">
            <h2 className="font-display text-2xl font-bold text-slate-900 sm:text-3xl dark:text-white">
              Six Integrated Intelligence Modules
            </h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Every module is backed by PostgreSQL persistence, role-based security, and explainable open-source AI/ML.
            </p>
          </div>
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {MODULES.map((m) => {
              const Icon = m.icon;
              return (
                <div key={m.title} className="ciq-card p-5 transition-all hover:-translate-y-0.5 hover:shadow-md">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 font-display text-base font-bold text-slate-900 dark:text-white">{m.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{m.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
