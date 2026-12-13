import React, { useEffect, useState } from "react";
import { Megaphone, Plus } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../../components/ui";

export function AnnouncementsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const canPublish = ["super_admin", "college_admin", "faculty"].includes(user?.role);

  const [items, setItems] = useState([]);
  const [form, setForm] = useState({ title: "", content: "", target_role: "all", priority: "normal" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/announcements");
      setItems(data.announcements || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load announcements.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const publish = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/announcements", form);
      toast.success("Announcement published and notifications delivered.");
      setForm({ title: "", content: "", target_role: "all", priority: "normal" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to publish announcement.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Announcements" description="Institutional notices and role-targeted communications." />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className={canPublish ? "space-y-3 lg:col-span-7" : "space-y-3 lg:col-span-12"}>
          {items.length === 0 ? (
            <EmptyState icon={Megaphone} title="No announcements yet" />
          ) : (
            items.map((a) => (
              <div key={a.id} className="ciq-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Megaphone className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                    <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">{a.title}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={a.priority === "urgent" ? "high" : a.priority === "important" ? "moderate" : "low"} />
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] capitalize text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      Audience: {a.target_role.replace(/_/g, " ")}
                    </span>
                  </div>
                </div>
                <p className="mt-2.5 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{a.content}</p>
                <div className="mt-3 text-xs text-slate-400">
                  Posted by {a.author_name} • {new Date(a.created_at).toLocaleString()}
                </div>
              </div>
            ))
          )}
        </div>

        {canPublish && (
          <form onSubmit={publish} className="ciq-card h-fit space-y-4 p-5 lg:col-span-5">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Publish Announcement</h2>
            <div>
              <label className="mb-1 block text-xs font-semibold">Title *</label>
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="ciq-input" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold">Target Audience</label>
                <select
                  value={user?.role === "faculty" ? "student" : form.target_role}
                  disabled={user?.role === "faculty"}
                  onChange={(e) => setForm({ ...form, target_role: e.target.value })}
                  className="ciq-input"
                >
                  <option value="all">All College Users</option>
                  <option value="student">Students</option>
                  <option value="faculty">Faculty</option>
                  <option value="placement_officer">Placement Officers</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Priority</label>
                <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="ciq-input">
                  <option value="normal">Normal</option>
                  <option value="important">Important</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Message *</label>
              <textarea required rows={4} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} className="ciq-input" />
            </div>
            <button type="submit" className="ciq-btn-primary w-full">
              <Plus className="h-4 w-4" /> Publish Notice
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
