import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../../shared/api";

export default function InstructorLessonNote() {
  const { lessonId } = useParams();
  const navigate = useNavigate();
  const [kind, setKind] = useState("car");
  const [skills, setSkills] = useState([]);
  const [ratings, setRatings] = useState({});
  const [practised, setPractised] = useState("");
  const [comment, setComment] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api
      .get(`/progress/skills?kind=${kind}`)
      .then((res) => {
        setSkills(res.data || []);
        const init = {};
        (res.data || []).forEach((s) => {
          init[s.id] = 3;
        });
        setRatings(init);
      })
      .catch(() => setError("Could not load skills list."));
  }, [kind]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await api.post(`/progress/lessons/${lessonId}/note`, {
        ratings,
        practised,
        comment,
      });
      setSaved(true);
      setTimeout(() => navigate(-1), 900);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to save lesson note.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Lesson #{lessonId} Notes</h1>
          <p className="text-sm text-slate-500">Rate skills in seconds; shared with learner &amp; parent.</p>
        </div>
        <select
          value={kind}
          onChange={(e) => setKind(e.target.value)}
          className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
        >
          <option value="car">Car skills</option>
          <option value="scooter">Scooter skills</option>
        </select>
      </div>

      {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
      {saved && <div className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">Note saved!</div>}

      <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
        <div className="divide-y divide-slate-100">
          {skills.map((skill) => (
            <div key={skill.id} className="flex items-center justify-between py-3">
              <div>
                <span className="font-medium text-slate-800">{skill.name}</span>
                {skill.critical && (
                  <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-medium text-amber-800">
                    Critical
                  </span>
                )}
              </div>
              <div className="flex gap-1">
                {[1, 2, 3, 4, 5].map((star) => {
                  const active = (ratings[skill.id] || 0) >= star;
                  return (
                    <button
                      key={star}
                      type="button"
                      onClick={() => setRatings((prev) => ({ ...prev, [skill.id]: star }))}
                      className={`h-9 w-9 rounded-lg text-sm font-semibold transition ${
                        active
                          ? "bg-amber-400 text-slate-900"
                          : "bg-[#F5F3EE] text-slate-400 hover:bg-slate-200"
                      }`}
                    >
                      {star}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">What we practised</label>
          <input
            type="text"
            value={practised}
            onChange={(e) => setPractised(e.target.value)}
            placeholder="e.g. Reverse parking, hill start, traffic junctions"
            className="mt-1 w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">Instructor comment</label>
          <textarea
            rows={3}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Quick tip for the learner and parent..."
            className="mt-1 w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
          />
        </div>

        <button
          type="submit"
          disabled={saving}
          className="w-full rounded-xl bg-slate-900 py-3 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save Lesson Note"}
        </button>
      </form>
    </div>
  );
}
