import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatCard } from "../../components/ui";

export function AcademicReportsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/academics/reports")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load academic reports."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Academic Performance Reports" description="Cohort CGPA distribution, attendance averages, and backlog tracking." />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Students Evaluated" value={data.total_students} />
        <StatCard title="Mean CGPA" value={`${data.avg_cgpa} / 10`} tone="indigo" />
        <StatCard title="Mean Attendance" value={`${data.avg_attendance}%`} tone="emerald" />
      </div>

      <div className="ciq-card p-5">
        <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">CGPA Band Distribution</h2>
        <div className="mt-4 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.cgpa_distribution}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="band" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" name="Students" fill="#4F46E5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <DataTable
        searchPlaceholder="Search student performance rows..."
        rows={data.student_rows}
        columns={[
          { key: "enrollment_number", header: "Enrollment", render: (r) => <span className="font-mono text-xs">{r.enrollment_number}</span> },
          { key: "name", header: "Student" },
          { key: "department", header: "Dept" },
          { key: "semester", header: "Sem" },
          { key: "cgpa", header: "CGPA" },
          { key: "attendance", header: "Attendance", render: (r) => `${r.attendance}%` },
          { key: "backlogs", header: "Backlogs" }
        ]}
      />
    </div>
  );
}
