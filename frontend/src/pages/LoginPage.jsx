import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Eye, EyeOff, KeyRound, Loader2, LogIn } from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const DEMO_ACCOUNTS = [
  { label: "Super Admin", email: "superadmin@campusiq.edu", pass: "SuperAdmin@123", note: "Platform-wide governance" },
  { label: "College Admin (AIT)", email: "admin@apex.edu", pass: "Admin@123", note: "Apex Institute of Tech" },
  { label: "Faculty (AIT)", email: "faculty@apex.edu", pass: "Faculty@123", note: "CSE Faculty Verifier" },
  { label: "Placement Officer (AIT)", email: "placement@apex.edu", pass: "Placement@123", note: "TPO & Resumes" },
  { label: "Student (AIT)", email: "student@apex.edu", pass: "Student@123", note: "Aarav Sharma (CSE)" },
  { label: "College Admin (NEC)", email: "admin@nec.edu", pass: "Admin@123", note: "Tenant #2 Isolation" }
];

export function LoginPage() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      toast.success("Signed in to CampusIQ");
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid credentials or inactive account.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-50 px-4 py-10 dark:bg-[#090D16]">
      <div className="mx-auto w-full max-w-4xl">
        <div className="mb-6 flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600 dark:text-slate-300">
            <ArrowLeft className="h-4 w-4" /> Back to Home
          </Link>
          <BrandLogo />
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="ciq-card p-7 lg:col-span-7">
            <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Sign in to CampusIQ</h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Accounts are provisioned exclusively by the Super Admin after institutional approval.
            </p>

            {error && (
              <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-800/70 dark:bg-rose-950/60 dark:text-rose-200">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                  Institutional Email
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@college.edu"
                  className="ciq-input"
                />
              </div>
              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                    Password
                  </label>
                  <Link to="/forgot-password" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
                    Forgot password?
                  </Link>
                </div>
                <div className="relative">
                  <input
                    type={showPwd ? "text" : "password"}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="ciq-input pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPwd((s) => !s)}
                    className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600"
                  >
                    {showPwd ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button type="submit" disabled={submitting} className="ciq-btn-primary w-full py-2.5">
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />}
                Sign In
              </button>
            </form>

            <div className="mt-6 border-t border-slate-100 pt-4 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
              Representing a new institution?{" "}
              <Link to="/register-college" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
                Submit College Registration Request
              </Link>
            </div>
          </div>

          {/* Demo Credential Quick-Fill Helper */}
          <div className="ciq-card p-6 lg:col-span-5">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <KeyRound className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              Local Demo Accounts
            </div>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Click any fictional demo role below to pre-fill credentials for testing.
            </p>
            <div className="mt-4 space-y-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword(acc.pass);
                    setError("");
                  }}
                  className="flex w-full items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-left text-xs transition-colors hover:border-indigo-300 hover:bg-indigo-50/50 dark:border-slate-800 dark:hover:border-indigo-700 dark:hover:bg-indigo-950/30"
                >
                  <div>
                    <div className="font-semibold text-slate-800 dark:text-slate-100">{acc.label}</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">{acc.email}</div>
                  </div>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {acc.note}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
