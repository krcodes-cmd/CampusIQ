import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileText, Loader2, RefreshCw, Upload } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader, ProgressRing } from "../../components/ui";

export function ResumeAnalyzerPage() {
  const { user } = useAuth();
  const toast = useToast();
  const isStudent = user?.role === "student";

  const [roles, setRoles] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [jrRes, rRes] = await Promise.all([api.get("/api/resumes/job-roles"), api.get("/api/resumes")]);
      const roleList = jrRes.data.job_roles || [];
      const resList = rRes.data.resumes || [];
      setRoles(roleList);
      setResumes(resList);
      if (resList.length) {
        const first = resList[0];
        setSelectedResume(first);
        if (first.latest_analysis?.job_role_id) {
          setSelectedRoleId(String(first.latest_analysis.job_role_id));
        } else if (roleList.length) {
          setSelectedRoleId(String(roleList[0].id));
        }
      } else if (roleList.length) {
        setSelectedRoleId(String(roleList[0].id));
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load resume analyzer.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const uploadResume = async (e) => {
    e.preventDefault();
    if (!file) {
      toast.error("Please select a PDF, DOCX, or TXT resume.");
      return;
    }
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      if (selectedRoleId) fd.append("job_role_id", selectedRoleId);
      const { data } = await api.post("/api/resumes/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      toast.success("Resume uploaded and analyzed.");
      setFile(null);
      await load();
      if (data.resume?.parse_warning) {
        toast.info(data.resume.parse_warning);
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || "Resume upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const reAnalyzeForRole = async (roleIdOverride = null) => {
    if (!selectedResume) return;
    const rid = roleIdOverride ?? selectedRoleId;
    setAnalyzing(true);
    try {
      const { data } = await api.post(`/api/resumes/${selectedResume.id}/analyze`, {
        job_role_id: rid ? Number(rid) : null
      });
      setSelectedResume((prev) => ({ ...prev, latest_analysis: data.analysis }));
      setResumes((prev) =>
        prev.map((r) => (r.id === selectedResume.id ? { ...r, latest_analysis: data.analysis } : r))
      );
      toast.success("Resume benchmarked against selected engineering role.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const downloadResume = async (resume) => {
    try {
      const res = await api.get(`/api/resumes/${resume.id}/download`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = resume.file_name;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Download failed.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const analysis = selectedResume?.latest_analysis;
  const csRoles = roles.filter((r) => r.branch === "Computer Science / IT");
  const otherRoles = roles.filter((r) => r.branch !== "Computer Science / IT");

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Resume Analyzer &amp; Predefined Role Matcher"
        description="Transparent ATS scoring, grammar &amp; formatting audit, and skill matching against 20 predefined engineering job roles."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Column: Upload & Stored Resumes */}
        <div className="space-y-4 lg:col-span-4">
          {isStudent && (
            <form onSubmit={uploadResume} className="ciq-card space-y-4 p-5">
              <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Upload Resume (PDF, DOCX, TXT)</h2>
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 px-4 py-6 text-center text-xs text-slate-600 hover:border-indigo-400 dark:border-slate-700 dark:text-slate-300">
                <Upload className="mb-2 h-6 w-6 text-indigo-500" />
                <span className="font-medium">{file ? file.name : "Click to select resume (max 5 MB)"}</span>
                <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              </label>

              <div>
                <label className="mb-1 block text-xs font-semibold">Target Predefined Job Role</label>
                <select value={selectedRoleId} onChange={(e) => setSelectedRoleId(e.target.value)} className="ciq-input">
                  <optgroup label="Computer Science / IT">
                    {csRoles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                  </optgroup>
                  <optgroup label="Other Engineering">
                    {otherRoles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                  </optgroup>
                </select>
              </div>

              <button type="submit" disabled={uploading} className="ciq-btn-primary w-full">
                {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
                Upload &amp; Analyze
              </button>
            </form>
          )}

          <div className="ciq-card p-5">
            <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">
              Analyzed Resumes ({resumes.length})
            </h3>
            <div className="mt-3 space-y-2">
              {resumes.map((r) => (
                <div
                  key={r.id}
                  onClick={() => {
                    setSelectedResume(r);
                    if (r.latest_analysis?.job_role_id) setSelectedRoleId(String(r.latest_analysis.job_role_id));
                  }}
                  className={`cursor-pointer rounded-lg border p-3 text-xs transition-colors ${
                    selectedResume?.id === r.id
                      ? "border-indigo-500 bg-indigo-50/50 dark:border-indigo-500 dark:bg-indigo-950/30"
                      : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-slate-900 dark:text-white">{r.file_name}</span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        downloadResume(r);
                      }}
                      className="text-slate-400 hover:text-indigo-600"
                    >
                      <Download className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-slate-500">
                    <span>{r.student_name || r.file_type.toUpperCase()}</span>
                    <span>ATS: <strong>{r.latest_analysis?.ats_score ?? "—"}</strong></span>
                  </div>
                </div>
              ))}
              {resumes.length === 0 && <p className="text-xs text-slate-500">No resumes uploaded yet.</p>}
            </div>
          </div>
        </div>

        {/* Right Column: Detailed Explainable Analysis */}
        <div className="space-y-5 lg:col-span-8">
          {selectedResume && (
            <div className="ciq-card flex flex-wrap items-center justify-between gap-3 p-4">
              <div className="flex flex-1 items-center gap-3">
                <label className="text-xs font-semibold uppercase text-slate-500 whitespace-nowrap">Compare Role</label>
                <select
                  value={selectedRoleId}
                  onChange={(e) => {
                    setSelectedRoleId(e.target.value);
                    reAnalyzeForRole(e.target.value);
                  }}
                  className="ciq-input max-w-xs"
                >
                  <optgroup label="Computer Science / IT">
                    {csRoles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                  </optgroup>
                  <optgroup label="Other Engineering">
                    {otherRoles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                  </optgroup>
                </select>
              </div>
              <button onClick={() => reAnalyzeForRole()} disabled={analyzing} className="ciq-btn-secondary">
                <RefreshCw className={`h-4 w-4 ${analyzing ? "animate-spin" : ""}`} /> Re-Score Role Match
              </button>
            </div>
          )}

          {selectedResume && !selectedResume.is_readable && (
            <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
              <div>
                <strong>Unreadable / Scanned Resume Detected:</strong> {selectedResume.parse_warning}
              </div>
            </div>
          )}

          {analysis ? (
            <>
              {/* Score Rings */}
              <div className="ciq-card grid gap-6 p-6 sm:grid-cols-3">
                <ProgressRing value={analysis.ats_score} max={100} size={100} label={`${analysis.ats_score}`} sublabel="ATS Compatibility / 100" color="#4F46E5" />
                <ProgressRing value={analysis.quality_score} max={100} size={100} label={`${analysis.quality_score}`} sublabel="Resume Quality / 100" color="#0EA5E9" />
                <ProgressRing
                  value={analysis.skill_match_score ?? 0}
                  max={100}
                  size={100}
                  label={analysis.skill_match_score != null ? `${analysis.skill_match_score}%` : "N/A"}
                  sublabel={analysis.job_role_title ? `${analysis.job_role_title} Match` : "Select Role"}
                  color="#10B981"
                />
              </div>

              {/* Transparent ATS Formula Breakdown */}
              {analysis.score_breakdown && (
                <div className="ciq-card p-5">
                  <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">How Your ATS Score Is Calculated</h3>
                  <p className="mt-1 text-xs text-slate-500">{analysis.score_breakdown.formula}</p>
                  <div className="mt-4 grid gap-3 sm:grid-cols-5">
                    {[
                      { label: "Contact", val: analysis.score_breakdown.contact_and_links, max: analysis.score_breakdown.contact_max || 15 },
                      { label: "Sections", val: analysis.score_breakdown.section_completeness, max: analysis.score_breakdown.section_max || 25 },
                      { label: "Skills", val: analysis.score_breakdown.technical_skills_density, max: analysis.score_breakdown.skills_max || 25 },
                      { label: "Impact/Verbs", val: analysis.score_breakdown.quantified_impact_and_verbs, max: analysis.score_breakdown.impact_max || 20 },
                      { label: "Format", val: analysis.score_breakdown.formatting_and_length, max: analysis.score_breakdown.formatting_max || 15 }
                    ].map((b) => (
                      <div key={b.label} className="rounded-lg border border-slate-100 p-2.5 text-center dark:border-slate-800">
                        <div className="text-[11px] font-medium text-slate-500">{b.label}</div>
                        <div className="mt-1 font-mono text-sm font-bold text-indigo-600 dark:text-indigo-400">
                          {b.val ?? 0} / {b.max}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Skills & Missing Keywords */}
              <div className="grid gap-5 md:grid-cols-2">
                <div className="ciq-card p-5">
                  <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">
                    Extracted Technical Skills ({analysis.extracted_skills?.length || 0})
                  </h3>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {(analysis.extracted_skills || []).map((sk) => (
                      <span key={sk} className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="ciq-card p-5">
                  <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">
                    Missing Keywords for {analysis.job_role_title || "Target Role"}
                  </h3>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {(analysis.missing_keywords || []).length > 0 ? (
                      analysis.missing_keywords.map((kw) => (
                        <span key={kw} className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
                          {kw}
                        </span>
                      ))
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600">
                        <CheckCircle2 className="h-4 w-4" /> All core role keywords detected!
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Strengths, Weaknesses, Grammar & Formatting */}
              <div className="grid gap-5 md:grid-cols-2">
                <div className="ciq-card p-5 space-y-3">
                  <h3 className="font-display text-sm font-bold text-emerald-700 dark:text-emerald-400">Strengths</h3>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-600 dark:text-slate-300">
                    {(analysis.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                  <h3 className="pt-2 font-display text-sm font-bold text-rose-700 dark:text-rose-400">Weaknesses &amp; Suggestions</h3>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-600 dark:text-slate-300">
                    {[...(analysis.weaknesses || []), ...(analysis.suggestions || [])].map((w, i) => <li key={i}>{w}</li>)}
                  </ul>
                </div>

                <div className="ciq-card p-5 space-y-3">
                  <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">Grammar &amp; Formatting Diagnostics</h3>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-600 dark:text-slate-300">
                    {[...(analysis.grammar_feedback || []), ...(analysis.formatting_feedback || [])].map((g, i) => <li key={i}>{g}</li>)}
                  </ul>
                  <h3 className="pt-2 font-display text-sm font-bold text-slate-900 dark:text-white">Detected Sections</h3>
                  <p className="text-xs text-slate-500">
                    Education lines: {analysis.education?.length || 0} • Projects: {analysis.projects?.length || 0} • Experience: {analysis.experience?.length || 0} • Certifications: {analysis.certifications?.length || 0}
                  </p>
                </div>
              </div>
            </>
          ) : (
            <div className="ciq-card p-10 text-center text-sm text-slate-500">
              Select or upload a resume to view explainable ATS and job-role matching results.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
