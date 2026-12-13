import React, { useEffect, useState } from "react";
import { Bookmark, CheckCircle2, Eye, EyeOff, MessageSquareCode, Search } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function InterviewPrepPage() {
  const { user } = useAuth();
  const toast = useToast();
  const isStudent = user?.role === "student";

  const [filtersMeta, setFiltersMeta] = useState({ branches: [], categories: [], subjects: [], topics: [], difficulties: [], job_roles: [] });
  const [filters, setFilters] = useState({ branch: "", category: "", subject: "", difficulty: "", job_role_title: "", search: "" });
  const [questions, setQuestions] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [progress, setProgress] = useState({ total_questions: 0, practiced: 0, bookmarked: 0, completion_pct: 0 });
  const [revealed, setRevealed] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadFilters = async (branchVal = "") => {
    const { data } = await api.get(`/api/interview/filters${branchVal ? `?branch=${encodeURIComponent(branchVal)}` : ""}`);
    setFiltersMeta(data);
  };

  const loadQuestions = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), page_size: "12" });
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params.append(k, v);
      });
      const reqs = [api.get(`/api/interview/questions?${params.toString()}`)];
      if (isStudent) reqs.push(api.get("/api/interview/progress"));
      const [qRes, pRes] = await Promise.all(reqs);
      setQuestions(qRes.data.questions || []);
      setTotal(qRes.data.total || 0);
      if (pRes) setProgress(pRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load interview bank.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFilters(filters.branch);
  }, [filters.branch]);

  useEffect(() => {
    loadQuestions();
  }, [filters, page]);

  const togglePractice = async (q, field) => {
    try {
      const payload = { [field]: !q[field] };
      const { data } = await api.post(`/api/interview/practice/${q.id}`, payload);
      setQuestions((prev) =>
        prev.map((item) => (item.id === q.id ? { ...item, ...data } : item))
      );
      const pRes = await api.get("/api/interview/progress");
      setProgress(pRes.data);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Could not update practice status.");
    }
  };

  if (error) return <ErrorBanner message={error} onRetry={loadQuestions} />;

  const totalPages = Math.max(1, Math.ceil(total / 12));

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Interview Preparation Assistant"
        description="Structured technical, common, and HR interview study bank across 6 engineering branches (text-based practice only)."
      />

      {isStudent && (
        <div className="ciq-card flex flex-wrap items-center justify-between gap-4 p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
              <MessageSquareCode className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 dark:text-white">
                Practiced {progress.practiced} of {progress.total_questions} Questions ({progress.completion_pct}%)
              </div>
              <div className="text-xs text-slate-500">Bookmarked for revision: {progress.bookmarked}</div>
            </div>
          </div>
          <div className="h-2.5 w-full max-w-xs rounded-full bg-slate-100 dark:bg-slate-800">
            <div className="h-2.5 rounded-full bg-indigo-600" style={{ width: `${Math.min(100, progress.completion_pct)}%` }} />
          </div>
        </div>
      )}

      {/* Multi-Criteria Filter Bar */}
      <div className="ciq-card grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-6">
        <select value={filters.branch} onChange={(e) => { setPage(1); setFilters({ ...filters, branch: e.target.value, subject: "" }); }} className="ciq-input">
          <option value="">All Branches</option>
          {filtersMeta.branches.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>
        <select value={filters.category} onChange={(e) => { setPage(1); setFilters({ ...filters, category: e.target.value }); }} className="ciq-input">
          <option value="">All Categories</option>
          {filtersMeta.categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={filters.subject} onChange={(e) => { setPage(1); setFilters({ ...filters, subject: e.target.value }); }} className="ciq-input">
          <option value="">All Subjects</option>
          {filtersMeta.subjects.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={filters.difficulty} onChange={(e) => { setPage(1); setFilters({ ...filters, difficulty: e.target.value }); }} className="ciq-input">
          <option value="">All Difficulties</option>
          {filtersMeta.difficulties.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
        <select value={filters.job_role_title} onChange={(e) => { setPage(1); setFilters({ ...filters, job_role_title: e.target.value }); }} className="ciq-input">
          <option value="">All Job Roles</option>
          {filtersMeta.job_roles.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={filters.search}
            onChange={(e) => { setPage(1); setFilters({ ...filters, search: e.target.value }); }}
            placeholder="Search keyword..."
            className="ciq-input pl-9"
          />
        </div>
      </div>

      {loading ? (
        <LoadingState />
      ) : (
        <div className="space-y-4">
          {questions.map((q) => {
            const isOpen = !!revealed[q.id];
            return (
              <div key={q.id} className="ciq-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5 text-xs">
                    <span className="rounded bg-indigo-50 px-2 py-0.5 font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">{q.branch}</span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">{q.category}</span>
                    <span className="text-slate-500">{q.subject} • {q.topic}</span>
                    <span className="text-slate-400">({q.job_role_title})</span>
                  </div>
                  <StatusBadge status={q.difficulty} />
                </div>

                <h3 className="mt-3 font-display text-base font-bold text-slate-900 dark:text-white">{q.question}</h3>

                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => setRevealed((r) => ({ ...r, [q.id]: !r[q.id] }))}
                    className="ciq-btn-secondary px-3 py-1.5 text-xs"
                  >
                    {isOpen ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                    {isOpen ? "Hide Sample Answer" : "Reveal Sample Answer"}
                  </button>
                  {isStudent && (
                    <>
                      <button
                        onClick={() => togglePractice(q, "is_practiced")}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                          q.is_practiced
                            ? "border-emerald-500 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                            : "border-slate-200 dark:border-slate-700"
                        }`}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> {q.is_practiced ? "Practiced" : "Mark Practiced"}
                      </button>
                      <button
                        onClick={() => togglePractice(q, "is_bookmarked")}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                          q.is_bookmarked
                            ? "border-amber-500 bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                            : "border-slate-200 dark:border-slate-700"
                        }`}
                      >
                        <Bookmark className="h-3.5 w-3.5" /> {q.is_bookmarked ? "Bookmarked" : "Bookmark"}
                      </button>
                    </>
                  )}
                </div>

                {isOpen && (
                  <div className="mt-4 rounded-xl border border-indigo-100 bg-indigo-50/40 p-4 text-sm dark:border-indigo-900/60 dark:bg-indigo-950/20">
                    <p className="leading-relaxed text-slate-700 dark:text-slate-200">{q.sample_answer}</p>
                    {q.key_points?.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {q.key_points.map((kp) => (
                          <span key={kp} className="rounded bg-white px-2.5 py-0.5 text-xs font-medium text-indigo-700 shadow-sm dark:bg-slate-900 dark:text-indigo-300">
                            Key Point: {kp}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}

          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-2 text-xs text-slate-500">
              <span>Showing page {page} of {totalPages} ({total} questions)</span>
              <div className="flex gap-2">
                <button disabled={page === 1} onClick={() => setPage((p) => p - 1)} className="ciq-btn-secondary px-3 py-1 text-xs">Previous</button>
                <button disabled={page === totalPages} onClick={() => setPage((p) => p + 1)} className="ciq-btn-secondary px-3 py-1 text-xs">Next</button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
