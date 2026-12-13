import React, { useEffect, useState } from "react";
import { Award, BookOpen, Compass, Plus, RefreshCw, Trash2 } from "lucide-react";
import api from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { ErrorBanner, LoadingState, PageHeader } from "../../components/ui";

export function CareerRecommendationPage() {
  const { user, refreshUser } = useAuth();
  const toast = useToast();
  const isStudent = user?.role === "student";

  const [students, setStudents] = useState([]);
  const [selectedStudentId, setSelectedStudentId] = useState(user?.student_profile?.id ? String(user.student_profile.id) : "");
  const [skillCatalog, setSkillCatalog] = useState([]);
  const [mySkills, setMySkills] = useState(user?.student_profile?.skills || []);
  const [interestsText, setInterestsText] = useState((user?.student_profile?.interests || []).join(", "));
  const [newSkillName, setNewSkillName] = useState("Python");
  const [newSkillLevel, setNewSkillLevel] = useState(3);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      try {
        const reqs = [api.get("/api/career/skills")];
        if (!isStudent) reqs.push(api.get("/api/academics/students"));
        const [skRes, stRes] = await Promise.all(reqs);
        setSkillCatalog(skRes.data.skills || []);
        if (stRes?.data?.students?.length) {
          setStudents(stRes.data.students);
          if (!selectedStudentId) setSelectedStudentId(String(stRes.data.students[0].id));
        }
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load career engine.");
      } finally {
        setLoading(false);
      }
    };
    init();
  }, []);

  useEffect(() => {
    if (!selectedStudentId) return;
    const url = isStudent ? "/api/career/recommendations" : `/api/career/recommendations?student_id=${selectedStudentId}`;
    api
      .get(url)
      .then((res) => setRecommendations(res.data.recommendations || []))
      .catch(() => {});
  }, [selectedStudentId, isStudent]);

  const addSkill = () => {
    const clean = newSkillName.trim();
    if (!clean) return;
    if (mySkills.some((s) => s.name.toLowerCase() === clean.toLowerCase())) {
      toast.info("Skill already added; adjust its slider.");
      return;
    }
    setMySkills([...mySkills, { name: clean, level: Number(newSkillLevel) }]);
  };

  const saveAndRecommend = async (e) => {
    e.preventDefault();
    try {
      const interests = interestsText.split(",").map((x) => x.trim()).filter(Boolean);
      const { data } = await api.put("/api/career/profile", { skills: mySkills, interests });
      setRecommendations(data.recommendations || []);
      await refreshUser();
      toast.success("Career recommendations updated from your skills & interests.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to update recommendations.");
    }
  };

  const recomputeForSelected = async () => {
    try {
      const { data } = await api.post(`/api/career/recommend?student_id=${selectedStudentId}`);
      setRecommendations(data.recommendations || []);
      toast.success("Career recommendations refreshed.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to refresh.");
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Explainable Career Recommendation Engine"
        description="Matches your skills (proficiency 1–5), interests, and academic stream to engineering career paths with skill-gap analysis."
        actions={
          !isStudent && students.length > 0 && (
            <div className="flex items-center gap-2">
              <select value={selectedStudentId} onChange={(e) => setSelectedStudentId(e.target.value)} className="ciq-input max-w-xs">
                {students.map((s) => <option key={s.id} value={s.id}>{s.full_name} ({s.enrollment_number})</option>)}
              </select>
              <button onClick={recomputeForSelected} className="ciq-btn-secondary">
                <RefreshCw className="h-4 w-4" /> Refresh
              </button>
            </div>
          )
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {isStudent && (
          <form onSubmit={saveAndRecommend} className="ciq-card h-fit space-y-4 p-5 lg:col-span-4">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">Your Skills &amp; Interests Profile</h2>

            <div>
              <label className="mb-1 block text-xs font-semibold">Add Technical Skill &amp; Proficiency</label>
              <div className="flex gap-2">
                <select value={newSkillName} onChange={(e) => setNewSkillName(e.target.value)} className="ciq-input flex-1">
                  {skillCatalog.map((sk) => (
                    <option key={sk.id} value={sk.name}>{sk.name} ({sk.category})</option>
                  ))}
                </select>
                <input type="number" min={1} max={5} value={newSkillLevel} onChange={(e) => setNewSkillLevel(e.target.value)} className="ciq-input w-16 text-center" />
                <button type="button" onClick={addSkill} className="ciq-btn-secondary px-2.5"><Plus className="h-4 w-4" /></button>
              </div>
            </div>

            <div className="max-h-60 space-y-2 overflow-y-auto pr-1">
              {mySkills.map((sk, idx) => (
                <div key={sk.name} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 px-3 py-2 text-xs dark:border-slate-800">
                  <span className="font-semibold">{sk.name}</span>
                  <div className="flex items-center gap-2">
                    <input
                      type="range"
                      min={1}
                      max={5}
                      value={sk.level}
                      onChange={(e) => {
                        const copy = [...mySkills];
                        copy[idx] = { ...copy[idx], level: Number(e.target.value) };
                        setMySkills(copy);
                      }}
                      className="w-20 accent-indigo-600"
                    />
                    <span className="w-7 text-right font-mono">{sk.level}/5</span>
                    <button type="button" onClick={() => setMySkills(mySkills.filter((x) => x.name !== sk.name))} className="text-slate-400 hover:text-rose-500">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold">Career Interests (comma-separated)</label>
              <textarea rows={2} value={interestsText} onChange={(e) => setInterestsText(e.target.value)} className="ciq-input" placeholder="Machine Learning, Cloud Infrastructure, Embedded IoT" />
            </div>

            <button type="submit" className="ciq-btn-primary w-full">
              <Compass className="h-4 w-4" /> Generate Recommendations
            </button>
          </form>
        )}

        <div className={isStudent ? "space-y-4 lg:col-span-8" : "space-y-4 lg:col-span-12"}>
          {recommendations.map((rec, idx) => (
            <div key={rec.id} className="ciq-card p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-indigo-600 px-2 py-0.5 font-mono text-xs font-bold text-white">#{idx + 1}</span>
                    <h3 className="font-display text-lg font-bold text-slate-900 dark:text-white">{rec.job_role_title}</h3>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">{rec.industry} • {rec.branch}</p>
                </div>
                <div className="text-right">
                  <div className="font-display text-2xl font-extrabold text-indigo-600 dark:text-indigo-400">{rec.match_score}%</div>
                  <div className="text-[11px] text-slate-500">Overall Fit</div>
                </div>
              </div>

              <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700 dark:bg-slate-900 dark:text-slate-200">
                <strong>Why Recommended:</strong> {rec.rationale}
              </p>

              <div className="mt-3 grid grid-cols-3 gap-3 text-center text-xs">
                <div className="rounded-lg border border-slate-100 py-2 dark:border-slate-800">
                  <div className="text-slate-500">Skill Match</div>
                  <div className="font-mono font-bold">{rec.skill_score}%</div>
                </div>
                <div className="rounded-lg border border-slate-100 py-2 dark:border-slate-800">
                  <div className="text-slate-500">Interest Match</div>
                  <div className="font-mono font-bold">{rec.interest_score}%</div>
                </div>
                <div className="rounded-lg border border-slate-100 py-2 dark:border-slate-800">
                  <div className="text-slate-500">Education Fit</div>
                  <div className="font-mono font-bold">{rec.education_score}%</div>
                </div>
              </div>

              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div>
                  <h4 className="text-xs font-bold uppercase text-emerald-700 dark:text-emerald-400">Skills You Possess</h4>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {(rec.possessed_skills || []).map((p) => (
                      <span key={p.skill} className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                        {p.skill} ({p.current_level}/{p.required_level})
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h4 className="text-xs font-bold uppercase text-rose-700 dark:text-rose-400">Skill Gaps (Current vs Required)</h4>
                  <div className="mt-2 space-y-1.5">
                    {(rec.skill_gaps || []).slice(0, 4).map((g) => (
                      <div key={g.skill} className="text-xs">
                        <div className="flex justify-between">
                          <span className="font-medium">{g.skill}</span>
                          <span className="text-slate-500">{g.current_level}/{g.required_level} ({g.status})</span>
                        </div>
                        <div className="mt-0.5 h-1.5 w-full rounded-full bg-slate-100 dark:bg-slate-800">
                          <div className="h-1.5 rounded-full bg-amber-500" style={{ width: `${(g.current_level / g.required_level) * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-4 grid gap-3 border-t border-slate-100 pt-3 text-xs md:grid-cols-2 dark:border-slate-800">
                <div>
                  <span className="inline-flex items-center gap-1 font-semibold text-slate-800 dark:text-slate-200"><BookOpen className="h-3.5 w-3.5 text-indigo-500" /> Recommended Courses:</span>
                  <ul className="mt-1 list-disc pl-4 text-slate-600 dark:text-slate-300">
                    {(rec.recommended_courses || []).map((c) => <li key={c}>{c}</li>)}
                  </ul>
                </div>
                <div>
                  <span className="inline-flex items-center gap-1 font-semibold text-slate-800 dark:text-slate-200"><Award className="h-3.5 w-3.5 text-indigo-500" /> Recommended Certifications:</span>
                  <ul className="mt-1 list-disc pl-4 text-slate-600 dark:text-slate-300">
                    {(rec.recommended_certifications || []).map((c) => <li key={c}>{c}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
