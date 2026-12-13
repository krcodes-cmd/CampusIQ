import React, { useEffect, useState } from "react";
import { CheckCircle2, Download, FileCheck2, UserCheck, XCircle } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { DataTable, ErrorBanner, LoadingState, Modal, PageHeader, StatCard, StatusBadge } from "../../components/ui";

export function AdmissionManagementPage() {
  const { user } = useAuth();
  const toast = useToast();
  const isAdmin = user?.role === "college_admin";
  const isFaculty = user?.role === "faculty";

  const [counts, setCounts] = useState({});
  const [apps, setApps] = useState([]);
  const [facultyList, setFacultyList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [assignTarget, setAssignTarget] = useState(null);
  const [selectedFacId, setSelectedFacId] = useState("");
  const [verifyTarget, setVerifyTarget] = useState(null);
  const [verifyForm, setVerifyForm] = useState({ verification_status: "verified", feedback: "" });
  const [decisionTarget, setDecisionTarget] = useState(null);
  const [decisionForm, setDecisionForm] = useState({ decision: "approved", notes: "" });

  const load = async () => {
    setLoading(true);
    try {
      const reqs = [api.get("/api/admissions/dashboard"), api.get("/api/admissions/applications")];
      if (isAdmin) reqs.push(api.get("/api/college-admin/overview"));
      const [dRes, aRes, oRes] = await Promise.all(reqs);
      setCounts(dRes.data.counts || {});
      setApps(aRes.data.applications || []);
      if (oRes?.data?.faculty) {
        setFacultyList(oRes.data.faculty);
        if (oRes.data.faculty.length && !selectedFacId) {
          setSelectedFacId(String(oRes.data.faculty[0].id));
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load admissions workflow.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const downloadDoc = async (doc) => {
    try {
      const res = await api.get(`/api/admissions/documents/${doc.id}`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = doc.file_name;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Failed to download document.");
    }
  };

  const assignFaculty = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/admissions/applications/${assignTarget.id}/assign`, {
        faculty_id: Number(selectedFacId)
      });
      toast.success("Application assigned to faculty for verification.");
      setAssignTarget(null);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to assign faculty.");
    }
  };

  const submitVerification = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/admissions/applications/${verifyTarget.id}/verify`, verifyForm);
      toast.success("Verification feedback submitted to College Admin.");
      setVerifyTarget(null);
      setVerifyForm({ verification_status: "verified", feedback: "" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Verification failed.");
    }
  };

  const submitDecision = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/admissions/applications/${decisionTarget.id}/decision`, decisionForm);
      toast.success(`Application ${decisionForm.decision}.`);
      setDecisionTarget(null);
      setDecisionForm({ decision: "approved", notes: "" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Decision failed.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={isFaculty ? "Assigned Admission Document Verification" : "Admission Applications Management"}
        description={
          isFaculty
            ? "Verify uploaded applicant documents and submit feedback. Final admission decisions are reserved for the College Admin."
            : "Assign incoming applications to faculty verifiers and make final admission decisions."
        }
      />

      <div className="grid gap-4 grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">
        <StatCard title="Total" value={counts.total ?? 0} />
        <StatCard title="Pending" value={counts.pending ?? 0} tone="amber" />
        <StatCard title="Assigned" value={counts.assigned ?? 0} tone="indigo" />
        <StatCard title="Verified" value={counts.verified ?? 0} tone="blue" />
        <StatCard title="Approved" value={counts.approved ?? 0} tone="emerald" />
        <StatCard title="Rejected" value={counts.rejected ?? 0} tone="rose" />
      </div>

      <DataTable
        searchPlaceholder="Search applicants..."
        rows={apps}
        columns={[
          { key: "applicant_name", header: "Applicant", render: (r) => <div><div className="font-semibold">{r.applicant_name}</div><div className="text-xs text-slate-500">{r.applicant_email}</div></div> },
          { key: "course_name", header: "Course" },
          { key: "previous_percentage", header: "Score", render: (r) => `${r.previous_percentage}% (Ent: ${r.entrance_score ?? "—"})` },
          { key: "assigned_faculty_name", header: "Assigned Faculty", render: (r) => r.assigned_faculty_name || "Unassigned" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          {
            key: "documents",
            header: "Docs",
            render: (r) =>
              r.documents?.map((d) => (
                <button key={d.id} onClick={() => downloadDoc(d)} className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800">
                  <Download className="h-3 w-3" /> {d.document_type}
                </button>
              ))
          },
          {
            key: "actions",
            header: "Workflow",
            render: (r) => (
              <div className="flex flex-wrap gap-1.5">
                {isAdmin && !["approved", "rejected"].includes(r.status) && (
                  <>
                    <button onClick={() => setAssignTarget(r)} className="ciq-btn-secondary px-2.5 py-1 text-xs">
                      <UserCheck className="h-3.5 w-3.5" /> Assign
                    </button>
                    <button onClick={() => setDecisionTarget(r)} className="ciq-btn-primary px-2.5 py-1 text-xs">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Decision
                    </button>
                  </>
                )}
                {isFaculty && !["approved", "rejected"].includes(r.status) && (
                  <button onClick={() => setVerifyTarget(r)} className="ciq-btn-primary px-2.5 py-1 text-xs">
                    <FileCheck2 className="h-3.5 w-3.5" /> Verify Docs
                  </button>
                )}
              </div>
            )
          }
        ]}
      />

      <Modal open={!!assignTarget} onClose={() => setAssignTarget(null)} title={`Assign Faculty: ${assignTarget?.applicant_name}`} maxWidth="max-w-md">
        <form onSubmit={assignFaculty} className="space-y-4">
          <select value={selectedFacId} onChange={(e) => setSelectedFacId(e.target.value)} className="ciq-input">
            {facultyList.map((f) => (
              <option key={f.id} value={f.id}>{f.full_name} ({f.department_name})</option>
            ))}
          </select>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAssignTarget(null)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Assign</button>
          </div>
        </form>
      </Modal>

      <Modal open={!!verifyTarget} onClose={() => setVerifyTarget(null)} title={`Document Verification: ${verifyTarget?.applicant_name}`} maxWidth="max-w-md">
        <form onSubmit={submitVerification} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold">Verification Status</label>
            <select value={verifyForm.verification_status} onChange={(e) => setVerifyForm({ ...verifyForm, verification_status: e.target.value })} className="ciq-input">
              <option value="verified">Documents Verified</option>
              <option value="needs_correction">Needs Correction</option>
              <option value="rejected_docs">Invalid / Mismatched Docs</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Verification Feedback *</label>
            <textarea required minLength={5} rows={3} value={verifyForm.feedback} onChange={(e) => setVerifyForm({ ...verifyForm, feedback: e.target.value })} className="ciq-input" placeholder="Record academic transcript & identity check notes..." />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setVerifyTarget(null)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Submit Verification</button>
          </div>
        </form>
      </Modal>

      <Modal open={!!decisionTarget} onClose={() => setDecisionTarget(null)} title={`Final Admission Decision: ${decisionTarget?.applicant_name}`} maxWidth="max-w-md">
        <form onSubmit={submitDecision} className="space-y-4">
          {decisionTarget?.verifications?.length > 0 && (
            <div className="rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-900">
              <strong>Faculty Verification:</strong> {decisionTarget.verifications[decisionTarget.verifications.length - 1].feedback}
            </div>
          )}
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setDecisionForm({ ...decisionForm, decision: "approved" })}
              className={`flex items-center justify-center gap-1.5 rounded-lg border py-2 text-sm font-medium ${
                decisionForm.decision === "approved" ? "border-emerald-500 bg-emerald-50 text-emerald-700" : "border-slate-200 dark:border-slate-700"
              }`}
            >
              <CheckCircle2 className="h-4 w-4" /> Approve
            </button>
            <button
              type="button"
              onClick={() => setDecisionForm({ ...decisionForm, decision: "rejected" })}
              className={`flex items-center justify-center gap-1.5 rounded-lg border py-2 text-sm font-medium ${
                decisionForm.decision === "rejected" ? "border-rose-500 bg-rose-50 text-rose-700" : "border-slate-200 dark:border-slate-700"
              }`}
            >
              <XCircle className="h-4 w-4" /> Reject
            </button>
          </div>
          <textarea rows={3} value={decisionForm.notes} onChange={(e) => setDecisionForm({ ...decisionForm, notes: e.target.value })} className="ciq-input" placeholder="Final decision remarks..." />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setDecisionTarget(null)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Confirm Decision</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
