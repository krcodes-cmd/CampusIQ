import React, { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Building2, CheckCircle2, Loader2, Upload } from "lucide-react";
import api from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { useToast } from "../context/ToastContext";

export function RegisterCollegePage() {
  const toast = useToast();
  const [form, setForm] = useState({
    college_name: "",
    official_email: "",
    institutional_email: "",
    contact_number: "",
    address: "",
    website: "",
    university_affiliation: "",
    registration_details: "",
    college_type: "Private",
    principal_name: "",
    principal_contact: "",
    principal_email: ""
  });
  const [docFile, setDocFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(null);
  const [error, setError] = useState("");

  const handleChange = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!docFile) {
      setError("Please attach a supporting affiliation/registration document (PDF, DOCX, PNG, JPG).");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v));
      fd.append("supporting_document", docFile);
      const { data } = await api.post("/api/public/college-registrations", fd, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      setSubmitted(data);
      toast.success("College registration request submitted for Super Admin review.");
    } catch (err) {
      setError(err.response?.data?.detail || "Submission failed. Please verify all required fields.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10 dark:bg-[#090D16]">
      <div className="mx-auto max-w-3xl">
        <div className="mb-6 flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600 dark:text-slate-300">
            <ArrowLeft className="h-4 w-4" /> Back to Home
          </Link>
          <BrandLogo />
        </div>

        {submitted ? (
          <div className="ciq-card p-8 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400">
              <CheckCircle2 className="h-7 w-7" />
            </div>
            <h2 className="mt-4 font-display text-2xl font-bold text-slate-900 dark:text-white">
              Registration Request Pending Review
            </h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Request <strong>#{submitted.id}</strong> for <strong>{submitted.college_name}</strong> has been recorded with status{" "}
              <span className="font-mono font-semibold text-amber-600">{submitted.status}</span>. Once approved by the
              Super Admin, your College Admin credentials will be provisioned.
            </p>
            <div className="mt-6 flex justify-center gap-3">
              <Link to="/" className="ciq-btn-secondary">Return Home</Link>
              <Link to="/login" className="ciq-btn-primary">Go to Sign In</Link>
            </div>
          </div>
        ) : (
          <div className="ciq-card p-6 sm:p-8">
            <div className="flex items-center gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                <Building2 className="h-5 w-5" />
              </div>
              <div>
                <h1 className="font-display text-xl font-bold text-slate-900 dark:text-white">
                  Institutional Registration Request
                </h1>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Colleges become active only after Super Admin verification and approval.
                </p>
              </div>
            </div>

            {error && (
              <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-800/70 dark:bg-rose-950/60 dark:text-rose-200">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">College Name *</label>
                  <input name="college_name" required value={form.college_name} onChange={handleChange} className="ciq-input" placeholder="e.g., Meridian Institute of Engineering" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Official Email *</label>
                  <input type="email" name="official_email" required value={form.official_email} onChange={handleChange} className="ciq-input" placeholder="office@college.edu" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Institutional Email (Registrar) *</label>
                  <input type="email" name="institutional_email" required value={form.institutional_email} onChange={handleChange} className="ciq-input" placeholder="registrar@college.edu" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Contact Number *</label>
                  <input name="contact_number" required value={form.contact_number} onChange={handleChange} className="ciq-input" placeholder="+91-80-4000-0000" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">College Type *</label>
                  <select name="college_type" value={form.college_type} onChange={handleChange} className="ciq-input">
                    <option value="Private">Private</option>
                    <option value="Government">Government</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">University Affiliation *</label>
                  <input name="university_affiliation" required value={form.university_affiliation} onChange={handleChange} className="ciq-input" placeholder="State Technical University" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Registration / AICTE Recognition *</label>
                  <input name="registration_details" required value={form.registration_details} onChange={handleChange} className="ciq-input" placeholder="AICTE-PRV-2026-1042" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Official Website</label>
                  <input name="website" value={form.website} onChange={handleChange} className="ciq-input" placeholder="https://college.edu" />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Campus Address *</label>
                  <textarea name="address" rows={2} required value={form.address} onChange={handleChange} className="ciq-input" placeholder="Full campus street address, city, state, PIN" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Principal / Director Name *</label>
                  <input name="principal_name" required value={form.principal_name} onChange={handleChange} className="ciq-input" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Principal Contact *</label>
                  <input name="principal_contact" required value={form.principal_contact} onChange={handleChange} className="ciq-input" />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Principal Email *</label>
                  <input type="email" name="principal_email" required value={form.principal_email} onChange={handleChange} className="ciq-input" />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                    Supporting Recognition / Affiliation Document (PDF, DOCX, Image, max 5 MB) *
                  </label>
                  <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 px-4 py-5 text-sm text-slate-600 hover:border-indigo-400 dark:border-slate-700 dark:text-slate-300">
                    <Upload className="h-4 w-4 text-indigo-500" />
                    <span>{docFile ? docFile.name : "Choose supporting document file..."}</span>
                    <input
                      type="file"
                      accept=".pdf,.docx,.png,.jpg,.jpeg"
                      className="hidden"
                      onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                    />
                  </label>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Link to="/login" className="ciq-btn-secondary">Cancel</Link>
                <button type="submit" disabled={submitting} className="ciq-btn-primary">
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  Submit Registration Request
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
