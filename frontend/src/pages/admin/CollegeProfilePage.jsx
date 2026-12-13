import React, { useEffect, useState } from "react";
import { BookOpen, Plus, Trash2, Users } from "lucide-react";
import api from "../../api/client";
import { ErrorBanner, LoadingState, PageHeader } from "../../components/ui";
import { useToast } from "../../context/ToastContext";

export function CollegeProfilePage() {
  const toast = useToast();
  const [overview, setOverview] = useState(null);
  const [kb, setKb] = useState([]);
  const [students, setStudents] = useState([]);
  const [assignForm, setAssignForm] = useState({ faculty_id: "", student_id: "" });
  const [kbForm, setKbForm] = useState({ category: "fees", title: "", content: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [ovRes, kbRes, stRes] = await Promise.all([
        api.get("/api/college-admin/overview"),
        api.get("/api/college-admin/admission-info"),
        api.get("/api/academics/students")
      ]);
      setOverview(ovRes.data);
      setKb(kbRes.data.items || []);
      setStudents(stRes.data.students || []);
      if (ovRes.data.faculty?.length && !assignForm.faculty_id) {
        setAssignForm((f) => ({ ...f, faculty_id: String(ovRes.data.faculty[0].id) }));
      }
      if (stRes.data.students?.length && !assignForm.student_id) {
        setAssignForm((f) => ({ ...f, student_id: String(stRes.data.students[0].id) }));
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load college details.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const addKb = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/college-admin/admission-info", kbForm);
      toast.success("Verified admission knowledge entry added.");
      setKbForm({ category: "fees", title: "", content: "" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to add knowledge base entry.");
    }
  };

  const deleteKb = async (id) => {
    try {
      await api.delete(`/api/college-admin/admission-info/${id}`);
      toast.info("Entry removed.");
      load();
    } catch {
      toast.error("Failed to remove entry.");
    }
  };

  const assignMentor = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/api/college-admin/assign-faculty-student", {
        faculty_id: Number(assignForm.faculty_id),
        student_id: Number(assignForm.student_id)
      });
      toast.success(data.message);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to assign student.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const col = overview.college;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${col.name} — Institutional Profile`}
        description="Verified college profile, faculty-student assignments, and AI Admission Assistant knowledge source."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-6">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Institution Details</h2>
          <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
            <div><dt className="text-slate-500">Code</dt><dd className="font-mono font-semibold">{col.code}</dd></div>
            <div><dt className="text-slate-500">Type</dt><dd className="font-semibold">{col.college_type}</dd></div>
            <div><dt className="text-slate-500">Affiliation</dt><dd>{col.university_affiliation}</dd></div>
            <div><dt className="text-slate-500">Registration</dt><dd className="font-mono">{col.registration_number}</dd></div>
            <div><dt className="text-slate-500">Principal</dt><dd>{col.principal_name}</dd></div>
            <div><dt className="text-slate-500">Official Email</dt><dd>{col.official_email}</dd></div>
            <div className="col-span-2"><dt className="text-slate-500">Address</dt><dd>{col.address}</dd></div>
          </dl>
        </div>

        <form onSubmit={assignMentor} className="ciq-card space-y-4 p-5 lg:col-span-6">
          <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
            <Users className="h-4 w-4 text-indigo-600" />
            Assign Faculty Advisor to Student
          </div>
          <p className="text-xs text-slate-500">
            Faculty can view and update academic records only for students explicitly assigned to them.
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Faculty Member</label>
              <select value={assignForm.faculty_id} onChange={(e) => setAssignForm({ ...assignForm, faculty_id: e.target.value })} className="ciq-input">
                {overview.faculty.map((f) => (
                  <option key={f.id} value={f.id}>{f.full_name} ({f.department_name})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Student</label>
              <select value={assignForm.student_id} onChange={(e) => setAssignForm({ ...assignForm, student_id: e.target.value })} className="ciq-input">
                {students.map((s) => (
                  <option key={s.id} value={s.id}>{s.full_name} ({s.enrollment_number})</option>
                ))}
              </select>
            </div>
          </div>
          <button type="submit" className="ciq-btn-primary">Assign Mentorship</button>
        </form>
      </div>

      {/* Verified Admission Knowledge Base */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
            <BookOpen className="h-4 w-4 text-indigo-600" />
            Verified Admission Chatbot Knowledge Base ({kb.length})
          </div>
          <div className="mt-4 space-y-3">
            {kb.map((item) => (
              <div key={item.id} className="rounded-lg border border-slate-100 p-3.5 dark:border-slate-800">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold uppercase text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                    {item.category}
                  </span>
                  <button onClick={() => deleteKb(item.id)} className="text-slate-400 hover:text-rose-500">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <h4 className="mt-1.5 text-sm font-semibold text-slate-900 dark:text-white">{item.title}</h4>
                <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">{item.content}</p>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={addKb} className="ciq-card space-y-4 p-5 lg:col-span-5">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Add Verified Admission Entry</h3>
          <div>
            <label className="mb-1 block text-xs font-semibold">Category</label>
            <select value={kbForm.category} onChange={(e) => setKbForm({ ...kbForm, category: e.target.value })} className="ciq-input">
              {["courses", "eligibility", "procedures", "fees", "documents", "deadlines", "scholarships", "faq", "contact"].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Title *</label>
            <input required value={kbForm.title} onChange={(e) => setKbForm({ ...kbForm, title: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Verified Official Content *</label>
            <textarea required rows={4} value={kbForm.content} onChange={(e) => setKbForm({ ...kbForm, content: e.target.value })} className="ciq-input" />
          </div>
          <button type="submit" className="ciq-btn-primary w-full">
            <Plus className="h-4 w-4" /> Publish to Chatbot KB
          </button>
        </form>
      </div>
    </div>
  );
}
