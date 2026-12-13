import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Briefcase, CalendarCheck, FileCheck2, GraduationCap, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { ErrorBanner, LoadingState, PageHeader, StatCard } from "../../components/ui";

export function CollegeAdminDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get("/api/college-admin/dashboard");
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load College Admin dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const s = data.stats;
  const admissionChart = [
    { stage: "Total", count: s.admission_applications },
    { stage: "Pending Verif", count: s.pending_document_verification },
    { stage: "Approved", count: s.approved_admissions },
    { stage: "Rejected", count: s.rejected_admissions }
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${data.college.name} (${data.college.code})`}
        description={`${data.college.college_type} Institution • ${data.college.university_affiliation}`}
        actions={
          <>
            <Link to="/admissions/manage" className="ciq-btn-secondary">Manage Admissions</Link>
            <Link to="/college-admin/profile" className="ciq-btn-primary">Admission Knowledge Base</Link>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Students" value={s.total_students} subtitle={`${s.total_faculty} faculty • ${s.total_placement_officers} TPO`} icon={GraduationCap} tone="indigo" />
        <StatCard title="Admission Pipeline" value={s.admission_applications} subtitle={`${s.pending_document_verification} pending • ${s.approved_admissions} approved • ${s.rejected_admissions} rejected`} icon={FileCheck2} tone="blue" />
        <StatCard title="Attendance & CGPA" value={`${s.average_attendance}%`} subtitle={`College Mean CGPA: ${s.average_cgpa}`} icon={CalendarCheck} tone="emerald" />
        <StatCard title="Student Risk Alerts" value={s.high_risk_alerts} subtitle={`${s.low_attendance_alerts} below 75% attendance`} icon={AlertTriangle} tone="rose" />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-6">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Department Academic Overview</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.department_overview}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="department" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avg_attendance" name="Avg Attendance %" fill="#4F46E5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ciq-card p-5 lg:col-span-6">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Admission Funnel &amp; Placement Snapshot</h2>
          <div className="mt-4 h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={admissionChart}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="stage" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" name="Applications" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-4 grid grid-cols-3 gap-3 border-t border-slate-100 pt-3 text-center dark:border-slate-800">
            <div>
              <div className="font-display text-lg font-bold text-slate-900 dark:text-white">{s.placement_drives}</div>
              <div className="text-xs text-slate-500">Active Drives</div>
            </div>
            <div>
              <div className="font-display text-lg font-bold text-emerald-600">{s.placed_students}</div>
              <div className="text-xs text-slate-500">Placed Students</div>
            </div>
            <div>
              <div className="font-display text-lg font-bold text-indigo-600">{s.avg_resume_ats}</div>
              <div className="text-xs text-slate-500">Avg Resume ATS</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
