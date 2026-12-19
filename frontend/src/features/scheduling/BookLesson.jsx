import { useEffect, useMemo, useState } from "react";
import { Calendar, Clock, MapPin, AlertTriangle, CheckCircle2 } from "lucide-react";
import { api } from "../../shared/api";

function nextSevenDays() {
  const days = [];
  const base = new Date();
  for (let i = 0; i < 7; i++) {
    const d = new Date(base);
    d.setDate(base.getDate() + i);
    days.push({
      iso: d.toISOString().slice(0, 10),
      weekday: d.toLocaleDateString("en-IN", { weekday: "short" }),
      dayNum: d.getDate(),
      month: d.toLocaleDateString("en-IN", { month: "short" }),
    });
  }
  return days;
}

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
}

export default function BookLesson({ learnerIdProp, enrollmentIdProp }) {
  const days = useMemo(() => nextSevenDays(), []);
  const storedUser = useMemo(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  }, []);

  const learnerId = learnerIdProp ?? storedUser.learner_id ?? 1;
  const enrollmentId = enrollmentIdProp ?? storedUser.enrollment_id ?? null;

  const [selectedDate, setSelectedDate] = useState(days[1]?.iso || days[0].iso);
  const [kind, setKind] = useState("car");
  const [pickup, setPickup] = useState(false);
  const [femaleOnly, setFemaleOnly] = useState(false);
  const [slots, setSlots] = useState([]);
  const [balance, setBalance] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [confirmOpt, setConfirmOpt] = useState(null);
  const [booking, setBooking] = useState(false);
  const [successMsg, setSuccessMsg] = useState("");

  useEffect(() => {
    if (!enrollmentId) return;
    api
      .get(`/scheduling/balance/${enrollmentId}`)
      .then((res) => setBalance(res.data))
      .catch(() => setBalance(null));
  }, [enrollmentId, successMsg]);

  useEffect(() => {
    setLoading(true);
    setError("");
    const params = {
      date: selectedDate,
      kind,
      learner_id: learnerId,
      pickup,
    };
    if (femaleOnly) params.instructor_gender = "female";

    api
      .get("/scheduling/slots", { params })
      .then((res) => setSlots(res.data || []))
      .catch((err) => setError(err?.response?.data?.detail || "Could not load free slots"))
      .finally(() => setLoading(false));
  }, [selectedDate, kind, learnerId, pickup, femaleOnly, successMsg]);

  async function handleConfirm() {
    if (!confirmOpt) return;
    setBooking(true);
    setError("");
    try {
      const res = await api.post("/scheduling/lessons", {
        learner_id: learnerId,
        enrollment_id: enrollmentId,
        instructor_id: confirmOpt.instructor.id,
        vehicle_id: confirmOpt.instructor.vehicle_id,
        kind: kind === "trial" ? "trial" : kind === "refresher" ? "refresher" : "regular",
        start_at: confirmOpt.start,
        pickup,
      });
      setSuccessMsg(
        `Lesson booked for ${formatTime(res.data.start_at)} with ${confirmOpt.instructor.name} (${confirmOpt.instructor.vehicle_label})`
      );
      setConfirmOpt(null);
    } catch (err) {
      setError(err?.response?.data?.detail || "Booking failed. Please choose another slot.");
    } finally {
      setBooking(false);
    }
  }

  const isExtraWarning = balance && balance.lessons_remaining <= 0 && kind !== "trial";

  return (
    <div className="max-w-2xl mx-auto p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Book a Lesson</h1>
          <p className="text-sm text-slate-500">Pick a date, filters, and an open time slot.</p>
        </div>
        {balance && (
          <div className="text-right bg-indigo-50 border border-indigo-100 rounded-xl px-3 py-2">
            <div className="text-xs text-indigo-700 font-medium">Lessons left</div>
            <div className="text-lg font-bold text-indigo-900">
              {balance.lessons_remaining} <span className="text-xs font-normal">/ {balance.lessons_total}</span>
            </div>
          </div>
        )}
      </div>

      {successMsg && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {isExtraWarning && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>
            Course lessons used or booked. This booking will be charged ₹{balance.extra_lesson_price || 450} as an extra lesson.
          </span>
        </div>
      )}

      {/* Date strip */}
      <div className="flex gap-2 overflow-x-auto pb-1">
        {days.map((d) => {
          const active = d.iso === selectedDate;
          return (
            <button
              key={d.iso}
              onClick={() => setSelectedDate(d.iso)}
              className={`min-w-[68px] rounded-xl border px-3 py-2 text-center transition ${
                active
                  ? "bg-indigo-600 text-white border-indigo-600 shadow-sm"
                  : "bg-white text-slate-700 border-slate-200 hover:border-indigo-300"
              }`}
            >
              <div className="text-[11px] uppercase opacity-80">{d.weekday}</div>
              <div className="text-lg font-bold leading-tight">{d.dayNum}</div>
              <div className="text-[11px] opacity-80">{d.month}</div>
            </button>
          );
        })}
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-3 flex flex-wrap gap-3 items-center">
        <select
          value={kind}
          onChange={(e) => setKind(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
        >
          <option value="car">Car (45 min)</option>
          <option value="scooter">Scooter (30 min)</option>
          <option value="refresher">Refresher (60 min)</option>
          <option value="trial">Trial (30 min)</option>
        </select>

        <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={femaleOnly}
            onChange={(e) => setFemaleOnly(e.target.checked)}
            className="rounded text-indigo-600"
          />
          Woman instructor
        </label>

        <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={pickup}
            onChange={(e) => setPickup(e.target.checked)}
            className="rounded text-indigo-600"
          />
          <MapPin className="w-3.5 h-3.5 text-slate-400" />
          Home pick-up (+15m buffer)
        </label>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">{error}</div>
      )}

      {/* Slot list */}
      {loading ? (
        <div className="text-center py-10 text-slate-500 text-sm">Finding open slots…</div>
      ) : slots.length === 0 ? (
        <div className="text-center py-10 bg-white rounded-xl border border-dashed border-slate-300 text-slate-500 text-sm">
          No free slots match your filters on this date.
        </div>
      ) : (
        <div className="space-y-2">
          {slots.map((slot) => (
            <div key={slot.start} className="bg-white rounded-xl border border-slate-200 p-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 mb-2">
                <Clock className="w-4 h-4 text-indigo-600" />
                {formatTime(slot.start)} – {formatTime(slot.end)}
                <span className="text-xs font-normal text-slate-400">({slot.duration_min} min)</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {slot.instructors.map((inst) => (
                  <button
                    key={`${slot.start}-${inst.id}`}
                    onClick={() => setConfirmOpt({ ...slot, instructor: inst })}
                    className="text-left rounded-lg border border-slate-200 hover:border-indigo-500 hover:bg-indigo-50 px-3 py-1.5 text-xs transition"
                  >
                    <div className="font-medium text-slate-800">{inst.name}</div>
                    <div className="text-slate-500">{inst.vehicle_label}</div>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Confirm modal */}
      {confirmOpt && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-end sm:items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-md p-5 space-y-4 shadow-xl">
            <div className="flex items-center gap-2">
              <Calendar className="w-5 h-5 text-indigo-600" />
              <h2 className="text-lg font-bold text-slate-900">Confirm Lesson</h2>
            </div>
            <div className="text-sm text-slate-700 space-y-1">
              <p><strong>Date:</strong> {selectedDate}</p>
              <p><strong>Time:</strong> {formatTime(confirmOpt.start)} – {formatTime(confirmOpt.end)}</p>
              <p><strong>Instructor:</strong> {confirmOpt.instructor.name}</p>
              <p><strong>Vehicle:</strong> {confirmOpt.instructor.vehicle_label}</p>
              <p><strong>Home pick-up:</strong> {pickup ? "Yes (15 min buffer)" : "No"}</p>
            </div>
            {isExtraWarning && (
              <div className="text-xs bg-amber-50 border border-amber-200 text-amber-800 rounded-lg p-2.5">
                You have used or booked all course lessons. This extra lesson costs ₹{balance.extra_lesson_price || 450}.
              </div>
            )}
            <p className="text-xs text-slate-500">
              Free changes or cancellations up to 3 hours before start.
            </p>
            <div className="flex gap-2 justify-end">
              <button
                onClick={() => setConfirmOpt(null)}
                className="px-4 py-2 rounded-lg border border-slate-300 text-sm text-slate-700"
              >
                Cancel
              </button>
              <button
                disabled={booking}
                onClick={handleConfirm}
                className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
              >
                {booking ? "Booking…" : "Confirm Booking"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
