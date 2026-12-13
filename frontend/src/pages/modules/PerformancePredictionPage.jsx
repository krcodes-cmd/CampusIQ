import React, { useEffect, useState } from "react";
import { AlertCircle, Cpu, Database, Play, Sliders, TrendingUp } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function PerformancePredictionPage() {
  const { user } = useAuth();
  const toast = useToast();
  const isStudent = user?.role === "student";

  const [tab, setTab] = useState(user?.role === "super_admin" ? "models" : "predict");
  const [students, setStudents] = useState([]);
  const [selectedStudentId, setSelectedStudentId] = useState(user?.student_profile?.id ? String(user.student_profile.id) : "");
  const [predictions, setPredictions] = useState([]);
  const [riskSummary, setRiskSummary] = useState([]);
  const [modelsMeta, setModelsMeta] = useState([]);
  const [simInput, setSimInput] = useState({
    previous_cgpa: 7.5,
    prev_semester_sgpa: 7.4,
    latest_semester_sgpa: 7.6,
    attendance_percentage: 82,
    internal_marks_pct: 74,
    assignment_score_pct: 78,
    previous_backlogs: 0,
    study_hours_per_week: 12,
    current_semester: 6
  });
  const [simResult, setSimResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadBase = async () => {
    setLoading(true);
    try {
      const reqs = [api.get("/api/predictions/models/metadata")];
      if (!isStudent && user?.role !== "super_admin") {
        reqs.push(api.get("/api/academics/students"));
        reqs.push(api.get("/api/predictions/college-risk-summary"));
      }
      const [mRes, stRes, rRes] = await Promise.all(reqs);
      setModelsMeta(mRes.data.models || []);
      if (stRes?.data?.students) {
        setStudents(stRes.data.students);
        if (!selectedStudentId && stRes.data.students.length) {
          setSelectedStudentId(String(stRes.data.students[0].id));
        }
      }
      if (rRes?.data?.students) {
        setRiskSummary(rRes.data.students);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load ML performance module.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBase();
  }, []);

  useEffect(() => {
    if (!selectedStudentId) return;
    api
      .get(`/api/predictions/student/${selectedStudentId}`)
      .then((res) => setPredictions(res.data.predictions || []))
      .catch(() => {});
  }, [selectedStudentId]);

  const runLivePrediction = async () => {
    if (!selectedStudentId) return;
    setRunning(true);
    try {
      const { data } = await api.post(`/api/predictions/predict/${selectedStudentId}`);
      setPredictions((prev) => [data.prediction, ...prev]);
      toast.success("Live ML prediction computed from academic records.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Prediction failed.");
    } finally {
      setRunning(false);
    }
  };

  const runSimulation = async (e) => {
    e.preventDefault();
    try {
      const payload = Object.fromEntries(Object.entries(simInput).map(([k, v]) => [k, Number(v)]));
      const { data } = await api.post("/api/predictions/simulate", payload);
      setSimResult(data.simulation);
      toast.info("What-if statistical estimate updated.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Simulation failed.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={loadBase} />;

  const latest = predictions[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Student Performance Prediction (ML &amp; PyTorch)"
        description="Real statistical inference trained on public UCI ID 697 &amp; UCI ID 320 academic benchmarks."
        actions={
          <div className="flex rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-700 dark:bg-slate-900">
            {user?.role !== "super_admin" && (
              <button onClick={() => setTab("predict")} className={`rounded-md px-3 py-1.5 text-xs font-semibold ${tab === "predict" ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"}`}>
                Live Prediction
              </button>
            )}
            <button onClick={() => setTab("simulate")} className={`rounded-md px-3 py-1.5 text-xs font-semibold ${tab === "simulate" ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"}`}>
              What-If Simulator
            </button>
            <button onClick={() => setTab("models")} className={`rounded-md px-3 py-1.5 text-xs font-semibold ${tab === "models" ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"}`}>
              Model Metrics &amp; Datasets
            </button>
          </div>
        }
      />

      {/* Statistical Estimate Disclaimer */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-900 dark:border-amber-800/70 dark:bg-amber-950/40 dark:text-amber-200">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          <strong>Transparency Notice:</strong> Predictions are statistical risk estimates generated by Scikit-learn &amp;
          PyTorch models trained on public UCI datasets (CC BY 4.0). They are early-warning decision aids—never guaranteed academic outcomes.
        </span>
      </div>

      {tab === "predict" && (
        <div className="space-y-6">
          <div className="ciq-card flex flex-wrap items-center justify-between gap-4 p-5">
            {!isStudent ? (
              <div className="flex flex-1 items-center gap-3">
                <label className="text-xs font-semibold uppercase text-slate-500">Select Student</label>
                <select value={selectedStudentId} onChange={(e) => setSelectedStudentId(e.target.value)} className="ciq-input max-w-md">
                  {students.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.full_name} ({s.enrollment_number}) — CGPA {s.cgpa}, Att {s.attendance_percentage}%
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div>
                <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Your Academic Risk Forecast</h2>
                <p className="text-xs text-slate-500">Computed from live attendance, marks, assignments, backlogs &amp; study hours.</p>
              </div>
            )}
            <button onClick={runLivePrediction} disabled={running || !selectedStudentId} className="ciq-btn-primary">
              <Play className="h-4 w-4" /> {running ? "Running ML Inference..." : "Run Fresh ML Prediction"}
            </button>
          </div>

          {latest && (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="ciq-card space-y-4 p-5 lg:col-span-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase text-slate-500">Predicted Next-Sem SGPA</span>
                  <StatusBadge status={latest.overall_risk_level} />
                </div>
                <div className="font-display text-4xl font-extrabold text-indigo-600 dark:text-indigo-400">
                  {latest.predicted_next_score} <span className="text-lg font-medium text-slate-400">/ 10</span>
                </div>
                <p className="text-sm font-medium text-slate-700 dark:text-slate-200">{latest.predicted_grade_band}</p>

                <div className="space-y-2.5 pt-2">
                  {[
                    { label: "Failure Risk Probability", val: latest.failure_risk_prob },
                    { label: "Backlog / Delay Risk", val: latest.backlog_risk_prob },
                    { label: "Low-Performance Risk", val: latest.low_performance_risk_prob }
                  ].map((bar) => (
                    <div key={bar.label}>
                      <div className="flex justify-between text-xs font-medium">
                        <span>{bar.label}</span>
                        <span>{(bar.val * 100).toFixed(1)}%</span>
                      </div>
                      <div className="mt-1 h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className={`h-2 rounded-full ${bar.val >= 0.55 ? "bg-rose-500" : bar.val >= 0.32 ? "bg-amber-500" : "bg-emerald-500"}`}
                          style={{ width: `${Math.min(100, bar.val * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
                <p className="text-[11px] font-mono text-slate-400">Model: {latest.model_version}</p>
              </div>

              <div className="ciq-card space-y-4 p-5 lg:col-span-7">
                <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Academic Feature Drivers</h3>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {(latest.feature_drivers || []).map((d) => (
                    <div key={d.factor} className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 text-xs dark:border-slate-800">
                      <div>
                        <div className="font-semibold text-slate-800 dark:text-slate-100">{d.factor}</div>
                        <div className="text-slate-500">{d.value}</div>
                      </div>
                      <span className={`rounded px-2 py-0.5 font-semibold ${d.impact === "Positive" ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300" : d.impact === "Negative" ? "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300" : "bg-slate-100 text-slate-600"}`}>
                        {d.impact}
                      </span>
                    </div>
                  ))}
                </div>

                <h3 className="pt-2 font-display text-sm font-bold text-slate-900 dark:text-white">Targeted Improvement Actions</h3>
                <ul className="list-disc space-y-1.5 pl-5 text-xs text-slate-600 dark:text-slate-300">
                  {(latest.recommendations || []).map((rec, idx) => (
                    <li key={idx}>{rec}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {!isStudent && riskSummary.length > 0 && (
            <DataTable
              searchPlaceholder="Filter college risk summary..."
              rows={riskSummary}
              columns={[
                { key: "enrollment_number", header: "Enrollment", render: (r) => <span className="font-mono text-xs">{r.enrollment_number}</span> },
                { key: "student_name", header: "Student" },
                { key: "department", header: "Dept" },
                { key: "cgpa", header: "CGPA" },
                { key: "attendance", header: "Attendance", render: (r) => `${r.attendance}%` },
                { key: "predicted_next_score", header: "Pred. SGPA" },
                { key: "failure_risk_prob", header: "Failure Risk", render: (r) => `${(r.failure_risk_prob * 100).toFixed(0)}%` },
                { key: "overall_risk_level", header: "Risk", render: (r) => <StatusBadge status={r.overall_risk_level} /> }
              ]}
            />
          )}
        </div>
      )}

      {tab === "simulate" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <form onSubmit={runSimulation} className="ciq-card grid gap-4 p-5 sm:grid-cols-2 lg:col-span-7">
            <div className="sm:col-span-2 flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
              <Sliders className="h-4 w-4 text-indigo-600" />
              Interactive What-If Estimator
            </div>
            {[
              { key: "previous_cgpa", label: "Previous CGPA (0-10)", step: "0.1", max: 10 },
              { key: "prev_semester_sgpa", label: "Prev Sem SGPA (0-10)", step: "0.1", max: 10 },
              { key: "latest_semester_sgpa", label: "Current Sem SGPA (0-10)", step: "0.1", max: 10 },
              { key: "attendance_percentage", label: "Attendance %", step: "0.5", max: 100 },
              { key: "internal_marks_pct", label: "Internal Marks %", step: "1", max: 100 },
              { key: "assignment_score_pct", label: "Assignment Avg %", step: "1", max: 100 },
              { key: "previous_backlogs", label: "Active Backlogs", step: "1", max: 15 },
              { key: "study_hours_per_week", label: "Study Hours / Week", step: "0.5", max: 60 }
            ].map((fld) => (
              <div key={fld.key}>
                <label className="mb-1 block text-xs font-semibold">{fld.label}</label>
                <input
                  type="number"
                  min={0}
                  max={fld.max}
                  step={fld.step}
                  value={simInput[fld.key]}
                  onChange={(e) => setSimInput({ ...simInput, [fld.key]: e.target.value })}
                  className="ciq-input"
                />
              </div>
            ))}
            <div className="sm:col-span-2">
              <button type="submit" className="ciq-btn-primary">Compute Estimate</button>
            </div>
          </form>

          <div className="ciq-card p-5 lg:col-span-5">
            <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Simulated Outcome</h3>
            {simResult ? (
              <div className="mt-4 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="font-display text-3xl font-bold text-indigo-600 dark:text-indigo-400">
                    {simResult.predicted_next_score} / 10 SGPA
                  </span>
                  <StatusBadge status={simResult.overall_risk_level} />
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  Failure Risk: <strong>{(simResult.failure_risk_prob * 100).toFixed(1)}%</strong> • Backlog Risk:{" "}
                  <strong>{(simResult.backlog_risk_prob * 100).toFixed(1)}%</strong>
                </p>
                <ul className="list-disc space-y-1.5 pl-4 text-xs text-slate-600 dark:text-slate-300">
                  {simResult.recommendations.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            ) : (
              <p className="mt-4 text-sm text-slate-500">Adjust academic parameters and click Compute Estimate to preview how attendance, study hours, and internals shift your risk forecast.</p>
            )}
          </div>
        </div>
      )}

      {tab === "models" && (
        <div className="grid gap-5 lg:grid-cols-2">
          {modelsMeta.map((m) => (
            <div key={m.model_key} className="ciq-card space-y-4 p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
                    <Cpu className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                    {m.model_name}
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">{m.algorithm}</p>
                </div>
                <span className="rounded bg-indigo-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {m.dataset_license}
                </span>
              </div>

              <div className="rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-900">
                <div className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-200">
                  <Database className="h-3.5 w-3.5" /> {m.dataset_name}
                </div>
                <p className="mt-1 text-slate-500">
                  Train split: {m.train_samples} rows • Test split: {m.test_samples} rows
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                {Object.entries(m.metrics || {})
                  .filter(([, v]) => typeof v === "number")
                  .map(([k, v]) => (
                    <div key={k} className="rounded-lg border border-slate-100 px-3 py-2 dark:border-slate-800">
                      <div className="text-[11px] uppercase text-slate-500">{k.replace(/_/g, " ")}</div>
                      <div className="font-mono text-sm font-bold text-slate-900 dark:text-white">{v}</div>
                    </div>
                  ))}
              </div>

              {m.confusion_matrix && (
                <div>
                  <div className="mb-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
                    Test Confusion Matrix ({m.confusion_matrix.labels.join(" / ")})
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-center font-mono text-xs">
                      <thead>
                        <tr>
                          <th className="p-1 text-left text-[10px] text-slate-400">Actual \ Pred</th>
                          {m.confusion_matrix.labels.map((lbl) => (
                            <th key={lbl} className="border border-slate-200 bg-slate-50 p-1.5 text-[10px] dark:border-slate-700 dark:bg-slate-900">
                              {lbl}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {m.confusion_matrix.matrix.map((row, rIdx) => (
                          <tr key={rIdx}>
                            <td className="border border-slate-200 bg-slate-50 p-1.5 text-left text-[10px] font-semibold dark:border-slate-700 dark:bg-slate-900">
                              {m.confusion_matrix.labels[rIdx]}
                            </td>
                            {row.map((cell, cIdx) => (
                              <td
                                key={cIdx}
                                className={`border border-slate-200 p-1.5 dark:border-slate-700 ${
                                  rIdx === cIdx ? "bg-indigo-50 font-bold text-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300" : ""
                                }`}
                              >
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                <strong>Limitations:</strong> {m.limitations}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
