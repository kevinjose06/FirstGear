import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Calendar, Clock, MapPin, AlertTriangle, CheckCircle2, ListPlus } from "lucide-react";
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
  const [searchParams] = useSearchParams();
  const days = useMemo(() => nextSevenDays(), []);
  const storedUser = useMemo(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  }, []);

  const paramLearnerId = searchParams.get("learner_id") ? Number(searchParams.get("learner_id")) : null;
  const paramEnrollmentId = searchParams.get("enrollment_id") ? Number(searchParams.get("enrollment_id")) : null;
  const paramKind = searchParams.get("kind");

  const isStaff = ["staff", "owner"].includes(storedUser.role);
  const [staffLearners, setStaffLearners] = useState([]);
  const [learnerId, setLearnerId] = useState(learnerIdProp ?? paramLearnerId ?? storedUser.learner_id ?? 1);
  const [enrollmentId, setEnrollmentId] = useState(enrollmentIdProp ?? paramEnrollmentId ?? storedUser.enrollment_id ?? null);

  const [selectedDate, setSelectedDate] = useState(days[1]?.iso || days[0].iso);
  const [kind, setKind] = useState(paramKind || "car");
  const [pickup, setPickup] = useState(false);
  const [pickupAddress, setPickupAddress] = useState("");
  const [femaleOnly, setFemaleOnly] = useState(false);
  const [slots, setSlots] = useState([]);
  const [balance, setBalance] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [confirmOpt, setConfirmOpt] = useState(null);
  const [booking, setBooking] = useState(false);
  const [successMsg, setSuccessMsg] = useState("");
  const [waitlistPriority, setWaitlistPriority] = useState("high");

  useEffect(() => {
    if (!isStaff) return;
    api.get("/learners/learners/search?q=").then((r) => setStaffLearners(r.data || [])).catch(() => {});
  }, [isStaff]);

  useEffect(() => {
    if (paramEnrollmentId) {
      setEnrollmentId(paramEnrollmentId);
      return;
    }
    api
      .get(`/learners/enrollments?learner_id=${learnerId}`)
      .then((r) => {
        const active = (r.data || []).find((e) => e.status === "active") || (r.data || [])[0];
        setEnrollmentId(active ? active.id : null);
      })
      .catch(() => setEnrollmentId(null));
  }, [learnerId, paramEnrollmentId]);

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
        pickup_address: pickup && pickupAddress.trim() ? pickupAddress.trim() : null,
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

  async function handleJoinWaitlist() {
    setError("");
    try {
      await api.post("/platform/waitlist", {
        learner_id: learnerId,
        enrollment_id: enrollmentId,
        preferred_date: selectedDate,
        preferred_slot: "morning",
        vehicle_kind: kind === "scooter" ? "scooter" : "car",
        instructor_gender: femaleOnly ? "female" : null,
        pickup_required: pickup,
        priority_label: waitlistPriority,
        notes: `Requested via Book Lesson (${kind})`,
      });
      setSuccessMsg(`Added to Priority Waitlist (${waitlistPriority}) for ${selectedDate}. Staff will notify you as soon as a slot opens.`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not join waitlist");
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
          <div className="text-right bg-[#F0EEE8] border border-[#D9D5CC] rounded-xl px-3 py-2">
            <div className="text-xs text-[#8A6A2E] font-medium">Lessons left</div>
            <div className="text-lg font-bold text-[#1F2328]">
              {balance.lessons_remaining} <span className="text-xs font-normal">/ {balance.lessons_total}</span>
            </div>
          </div>
        )}
      </div>

      {isStaff && staffLearners.length > 0 && (
        <div className="bg-white rounded-xl border border-[#D9D5CC] p-3 flex items-center justify-between gap-3">
          <span className="text-xs font-semibold text-slate-600 uppercase">Booking for Learner:</span>
          <select
            value={learnerId}
            onChange={(e) => setLearnerId(Number(e.target.value))}
            className="flex-1 rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm bg-white"
          >
            {staffLearners.map((l) => (
              <option key={l.id} value={l.id}>
                {l.code} — {l.name} ({l.phone}) [{l.status}]
              </option>
            ))}
          </select>
        </div>
      )}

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
                  ? "bg-[#1F2328] text-white border-[#1F2328] shadow-sm"
                  : "bg-white text-slate-700 border-[#D9D5CC] hover:border-[#8A6A2E]"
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
      <div className="bg-white rounded-xl border border-[#D9D5CC] p-3 flex flex-wrap gap-3 items-center">
        <select
          value={kind}
          onChange={(e) => setKind(e.target.value)}
          className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm bg-white"
        >
          <option value="car">Car (60 min / 1 hr)</option>
          <option value="scooter">Scooter (60 min / 1 hr)</option>
          <option value="refresher">Refresher (60 min / 1 hr)</option>
          <option value="trial">Trial (30 min)</option>
        </select>

        <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={femaleOnly}
            onChange={(e) => setFemaleOnly(e.target.checked)}
            className="rounded text-[#8A6A2E]"
          />
          Woman instructor
        </label>

        <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={pickup}
            onChange={(e) => setPickup(e.target.checked)}
            className="rounded text-[#8A6A2E]"
          />
          <MapPin className="w-3.5 h-3.5 text-slate-400" />
          Distant pick-up (+15m instructor gap)
        </label>

        {pickup && (
          <input
            value={pickupAddress}
            onChange={(e) => setPickupAddress(e.target.value)}
            placeholder="Notify instructor: pick-up landmark / address..."
            className="w-full rounded border border-[#CFCABF] px-3 py-1.5 text-xs bg-white"
          />
        )}

        <div className="ml-auto flex items-center gap-1.5">
          <select
            value={waitlistPriority}
            onChange={(e) => setWaitlistPriority(e.target.value)}
            className="rounded-lg border border-[#CFCABF] px-2 py-1 text-xs bg-white"
          >
            <option value="normal">Normal Priority</option>
            <option value="high">High Priority</option>
            <option value="rto_urgent">RTO Urgent</option>
          </select>
          <button
            type="button"
            onClick={handleJoinWaitlist}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-amber-50 border border-amber-300 text-amber-800 text-xs font-medium hover:bg-amber-100"
          >
            <ListPlus className="w-3.5 h-3.5" /> Join Waitlist
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-white border border-[#A32A2A] text-[#A32A2A] text-sm">{error}</div>
      )}

      {/* Slot list */}
      {loading ? (
        <div className="text-center py-10 text-slate-500 text-sm">Finding open slots…</div>
      ) : slots.length === 0 ? (
        <div className="text-center py-10 bg-white rounded-xl border border-dashed border-[#CFCABF] text-slate-500 text-sm">
          No free slots match your filters on this date.
        </div>
      ) : (
        <div className="space-y-2">
          {slots.map((slot) => (
            <div key={slot.start} className="bg-white rounded-xl border border-[#D9D5CC] p-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 mb-2">
                <Clock className="w-4 h-4 text-[#8A6A2E]" />
                {formatTime(slot.start)} – {formatTime(slot.end)}
                <span className="text-xs font-normal text-slate-400">({slot.duration_min} min)</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {slot.instructors.map((inst) => (
                  <button
                    key={`${slot.start}-${inst.id}`}
                    onClick={() => setConfirmOpt({ ...slot, instructor: inst })}
                    className="text-left rounded-lg border border-[#D9D5CC] hover:border-[#8A6A2E] hover:bg-[#F0EEE8] px-3 py-1.5 text-xs transition"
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
              <Calendar className="w-5 h-5 text-[#8A6A2E]" />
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
                className="px-4 py-2 rounded-lg border border-[#CFCABF] text-sm text-slate-700"
              >
                Cancel
              </button>
              <button
                disabled={booking}
                onClick={handleConfirm}
                className="px-4 py-2 rounded-lg bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650] disabled:opacity-50"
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
