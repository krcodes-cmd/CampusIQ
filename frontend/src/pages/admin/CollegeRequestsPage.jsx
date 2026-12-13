import React, { useEffect, useState } from "react";
import { Check, Download, FileCheck2, X } from "lucide-react";
import api from "../../api/client";
import { ConfirmDialog, DataTable, ErrorBanner, LoadingState, Modal, PageHeader, StatusBadge } from "../../components/ui";
import { useToast } from "../../context/ToastContext";

export function CollegeRequestsPage() {
  const toast = useToast();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [reviewForm, setReviewForm] = useState({ decision: "approved", review_notes: "", college_code: "" });
  const [submitting, setSubmitting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/super-admin/college-requests");
      setRequests(data.requests || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load requests.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const downloadDoc = async (req) => {
    try {
      const res = await api.get(`/api/super-admin/college-requests/${req.id}/document`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = req.supporting_doc_name || `request_${req.id}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Failed to download supporting document.");
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.post(`/api/super-admin/college-requests/${selected.id}/review`, {
        decision: reviewForm.decision,
        review_notes: reviewForm.review_notes || undefined,
        college_code: reviewForm.college_code || undefined
      });
      toast.success(`Request ${reviewForm.decision} successfully.`);
      setSelected(null);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Review submission failed.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="College Registration Approvals"
        description="Vet submitted institutional documents before activating colleges on CampusIQ."
      />

      <DataTable
        searchPlaceholder="Search college requests..."
        rows={requests}
        columns={[
          { key: "college_name", header: "Institution", render: (r) => <div><div className="font-semibold">{r.college_name}</div><div className="text-xs text-slate-500">{r.university_affiliation}</div></div> },
          { key: "college_type", header: "Type" },
          { key: "principal_name", header: "Principal / Director", render: (r) => <div><div>{r.principal_name}</div><div className="text-xs text-slate-500">{r.official_email}</div></div> },
          { key: "registration_details", header: "Recognition ID", render: (r) => <span className="font-mono text-xs">{r.registration_details}</span> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          {
            key: "actions",
            header: "Actions",
            render: (r) => (
              <div className="flex items-center gap-2">
                <button onClick={() => downloadDoc(r)} className="ciq-btn-secondary px-2.5 py-1 text-xs" title="Download supporting document">
                  <Download className="h-3.5 w-3.5" /> Doc
                </button>
                {r.status === "pending" && (
                  <button
                    onClick={() => {
                      setSelected(r);
                      setReviewForm({ decision: "approved", review_notes: "", college_code: "" });
                    }}
                    className="ciq-btn-primary px-2.5 py-1 text-xs"
                  >
                    <FileCheck2 className="h-3.5 w-3.5" /> Review
                  </button>
                )}
              </div>
            )
          }
        ]}
      />

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Review Request: ${selected?.college_name}`}>
        {selected && (
          <form onSubmit={submitReview} className="space-y-4">
            <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600 dark:bg-slate-900 dark:text-slate-300">
              <div><strong>Address:</strong> {selected.address}</div>
              <div><strong>Registration:</strong> {selected.registration_details}</div>
              <div><strong>Institutional Email:</strong> {selected.institutional_email}</div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold">Decision</label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setReviewForm((f) => ({ ...f, decision: "approved" }))}
                  className={`flex items-center justify-center gap-1.5 rounded-lg border py-2 text-sm font-medium ${
                    reviewForm.decision === "approved"
                      ? "border-emerald-500 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                      : "border-slate-200 dark:border-slate-700"
                  }`}
                >
                  <Check className="h-4 w-4" /> Approve
                </button>
                <button
                  type="button"
                  onClick={() => setReviewForm((f) => ({ ...f, decision: "rejected" }))}
                  className={`flex items-center justify-center gap-1.5 rounded-lg border py-2 text-sm font-medium ${
                    reviewForm.decision === "rejected"
                      ? "border-rose-500 bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300"
                      : "border-slate-200 dark:border-slate-700"
                  }`}
                >
                  <X className="h-4 w-4" /> Reject
                </button>
              </div>
            </div>

            {reviewForm.decision === "approved" && (
              <div>
                <label className="mb-1 block text-xs font-semibold">College Short Code (optional, e.g. VIE)</label>
                <input
                  value={reviewForm.college_code}
                  onChange={(e) => setReviewForm((f) => ({ ...f, college_code: e.target.value.toUpperCase() }))}
                  placeholder="Auto-generated if blank"
                  className="ciq-input font-mono uppercase"
                />
              </div>
            )}

            <div>
              <label className="mb-1 block text-xs font-semibold">Review Notes</label>
              <textarea
                rows={3}
                value={reviewForm.review_notes}
                onChange={(e) => setReviewForm((f) => ({ ...f, review_notes: e.target.value }))}
                placeholder="Verification findings or rejection rationale..."
                className="ciq-input"
              />
            </div>

            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setSelected(null)} className="ciq-btn-secondary">Cancel</button>
              <button type="submit" disabled={submitting} className="ciq-btn-primary">Submit Decision</button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
