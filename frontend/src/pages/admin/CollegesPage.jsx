import React, { useEffect, useState } from "react";
import { Building2, Power } from "lucide-react";
import api from "../../api/client";
import { DataTable, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";
import { useToast } from "../../context/ToastContext";

export function CollegesPage() {
  const toast = useToast();
  const [colleges, setColleges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/super-admin/colleges");
      setColleges(data.colleges || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load colleges.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleActive = async (c) => {
    try {
      await api.patch(`/api/super-admin/colleges/${c.id}`, { is_active: !c.is_active });
      toast.success(`${c.name} is now ${!c.is_active ? "active" : "inactive"}.`);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to update college status.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Registered Institutions"
        description="Manage approved colleges, institutional status, and multi-tenant isolation boundaries."
      />
      <DataTable
        searchPlaceholder="Search colleges..."
        rows={colleges}
        columns={[
          { key: "code", header: "Code", render: (r) => <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">{r.code}</span> },
          { key: "name", header: "College", render: (r) => <div><div className="font-semibold">{r.name}</div><div className="text-xs text-slate-500">{r.university_affiliation}</div></div> },
          { key: "college_type", header: "Type" },
          { key: "principal_name", header: "Principal", render: (r) => <div><div>{r.principal_name}</div><div className="text-xs text-slate-500">{r.official_email}</div></div> },
          { key: "users_count", header: "Accounts" },
          { key: "is_active", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "active" : "inactive"} /> },
          {
            key: "actions",
            header: "Control",
            render: (r) => (
              <button onClick={() => toggleActive(r)} className="ciq-btn-secondary px-2.5 py-1 text-xs">
                <Power className="h-3.5 w-3.5" />
                {r.is_active ? "Deactivate" : "Activate"}
              </button>
            )
          }
        ]}
      />
    </div>
  );
}
