import React, { useEffect, useState } from "react";
import { Bot, CheckCircle2, FileText, Loader2, Send, Upload } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

const QUICK_PROMPTS = [
  "What are the annual tuition and hostel fees?",
  "What is the eligibility criteria for B.Tech?",
  "What documents are required for admission?",
  "When is the admission application deadline?",
  "Are there any merit scholarships available?",
  "Do you offer underwater robotics PhD?"
];

export function AdmissionAssistantPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [tab, setTab] = useState("chat");
  const [courses, setCourses] = useState([]);
  const [applications, setApplications] = useState([]);
  const [messages, setMessages] = useState([
    {
      sender: "bot",
      text: `Hello! I am the verified AI Admission Assistant for ${user?.college_name || "your college"}. Ask me about courses, fees, eligibility, documents, scholarships, or deadlines.`,
      grounded: true,
      sources: []
    }
  ]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);

  const [form, setForm] = useState({
    applicant_name: user?.full_name || "",
    applicant_email: user?.email || "",
    applicant_phone: user?.phone || "+91-98000-00000",
    date_of_birth: "2006-04-12",
    gender: "Male",
    address: "",
    previous_qualification: "Class 12 (PCM)",
    previous_institution: "",
    previous_percentage: "85",
    entrance_score: "90",
    course_id: "",
    document_type: "Class 12 Marksheet"
  });
  const [docFile, setDocFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const [infoRes, appRes] = await Promise.all([
        api.get(`/api/admissions/info/${user.college_id}`),
        api.get("/api/admissions/applications")
      ]);
      const crs = infoRes.data.courses || [];
      setCourses(crs);
      if (crs.length && !form.course_id) {
        setForm((f) => ({ ...f, course_id: String(crs[0].id) }));
      }
      setApplications(appRes.data.applications || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load admission services.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.college_id) loadData();
  }, [user]);

  const askBot = async (textOverride = null) => {
    const q = (textOverride ?? question).trim();
    if (!q || asking) return;
    setQuestion("");
    setMessages((m) => [...m, { sender: "user", text: q }]);
    setAsking(true);
    try {
      const { data } = await api.post("/api/admissions/chat", {
        college_id: user.college_id,
        question: q
      });
      setMessages((m) => [
        ...m,
        {
          sender: "bot",
          text: data.answer,
          grounded: data.grounded,
          confidence: data.confidence,
          sources: data.sources || []
        }
      ]);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Chatbot request failed.");
    } finally {
      setAsking(false);
    }
  };

  const submitApplication = async (e) => {
    e.preventDefault();
    if (!docFile) {
      toast.error("Please upload your supporting academic document (PDF/DOCX/Image).");
      return;
    }
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v));
      fd.append("document", docFile);
      await api.post("/api/admissions/applications", fd, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      toast.success("Admission application submitted!");
      setDocFile(null);
      setTab("track");
      loadData();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to submit application.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Admission Assistant &amp; Applications"
        description={`Grounded strictly on verified admission records for ${user?.college_name}.`}
        actions={
          <div className="flex rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-700 dark:bg-slate-900">
            {[
              { id: "chat", label: "AI Admission Chat" },
              { id: "apply", label: "Online Application" },
              { id: "track", label: `Track Status (${applications.length})` }
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`rounded-md px-3 py-1.5 text-xs font-semibold ${
                  tab === t.id ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        }
      />

      {tab === "chat" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="ciq-card flex h-[540px] flex-col lg:col-span-8">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
              <div className="flex items-center gap-2 font-display text-sm font-bold text-slate-900 dark:text-white">
                <Bot className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                {user?.college_name} Verified Counselor
              </div>
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                Zero-Hallucination Retrieval
              </span>
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-5">
              {messages.map((m, i) => (
                <div key={i} className={`flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}>
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                      m.sender === "user"
                        ? "bg-indigo-600 text-white"
                        : "border border-slate-200 bg-slate-50 text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                    }`}
                  >
                    <p className="whitespace-pre-line leading-relaxed">{m.text}</p>
                    {m.sender === "bot" && m.sources?.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-slate-200/70 pt-2 dark:border-slate-700">
                        {m.sources.map((s) => (
                          <span key={s.id} className="rounded bg-white px-2 py-0.5 text-[10px] font-medium text-indigo-700 shadow-sm dark:bg-slate-800 dark:text-indigo-300">
                            Source: {s.title} ({Math.round(s.relevance * 100)}%)
                          </span>
                        ))}
                      </div>
                    )}
                    {m.sender === "bot" && m.grounded === false && (
                      <div className="mt-2 text-[11px] font-medium text-amber-600 dark:text-amber-400">
                        Guardrail Active: Information not present in verified institutional records.
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {asking && (
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <Loader2 className="h-4 w-4 animate-spin" /> Searching verified knowledge base...
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                askBot();
              }}
              className="flex gap-2 border-t border-slate-100 p-4 dark:border-slate-800"
            >
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about fees, eligibility, required documents, deadlines..."
                className="ciq-input flex-1"
              />
              <button type="submit" disabled={asking} className="ciq-btn-primary">
                <Send className="h-4 w-4" /> Ask
              </button>
            </form>
          </div>

          <div className="ciq-card h-fit space-y-4 p-5 lg:col-span-4">
            <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">Sample Questions</h3>
            <div className="space-y-2">
              {QUICK_PROMPTS.map((p) => (
                <button
                  key={p}
                  onClick={() => askBot(p)}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-left text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-800 dark:text-slate-300 dark:hover:border-indigo-700"
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "apply" && (
        <form onSubmit={submitApplication} className="ciq-card grid gap-4 p-6 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <h2 className="font-display text-lg font-bold text-slate-900 dark:text-white">Online Admission Application</h2>
            <p className="text-xs text-slate-500">Submitted applications go to College Admin -&gt; Faculty Verification -&gt; Final Admin Decision.</p>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Applicant Full Name *</label>
            <input required value={form.applicant_name} onChange={(e) => setForm({ ...form, applicant_name: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Email *</label>
            <input type="email" required value={form.applicant_email} onChange={(e) => setForm({ ...form, applicant_email: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Phone *</label>
            <input required value={form.applicant_phone} onChange={(e) => setForm({ ...form, applicant_phone: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Course Selection *</label>
            <select value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })} className="ciq-input">
              {courses.map((c) => (
                <option key={c.id} value={c.id}>{c.name} (INR {c.annual_fee?.toLocaleString()}/yr)</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Date of Birth *</label>
            <input type="date" required value={form.date_of_birth} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Gender *</label>
            <select value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })} className="ciq-input">
              <option>Male</option>
              <option>Female</option>
              <option>Other</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Previous Qualification *</label>
            <input required value={form.previous_qualification} onChange={(e) => setForm({ ...form, previous_qualification: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Previous Institution *</label>
            <input required value={form.previous_institution} onChange={(e) => setForm({ ...form, previous_institution: e.target.value })} className="ciq-input" placeholder="Senior Secondary School" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Previous Percentage (%) *</label>
            <input type="number" step="0.1" min={0} max={100} required value={form.previous_percentage} onChange={(e) => setForm({ ...form, previous_percentage: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Entrance Score / Percentile</label>
            <input type="number" step="0.1" min={0} max={100} value={form.entrance_score} onChange={(e) => setForm({ ...form, entrance_score: e.target.value })} className="ciq-input" />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold">Residential Address *</label>
            <textarea rows={2} required value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} className="ciq-input" />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold">Upload Academic Document (PDF/DOCX/Image) *</label>
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 px-4 py-4 text-sm text-slate-600 hover:border-indigo-400 dark:border-slate-700 dark:text-slate-300">
              <Upload className="h-4 w-4 text-indigo-500" />
              <span>{docFile ? docFile.name : "Select marksheet or ID document..."}</span>
              <input type="file" accept=".pdf,.docx,.png,.jpg,.jpeg" className="hidden" onChange={(e) => setDocFile(e.target.files?.[0] || null)} />
            </label>
          </div>
          <div className="sm:col-span-2 flex justify-end">
            <button type="submit" disabled={submitting} className="ciq-btn-primary">
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Submit Application
            </button>
          </div>
        </form>
      )}

      {tab === "track" && (
        <div className="space-y-4">
          {applications.length === 0 ? (
            <div className="ciq-card p-8 text-center text-sm text-slate-500">No applications submitted yet.</div>
          ) : (
            applications.map((app) => (
              <div key={app.id} className="ciq-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">
                      Application #{app.id} — {app.course_name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      Submitted {new Date(app.created_at).toLocaleDateString()} • Aggregate {app.previous_percentage}%
                    </p>
                  </div>
                  <StatusBadge status={app.status} />
                </div>
                {app.verifications?.length > 0 && (
                  <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-900">
                    <strong>Faculty Verification Feedback:</strong> {app.verifications[app.verifications.length - 1].feedback}
                  </div>
                )}
                {app.final_decision_notes && (
                  <div className="mt-2 rounded-lg bg-indigo-50/70 p-3 text-xs text-indigo-900 dark:bg-indigo-950/40 dark:text-indigo-200">
                    <strong>Final Decision Notes:</strong> {app.final_decision_notes}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
