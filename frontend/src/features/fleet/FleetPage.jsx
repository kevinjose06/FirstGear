import { useEffect, useState } from "react";
import { AlertTriangle, Car, Plus, Search, UserCheck, Wrench, CheckCircle2 } from "lucide-react";
import { api } from "../../shared/api";

const TABS = [
  { id: "instructors", label: "Instructors", icon: UserCheck },
  { id: "vehicles", label: "Vehicles", icon: Car },
  { id: "breakdowns", label: "Breakdowns", icon: Wrench },
  { id: "fines", label: "Fines & Tracing", icon: AlertTriangle },
];

const STATUS_BADGE = {
  available: "bg-emerald-100 text-emerald-800",
  garage: "bg-amber-100 text-amber-800",
  breakdown: "bg-[#A32A2A] text-white",
  open: "bg-[#A32A2A] text-white",
  resolved: "bg-emerald-100 text-emerald-800",
  paid: "bg-emerald-100 text-emerald-800",
  contested: "bg-amber-100 text-amber-800",
};

export default function FleetPage() {
  const [tab, setTab] = useState("instructors");
  const [instructors, setInstructors] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [breakdowns, setBreakdowns] = useState([]);
  const [stats, setStats] = useState([]);
  const [fines, setFines] = useState([]);
  const [toast, setToast] = useState("");

  // Add Instructor form
  const [instForm, setInstForm] = useState({
    name: "",
    phone: "",
    gender: "female",
    shift: "full",
    skills: "car",
    hourly_pay: "250",
  });

  // Add Vehicle form
  const [vehForm, setVehForm] = useState({
    label: "",
    reg_no: "",
    kind: "car",
    model: "",
    dual_control: true,
    odometer: "0",
  });

  // Breakdown form
  const [bdVehicleId, setBdVehicleId] = useState("");
  const [bdDesc, setBdDesc] = useState("");

  // Add Fine form
  const [fineForm, setFineForm] = useState({
    vehicle_id: "",
    challan_no: "",
    amount: "1000",
    offence: "",
    offence_at: "",
  });

  function loadAll() {
    api.get("/fleet/instructors").then((r) => setInstructors(r.data || []));
    api.get("/fleet/vehicles").then((r) => setVehicles(r.data || []));
    api.get("/fleet/breakdowns").then((r) => setBreakdowns(r.data || []));
    api.get("/fleet/breakdowns/stats").then((r) => setStats(r.data || []));
    api.get("/fleet/fines").then((r) => setFines(r.data || []));
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleAddInstructor(e) {
    e.preventDefault();
    await api.post("/fleet/instructors", {
      ...instForm,
      hourly_pay: Number(instForm.hourly_pay || 250),
    });
    setToast(`Added instructor ${instForm.name}.`);
    setInstForm({ name: "", phone: "", gender: "female", shift: "full", skills: "car", hourly_pay: "250" });
    loadAll();
  }

  async function handleAddVehicle(e) {
    e.preventDefault();
    await api.post("/fleet/vehicles", {
      ...vehForm,
      odometer: Number(vehForm.odometer || 0),
    });
    setToast(`Added vehicle ${vehForm.label}.`);
    setVehForm({ label: "", reg_no: "", kind: "car", model: "", dual_control: true, odometer: "0" });
    loadAll();
  }

  async function handleAddFine(e) {
    e.preventDefault();
    await api.post("/fleet/fines", {
      vehicle_id: Number(fineForm.vehicle_id),
      challan_no: fineForm.challan_no.trim(),
      amount: Number(fineForm.amount),
      offence: fineForm.offence.trim(),
      offence_at: fineForm.offence_at.length === 16 ? `${fineForm.offence_at}:00` : fineForm.offence_at,
    });
    setToast(`Added challan ${fineForm.challan_no}.`);
    setFineForm({ vehicle_id: "", challan_no: "", amount: "1000", offence: "", offence_at: "" });
    loadAll();
  }

  async function markSick(inst) {
    const today = new Date().toLocaleDateString("en-CA");
    await api.post(`/fleet/instructors/${inst.id}/leave`, {
      date_from: today,
      date_to: today,
      reason: "sick",
    });
    setToast(`${inst.name} marked sick for today; lessons replanned.`);
    loadAll();
  }

  async function sendToGarage(veh) {
    const today = new Date().toLocaleDateString("en-CA");
    await api.post(`/fleet/vehicles/${veh.id}/downtime`, {
      date_from: today,
      date_to: today,
      reason: "garage",
    });
    setToast(`${veh.label} sent to garage; lessons replanned.`);
    loadAll();
  }

  async function markAvailable(veh) {
    await api.patch(`/fleet/vehicles/${veh.id}`, { status: "available" });
    setToast(`${veh.label} marked available.`);
    loadAll();
  }

  async function handleReportBreakdown(e) {
    e.preventDefault();
    if (!bdVehicleId || !bdDesc.trim()) return;
    await api.post("/fleet/breakdowns", {
      vehicle_id: Number(bdVehicleId),
      description: bdDesc.trim(),
    });
    setBdDesc("");
    setToast("Breakdown reported and affected lessons replanned.");
    loadAll();
  }

  async function resolveBreakdown(id) {
    await api.patch(`/fleet/breakdowns/${id}`, { status: "resolved" });
    setToast("Breakdown marked resolved.");
    loadAll();
  }

  async function traceFine(fine) {
    const res = await api.post(`/fleet/fines/${fine.id}/trace`);
    const updated = res.data;
    if (updated.traced_instructor_id) {
      setToast(
        `Challan ${fine.challan_no} traced to Instructor #${updated.traced_instructor_id} (Learner #${updated.traced_learner_id}).`
      );
    } else {
      setToast(`Challan ${fine.challan_no}: ${updated.trace_note}`);
    }
    loadAll();
  }

  return (
    <div className="p-4 space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Fleet &amp; Fines</h1>
        <p className="text-sm text-slate-500">Manage instructors, cars &amp; scooters, breakdowns, and traffic fine tracing.</p>
      </div>

      {toast && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-[#F0EEE8] border border-[#D9D5CC] text-[#1F2328] text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-[#D9D5CC] overflow-x-auto">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition whitespace-nowrap ${
              tab === id
                ? "border-[#1F2328] text-[#8A6A2E]"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </div>

      {tab === "instructors" && (
        <div className="space-y-4">
          <form onSubmit={handleAddInstructor} className="bg-white rounded-xl border border-[#D9D5CC] p-4 flex flex-wrap gap-3 items-end">
            <input
              type="text"
              required
              placeholder="Name"
              value={instForm.name}
              onChange={(e) => setInstForm({ ...instForm, name: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="Phone"
              value={instForm.phone}
              onChange={(e) => setInstForm({ ...instForm, phone: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-36"
            />
            <select
              value={instForm.gender}
              onChange={(e) => setInstForm({ ...instForm, gender: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
            >
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
            </select>
            <select
              value={instForm.shift}
              onChange={(e) => setInstForm({ ...instForm, shift: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
            >
              <option value="morning">Morning</option>
              <option value="evening">Evening</option>
              <option value="full">Full</option>
            </select>
            <input
              type="text"
              placeholder="Skills (car,scooter)"
              value={instForm.skills}
              onChange={(e) => setInstForm({ ...instForm, skills: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-36"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1 px-4 py-2 rounded-lg bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650]"
            >
              <Plus className="w-4 h-4" /> Add Instructor
            </button>
          </form>

          <div className="bg-white rounded-xl border border-[#D9D5CC] overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 border-b border-[#D9D5CC]">
                <tr>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Name</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Phone</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Gender</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Shift</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Skills</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Rate</th>
                  <th className="text-right px-4 py-2.5 font-semibold text-slate-700">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {instructors.map((i) => (
                  <tr key={i.id}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{i.name}</td>
                    <td className="px-4 py-2.5 text-slate-600">{i.phone}</td>
                    <td className="px-4 py-2.5 capitalize text-slate-600">{i.gender}</td>
                    <td className="px-4 py-2.5 capitalize text-slate-600">{i.shift}</td>
                    <td className="px-4 py-2.5 text-slate-600">{i.skills}</td>
                    <td className="px-4 py-2.5 text-slate-600">₹{i.hourly_pay}/hr</td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        onClick={() => markSick(i)}
                        className="text-xs px-2.5 py-1 rounded-lg border border-[#A32A2A] text-[#A32A2A] hover:bg-white"
                      >
                        Mark sick today
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "vehicles" && (
        <div className="space-y-4">
          <form onSubmit={handleAddVehicle} className="bg-white rounded-xl border border-[#D9D5CC] p-4 flex flex-wrap gap-3 items-end">
            <input
              type="text"
              required
              placeholder="Label (e.g. Car 13)"
              value={vehForm.label}
              onChange={(e) => setVehForm({ ...vehForm, label: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-36"
            />
            <input
              type="text"
              required
              placeholder="Reg No (MH12...)"
              value={vehForm.reg_no}
              onChange={(e) => setVehForm({ ...vehForm, reg_no: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-36"
            />
            <select
              value={vehForm.kind}
              onChange={(e) => setVehForm({ ...vehForm, kind: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
            >
              <option value="car">Car</option>
              <option value="scooter">Scooter</option>
            </select>
            <input
              type="text"
              placeholder="Model"
              value={vehForm.model}
              onChange={(e) => setVehForm({ ...vehForm, model: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-36"
            />
            <label className="flex items-center gap-1.5 text-xs text-slate-700 py-2">
              <input
                type="checkbox"
                checked={vehForm.dual_control}
                onChange={(e) => setVehForm({ ...vehForm, dual_control: e.target.checked })}
              />
              Dual control
            </label>
            <button
              type="submit"
              className="inline-flex items-center gap-1 px-4 py-2 rounded-lg bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650]"
            >
              <Plus className="w-4 h-4" /> Add Vehicle
            </button>
          </form>

          <div className="bg-white rounded-xl border border-[#D9D5CC] overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 border-b border-[#D9D5CC]">
                <tr>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Label</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Reg No</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Kind</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Model</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Dual Control</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Status</th>
                  <th className="text-right px-4 py-2.5 font-semibold text-slate-700">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {vehicles.map((v) => (
                  <tr key={v.id}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{v.label}</td>
                    <td className="px-4 py-2.5 text-slate-600">{v.reg_no}</td>
                    <td className="px-4 py-2.5 capitalize text-slate-600">{v.kind}</td>
                    <td className="px-4 py-2.5 text-slate-600">{v.model || "—"}</td>
                    <td className="px-4 py-2.5 text-slate-600">{v.dual_control ? "Yes" : "No"}</td>
                    <td className="px-4 py-2.5">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${STATUS_BADGE[v.status] || "bg-[#F5F3EE]"}`}>
                        {v.status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      {v.status === "available" ? (
                        <button
                          onClick={() => sendToGarage(v)}
                          className="text-xs px-2.5 py-1 rounded border border-[#B45309] text-[#B45309] hover:bg-[#EFECE5]"
                        >
                          Send to garage
                        </button>
                      ) : (
                        <button
                          onClick={() => markAvailable(v)}
                          className="text-xs px-2.5 py-1 rounded border border-[#2F6B52] text-[#2F6B52] hover:bg-[#EFECE5]"
                        >
                          Mark available
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "breakdowns" && (
        <div className="space-y-4">
          <form onSubmit={handleReportBreakdown} className="bg-white rounded-xl border border-[#D9D5CC] p-4 flex flex-wrap gap-3 items-end">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Vehicle</label>
              <select
                value={bdVehicleId}
                onChange={(e) => setBdVehicleId(e.target.value)}
                required
                className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
              >
                <option value="">Select vehicle…</option>
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label} ({v.reg_no})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex-1 min-w-[220px]">
              <label className="block text-xs font-medium text-slate-600 mb-1">Issue description</label>
              <input
                type="text"
                required
                value={bdDesc}
                onChange={(e) => setBdDesc(e.target.value)}
                placeholder="e.g., Clutch cable snapped at 6:15 AM"
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#A32A2A] text-white text-sm font-medium hover:bg-[#8A2222]"
            >
              Report Breakdown &amp; Replan
            </button>
          </form>

          <div className="grid sm:grid-cols-2 gap-4">
            <div className="bg-white rounded-xl border border-[#D9D5CC] p-4">
              <h2 className="text-sm font-bold text-slate-900 mb-3">Recent Incidents</h2>
              <div className="space-y-2">
                {breakdowns.map((b) => (
                  <div key={b.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-medium text-slate-900">
                        Vehicle #{b.vehicle_id} — {b.description}
                      </div>
                      <span className={`inline-block mt-1 text-[11px] px-2 py-0.5 rounded-full font-medium ${STATUS_BADGE[b.status] || "bg-[#F5F3EE]"}`}>
                        {b.status}
                      </span>
                    </div>
                    {b.status === "open" && (
                      <button
                        onClick={() => resolveBreakdown(b.id)}
                        className="text-xs px-2.5 py-1 rounded-lg bg-emerald-600 text-white hover:bg-emerald-700"
                      >
                        Resolve
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-xl border border-[#D9D5CC] p-4">
              <h2 className="text-sm font-bold text-slate-900 mb-3">Breakdowns by Vehicle</h2>
              <div className="space-y-1.5 text-sm">
                {stats.filter((s) => s.total_count > 0).map((s) => (
                  <div key={s.vehicle_id} className="flex justify-between py-1 border-b border-slate-100 last:border-0">
                    <span className="text-slate-700">{s.label}</span>
                    <span className="font-semibold text-slate-900">
                      {s.total_count} total {s.open_count > 0 ? `(${s.open_count} open)` : ""}
                    </span>
                  </div>
                ))}
                {stats.every((s) => s.total_count === 0) && (
                  <div className="text-slate-400 text-xs">No breakdowns recorded yet.</div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "fines" && (
        <div className="space-y-4">
          <form onSubmit={handleAddFine} className="bg-white rounded-xl border border-[#D9D5CC] p-4 flex flex-wrap gap-3 items-end">
            <select
              required
              value={fineForm.vehicle_id}
              onChange={(e) => setFineForm({ ...fineForm, vehicle_id: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm bg-white"
            >
              <option value="">Vehicle…</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.label}
                </option>
              ))}
            </select>
            <input
              type="text"
              required
              placeholder="Challan No"
              value={fineForm.challan_no}
              onChange={(e) => setFineForm({ ...fineForm, challan_no: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-40"
            />
            <input
              type="number"
              required
              placeholder="Amount ₹"
              value={fineForm.amount}
              onChange={(e) => setFineForm({ ...fineForm, amount: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm w-28"
            />
            <input
              type="text"
              required
              placeholder="Offence"
              value={fineForm.offence}
              onChange={(e) => setFineForm({ ...fineForm, offence: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm flex-1 min-w-[160px]"
            />
            <input
              type="datetime-local"
              required
              value={fineForm.offence_at}
              onChange={(e) => setFineForm({ ...fineForm, offence_at: e.target.value })}
              className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1 px-4 py-2 rounded-lg bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650]"
            >
              <Plus className="w-4 h-4" /> Add Fine
            </button>
          </form>

          <div className="bg-white rounded-xl border border-[#D9D5CC] overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 border-b border-[#D9D5CC]">
                <tr>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Challan</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Vehicle</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Offence</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Amount</th>
                  <th className="text-left px-4 py-2.5 font-semibold text-slate-700">Traced Driver</th>
                  <th className="text-right px-4 py-2.5 font-semibold text-slate-700">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {fines.map((f) => (
                  <tr key={f.id}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{f.challan_no}</td>
                    <td className="px-4 py-2.5 text-slate-600">#{f.vehicle_id}</td>
                    <td className="px-4 py-2.5 text-slate-600">{f.offence}</td>
                    <td className="px-4 py-2.5 font-medium text-slate-900">₹{f.amount}</td>
                    <td className="px-4 py-2.5 text-xs">
                      {f.traced_instructor_id ? (
                        <span className="text-emerald-700 font-medium">
                          Instructor #{f.traced_instructor_id} · Learner #{f.traced_learner_id}
                        </span>
                      ) : f.trace_note ? (
                        <span className="text-amber-700">{f.trace_note}</span>
                      ) : (
                        <span className="text-slate-400">Not traced yet</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        onClick={() => traceFine(f)}
                        className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg bg-[#1F2328] text-white hover:bg-[#3D4650]"
                      >
                        <Search className="w-3 h-3" /> Trace driver
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
