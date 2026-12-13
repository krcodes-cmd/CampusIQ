import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  GraduationCap,
  ShieldAlert,
  UserCheck,
  Users
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatCard, StatusBadge } from "../../components/ui";

export function SuperAdminDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/api/super-admin/dashboard");
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load Super Admin dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingState message="Loading platform intelligence..." />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const s = data.stats;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Governance Overview"
        description="Central multi-college analytics, institutional approvals, and user provisioning."
        actions={
          <>
            <Link to="/super-admin/college-requests" className="ciq-btn-secondary">
              Review Pending ({s.pending_college_requests})
            </Link>
            <Link to="/super-admin/users" className="ciq-btn-primary">
              Create User Account <ArrowRight className="h-4 w-4" />
            </Link>
          </>
        }
      />

      {/* Primary KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Colleges" value={s.total_colleges} subtitle={`${s.active_colleges} active institutions`} icon={Building2} tone="indigo" />
        <StatCard title="Pending Requests" value={s.pending_college_requests} subtitle={`${s.approved_colleges} approved overall`} icon={Clock} tone="amber" />
        <StatCard title="Total Students" value={s.total_students} subtitle={`${s.total_faculty} faculty members`} icon={GraduationCap} tone="blue" />
        <StatCard title="College Admins & TPOs" value={s.total_college_admins + s.total_placement_officers} subtitle={`${s.total_college_admins} admins • ${s.total_placement_officers} TPOs`} icon={UserCheck} tone="emerald" />
      </div>

      {/* Charts + Recent Audits */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">
            College-Wise Performance &amp; Enrollment Comparison
          </h2>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Average attendance (%), student count, and admission volume across approved tenants.
          </p>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.college_comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="avg_attendance" name="Avg Attendance %" fill="#4F46E5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="students" name="Students" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
                <Bar dataKey="applications" name="Admissions" fill="#10B981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ciq-card p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Recent Audit Trail</h2>
            <Link to="/super-admin/logs" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
              View All
            </Link>
          </div>
          <div className="mt-4 space-y-3">
            {data.recent_audit_logs.map((log) => (
              <div key={log.id} className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-100">
                    {log.severity === "warning" ? (
                      <ShieldAlert className="h-3.5 w-3.5 text-amber-500" />
                    ) : (
                      <Activity className="h-3.5 w-3.5 text-indigo-500" />
                    )}
                    {log.event_type.replace(/_/g, " ")}
                  </span>
                  <span className="text-[11px] text-slate-400">{new Date(log.created_at).toLocaleDateString()}</span>
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{log.description}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* College Comparison Table */}
      <DataTable
        searchPlaceholder="Filter colleges..."
        rows={data.college_comparison}
        columns={[
          { key: "code", header: "Code", render: (r) => <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">{r.code}</span> },
          { key: "name", header: "Institution" },
          { key: "college_type", header: "Type" },
          { key: "students", header: "Students" },
          { key: "faculty", header: "Faculty" },
          { key: "avg_cgpa", header: "Avg CGPA" },
          { key: "avg_attendance", header: "Attendance", render: (r) => `${r.avg_attendance}%` },
          { key: "high_risk_predictions", header: "High Risk Alerts" },
          { key: "is_active", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "active" : "inactive"} /> }
        ]}
      />
    </div>
  );
}
