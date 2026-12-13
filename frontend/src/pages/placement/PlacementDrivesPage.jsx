import React, { useEffect, useState } from "react";
import { Briefcase, Plus } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, Modal, PageHeader, StatusBadge } from "../../components/ui";

export function PlacementDrivesPage() {
  const { user } = useAuth();
  const toast = useToast();
  const canCreate = ["placement_officer", "college_admin"].includes(user?.role);

  const [drives, setDrives] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    company_name: "",
    job_role_title: "Software Engineer",
    package_lpa: 10.0,
    min_cgpa: 7.0,
    eligible_branches: "CSE, ECE",
    drive_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
    application_deadline: new Date(Date.now() + 10 * 86400000).toISOString().slice(0, 10),
    description: "",
    status: "upcoming"
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/placement/drives");
      setDrives(data.drives || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load placement drives.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createDrive = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/placement/drives", {
        ...form,
        package_lpa: Number(form.package_lpa),
        min_cgpa: Number(form.min_cgpa),
        eligible_branches: form.eligible_branches.split(",").map((b) => b.trim()).filter(Boolean)
      });
      toast.success("Placement drive published and eligible students notified.");
      setOpen(false);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to publish drive.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Campus Placement Drives"
        description="Tenant-scoped recruitment opportunities and eligibility criteria."
        actions={
          canCreate && (
            <button onClick={() => setOpen(true)} className="ciq-btn-primary">
              <Plus className="h-4 w-4" /> Create Drive
            </button>
          )
        }
      />

      <div className="grid gap-4 md:grid-cols-2">
        {drives.map((d) => (
          <div key={d.id} className="ciq-card p-5">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                  <Briefcase className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">{d.company_name}</h3>
                  <p className="text-xs font-medium text-indigo-600 dark:text-indigo-400">{d.job_role_title} • {d.package_lpa} LPA</p>
                </div>
              </div>
              <StatusBadge status={d.status} />
            </div>
            <p className="mt-3 text-xs leading-relaxed text-slate-600 dark:text-slate-300">{d.description}</p>
            <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-slate-800">
              <span>Min CGPA: <strong>{d.min_cgpa}</strong></span>
              <span>Branches: <strong>{(d.eligible_branches || []).join(", ")}</strong></span>
              <span>Deadline: <strong>{d.application_deadline}</strong></span>
            </div>
          </div>
        ))}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Publish New Placement Drive">
        <form onSubmit={createDrive} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold">Company Name *</label>
            <input required value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Role Title *</label>
            <input required value={form.job_role_title} onChange={(e) => setForm({ ...form, job_role_title: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Package (LPA) *</label>
            <input type="number" step="0.5" min={1} required value={form.package_lpa} onChange={(e) => setForm({ ...form, package_lpa: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Minimum CGPA *</label>
            <input type="number" step="0.1" min={0} max={10} required value={form.min_cgpa} onChange={(e) => setForm({ ...form, min_cgpa: e.target.value })} className="ciq-input" />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold">Eligible Branches (comma-separated)</label>
            <input value={form.eligible_branches} onChange={(e) => setForm({ ...form, eligible_branches: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Drive Date *</label>
            <input type="date" required value={form.drive_date} onChange={(e) => setForm({ ...form, drive_date: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Application Deadline *</label>
            <input type="date" required value={form.application_deadline} onChange={(e) => setForm({ ...form, application_deadline: e.target.value })} className="ciq-input" />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold">Description *</label>
            <textarea required rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="ciq-input" />
          </div>
          <div className="sm:col-span-2 flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Publish Drive</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
