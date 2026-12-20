import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../shared/api";

export default function VehicleCareHome() {
  const [due, setDue] = useState({ documents: [], services: [] });
  const [costs, setCosts] = useState([]);
  const [modal, setModal] = useState(null); // "doc" | "service" | "fuel" | null
  const [form, setForm] = useState({
    vehicle_id: "1",
    kind: "insurance",
    number: "",
    expires_on: "",
    cost: "0",
    odometer: "12000",
    next_due_on: "",
    next_due_odometer: "",
    notes: "",
    litres: "10",
    amount: "1050",
  });
  const [statusMsg, setStatusMsg] = useState("");

  const loadAll = () => {
    api.get("/vehiclecare/due?days=30").then((r) => setDue(r.data || { documents: [], services: [] }));
    api.get("/vehiclecare/costs").then((r) => setCosts(r.data || []));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setStatusMsg("");
    const vid = Number(form.vehicle_id);
    if (modal === "doc") {
      await api.post("/vehiclecare/documents", {
        vehicle_id: vid,
        kind: form.kind,
        number: form.number || null,
        expires_on: form.expires_on,
        cost: Number(form.cost || 0),
      });
      setStatusMsg("Vehicle document saved.");
    } else if (modal === "service") {
      await api.post("/vehiclecare/services", {
        vehicle_id: vid,
        kind: form.kind || "periodic_service",
        odometer: Number(form.odometer || 0),
        cost: Number(form.cost || 0),
        next_due_on: form.next_due_on || null,
        next_due_odometer: form.next_due_odometer ? Number(form.next_due_odometer) : null,
        notes: form.notes || null,
      });
      setStatusMsg("Service record saved.");
    } else if (modal === "fuel") {
      await api.post("/vehiclecare/fuel", {
        vehicle_id: vid,
        litres: Number(form.litres),
        amount: Number(form.amount),
        odometer: Number(form.odometer || 0),
      });
      setStatusMsg("Fuel log saved.");
    }
    setModal(null);
    loadAll();
  };

  return (
    <div className="mx-auto max-w-5xl p-4 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Vehicle Care &amp; Compliance</h1>
          <p className="text-sm text-slate-500">Insurance, PUC, RC, fitness, services, and fuel costs.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => {
              setForm((f) => ({ ...f, kind: "insurance" }));
              setModal("doc");
            }}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-semibold text-white"
          >
            + Paper
          </button>
          <button
            onClick={() => {
              setForm((f) => ({ ...f, kind: "periodic_service" }));
              setModal("service");
            }}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-semibold text-white"
          >
            + Service
          </button>
          <button
            onClick={() => setModal("fuel")}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-semibold text-white"
          >
            + Fuel
          </button>
          <button
            onClick={() =>
              api.post("/vehiclecare/run-checks").then(() => setStatusMsg("Expiry alerts published."))
            }
            className="rounded-lg border border-[#CFCABF] bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50"
          >
            Send Expiry Alerts
          </button>
        </div>
      </div>

      {statusMsg && <div className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{statusMsg}</div>}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-base font-semibold text-slate-900">Expiring Papers (Next 30 Days)</h2>
          {due.documents.length === 0 ? (
            <p className="text-sm text-slate-500">All vehicle papers are up to date.</p>
          ) : (
            <div className="space-y-2">
              {due.documents.map((d) => (
                <div key={d.id} className="flex items-center justify-between rounded-lg bg-slate-50 p-2.5 text-sm">
                  <div>
                    <Link to={`/vehicle-care/${d.vehicle_id}`} className="font-semibold text-slate-900 hover:underline">
                      {d.vehicle_label}
                    </Link>
                    <p className="text-xs text-slate-500">
                      {d.kind.toUpperCase()} • Expires {d.expires_on}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      d.alert_level === "red" ? "bg-red-100 text-red-700" : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {d.days_left}d left
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-base font-semibold text-slate-900">Services Due</h2>
          {due.services.length === 0 ? (
            <p className="text-sm text-slate-500">No services due soon.</p>
          ) : (
            <div className="space-y-2">
              {due.services.map((s) => (
                <div key={s.vehicle_id} className="flex items-center justify-between rounded-lg bg-slate-50 p-2.5 text-sm">
                  <div>
                    <Link to={`/vehicle-care/${s.vehicle_id}`} className="font-semibold text-slate-900 hover:underline">
                      {s.vehicle_label}
                    </Link>
                    <p className="text-xs text-slate-500">
                      Due: {s.next_due_on || "—"} • {s.next_due_odometer ? `${s.next_due_odometer} km` : ""}
                    </p>
                  </div>
                  <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                    Due
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Vehicle Cost Summary</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#D9D5CC] text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2">Vehicle</th>
                <th className="py-2">Fuel</th>
                <th className="py-2">Service</th>
                <th className="py-2">Papers</th>
                <th className="py-2">Total</th>
                <th className="py-2">Breakdowns</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {costs.map((c) => (
                <tr key={c.vehicle_id} className={c.breakdowns_count >= 2 ? "bg-red-50" : ""}>
                  <td className="py-2 font-medium">
                    <Link to={`/vehicle-care/${c.vehicle_id}`} className="text-[#8A6A2E] hover:underline">
                      {c.label}
                    </Link>
                  </td>
                  <td className="py-2">₹{c.fuel_cost}</td>
                  <td className="py-2">₹{c.service_cost}</td>
                  <td className="py-2">₹{c.document_cost}</td>
                  <td className="py-2 font-semibold">₹{c.total_cost}</td>
                  <td className="py-2">{c.breakdowns_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form onSubmit={handleSave} className="w-full max-w-md rounded-2xl bg-white p-5 shadow-xl space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">
                {modal === "doc" ? "Add Vehicle Paper" : modal === "service" ? "Log Service" : "Log Fuel"}
              </h2>
              <button type="button" onClick={() => setModal(null)} className="text-sm text-slate-500">
                Close
              </button>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600">Vehicle</label>
              <select
                value={form.vehicle_id}
                onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })}
                className="mt-1 w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
              >
                {costs.length > 0 ? (
                  costs.map((c) => (
                    <option key={c.vehicle_id} value={c.vehicle_id}>
                      {c.label}
                    </option>
                  ))
                ) : (
                  <option value="1">Vehicle #1</option>
                )}
              </select>
            </div>

            {modal === "doc" && (
              <>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Document Type</label>
                    <select
                      value={form.kind}
                      onChange={(e) => setForm({ ...form, kind: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                    >
                      <option value="insurance">Insurance</option>
                      <option value="puc">PUC</option>
                      <option value="rc">RC</option>
                      <option value="fitness">Fitness</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Expires On</label>
                    <input
                      type="date"
                      required
                      value={form.expires_on}
                      onChange={(e) => setForm({ ...form, expires_on: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    placeholder="Policy / Doc Number"
                    value={form.number}
                    onChange={(e) => setForm({ ...form, number: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                  <input
                    type="number"
                    placeholder="Cost (₹)"
                    value={form.cost}
                    onChange={(e) => setForm({ ...form, cost: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                </div>
              </>
            )}

            {modal === "service" && (
              <>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    placeholder="Kind (e.g. periodic_service)"
                    value={form.kind}
                    onChange={(e) => setForm({ ...form, kind: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                  <input
                    type="number"
                    placeholder="Cost (₹)"
                    value={form.cost}
                    onChange={(e) => setForm({ ...form, cost: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="number"
                    placeholder="Odometer (km)"
                    value={form.odometer}
                    onChange={(e) => setForm({ ...form, odometer: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                  <input
                    type="date"
                    placeholder="Next due on"
                    value={form.next_due_on}
                    onChange={(e) => setForm({ ...form, next_due_on: e.target.value })}
                    className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                  />
                </div>
                <input
                  type="text"
                  placeholder="Notes"
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                />
              </>
            )}

            {modal === "fuel" && (
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="number"
                  step="0.1"
                  required
                  placeholder="Litres"
                  value={form.litres}
                  onChange={(e) => setForm({ ...form, litres: e.target.value })}
                  className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  required
                  placeholder="Amount (₹)"
                  value={form.amount}
                  onChange={(e) => setForm({ ...form, amount: e.target.value })}
                  className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  placeholder="Odometer"
                  value={form.odometer}
                  onChange={(e) => setForm({ ...form, odometer: e.target.value })}
                  className="rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
                />
              </div>
            )}

            <button type="submit" className="w-full rounded-xl bg-slate-900 py-2.5 text-sm font-semibold text-white">
              Save
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
