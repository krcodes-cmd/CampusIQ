import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, BookOpenCheck, CalendarCheck, FileCheck2, GraduationCap, Megaphone } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { ErrorBanner, LoadingState, PageHeader, StatCard, StatusBadge } from "../../components/ui";

export function FacultyDashboard() {
  const { user } = useAuth();
  const [students, setStudents] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [admCounts, setAdmCounts] = useState({ assigned: 0 });
  const [announcements, setAnnouncements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get("/api/academics/students"),
      api.get("/api/academics/alerts"),
      api.get("/api/admissions/dashboard"),
      api.get("/api/announcements")
    ])
      .then(([stRes, alRes, adRes, anRes]) => {
        setStudents(stRes.data.students || []);
        setAlerts(alRes.data.alerts || []);
        setAdmCounts(adRes.data.counts || {});
        setAnnouncements(anRes.data.announcements || []);
      })
      .catch((err) => setError(err.response?.data?.detail || "Failed to load Faculty dashboard."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  const avgAtt = students.length ? (students.reduce((s, x) => s + x.attendance_percentage, 0) / students.length).toFixed(1) : "0";
  const avgCgpa = students.length ? (students.reduce((s, x) => s + x.cgpa, 0) / students.length).toFixed(2) : "0";

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${user?.full_name}`}
        description={`Department: ${user?.faculty_profile?.department_name || "Faculty"} • Employee ID: ${user?.faculty_profile?.employee_id || "—"}`}
        actions={
          <>
            <Link to="/attendance" className="ciq-btn-secondary">Mark Attendance</Link>
            <Link to="/academics/marks" className="ciq-btn-primary">Update Marks &amp; Assignments</Link>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Assigned Students" value={students.length} subtitle={`Avg CGPA ${avgCgpa}`} icon={GraduationCap} tone="indigo" />
        <StatCard title="Attendance Overview" value={`${avgAtt}%`} subtitle="Across assigned mentees" icon={CalendarCheck} tone="emerald" />
        <StatCard title="Pending Doc Verification" value={admCounts.assigned || 0} subtitle="Assigned admission files" icon={FileCheck2} tone="amber" />
        <StatCard title="Student Risk Alerts" value={alerts.length} subtitle="Low attendance or backlogs" icon={AlertTriangle} tone="rose" />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Assigned Students &amp; Risk Flags</h2>
            <Link to="/students" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">View Directory</Link>
          </div>
          <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
            {students.map((st) => (
              <div key={st.id} className="flex items-center justify-between py-3">
                <div>
                  <Link to={`/students/${st.id}`} className="text-sm font-semibold text-slate-900 hover:text-indigo-600 dark:text-white">
                    {st.full_name}
                  </Link>
                  <p className="text-xs text-slate-500">
                    {st.enrollment_number} • CGPA {st.cgpa} • Attendance {st.attendance_percentage}%
                  </p>
                </div>
                <StatusBadge status={st.is_academic_risk ? "high" : "low"} />
              </div>
            ))}
            {students.length === 0 && <p className="py-6 text-center text-sm text-slate-500">No students assigned yet.</p>}
          </div>
        </div>

        <div className="ciq-card p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Recent Announcements</h2>
            <Link to="/announcements" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
              Publish
            </Link>
          </div>
          <div className="mt-4 space-y-3">
            {announcements.slice(0, 5).map((a) => (
              <div key={a.id} className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                <div className="flex items-center gap-2 text-xs font-semibold text-slate-900 dark:text-white">
                  <Megaphone className="h-3.5 w-3.5 text-indigo-500" />
                  {a.title}
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{a.content}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
