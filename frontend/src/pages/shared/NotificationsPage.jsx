import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, Check, CheckCheck } from "lucide-react";
import api from "../../api/client";
import { EmptyState, ErrorBanner, LoadingState, PageHeader } from "../../components/ui";

export function NotificationsPage() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/notifications");
      setItems(data.notifications || []);
      setUnread(data.unread_count || 0);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load notifications.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (n) => {
    await api.patch(`/api/notifications/${n.id}/read`);
    load();
    if (n.link) navigate(n.link);
  };

  const markAll = async () => {
    await api.patch("/api/notifications/read-all");
    load();
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notification Center"
        description={`${unread} unread notification${unread === 1 ? "" : "s"} stored in PostgreSQL.`}
        actions={
          unread > 0 && (
            <button onClick={markAll} className="ciq-btn-secondary">
              <CheckCheck className="h-4 w-4" /> Mark All Read
            </button>
          )
        }
      />

      {items.length === 0 ? (
        <EmptyState icon={Bell} title="No notifications" description="Updates about admissions, attendance, performance alerts, and placements appear here." />
      ) : (
        <div className="ciq-card divide-y divide-slate-100 dark:divide-slate-800">
          {items.map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 p-4 ${
                !n.is_read ? "bg-indigo-50/40 dark:bg-indigo-950/20" : ""
              }`}
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {n.category.replace(/_/g, " ")}
                  </span>
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{n.title}</h3>
                  {!n.is_read && <span className="h-2 w-2 rounded-full bg-indigo-600" />}
                </div>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{n.message}</p>
                <p className="mt-1 text-xs text-slate-400">{new Date(n.created_at).toLocaleString()}</p>
              </div>
              {!n.is_read && (
                <button onClick={() => markRead(n)} className="ciq-btn-secondary px-3 py-1 text-xs">
                  <Check className="h-3.5 w-3.5" /> Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
