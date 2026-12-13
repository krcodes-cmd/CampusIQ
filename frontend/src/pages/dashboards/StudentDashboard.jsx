import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Bot,
  Compass,
  FileText,
  GraduationCap,
  MessageSquareCode,
  TrendingUp
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { ErrorBanner, LoadingState, PageHeader, ProgressRing, StatusBadge } from "../../components/ui";

export function StudentDashboard() {
  const { user } = useAuth();
  const [detail, setDetail] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [careers, setCareers] = useState([]);
  const [interviewProg, setInterviewProg] = useState({ practiced: 0, total_questions: 0, completion_pct: 0 });
  const [admissions, setAdmissions] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const sid = user?.student_profile?.id;
    if (!sid) {
      setLoading(false);
      return;
    }
    Promise.all([
      api.get(`/api/academics/students/${sid}`),
      api.get(`/api/predictions/student/${sid}`),
      api.get("/api/resumes"),
      api.get("/api/career/recommendations"),
      api.get("/api/interview/progress"),
      api.get("/api/admissions/applications"),
      api.get("/api/notifications")
    ])
      .then(([dRes, pRes, rRes, cRes, iRes, aRes, nRes]) => {
        setDetail(dRes.data);
        setPrediction((pRes.data.predictions || [])[0] || null);
        setResumes(rRes.data.resumes || []);
        setCareers(cRes.data.recommendations || []);
        setInterviewProg(iRes.data);
        setAdmissions(aRes.data.applications || []);
        setNotifications(nRes.data.notifications || []);
      })
      .catch((err) => setError(err.response?.data?.detail || "Failed to load student dashboard."))
      .finally(() => setLoading(false));
  }, [user]);

  if (loading) return <LoadingState message="Loading your CampusIQ intelligence hub..." />;
  if (error) return <ErrorBanner message={error} />;

  const st = detail?.student || user?.student_profile;
  const latestAnalysis = resumes[0]?.latest_analysis;
  const topCareer = careers[0];
  const subjChartData = (detail?.academic_records || []).map((r) => ({
    subject: r.subject_code,
    score: r.total_marks
  }));

  const quickModules = [
    { to: "/admissions/assistant", label: "AI Admission Assistant", icon: Bot, desc: "Ask college-verified rules or track applications" },
    { to: "/academics/my-record", label: "Smart Academics", icon: GraduationCap, desc: "Attendance, marks, assignments & SGPA" },
    { to: "/performance-prediction", label: "ML Performance Predictor", icon: TrendingUp, desc: "Next-sem score & academic risk forecast" },
    { to: "/resume-analyzer", label: "AI Resume Analyzer", icon: FileText, desc: "ATS score & predefined role skill match" },
    { to: "/career-recommendations", label: "Career Engine", icon: Compass, desc: "Explainable role fit & skill gap roadmap" },
    { to: "/interview-prep", label: "Interview Assistant", icon: MessageSquareCode, desc: "Branch-wise technical & HR practice" }
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Hello, ${user?.full_name}`}
        description={`${st?.enrollment_number} • ${st?.course_name || "Engineering"} • Semester ${st?.current_semester}`}
      />

      {/* Top Summary Strip with Radial Gauges */}
      <div className="grid gap-4 md:grid-cols-4">
        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current CGPA</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 dark:text-white">{st?.cgpa} / 10</p>
            <p className="mt-1 text-xs text-slate-500">Backlogs: {st?.previous_backlogs ?? 0}</p>
          </div>
          <ProgressRing value={st?.cgpa || 0} max={10} size={74} label={`${st?.cgpa}`} color="#4F46E5" />
        </div>

        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Attendance</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 dark:text-white">{st?.attendance_percentage}%</p>
            <p className="mt-1 text-xs text-slate-500">{st?.attendance_percentage < 75 ? "Below 75% threshold" : "Good standing"}</p>
          </div>
          <ProgressRing
            value={st?.attendance_percentage || 0}
            max={100}
            size={74}
            color={st?.attendance_percentage < 75 ? "#E11D48" : "#10B981"}
          />
        </div>

        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">ML Risk Forecast</p>
            <div className="mt-1.5 flex items-center gap-2">
              <span className="font-display text-xl font-bold text-slate-900 dark:text-white">
                {prediction ? `${prediction.predicted_next_score} SGPA` : "—"}
              </span>
              {prediction && <StatusBadge status={prediction.overall_risk_level} />}
            </div>
            <Link to="/performance-prediction" className="mt-1.5 inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
              Inspect ML drivers <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>

        <div className="ciq-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Resume ATS &amp; Career</p>
            <p className="mt-1 font-display text-xl font-bold text-slate-900 dark:text-white">
              {latestAnalysis ? `${latestAnalysis.ats_score}/100` : "No Resume"}
            </p>
            <p className="mt-1 truncate text-xs text-slate-500">
              {topCareer ? `Top Fit: ${topCareer.job_role_title} (${topCareer.match_score}%)` : "Run career engine"}
            </p>
          </div>
        </div>
      </div>

      {/* Quick Access to 6 Core Modules */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {quickModules.map((m) => {
          const Icon = m.icon;
          return (
            <Link
              key={m.to}
              to={m.to}
              className="ciq-card group flex items-start gap-3.5 p-4 transition-all hover:border-indigo-300 hover:shadow-md dark:hover:border-indigo-700"
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 group-hover:bg-indigo-600 group-hover:text-white dark:bg-indigo-950/60 dark:text-indigo-400">
                <Icon className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">{m.label}</h3>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{m.desc}</p>
              </div>
            </Link>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Subject-Wise Academic Performance</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={subjChartData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="subject" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="score" name="Total Marks /100" fill="#4F46E5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="space-y-4 lg:col-span-5">
          <div className="ciq-card p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Recent Alerts &amp; Notifications</h2>
              <Link to="/notifications" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
                All ({notifications.length})
              </Link>
            </div>
            <div className="mt-3 space-y-2.5">
              {notifications.slice(0, 4).map((n) => (
                <div key={n.id} className="flex items-start gap-2.5 rounded-lg border border-slate-100 p-2.5 text-xs dark:border-slate-800">
                  {n.category === "academic_alert" ? (
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                  ) : (
                    <Bell className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
                  )}
                  <div>
                    <div className="font-semibold text-slate-900 dark:text-white">{n.title}</div>
                    <p className="mt-0.5 text-slate-600 dark:text-slate-300">{n.message}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="ciq-card p-5">
            <div className="flex items-center justify-between text-sm">
              <span className="font-display font-bold text-slate-900 dark:text-white">Interview Prep &amp; Admissions</span>
              <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">
                {interviewProg.practiced}/{interviewProg.total_questions} practiced
              </span>
            </div>
            <div className="mt-3 text-xs text-slate-600 dark:text-slate-300">
              {admissions.length > 0 ? (
                <div className="flex items-center justify-between rounded-lg bg-slate-50 p-2.5 dark:bg-slate-900">
                  <span>Latest Application: <strong>{admissions[0].course_name}</strong></span>
                  <StatusBadge status={admissions[0].status} />
                </div>
              ) : (
                <p>No active admission applications.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
