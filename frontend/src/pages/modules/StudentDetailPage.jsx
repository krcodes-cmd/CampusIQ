import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { ErrorBanner, LoadingState, PageHeader, ProgressRing, StatusBadge } from "../../components/ui";

export function StudentDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const targetId = id || user?.student_profile?.id;

  const [data, setData] = useState(null);
  const [assignments, setAssignments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!targetId) return;
    setLoading(true);
    Promise.all([api.get(`/api/academics/students/${targetId}`), api.get("/api/academics/assignments")])
      .then(([sRes, aRes]) => {
        setData(sRes.data);
        setAssignments(aRes.data.assignments || []);
      })
      .catch((err) => setError(err.response?.data?.detail || "Unable to load academic record."))
      .finally(() => setLoading(false));
  }, [targetId]);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  const st = data.student;

  return (
    <div className="space-y-6">
      <PageHeader
        title={st.full_name}
        description={`${st.enrollment_number} • ${st.department_name} • ${st.course_name} • Semester ${st.current_semester}`}
      />

      <div className="grid gap-4 md:grid-cols-4">
        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Cumulative CGPA</p>
            <p className="mt-1 font-display text-2xl font-bold">{st.cgpa} / 10</p>
          </div>
          <ProgressRing value={st.cgpa} max={10} size={70} label={String(st.cgpa)} />
        </div>
        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Attendance</p>
            <p className="mt-1 font-display text-2xl font-bold">{st.attendance_percentage}%</p>
          </div>
          <ProgressRing
            value={st.attendance_percentage}
            max={100}
            size={70}
            color={st.attendance_percentage < 75 ? "#E11D48" : "#10B981"}
          />
        </div>
        <div className="ciq-card p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Active Backlogs</p>
          <p className="mt-2 font-display text-2xl font-bold">{st.previous_backlogs}</p>
          <p className="mt-1 text-xs text-slate-500">Study load: {st.study_hours_per_week} hrs/wk</p>
        </div>
        <div className="ciq-card p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Placement Status</p>
          <div className="mt-2"><StatusBadge status={st.placement_status} /></div>
          <p className="mt-2 truncate text-xs text-slate-500">{st.email}</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Subject-Wise Marks Breakdown</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.academic_records}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="subject_code" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="internal_marks" stackId="a" name="Internal" fill="#6366F1" />
                <Bar dataKey="external_marks" stackId="a" name="External" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ciq-card p-5 lg:col-span-5">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Semester SGPA Trend</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.semester_results}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="semester_number" tickFormatter={(v) => `Sem ${v}`} />
                <YAxis domain={[0, 10]} />
                <Tooltip />
                <Line type="monotone" dataKey="sgpa" name="SGPA" stroke="#4F46E5" strokeWidth={2.5} />
                <Line type="monotone" dataKey="cgpa" name="CGPA" stroke="#10B981" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Subject Marks Table */}
      <div className="ciq-card overflow-hidden">
        <div className="border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Subject Academic Records</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-900">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Sem</th>
                <th className="px-4 py-3">Internal</th>
                <th className="px-4 py-3">External</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Grade</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.academic_records.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-mono text-xs font-semibold">{r.subject_code}</td>
                  <td className="px-4 py-3">{r.subject_name}</td>
                  <td className="px-4 py-3">{r.semester_number}</td>
                  <td className="px-4 py-3">{r.internal_marks}</td>
                  <td className="px-4 py-3">{r.external_marks}</td>
                  <td className="px-4 py-3 font-semibold">{r.total_marks}/{r.max_marks}</td>
                  <td className="px-4 py-3"><StatusBadge status={r.is_backlog ? "high" : "approved"} /> <span className="ml-1 font-mono text-xs">{r.grade}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Attendance + Assignments */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="ciq-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Recent Attendance Logs</h3>
          <div className="mt-3 max-h-64 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
            {data.attendance_history.map((a) => (
              <div key={a.id} className="flex items-center justify-between py-2 text-xs">
                <div>
                  <span className="font-medium">{a.subject_name}</span>
                  <span className="ml-2 text-slate-400">{a.date}</span>
                </div>
                <StatusBadge status={a.status} />
              </div>
            ))}
          </div>
        </div>

        <div className="ciq-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">Course Assignments</h3>
          <div className="mt-3 space-y-2.5">
            {assignments.map((a) => (
              <div key={a.id} className="rounded-lg border border-slate-100 p-3 text-xs dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900 dark:text-white">{a.title}</span>
                  {a.my_submission && <StatusBadge status={a.my_submission.status} />}
                </div>
                <p className="mt-1 text-slate-500">{a.subject_name} • Max Score {a.max_score}</p>
                {a.my_submission?.score != null && (
                  <p className="mt-1 font-semibold text-indigo-600 dark:text-indigo-400">
                    Score: {a.my_submission.score}/{a.max_score} — {a.my_submission.feedback}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
