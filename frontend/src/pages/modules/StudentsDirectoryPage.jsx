import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function StudentsDirectoryPage() {
  const [students, setStudents] = useState([]);
  const [riskOnly, setRiskOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get(`/api/academics/students?risk_only=${riskOnly}`);
      setStudents(data.students || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load students.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [riskOnly]);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Smart Student Directory"
        description="Tenant-isolated academic profiles, attendance metrics, backlogs, and early risk flags."
        actions={
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold dark:border-slate-700 dark:bg-slate-900">
            <input type="checkbox" checked={riskOnly} onChange={(e) => setRiskOnly(e.target.checked)} className="rounded text-indigo-600" />
            At-Risk Students Only
          </label>
        }
      />

      <DataTable
        searchPlaceholder="Search by student name or enrollment no..."
        rows={students}
        columns={[
          { key: "enrollment_number", header: "Enrollment", render: (r) => <span className="font-mono text-xs font-semibold">{r.enrollment_number}</span> },
          { key: "full_name", header: "Student", render: (r) => <div><div className="font-semibold">{r.full_name}</div><div className="text-xs text-slate-500">{r.email}</div></div> },
          { key: "department_code", header: "Dept / Sem", render: (r) => `${r.department_code} • Sem ${r.current_semester}` },
          { key: "cgpa", header: "CGPA", render: (r) => <span className="font-semibold">{r.cgpa}</span> },
          { key: "attendance_percentage", header: "Attendance", render: (r) => <span className={r.is_low_attendance ? "font-semibold text-rose-600" : ""}>{r.attendance_percentage}%</span> },
          { key: "previous_backlogs", header: "Backlogs" },
          { key: "is_academic_risk", header: "Standing", render: (r) => <StatusBadge status={r.is_academic_risk ? "high" : "low"} /> },
          {
            key: "actions",
            header: "Profile",
            render: (r) => (
              <Link to={`/students/${r.id}`} className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
                Open Record <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )
          }
        ]}
      />
    </div>
  );
}
