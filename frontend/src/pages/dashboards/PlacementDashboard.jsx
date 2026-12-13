import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Award, Briefcase, FileText, TrendingUp, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { ErrorBanner, LoadingState, PageHeader, StatCard, StatusBadge } from "../../components/ui";

export function PlacementDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/placement/dashboard")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load Placement dashboard."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  const s = data.stats;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Placement & Career Readiness Hub"
        description="Monitor student resumes, ATS scores, skill trends, and active recruitment drives."
        actions={
          <>
            <Link to="/placement/profiles" className="ciq-btn-secondary">Student Profiles</Link>
            <Link to="/placement/drives" className="ciq-btn-primary">Manage Placement Drives</Link>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Placement Ready" value={s.placement_ready_students} subtitle={`Out of ${s.total_students} students`} icon={Users} tone="indigo" />
        <StatCard title="Resumes Analyzed" value={s.resumes_analyzed} subtitle={`Mean ATS Score: ${s.average_ats_score}/100`} icon={FileText} tone="blue" />
        <StatCard title="Placed Students" value={s.placed_students} subtitle="Confirmed offers" icon={Award} tone="emerald" />
        <StatCard title="Active Drives" value={s.active_drives} subtitle="Upcoming & ongoing" icon={Briefcase} tone="amber" />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Top Technical Skills Across Cohort</h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.top_student_skills} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="skill" width={100} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Students" fill="#4F46E5" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ciq-card p-5 lg:col-span-5">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Upcoming Recruitment Drives</h2>
          <div className="mt-4 space-y-3">
            {data.drives.map((d) => (
              <div key={d.id} className="rounded-lg border border-slate-100 p-3.5 dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900 dark:text-white">{d.company_name}</span>
                  <StatusBadge status={d.status} />
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                  {d.job_role_title} • <strong>{d.package_lpa} LPA</strong> • Min CGPA {d.min_cgpa}
                </p>
                <p className="mt-1 text-[11px] text-slate-400">Drive Date: {d.drive_date}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
