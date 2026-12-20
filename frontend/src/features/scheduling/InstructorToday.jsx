import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Phone, MapPin, UserX } from "lucide-react";
import { api } from "../../shared/api";

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
}

export default function InstructorToday() {
  const navigate = useNavigate();
  const [lessons, setLessons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  function load() {
    setLoading(true);
    api
      .get("/scheduling/instructor/today")
      .then((res) => setLessons(res.data || []))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function markComplete(lesson) {
    setBusyId(lesson.id);
    try {
      await api.post(`/scheduling/lessons/${lesson.id}/complete`);
      // Navigate to Dev 3's notes screen if present, else reload
      navigate(`/instructor/lesson/${lesson.id}/note`);
    } catch {
      load();
    } finally {
      setBusyId(null);
    }
  }

  async function markNoShow(lesson) {
    setBusyId(lesson.id);
    try {
      await api.post(`/scheduling/lessons/${lesson.id}/no-show`);
      load();
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="max-w-xl mx-auto p-4 space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Today&apos;s Lessons</h1>
        <p className="text-sm text-slate-500">Tap Complete when finished to record skill notes.</p>
      </div>

      {loading ? (
        <div className="text-center py-8 text-slate-500 text-sm">Loading schedule…</div>
      ) : lessons.length === 0 ? (
        <div className="text-center py-10 bg-white rounded-xl border border-dashed border-[#CFCABF] text-slate-500 text-sm">
          No lessons assigned today.
        </div>
      ) : (
        <div className="space-y-3">
          {lessons.map((l) => (
            <div key={l.id} className="bg-white rounded-2xl border border-[#D9D5CC] p-4 space-y-3 shadow-sm">
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-lg font-bold text-slate-900">
                    {formatTime(l.start_at)} – {formatTime(l.end_at)}
                  </div>
                  <div className="text-sm text-slate-600">
                    Learner #{l.learner_id} · Vehicle #{l.vehicle_id} · {l.kind}
                  </div>
                </div>
                <span className="text-xs px-2.5 py-1 rounded-full bg-[#F5F3EE] text-slate-700 font-medium">
                  {l.status.replace("_", " ")}
                </span>
              </div>

              {l.pickup && (
                <div className="flex items-center gap-2 text-xs text-slate-600 bg-slate-50 rounded-lg p-2">
                  <MapPin className="w-3.5 h-3.5 text-[#8A6A2E] shrink-0" />
                  <span>{l.pickup_address || "Home pick-up requested"}</span>
                </div>
              )}

              <div className="flex gap-2">
                <a
                  href={`tel:`}
                  className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-xl border border-[#D9D5CC] text-sm font-medium text-slate-700"
                >
                  <Phone className="w-4 h-4" /> Call
                </a>
                {l.pickup && l.pickup_address && (
                  <a
                    href={`https://maps.google.com/?q=${encodeURIComponent(l.pickup_address)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-xl border border-[#D9D5CC] text-sm font-medium text-slate-700"
                  >
                    <MapPin className="w-4 h-4" /> Map
                  </a>
                )}
              </div>

              {l.status === "booked" && (
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <button
                    disabled={busyId === l.id}
                    onClick={() => markComplete(l)}
                    className="flex items-center justify-center gap-1.5 py-3 rounded-xl bg-emerald-600 text-white text-sm font-semibold hover:bg-emerald-700 disabled:opacity-50"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    Complete
                  </button>
                  <button
                    disabled={busyId === l.id}
                    onClick={() => markNoShow(l)}
                    className="flex items-center justify-center gap-1.5 py-3 rounded-xl bg-white border border-[#A32A2A] text-[#A32A2A] text-sm font-semibold hover:bg-[#A32A2A] disabled:opacity-50"
                  >
                    <UserX className="w-4 h-4" />
                    No-show
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
