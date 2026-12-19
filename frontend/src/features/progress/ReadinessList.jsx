import { useEffect, useState } from "react";
import { api } from "../../shared/api";

export default function ReadinessList() {
  const [kind, setKind] = useState("driving");
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    api
      .get(`/progress/readiness?kind=${kind}`)
      .then((r) => setItems(r.data || []))
      .finally(() => setLoading(false));
  }, [kind]);

  return (
    <div className="mx-auto max-w-3xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-slate-900">Test Readiness</h1>
        <div className="flex rounded-lg bg-slate-100 p-1 text-sm">
          {[
            ["driving", "Driving Test"],
            ["ll", "LL Test"],
          ].map(([k, label]) => (
            <button
              key={k}
              onClick={() => setKind(k)}
              className={`rounded-md px-3 py-1.5 font-medium ${
                kind === k ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <p className="text-sm text-slate-500">Checking readiness...</p>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
          No learners currently meet the {kind.toUpperCase()} test readiness criteria.
        </div>
      ) : (
        <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
          {items.map((item) => (
            <div key={item.learner_id} className="flex items-center justify-between p-4">
              <div>
                <p className="font-semibold text-slate-900">
                  {item.learner_name || `Learner #${item.learner_id}`}
                </p>
                <p className="text-xs text-slate-500">
                  {kind === "ll"
                    ? `Recent scores: ${(item.last_scores || []).join("%, ")}%`
                    : `${item.lessons_done} lessons • ${item.vehicle_kind}`}
                </p>
              </div>
              <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800">
                Ready
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
