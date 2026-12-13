import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import api from "../../api/client";
import { useToast } from "../../context/ToastContext";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function PlacementProfilesPage() {
  const toast = useToast();
  const [profiles, setProfiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/placement/profiles")
      .then((res) => setProfiles(res.data.profiles || []))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load placement profiles."))
      .finally(() => setLoading(false));
  }, []);

  const downloadResume = async (resumeId, name) => {
    try {
      const res = await api.get(`/api/resumes/${resumeId}/download`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${name}_Resume.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Failed to download student resume.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Placement-Ready Student Profiles"
        description="Review student CGPA, ATS resume scores, recommended career paths, and readiness status."
      />

      <DataTable
        searchPlaceholder="Search student, branch, or career role..."
        rows={profiles}
        columns={[
          { key: "enrollment_number", header: "Enrollment", render: (r) => <span className="font-mono text-xs">{r.enrollment_number}</span> },
          { key: "full_name", header: "Student", render: (r) => <div><div className="font-semibold">{r.full_name}</div><div className="text-xs text-slate-500">{r.department} • CGPA {r.cgpa}</div></div> },
          { key: "ats_score", header: "ATS Score", render: (r) => (r.ats_score != null ? <span className="font-semibold">{r.ats_score}/100</span> : "No Resume") },
          { key: "top_career_recommendation", header: "Top Career Fit", render: (r) => r.top_career_recommendation ? `${r.top_career_recommendation} (${r.career_match_score}%)` : "—" },
          { key: "readiness", header: "Readiness", render: (r) => <StatusBadge status={r.readiness === "Ready" ? "ready" : r.readiness === "Moderate" ? "moderate" : "high"} /> },
          { key: "placement_status", header: "Status", render: (r) => <StatusBadge status={r.placement_status} /> },
          {
            key: "resume",
            header: "Resume",
            render: (r) =>
              r.latest_resume_id ? (
                <button onClick={() => downloadResume(r.latest_resume_id, r.enrollment_number)} className="ciq-btn-secondary px-2.5 py-1 text-xs">
                  <Download className="h-3.5 w-3.5" /> Resume
                </button>
              ) : (
                <span className="text-xs text-slate-400">—</span>
              )
          }
        ]}
      />
    </div>
  );
}
