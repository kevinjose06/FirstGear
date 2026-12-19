import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../../shared/api";

export default function VehicleSummary() {
  const { vehicleId } = useParams();
  const [data, setData] = useState(null);

  useEffect(() => {
    api.get(`/vehiclecare/vehicles/${vehicleId}/summary`).then((r) => setData(r.data));
  }, [vehicleId]);

  if (!data) return <div className="p-4 text-slate-500">Loading vehicle summary...</div>;

  return (
    <div className="mx-auto max-w-4xl p-4 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900">{data.vehicle.label}</h1>
          <p className="text-sm text-slate-500">
            {data.vehicle.reg_no} • {data.vehicle.model} • Odometer: {data.vehicle.odometer} km
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs text-slate-500">Total Cost</p>
          <p className="text-lg font-bold text-slate-900">₹{data.costs.total_cost}</p>
        </div>
      </div>

      <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-base font-semibold text-slate-900">Documents</h2>
        <div className="divide-y divide-slate-100 text-sm">
          {data.documents.map((d) => (
            <div key={d.id} className="flex items-center justify-between py-2">
              <span className="font-medium uppercase">{d.kind}</span>
              <span className="text-slate-500">Expires {d.expires_on}</span>
              <span className="font-semibold">{d.days_left}d left</span>
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
          <h2 className="mb-2 text-base font-semibold text-slate-900">Services</h2>
          <div className="divide-y divide-slate-100 text-sm">
            {data.services.map((s) => (
              <div key={s.id} className="py-2">
                <div className="flex justify-between font-medium">
                  <span>{s.kind}</span>
                  <span>₹{s.cost}</span>
                </div>
                <p className="text-xs text-slate-500">
                  {s.done_on} • {s.odometer} km
                </p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm">
          <h2 className="mb-2 text-base font-semibold text-slate-900">Fuel Logs</h2>
          <div className="divide-y divide-slate-100 text-sm">
            {data.fuel_logs.map((f) => (
              <div key={f.id} className="flex justify-between py-2">
                <span>{f.litres} L</span>
                <span className="font-medium">₹{f.amount}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
