import React, { useEffect, useState } from "react";
import { BookOpenCheck, Plus } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function MarksAndAssignmentsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const isFaculty = user?.role === "faculty";

  const [students, setStudents] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [marksForm, setMarksForm] = useState({
    student_id: "",
    subject_id: "",
    semester_number: 5,
    internal_marks: 24,
    external_marks: 56
  });
  const [assignForm, setAssignForm] = useState({
    subject_id: "",
    title: "",
    description: "",
    due_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 16),
    max_score: 20
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [stRes, suRes, asRes] = await Promise.all([
        api.get("/api/academics/students"),
        api.get("/api/academics/subjects"),
        api.get("/api/academics/assignments")
      ]);
      const studs = stRes.data.students || [];
      const subs = suRes.data.subjects || [];
      setStudents(studs);
      setSubjects(subs);
      setAssignments(asRes.data.assignments || []);
      if (studs.length && !marksForm.student_id) setMarksForm((f) => ({ ...f, student_id: String(studs[0].id) }));
      if (subs.length && !marksForm.subject_id) {
        setMarksForm((f) => ({ ...f, subject_id: String(subs[0].id), semester_number: subs[0].semester_number }));
        setAssignForm((f) => ({ ...f, subject_id: String(subs[0].id) }));
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load marks and assignments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveMarks = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/api/academics/marks", {
        student_id: Number(marksForm.student_id),
        subject_id: Number(marksForm.subject_id),
        semester_number: Number(marksForm.semester_number),
        internal_marks: Number(marksForm.internal_marks),
        external_marks: Number(marksForm.external_marks)
      });
      toast.success(`Marks saved (Grade ${data.grade}, Updated CGPA: ${data.cgpa}).`);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to save marks.");
    }
  };

  const createAssignment = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/academics/assignments", {
        ...assignForm,
        subject_id: Number(assignForm.subject_id),
        max_score: Number(assignForm.max_score),
        due_date: new Date(assignForm.due_date).toISOString()
      });
      toast.success("Assignment created.");
      setAssignForm((f) => ({ ...f, title: "", description: "" }));
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to create assignment.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Subject Marks &amp; Assignments" description="Update internal/external subject marks (auto-recalculates SGPA/CGPA) and manage assignments." />

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={saveMarks} className="ciq-card space-y-4 p-5 lg:col-span-6">
          <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
            <BookOpenCheck className="h-4 w-4 text-indigo-600" />
            Record / Update Subject Marks
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Student</label>
            <select value={marksForm.student_id} onChange={(e) => setMarksForm({ ...marksForm, student_id: e.target.value })} className="ciq-input">
              {students.map((s) => (
                <option key={s.id} value={s.id}>{s.full_name} ({s.enrollment_number})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Subject</label>
            <select
              value={marksForm.subject_id}
              onChange={(e) => {
                const sub = subjects.find((x) => String(x.id) === e.target.value);
                setMarksForm({ ...marksForm, subject_id: e.target.value, semester_number: sub?.semester_number || 5 });
              }}
              className="ciq-input"
            >
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>{s.code} — {s.name} (Sem {s.semester_number})</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold">Semester</label>
              <input type="number" min={1} max={8} value={marksForm.semester_number} onChange={(e) => setMarksForm({ ...marksForm, semester_number: e.target.value })} className="ciq-input" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Internal (/30)</label>
              <input type="number" min={0} max={30} step="0.5" value={marksForm.internal_marks} onChange={(e) => setMarksForm({ ...marksForm, internal_marks: e.target.value })} className="ciq-input" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">External (/70)</label>
              <input type="number" min={0} max={70} step="0.5" value={marksForm.external_marks} onChange={(e) => setMarksForm({ ...marksForm, external_marks: e.target.value })} className="ciq-input" />
            </div>
          </div>
          <button type="submit" className="ciq-btn-primary">Save Marks &amp; Recompute CGPA</button>
        </form>

        {isFaculty ? (
          <form onSubmit={createAssignment} className="ciq-card space-y-4 p-5 lg:col-span-6">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Create New Assignment</h2>
            <div>
              <label className="mb-1 block text-xs font-semibold">Subject</label>
              <select value={assignForm.subject_id} onChange={(e) => setAssignForm({ ...assignForm, subject_id: e.target.value })} className="ciq-input">
                {subjects.map((s) => (
                  <option key={s.id} value={s.id}>{s.code} — {s.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Title *</label>
              <input required value={assignForm.title} onChange={(e) => setAssignForm({ ...assignForm, title: e.target.value })} className="ciq-input" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold">Due Date *</label>
                <input type="datetime-local" required value={assignForm.due_date} onChange={(e) => setAssignForm({ ...assignForm, due_date: e.target.value })} className="ciq-input" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Max Score</label>
                <input type="number" min={5} max={100} value={assignForm.max_score} onChange={(e) => setAssignForm({ ...assignForm, max_score: e.target.value })} className="ciq-input" />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Instructions *</label>
              <textarea rows={2} required value={assignForm.description} onChange={(e) => setAssignForm({ ...assignForm, description: e.target.value })} className="ciq-input" />
            </div>
            <button type="submit" className="ciq-btn-primary"><Plus className="h-4 w-4" /> Publish Assignment</button>
          </form>
        ) : (
          <div className="ciq-card p-5 lg:col-span-6">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Active Assignments ({assignments.length})</h2>
            <div className="mt-3 space-y-2.5">
              {assignments.map((a) => (
                <div key={a.id} className="rounded-lg border border-slate-100 p-3 text-xs dark:border-slate-800">
                  <div className="font-semibold text-slate-900 dark:text-white">{a.title}</div>
                  <p className="mt-0.5 text-slate-500">{a.subject_code} • Submissions: {a.submissions_count}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {isFaculty && (
        <div className="ciq-card p-5">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Published Assignments &amp; Submissions</h2>
          <div className="mt-3 space-y-3">
            {assignments.map((a) => (
              <div key={a.id} className="rounded-lg border border-slate-100 p-4 dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900 dark:text-white">{a.title} ({a.subject_code})</span>
                  <span className="text-xs text-slate-500">{a.submissions_count} submission(s)</span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{a.description}</p>
                {a.submissions?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {a.submissions.map((s) => (
                      <span key={s.id} className="inline-flex items-center gap-1.5 rounded bg-slate-50 px-2.5 py-1 text-xs dark:bg-slate-900">
                        Student #{s.student_id}: <StatusBadge status={s.status} /> {s.score != null ? `(${s.score}/${a.max_score})` : ""}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
