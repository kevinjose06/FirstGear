import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, ArrowRightLeft, CalendarClock, Clock, XCircle } from "lucide-react";
import { api } from "../../shared/api";

function formatDT(iso) {
  const d = new Date(iso);
  return `${d.toLocaleDateString("en-IN", { day: "numeric", month: "short" })} · ${d.toLocaleTimeString(
    "en-IN",
    { hour: "2-digit", minute: "2-digit", hour12: true }
  )}`;
}

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
}

function isWithinThreeHours(startIso) {
  const diffMs = new Date(startIso).getTime() - Date.now();
  return diffMs < 3 * 60 * 60 * 1000;
}

const STATUS_BADGE = {
  booked: "bg-indigo-100 text-indigo-800",
  completed: "bg-emerald-100 text-emerald-800",
  cancelled: "bg-slate-100 text-slate-600",
  cancelled_late: "bg-amber-100 text-amber-800",
  no_show: "bg-rose-100 text-rose-800",
};

export default function MyLessons() {
  const storedUser = useMemo(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  }, []);
  const learnerId = storedUser.learner_id ?? 1;
  const enrollmentId = storedUser.enrollment_id ?? null;

  const [lessons, setLessons] = useState([]);
  const [balance, setBalance] = useState(null);
  const [loading, setLoading] = useState(true);

  const [cancelTarget, setCancelTarget] = useState(null);
  const [cancelReason, setCancelReason] = useState("");
  const [busy, setBusy] = useState(false);

  const [moveTarget, setMoveTarget] = useState(null);
  const [moveDate, setMoveDate] = useState("");
  const [moveSlots, setMoveSlots] = useState([]);
  const [moveSlotsLoading, setMoveSlotsLoading] = useState(false);
  const [selectedMoveOpt, setSelectedMoveOpt] = useState(null);
  const [moveError, setMoveError] = useState("");

  function refresh() {
    setLoading(true);
    api
      .get("/scheduling/lessons", { params: { learner_id: learnerId } })
      .then((res) => setLessons(res.data || []))
      .finally(() => setLoading(false));

    if (enrollmentId) {
      api
        .get(`/scheduling/balance/${enrollmentId}`)
        .then((res) => setBalance(res.data))
        .catch(() => setBalance(null));
    }
  }

  useEffect(() => {
    refresh();
  }, [learnerId, enrollmentId]);

  useEffect(() => {
    if (!moveTarget || !moveDate) return;
    setMoveSlotsLoading(true);
    setMoveError("");
    setSelectedMoveOpt(null);
    api
      .get("/scheduling/slots", {
        params: {
          date: moveDate,
          kind: moveTarget.kind === "regular" ? "car" : moveTarget.kind,
          learner_id: learnerId,
          pickup: moveTarget.pickup,
        },
      })
      .then((res) => setMoveSlots(res.data || []))
      .catch((err) => setMoveError(err?.response?.data?.detail || "Could not load free slots"))
      .finally(() => setMoveSlotsLoading(false));
  }, [moveTarget, moveDate, learnerId]);

  function openMoveModal(lesson) {
    setMoveTarget(lesson);
    setMoveDate(lesson.start_at.slice(0, 10));
    setMoveSlots([]);
    setSelectedMoveOpt(null);
    setMoveError("");
  }

  async function confirmMove() {
    if (!moveTarget || !selectedMoveOpt) return;
    setBusy(true);
    setMoveError("");
    try {
      await api.post(`/scheduling/lessons/${moveTarget.id}/move`, {
        new_start_at: selectedMoveOpt.start,
        new_instructor_id: selectedMoveOpt.instructor.id,
        new_vehicle_id: selectedMoveOpt.instructor.vehicle_id,
        reason: "learner_request",
      });
      setMoveTarget(null);
      refresh();
    } catch (err) {
      setMoveError(err?.response?.data?.detail || "Could not move lesson");
    } finally {
      setBusy(false);
    }
  }

  async function confirmCancel() {
    if (!cancelTarget) return;
    setBusy(true);
    try {
      await api.post(`/scheduling/lessons/${cancelTarget.id}/cancel`, {
        reason: cancelReason || "learner_cancelled",
      });
      setCancelTarget(null);
      setCancelReason("");
      refresh();
    } finally {
      setBusy(false);
    }
  }

  const used = balance?.lessons_used ?? lessons.filter((l) => l.status === "completed").length;
  const total = balance?.lessons_total ?? 20;
  const pct = total > 0 ? Math.min(100, Math.round((used / total) * 100)) : 0;

  return (
    <div className="max-w-2xl mx-auto p-4 space-y-4">
      {/* Countdown ring */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex items-center gap-4">
        <div
          className="w-16 h-16 rounded-full flex items-center justify-center shrink-0"
          style={{
            background: `conic-gradient(#4f46e5 ${pct}%, #e2e8f0 ${pct}%)`,
          }}
        >
          <div className="w-12 h-12 rounded-full bg-white flex flex-col items-center justify-center">
            <span className="text-sm font-bold text-slate-900">{used}</span>
            <span className="text-[10px] text-slate-400">of {total}</span>
          </div>
        </div>
        <div>
          <h1 className="text-lg font-bold text-slate-900">My Lessons</h1>
          <p className="text-sm text-slate-600">
            {used} of {total} lessons completed
            {balance ? ` · ${balance.lessons_remaining} left to book` : ""}
          </p>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-8 text-slate-500 text-sm">Loading lessons…</div>
      ) : lessons.length === 0 ? (
        <div className="text-center py-8 bg-white rounded-xl border border-dashed border-slate-300 text-slate-500 text-sm">
          No lessons yet. Head to Book lesson to schedule your first slot.
        </div>
      ) : (
        <div className="space-y-2">
          {lessons.map((l) => (
            <div
              key={l.id}
              className="bg-white rounded-xl border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3"
            >
              <div>
                <div className="flex items-center gap-2">
                  <CalendarClock className="w-4 h-4 text-indigo-600" />
                  <span className="font-semibold text-sm text-slate-900">{formatDT(l.start_at)}</span>
                  <span className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${STATUS_BADGE[l.status] || "bg-slate-100"}`}>
                    {l.status.replace("_", " ")}
                  </span>
                  {l.is_extra && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
                      Extra ₹450
                    </span>
                  )}
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  Lesson #{l.lesson_no || l.id} · {l.kind} · {l.duration_min} min
                  {l.pickup ? " · Home pick-up" : ""}
                </div>
              </div>
              {l.status === "booked" && (
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => openMoveModal(l)}
                    className="text-xs px-3 py-1.5 rounded-lg border border-indigo-200 text-indigo-600 hover:bg-indigo-50 flex items-center gap-1"
                  >
                    <ArrowRightLeft className="w-3.5 h-3.5" />
                    Move
                  </button>
                  <button
                    onClick={() => setCancelTarget(l)}
                    className="text-xs px-3 py-1.5 rounded-lg border border-rose-200 text-rose-600 hover:bg-rose-50 flex items-center gap-1"
                  >
                    <XCircle className="w-3.5 h-3.5" />
                    Cancel
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Move Lesson Modal */}
      {moveTarget && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-end sm:items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-md p-5 space-y-3 shadow-xl max-h-[85vh] overflow-y-auto">
            <h2 className="text-lg font-bold text-slate-900">Move Lesson</h2>
            <p className="text-xs text-slate-500">Current: {formatDT(moveTarget.start_at)}</p>

            {isWithinThreeHours(moveTarget.start_at) && (
              <div className="flex items-start gap-2 p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  Your lesson starts in under 3 hours — moving late may count under school policy.
                </span>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">New Date</label>
              <input
                type="date"
                value={moveDate}
                onChange={(e) => setMoveDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            {moveError && (
              <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                {moveError}
              </div>
            )}

            <div className="space-y-2 max-h-52 overflow-y-auto">
              {moveSlotsLoading ? (
                <div className="text-xs text-slate-500 py-4 text-center">Loading free slots…</div>
              ) : moveSlots.length === 0 ? (
                <div className="text-xs text-slate-400 py-4 text-center">No free slots on this date.</div>
              ) : (
                moveSlots.map((slot) => (
                  <div key={slot.start} className="rounded-lg border border-slate-200 p-2">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800 mb-1.5">
                      <Clock className="w-3.5 h-3.5 text-indigo-600" />
                      {formatTime(slot.start)} – {formatTime(slot.end)}
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {slot.instructors.map((inst) => {
                        const isSel =
                          selectedMoveOpt?.start === slot.start && selectedMoveOpt?.instructor?.id === inst.id;
                        return (
                          <button
                            key={`${slot.start}-${inst.id}`}
                            type="button"
                            onClick={() => setSelectedMoveOpt({ start: slot.start, instructor: inst })}
                            className={`text-[11px] px-2.5 py-1 rounded border transition ${
                              isSel
                                ? "bg-indigo-600 text-white border-indigo-600"
                                : "bg-white text-slate-700 border-slate-200 hover:border-indigo-400"
                            }`}
                          >
                            {inst.name} ({inst.vehicle_label})
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                onClick={() => setMoveTarget(null)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-sm text-slate-700"
              >
                Close
              </button>
              <button
                disabled={busy || !selectedMoveOpt}
                onClick={confirmMove}
                className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
              >
                {busy ? "Moving…" : "Confirm Move"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Cancel Lesson Modal */}
      {cancelTarget && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-end sm:items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-md p-5 space-y-3 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">Cancel Lesson?</h2>
            <p className="text-sm text-slate-600">{formatDT(cancelTarget.start_at)}</p>

            {isWithinThreeHours(cancelTarget.start_at) && (
              <div className="flex items-start gap-2 p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  This lesson starts in less than 3 hours. Cancelling now <strong>counts as used</strong> under the 3-hour rule.
                </span>
              </div>
            )}

            <input
              type="text"
              placeholder="Reason (optional)"
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />

            <div className="flex justify-end gap-2">
              <button
                onClick={() => setCancelTarget(null)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-sm text-slate-700"
              >
                Keep Lesson
              </button>
              <button
                disabled={busy}
                onClick={confirmCancel}
                className="px-4 py-2 rounded-lg bg-rose-600 text-white text-sm font-medium hover:bg-rose-700 disabled:opacity-50"
              >
                {busy ? "Cancelling…" : "Confirm Cancel"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
