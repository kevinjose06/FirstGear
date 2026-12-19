import { useEffect, useState } from "react";
import { RefreshCw, UserX, Wrench } from "lucide-react";
import { api } from "../../shared/api";

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

const STATUS_STYLE = {
  booked: "bg-indigo-100 border-indigo-300 text-indigo-900 hover:bg-indigo-200 cursor-pointer",
  completed: "bg-emerald-100 border-emerald-300 text-emerald-900",
  cancelled: "bg-slate-100 border-slate-200 text-slate-500 line-through",
  cancelled_late: "bg-amber-100 border-amber-300 text-amber-900",
  no_show: "bg-rose-100 border-rose-300 text-rose-900",
};

export default function TimetableBoard() {
  const [targetDate, setTargetDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [board, setBoard] = useState({ instructors: [], vehicles: [], lessons: [] });
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState("");

  // Click-to-move state
  const [editLesson, setEditLesson] = useState(null);
  const [newDate, setNewDate] = useState("");
  const [newTime, setNewTime] = useState("");
  const [newInstId, setNewInstId] = useState("");
  const [newVehId, setNewVehId] = useState("");
  const [moveError, setMoveError] = useState("");
  const [moving, setMoving] = useState(false);

  function load() {
    setLoading(true);
    api
      .get("/scheduling/board", { params: { date: targetDate } })
      .then((res) => setBoard(res.data || { instructors: [], vehicles: [], lessons: [] }))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, [targetDate]);

  function openLessonMove(lesson) {
    if (lesson.status !== "booked") return;
    setEditLesson(lesson);
    setNewDate(lesson.start_at.slice(0, 10));
    setNewTime(lesson.start_at.slice(11, 16));
    setNewInstId(String(lesson.instructor_id));
    setNewVehId(String(lesson.vehicle_id));
    setMoveError("");
  }

  async function submitBoardMove(e) {
    e.preventDefault();
    if (!editLesson || !newDate || !newTime) return;
    setMoving(true);
    setMoveError("");
    try {
      await api.post(`/scheduling/lessons/${editLesson.id}/move`, {
        new_start_at: `${newDate}T${newTime}:00`,
        new_instructor_id: Number(newInstId),
        new_vehicle_id: Number(newVehId),
        reason: "staff_board_move",
      });
      setToast(`Lesson #${editLesson.id} moved to ${newDate} ${newTime}.`);
      setEditLesson(null);
      load();
    } catch (err) {
      setMoveError(err?.response?.data?.detail || "Conflict or invalid slot");
    } finally {
      setMoving(false);
    }
  }

  async function markInstructorSick(inst) {
    setToast("");
    try {
      await api.post(`/fleet/instructors/${inst.id}/leave`, {
        date_from: targetDate,
        date_to: targetDate,
        reason: "sick",
      });
      setToast(`${inst.name} marked sick — affected lessons automatically replanned.`);
      load();
    } catch (err) {
      setToast(err?.response?.data?.detail || "Could not mark instructor sick");
    }
  }

  async function sendVehicleToGarage(veh) {
    setToast("");
    try {
      await api.post(`/fleet/vehicles/${veh.id}/downtime`, {
        date_from: targetDate,
        date_to: targetDate,
        reason: "garage",
      });
      setToast(`${veh.label} sent to garage — affected lessons automatically replanned.`);
      load();
    } catch (err) {
      setToast(err?.response?.data?.detail || "Could not move vehicle to garage");
    }
  }

  const lessonsByInst = {};
  for (const l of board.lessons) {
    if (!lessonsByInst[l.instructor_id]) lessonsByInst[l.instructor_id] = [];
    lessonsByInst[l.instructor_id].push(l);
  }

  return (
    <div className="p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Timetable Board</h1>
          <p className="text-sm text-slate-500">
            Click any booked lesson block to move it, or trigger sick leave / garage downtime for 7 AM replanning.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="date"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
          />
          <button
            onClick={load}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-sm hover:bg-slate-50"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>
      </div>

      {toast && (
        <div className="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-indigo-900 text-sm">
          {toast}
        </div>
      )}

      {/* Vehicle quick bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-3">
        <div className="text-xs font-semibold text-slate-500 uppercase mb-2">Vehicles quick action</div>
        <div className="flex flex-wrap gap-2">
          {board.vehicles.map((v) => (
            <button
              key={v.id}
              onClick={() => sendVehicleToGarage(v)}
              className={`text-xs px-2.5 py-1 rounded-lg border flex items-center gap-1 ${
                v.status === "available"
                  ? "bg-white border-slate-200 text-slate-700 hover:border-amber-400"
                  : "bg-amber-50 border-amber-300 text-amber-800"
              }`}
              title="Send to garage & replan lessons"
            >
              <Wrench className="w-3 h-3" />
              {v.label} ({v.status})
            </button>
          ))}
        </div>
      </div>

      {/* Instructor timetable grid */}
      {loading ? (
        <div className="text-center py-10 text-slate-500 text-sm">Loading timetable…</div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-4 py-2.5 font-semibold text-slate-700 w-56">Instructor</th>
                <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Lessons</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {board.instructors.map((inst) => {
                const instLessons = lessonsByInst[inst.id] || [];
                return (
                  <tr key={inst.id}>
                    <td className="px-4 py-3 align-top">
                      <div className="font-semibold text-slate-900">{inst.name}</div>
                      <div className="text-xs text-slate-500 capitalize">
                        {inst.shift} shift · {inst.skills}
                      </div>
                      <button
                        onClick={() => markInstructorSick(inst)}
                        className="mt-1.5 inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded border border-rose-200 text-rose-600 hover:bg-rose-50"
                      >
                        <UserX className="w-3 h-3" /> Mark sick
                      </button>
                    </td>
                    <td className="px-4 py-3">
                      {instLessons.length === 0 ? (
                        <span className="text-xs text-slate-400">No lessons</span>
                      ) : (
                        <div className="flex flex-wrap gap-2">
                          {instLessons.map((l) => (
                            <button
                              key={l.id}
                              type="button"
                              disabled={l.status !== "booked"}
                              onClick={() => openLessonMove(l)}
                              className={`text-left rounded-lg border px-2.5 py-1.5 text-xs transition ${STATUS_STYLE[l.status] || "bg-slate-100"}`}
                            >
                              <div className="font-semibold">
                                {formatTime(l.start_at)}–{formatTime(l.end_at)}
                              </div>
                              <div>
                                L#{l.learner_id} · V#{l.vehicle_id} · {l.kind}
                              </div>
                            </button>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Click-to-move Modal */}
      {editLesson && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <form onSubmit={submitBoardMove} className="bg-white rounded-2xl w-full max-w-md p-5 space-y-3 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">Move Lesson #{editLesson.id}</h2>
            <p className="text-xs text-slate-500">
              Learner #{editLesson.learner_id} · Currently {formatTime(editLesson.start_at)}–{formatTime(editLesson.end_at)}
            </p>

            {moveError && (
              <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                {moveError}
              </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Date</label>
                <input
                  type="date"
                  required
                  value={newDate}
                  onChange={(e) => setNewDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Start Time</label>
                <input
                  type="time"
                  step="900"
                  required
                  value={newTime}
                  onChange={(e) => setNewTime(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Instructor</label>
              <select
                value={newInstId}
                onChange={(e) => setNewInstId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                {board.instructors.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.name} ({i.shift})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Vehicle</label>
              <select
                value={newVehId}
                onChange={(e) => setNewVehId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                {board.vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label} ({v.kind} · {v.status})
                  </option>
                ))}
              </select>
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setEditLesson(null)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-sm text-slate-700"
              >
                Cancel
              </button>
              <button
                disabled={moving}
                type="submit"
                className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
              >
                {moving ? "Moving…" : "Save Move"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
