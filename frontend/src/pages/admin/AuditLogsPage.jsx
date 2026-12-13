import React, { useEffect, useState } from "react";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function AuditLogsPage() {
  const [data, setData] = useState({ audit_logs: [], activity_logs: [] });
  const [tab, setTab] = useState("audit");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/super-admin/logs?limit=100")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load logs."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Audit &amp; Activity Monitoring"
        description="Immutable security, approval, account provisioning, and user activity trail."
        actions={
          <div className="flex rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-700 dark:bg-slate-900">
            <button
              onClick={() => setTab("audit")}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold ${tab === "audit" ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"}`}
            >
              Audit Logs ({data.audit_logs.length})
            </button>
            <button
              onClick={() => setTab("activity")}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold ${tab === "activity" ? "bg-indigo-600 text-white" : "text-slate-600 dark:text-slate-300"}`}
            >
              Activity Logs ({data.activity_logs.length})
            </button>
          </div>
        }
      />

      {tab === "audit" ? (
        <DataTable
          searchPlaceholder="Filter audit logs..."
          rows={data.audit_logs}
          columns={[
            { key: "event_type", header: "Event", render: (r) => <span className="font-mono text-xs font-semibold">{r.event_type}</span> },
            { key: "severity", header: "Severity", render: (r) => <StatusBadge status={r.severity} /> },
            { key: "description", header: "Description" },
            { key: "college_id", header: "College ID", render: (r) => r.college_id ?? "Platform" },
            { key: "created_at", header: "Timestamp", render: (r) => new Date(r.created_at).toLocaleString() }
          ]}
        />
      ) : (
        <DataTable
          searchPlaceholder="Filter user activity..."
          rows={data.activity_logs}
          columns={[
            { key: "action", header: "Action", render: (r) => <span className="font-mono text-xs font-semibold">{r.action}</span> },
            { key: "resource_type", header: "Resource" },
            { key: "resource_id", header: "ID", render: (r) => r.resource_id || "—" },
            { key: "user_id", header: "User ID", render: (r) => r.user_id ?? "—" },
            { key: "ip_address", header: "IP", render: (r) => r.ip_address || "—" },
            { key: "created_at", header: "Timestamp", render: (r) => new Date(r.created_at).toLocaleString() }
          ]}
        />
      )}
    </div>
  );
}
