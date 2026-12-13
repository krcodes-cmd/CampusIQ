import React, { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2, KeyRound, Loader2 } from "lucide-react";
import api from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { useToast } from "../context/ToastContext";

export function ForgotPasswordPage() {
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const requestReset = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/api/auth/forgot-password", { email });
      if (data.reset_token) {
        setToken(data.reset_token);
      }
      setStep(2);
      toast.info(data.message);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not process request.");
    } finally {
      setLoading(false);
    }
  };

  const completeReset = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await api.post("/api/auth/reset-password", { token, new_password: newPassword });
      setStep(3);
      toast.success("Password reset completed.");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid or expired token.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-50 px-4 py-10 dark:bg-[#090D16]">
      <div className="mx-auto w-full max-w-md">
        <div className="mb-6 flex items-center justify-between">
          <Link to="/login" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600 dark:text-slate-300">
            <ArrowLeft className="h-4 w-4" /> Back to Sign In
          </Link>
          <BrandLogo />
        </div>

        <div className="ciq-card p-6 sm:p-7">
          <div className="flex items-center gap-2 font-display text-xl font-bold text-slate-900 dark:text-white">
            <KeyRound className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            Password Recovery
          </div>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
              {error}
            </div>
          )}

          {step === 1 && (
            <form onSubmit={requestReset} className="mt-5 space-y-4">
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Enter your registered account email to generate a secure time-limited reset token.
              </p>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="ciq-input" placeholder="user@college.edu" />
              <button type="submit" disabled={loading} className="ciq-btn-primary w-full">
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                Generate Reset Token
              </button>
            </form>
          )}

          {step === 2 && (
            <form onSubmit={completeReset} className="mt-5 space-y-4">
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Local development token issued. Enter the token and choose a new password (min 8 characters).
              </p>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Reset Token</label>
                <input required value={token} onChange={(e) => setToken(e.target.value)} className="ciq-input font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">New Password</label>
                <input type="password" minLength={8} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="ciq-input" />
              </div>
              <button type="submit" disabled={loading} className="ciq-btn-primary w-full">
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                Reset Password
              </button>
            </form>
          )}

          {step === 3 && (
            <div className="mt-5 text-center">
              <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-500" />
              <p className="mt-3 text-sm text-slate-700 dark:text-slate-200">Your password has been updated.</p>
              <Link to="/login" className="ciq-btn-primary mt-4 w-full">Return to Sign In</Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
