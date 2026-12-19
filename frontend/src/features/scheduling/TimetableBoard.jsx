import { useEffect, useState } from "react";
import { RefreshCw, UserX, Wrench, CheckCircle2 } from "lucide-react";
import { api } from "../../shared/api";
import { showToast } from "../../shared/toast";

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

const STATUS_STYLE = {
  booked: "bg-indigo-100 border-[#8A6A2E] text-[#1F2328] hover:bg-indigo-200 cursor-pointer",
  completed: "bg-emerald-100 border-emerald-300 text-emerald-900",
  cancelled: "bg-[#F5F3EE] border-[#D9D5CC] text-slate-500 line-through",
  cancelled_late: "bg-amber-100 border-amber-300 text-amber-900",
  no_show: "bg-[#A32A2A] border-rose-300 text-rose-900",
};

export default function TimetableBoard() {
  const [targetDate, setTargetDate] = useState(() => new Date().toLocaleDateString("en-CA"));
  const [board, setBoard] = useState({ instructors: [], vehicles: [], lessons: [] });
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState("");
  const [selectedVehId, setSelectedVehId] = useState("");
  const [selectedInstId, setSelectedInstId] = useState("with_lessons");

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
      const msg = `${inst.name} marked on leave for ${targetDate} — affected lessons replanned.`;
      setToast(msg);
      showToast(msg, "success");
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
      const msg = `${veh.label} sent to garage for ${targetDate} — affected lessons replanned.`;
      setToast(msg);
      showToast(msg, "success");
      load();
    } catch (err) {
      setToast(err?.response?.data?.detail || "Could not move vehicle to garage");
    }
  }

  async function markVehicleAvailable(veh) {
    setToast("");
    try {
      await api.patch(`/fleet/vehicles/${veh.id}`, { status: "available" });
      const msg = `${veh.label} marked available.`;
      setToast(msg);
      showToast(msg, "success");
      load();
    } catch (err) {
      setToast(err?.response?.data?.detail || "Could not mark vehicle available");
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
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm bg-white"
          />
          <button
            onClick={load}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#CFCABF] bg-white text-sm hover:bg-slate-50"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>
      </div>

      {toast && (
        <div className="p-3 rounded-xl bg-[#F0EEE8] border border-[#D9D5CC] text-[#1F2328] text-sm">
          {toast}
        </div>
      )}

      {/* Compact Vehicle & Instructor selectors */}
      <div className="bg-white rounded border border-[#D9D5CC] p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-xs font-semibold text-[#4B5058] uppercase tracking-wide w-24 shrink-0">Vehicle:</span>
          <select
            value={selectedVehId}
            onChange={(e) => setSelectedVehId(e.target.value)}
            className="flex-1 max-w-md rounded border border-[#CFCABF] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">Select vehicle ({board.vehicles.length})</option>
            {board.vehicles.map((v) => (
              <option key={v.id} value={v.id}>
                {v.label} — {v.status}
              </option>
            ))}
          </select>
          {(() => {
            const selectedVeh = board.vehicles.find((v) => String(v.id) === String(selectedVehId));
            if (selectedVeh && selectedVeh.status !== "available") {
              return (
                <button
                  type="button"
                  onClick={() => markVehicleAvailable(selectedVeh)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#2F6B52] bg-white text-xs font-medium text-[#2F6B52] hover:bg-[#EFECE5] shrink-0"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Mark available
                </button>
              );
            }
            return (
              <button
                type="button"
                disabled={!selectedVeh}
                onClick={() => selectedVeh && sendVehicleToGarage(selectedVeh)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#1F2328] bg-white text-xs font-medium text-[#1F2328] hover:bg-[#EFECE5] disabled:opacity-50 shrink-0"
              >
                <Wrench className="w-3.5 h-3.5" /> Send to garage &amp; replan
              </button>
            );
          })()}
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-[#E7E3DA]">
          <span className="text-xs font-semibold text-[#4B5058] uppercase tracking-wide w-24 shrink-0">Instructor:</span>
          <select
            value={selectedInstId}
            onChange={(e) => setSelectedInstId(e.target.value)}
            className="flex-1 max-w-md rounded border border-[#CFCABF] bg-white px-3 py-1.5 text-sm"
          >
            <option value="with_lessons">
              Instructors with lessons ({board.instructors.filter((i) => (lessonsByInst[i.id] || []).length > 0).length})
            </option>
            {board.instructors.map((i) => (
              <option key={i.id} value={i.id}>
                {i.name} ({i.shift}){i.on_leave ? " — On Leave" : ""} [{(lessonsByInst[i.id] || []).length} lessons]
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Focused Instructor & Lessons View */}
      {loading ? (
        <div className="text-center py-10 text-[#6B7078] text-sm">Loading timetable…</div>
      ) : (
        (() => {
          const visibleInstructors =
            selectedInstId === "with_lessons"
              ? board.instructors.filter((inst) => (lessonsByInst[inst.id] || []).length > 0)
              : board.instructors.filter((inst) => String(inst.id) === String(selectedInstId));

          if (visibleInstructors.length === 0) {
            return (
              <div className="bg-white rounded border border-[#D9D5CC] p-8 text-center text-sm text-[#6B7078]">
                {selectedInstId === "with_lessons"
                  ? "No instructors have lessons on this date. Pick an instructor from the dropdown above to inspect or mark leave."
                  : "No lessons found for this instructor."}
              </div>
            );
          }

          return (
            <div className="bg-white rounded border border-[#D9D5CC] overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F0EEE8] border-b border-[#D9D5CC]">
                  <tr>
                    <th className="text-left px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-[#4B5058] w-64">Instructor</th>
                    <th className="text-left px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-[#4B5058]">Lessons</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E7E3DA]">
                  {visibleInstructors.map((inst) => {
                    const instLessons = lessonsByInst[inst.id] || [];
                    return (
                      <tr key={inst.id}>
                        <td className="px-4 py-3 align-top">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-[#1A1D21]">{inst.name}</span>
                            {inst.on_leave && (
                              <span className="px-1.5 py-0.5 rounded-sm border border-[#B45309] text-[#B45309] text-[10px] font-medium">
                                On Leave
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-[#6B7078] capitalize">
                            {inst.shift} shift · {inst.skills}
                          </div>
                          {!inst.on_leave && (
                            <button
                              onClick={() => markInstructorSick(inst)}
                              className="mt-1.5 inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded border border-[#A32A2A] text-[#A32A2A] hover:bg-[#EFECE5]"
                            >
                              <UserX className="w-3 h-3" /> Mark sick
                            </button>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {instLessons.length === 0 ? (
                            <span className="text-xs text-[#8B857A]">No lessons scheduled on {targetDate}</span>
                          ) : (
                            <div className="flex flex-wrap gap-2">
                              {instLessons.map((l) => (
                                <button
                                  key={l.id}
                                  type="button"
                                  disabled={l.status !== "booked"}
                                  onClick={() => openLessonMove(l)}
                                  className={`text-left rounded border px-2.5 py-1.5 text-xs transition ${STATUS_STYLE[l.status] || "bg-[#F5F3EE]"}`}
                                >
                                  <div className="font-semibold tabular-nums">
                                    {formatTime(l.start_at)}–{formatTime(l.end_at)} ({l.duration_min}m)
                                  </div>
                                  <div>
                                    Learner #{l.learner_id} · {board.vehicles.find((v) => v.id === l.vehicle_id)?.label || `Vehicle #${l.vehicle_id}`} · {l.kind}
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
          );
        })()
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
              <div className="p-2.5 rounded-lg bg-white border border-[#A32A2A] text-[#A32A2A] text-xs">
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
                  className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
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
                  className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Instructor</label>
              <select
                value={newInstId}
                onChange={(e) => setNewInstId(e.target.value)}
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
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
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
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
                className="px-4 py-2 rounded-lg border border-[#CFCABF] text-sm text-slate-700"
              >
                Cancel
              </button>
              <button
                disabled={moving}
                type="submit"
                className="px-4 py-2 rounded-lg bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650] disabled:opacity-50"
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
