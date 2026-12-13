import React, { useEffect, useState } from "react";
import { CalendarCheck, Check } from "lucide-react";
import api from "../../api/client";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function AttendancePage() {
  const toast = useToast();
  const [subjects, setSubjects] = useState([]);
  const [students, setStudents] = useState([]);
  const [subjectId, setSubjectId] = useState("");
  const [dateStr, setDateStr] = useState(new Date().toISOString().slice(0, 10));
  const [marks, setMarks] = useState({});
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [suRes, stRes, hiRes] = await Promise.all([
        api.get("/api/academics/subjects"),
        api.get("/api/academics/students"),
        api.get("/api/academics/attendance")
      ]);
      const subs = suRes.data.subjects || [];
      const studs = stRes.data.students || [];
      setSubjects(subs);
      setStudents(studs);
      setHistory(hiRes.data.records || []);
      if (subs.length && !subjectId) setSubjectId(String(subs[0].id));
      const init = {};
      studs.forEach((s) => {
        init[s.id] = "present";
      });
      setMarks(init);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load attendance workspace.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submitBulk = async (e) => {
    e.preventDefault();
    try {
      const records = students.map((s) => ({ student_id: s.id, status: marks[s.id] || "present" }));
      const { data } = await api.post("/api/academics/attendance/bulk", {
        subject_id: Number(subjectId),
        date: dateStr,
        records
      });
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to record attendance.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Attendance Management" description="Mark session attendance and monitor low-attendance (<75%) alerts." />

      <form onSubmit={submitBulk} className="ciq-card p-5 space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold">Subject</label>
            <select value={subjectId} onChange={(e) => setSubjectId(e.target.value)} className="ciq-input">
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>{s.code} — {s.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Session Date</label>
            <input type="date" value={dateStr} onChange={(e) => setDateStr(e.target.value)} className="ciq-input" />
          </div>
          <div className="flex items-end">
            <button type="submit" className="ciq-btn-primary w-full">
              <Check className="h-4 w-4" /> Save Attendance
            </button>
          </div>
        </div>

        <div className="overflow-x-auto border-t border-slate-100 pt-3 dark:border-slate-800">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2">Enrollment</th>
                <th className="py-2">Student</th>
                <th className="py-2">Current %</th>
                <th className="py-2">Mark Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {students.map((st) => (
                <tr key={st.id}>
                  <td className="py-2.5 font-mono text-xs">{st.enrollment_number}</td>
                  <td className="py-2.5 font-medium">{st.full_name}</td>
                  <td className={`py-2.5 text-xs font-semibold ${st.is_low_attendance ? "text-rose-600" : "text-emerald-600"}`}>
                    {st.attendance_percentage}%
                  </td>
                  <td className="py-2.5">
                    <div className="flex gap-1.5">
                      {["present", "absent", "late"].map((val) => (
                        <button
                          key={val}
                          type="button"
                          onClick={() => setMarks((m) => ({ ...m, [st.id]: val }))}
                          className={`rounded-md border px-2.5 py-1 text-xs capitalize ${
                            marks[st.id] === val
                              ? "border-indigo-600 bg-indigo-600 text-white"
                              : "border-slate-200 dark:border-slate-700"
                          }`}
                        >
                          {val}
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </form>

      <div className="ciq-card p-5">
        <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Recent Attendance Logs</h2>
        <div className="mt-3 max-h-64 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
          {history.slice(0, 25).map((h) => (
            <div key={h.id} className="flex items-center justify-between py-2 text-xs">
              <span>Student #{h.student_id} • {h.subject_name} • {h.date}</span>
              <StatusBadge status={h.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
