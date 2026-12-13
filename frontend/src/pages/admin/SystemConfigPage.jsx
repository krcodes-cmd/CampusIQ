import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import api from "../../api/client";
import { ErrorBanner, LoadingState, PageHeader } from "../../components/ui";
import { useToast } from "../../context/ToastContext";

export function SystemConfigPage() {
  const toast = useToast();
  const [configs, setConfigs] = useState([]);
  const [form, setForm] = useState({ key: "", value: "", description: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/api/super-admin/config");
      setConfigs(data.configs || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load configuration.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveConfig = async (e) => {
    e.preventDefault();
    try {
      await api.put("/api/super-admin/config", form);
      toast.success(`Configuration '${form.key}' saved.`);
      setForm({ key: "", value: "", description: "" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to save configuration.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <PageHeader title="System Configuration" description="Platform-wide operational parameters stored in PostgreSQL." />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="ciq-card p-5 lg:col-span-7">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Active Settings</h2>
          <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
            {configs.map((c) => (
              <div key={c.id} className="flex items-start justify-between gap-4 py-3">
                <div>
                  <div className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">{c.key}</div>
                  <div className="mt-0.5 text-sm font-medium text-slate-900 dark:text-white">{c.value}</div>
                  {c.description && <div className="mt-0.5 text-xs text-slate-500">{c.description}</div>}
                </div>
                <button
                  onClick={() => setForm({ key: c.key, value: c.value, description: c.description || "" })}
                  className="ciq-btn-secondary px-2.5 py-1 text-xs"
                >
                  Edit
                </button>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={saveConfig} className="ciq-card space-y-4 p-5 lg:col-span-5">
          <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Add / Update Parameter</h2>
          <div>
            <label className="mb-1 block text-xs font-semibold">Key *</label>
            <input required value={form.key} onChange={(e) => setForm({ ...form, key: e.target.value })} className="ciq-input font-mono text-xs" placeholder="e.g. min_attendance_threshold" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Value *</label>
            <input required value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Description</label>
            <textarea rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="ciq-input" />
          </div>
          <button type="submit" className="ciq-btn-primary w-full">
            <Save className="h-4 w-4" /> Save Configuration
          </button>
        </form>
      </div>
    </div>
  );
}
