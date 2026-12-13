import React, { useState } from "react";
import { KeyRound, Save, UserCheck } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { PageHeader } from "../../components/ui";

export function ProfileSettingsPage() {
  const { user, refreshUser } = useAuth();
  const toast = useToast();

  const [profile, setProfile] = useState({
    full_name: user?.full_name || "",
    phone: user?.phone || "",
    bio: user?.student_profile?.bio || "",
    linkedin_url: user?.student_profile?.linkedin_url || "",
    github_url: user?.student_profile?.github_url || "",
    study_hours_per_week: user?.student_profile?.study_hours_per_week || 12
  });
  const [pwd, setPwd] = useState({ current_password: "", new_password: "" });

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      await api.put("/api/auth/profile", {
        ...profile,
        study_hours_per_week: Number(profile.study_hours_per_week)
      });
      await refreshUser();
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to update profile.");
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/auth/change-password", pwd);
      toast.success("Password changed successfully.");
      setPwd({ current_password: "", new_password: "" });
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to change password.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Profile &amp; Account Security" description={`${user?.email} • Role: ${user?.role?.replace(/_/g, " ")}`} />

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={saveProfile} className="ciq-card space-y-4 p-6 lg:col-span-7">
          <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
            <UserCheck className="h-4 w-4 text-indigo-600" />
            Personal Information
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Full Name</label>
              <input required value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} className="ciq-input" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Phone</label>
              <input value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} className="ciq-input" />
            </div>
            {user?.student_profile && (
              <>
                <div>
                  <label className="mb-1 block text-xs font-semibold">LinkedIn URL</label>
                  <input value={profile.linkedin_url} onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })} className="ciq-input" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold">GitHub URL</label>
                  <input value={profile.github_url} onChange={(e) => setProfile({ ...profile, github_url: e.target.value })} className="ciq-input" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold">Weekly Study Hours</label>
                  <input type="number" min={0} max={80} step="0.5" value={profile.study_hours_per_week} onChange={(e) => setProfile({ ...profile, study_hours_per_week: e.target.value })} className="ciq-input" />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold">Bio</label>
                  <textarea rows={3} value={profile.bio} onChange={(e) => setProfile({ ...profile, bio: e.target.value })} className="ciq-input" />
                </div>
              </>
            )}
          </div>
          <button type="submit" className="ciq-btn-primary">
            <Save className="h-4 w-4" /> Save Changes
          </button>
        </form>

        <form onSubmit={changePassword} className="ciq-card h-fit space-y-4 p-6 lg:col-span-5">
          <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900 dark:text-white">
            <KeyRound className="h-4 w-4 text-indigo-600" />
            Change Password
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Current Password</label>
            <input type="password" required value={pwd.current_password} onChange={(e) => setPwd({ ...pwd, current_password: e.target.value })} className="ciq-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">New Password (min 8 chars)</label>
            <input type="password" minLength={8} required value={pwd.new_password} onChange={(e) => setPwd({ ...pwd, new_password: e.target.value })} className="ciq-input" />
          </div>
          <button type="submit" className="ciq-btn-primary w-full">Update Password</button>
        </form>
      </div>
    </div>
  );
}
