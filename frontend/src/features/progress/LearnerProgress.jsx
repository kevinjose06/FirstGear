import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../../shared/api";
import { useAuth } from "../../shared/auth";

const ratingColor = (r) => {
  if (!r) return "bg-slate-200 text-slate-600";
  if (r <= 2) return "bg-red-100 text-red-700";
  if (r === 3) return "bg-amber-100 text-amber-800";
  return "bg-emerald-100 text-emerald-700";
};

const barColor = (r) => {
  if (!r) return "bg-slate-300";
  if (r <= 2) return "bg-red-500";
  if (r === 3) return "bg-amber-500";
  return "bg-emerald-500";
};

const trendArrow = (t) => (t === "up" ? "↑" : t === "down" ? "↓" : "→");

export default function LearnerProgress() {
  const { learnerId: paramId } = useParams();
  const { user } = useAuth();
  const learnerId = paramId || user?.learner_id || 1;

  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get(`/progress/learners/${learnerId}/progress`)
      .then((res) => setData(res.data))
      .catch(() => setError("Could not load learner progress."));
  }, [learnerId]);

  if (error) return <div className="p-4 text-red-600">{error}</div>;
  if (!data) return <div className="p-4 text-slate-500">Loading progress...</div>;

  return (
    <div className="mx-auto max-w-4xl p-4 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            {data.learner_name || `Learner #${data.learner_id}`} — Progress
          </h1>
          <p className="text-sm text-slate-500">
            {data.lessons_done} lessons completed • {data.vehicle_kind.toUpperCase()}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              data.ready_for_ll ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600"
            }`}
          >
            {data.ready_for_ll ? "Ready for LL Test" : "LL Practice Pending"}
          </span>
          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              data.ready_for_driving ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600"
            }`}
          >
            {data.ready_for_driving ? "Ready for Driving Test" : "Driving Test Not Ready"}
          </span>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Skill Matrix</h2>
        <div className="space-y-3">
          {data.skills.map((s) => {
            const pct = s.latest_rating ? (s.latest_rating / 5) * 100 : 0;
            return (
              <div key={s.skill_id} className="space-y-1">
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-slate-800">{s.name}</span>
                    {s.critical && (
                      <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[11px] font-medium text-amber-700">
                        Critical
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-slate-400">
                      {s.last_three?.length ? `Last 3: ${s.last_three.join(", ")}` : "No ratings yet"}
                    </span>
                    <span className="text-xs font-semibold text-slate-500">{trendArrow(s.trend)}</span>
                    <span className={`rounded px-2 py-0.5 text-xs font-bold ${ratingColor(s.latest_rating)}`}>
                      {s.latest_rating ? `${s.latest_rating}/5` : "—"}
                    </span>
                  </div>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div className={`h-full transition-all ${barColor(s.latest_rating)}`} style={{ width: `${pct}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Recent Instructor Notes</h2>
        {data.notes.length === 0 ? (
          <p className="text-sm text-slate-500">No lesson notes recorded yet.</p>
        ) : (
          <div className="space-y-3">
            {data.notes.map((n) => (
              <div key={n.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Lesson #{n.lesson_id}</span>
                  <span>{new Date(n.created_at).toLocaleDateString("en-IN")}</span>
                </div>
                <p className="mt-1 text-sm font-medium text-slate-800">{n.practised}</p>
                {n.comment && <p className="mt-1 text-sm text-slate-600">{n.comment}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
