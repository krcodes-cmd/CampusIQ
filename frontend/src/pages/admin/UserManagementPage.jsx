import React, { useEffect, useState } from "react";
import { KeyRound, Plus, Power, UserPlus } from "lucide-react";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, Modal, PageHeader, StatusBadge } from "../../components/ui";
import { useToast } from "../../context/ToastContext";

export function UserManagementPage() {
  const toast = useToast();
  const [users, setUsers] = useState([]);
  const [colleges, setColleges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [resetTarget, setResetTarget] = useState(null);
  const [newPwd, setNewPwd] = useState("");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    phone: "",
    role: "student",
    college_id: "",
    department_id: "",
    course_id: "",
    enrollment_number: "",
    employee_id: "",
    current_semester: 1
  });

  const load = async () => {
    setLoading(true);
    try {
      const [uRes, cRes] = await Promise.all([api.get("/api/super-admin/users"), api.get("/api/super-admin/colleges")]);
      setUsers(uRes.data.users || []);
      const cols = (cRes.data.colleges || []).filter((c) => c.is_active);
      setColleges(cols);
      if (cols.length && !form.college_id) {
        setForm((f) => ({ ...f, college_id: String(cols[0].id) }));
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load user accounts.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const selectedCollege = colleges.find((c) => String(c.id) === String(form.college_id));

  const createAccount = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/super-admin/users", {
        ...form,
        college_id: Number(form.college_id),
        department_id: form.department_id ? Number(form.department_id) : null,
        course_id: form.course_id ? Number(form.course_id) : null,
        current_semester: Number(form.current_semester || 1)
      });
      toast.success("Account provisioned successfully.");
      setCreateOpen(false);
      setForm((f) => ({ ...f, full_name: "", email: "", password: "", enrollment_number: "", employee_id: "" }));
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Could not create user.");
    }
  };

  const toggleUser = async (u) => {
    try {
      await api.patch(`/api/super-admin/users/${u.id}`, { is_active: !u.is_active });
      toast.success(`User ${u.email} ${!u.is_active ? "activated" : "deactivated"}.`);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to update user.");
    }
  };

  const resetPassword = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/super-admin/users/${resetTarget.id}/reset-password`, { new_password: newPwd });
      toast.success(`Password updated for ${resetTarget.email}.`);
      setResetTarget(null);
      setNewPwd("");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to reset password.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform User Management"
        description="Only Super Admin provisions College Admin, Faculty, Placement Officer, and Student accounts."
        actions={
          <button onClick={() => setCreateOpen(true)} className="ciq-btn-primary">
            <UserPlus className="h-4 w-4" /> Create Account
          </button>
        }
      />

      <DataTable
        searchPlaceholder="Search by name or email..."
        rows={users}
        columns={[
          { key: "full_name", header: "User", render: (r) => <div><div className="font-semibold">{r.full_name}</div><div className="text-xs text-slate-500">{r.email}</div></div> },
          { key: "role", header: "Role", render: (r) => <span className="capitalize font-medium">{r.role.replace(/_/g, " ")}</span> },
          { key: "college_name", header: "Tenant College" },
          { key: "is_active", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "active" : "inactive"} /> },
          {
            key: "actions",
            header: "Actions",
            render: (r) =>
              r.role !== "super_admin" ? (
                <div className="flex gap-2">
                  <button onClick={() => toggleUser(r)} className="ciq-btn-secondary px-2.5 py-1 text-xs">
                    <Power className="h-3.5 w-3.5" /> {r.is_active ? "Deactivate" : "Activate"}
                  </button>
                  <button onClick={() => setResetTarget(r)} className="ciq-btn-secondary px-2.5 py-1 text-xs">
                    <KeyRound className="h-3.5 w-3.5" /> Reset Pwd
                  </button>
                </div>
              ) : (
                <span className="text-xs text-slate-400">Protected</span>
              )
          }
        ]}
      />

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create New User Account" maxWidth="max-w-xl">
        <form onSubmit={createAccount} className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold">Full Name *</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Email *</label>
            <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Initial Password *</label>
            <input type="password" minLength={8} required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Role *</label>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="ciq-input">
              <option value="college_admin">College Admin</option>
              <option value="faculty">Faculty</option>
              <option value="placement_officer">Placement Officer</option>
              <option value="student">Student</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">College Tenant *</label>
            <select required value={form.college_id} onChange={(e) => setForm({ ...form, college_id: e.target.value, department_id: "", course_id: "" })} className="ciq-input">
              {colleges.map((c) => (
                <option key={c.id} value={c.id}>{c.name} ({c.code})</option>
              ))}
            </select>
          </div>

          {(form.role === "student" || form.role === "faculty") && selectedCollege?.departments?.length > 0 && (
            <div>
              <label className="mb-1 block text-xs font-semibold">Department</label>
              <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="ciq-input">
                <option value="">Default Department</option>
                {selectedCollege.departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
            </div>
          )}

          {form.role === "student" && (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold">Enrollment Number</label>
                <input value={form.enrollment_number} onChange={(e) => setForm({ ...form, enrollment_number: e.target.value })} placeholder="Auto-generated if blank" className="ciq-input" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Current Semester</label>
                <input type="number" min={1} max={8} value={form.current_semester} onChange={(e) => setForm({ ...form, current_semester: e.target.value })} className="ciq-input" />
              </div>
            </>
          )}

          {(form.role === "faculty" || form.role === "placement_officer") && (
            <div>
              <label className="mb-1 block text-xs font-semibold">Employee ID</label>
              <input value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })} placeholder="Auto-generated if blank" className="ciq-input" />
            </div>
          )}

          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary"><Plus className="h-4 w-4" /> Provision Account</button>
          </div>
        </form>
      </Modal>

      <Modal open={!!resetTarget} onClose={() => setResetTarget(null)} title={`Reset Password: ${resetTarget?.email}`} maxWidth="max-w-md">
        <form onSubmit={resetPassword} className="space-y-4">
          <input type="password" minLength={8} required value={newPwd} onChange={(e) => setNewPwd(e.target.value)} placeholder="New password (min 8 chars)" className="ciq-input" />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setResetTarget(null)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Update Password</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
