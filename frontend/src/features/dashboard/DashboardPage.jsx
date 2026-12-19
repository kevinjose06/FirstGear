import { useEffect, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [audit, setAudit] = useState([]);

  useEffect(() => {
    api.get("/dashboard/summary").then((r) => setData(r.data));
    api.get("/dashboard/audit?limit=25").then((r) => setAudit(r.data));
  }, []);

  if (!data) return <div className="p-4 text-sm text-slate-500">Loading dashboard...</div>;
  const { kpis, income_per_course, cost_per_car } = data;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <Card><div className="text-xs text-slate-500">Total Billed</div><div className="text-lg font-bold">₹{kpis.total_billed}</div></Card>
        <Card><div className="text-xs text-slate-500">Collected</div><div className="text-lg font-bold text-emerald-600">₹{kpis.total_collected}</div></Card>
        <Card><div className="text-xs text-slate-500">Dues</div><div className="text-lg font-bold text-[#A32A2A]">₹{kpis.total_dues}</div></Card>
        <Card><div className="text-xs text-slate-500">Active Learners</div><div className="text-lg font-bold">{kpis.active_learners}</div></Card>
        <Card><div className="text-xs text-slate-500">Enquiry Conv.</div><div className="text-lg font-bold">{kpis.enquiry_conversion_pct}%</div></Card>
        <Card><div className="text-xs text-slate-500">1st Pass Rate</div><div className="text-lg font-bold">{kpis.first_attempt_pass_pct}%</div></Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Revenue by Course">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={income_per_course}>
                <XAxis dataKey="code" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="revenue" fill="#1F2328" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Cost per Car (Fuel & Service)">
          <div className="overflow-x-auto max-h-64 overflow-y-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b">
                  <th className="py-1.5">Vehicle</th>
                  <th>Fuel</th>
                  <th>Service</th>
                  <th>Total</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {cost_per_car.map((c) => (
                  <tr key={c.id}>
                    <td className="py-1.5 font-medium">{c.label}</td>
                    <td>₹{c.fuel_cost}</td>
                    <td>₹{c.service_cost}</td>
                    <td className="font-semibold">₹{c.fuel_cost + c.service_cost}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Card title="System Audit Trail (Recent Activity)">
        <div className="space-y-2 max-h-72 overflow-y-auto">
          {audit.map((a) => (
            <div key={a.id} className="flex items-center justify-between text-xs border-b pb-1.5 last:border-b-0">
              <div>
                <span className="font-mono text-[#8A6A2E] mr-2">{a.kind}</span>
                <span className="font-medium text-slate-800">{a.title}</span>
                {a.learner_name && <span className="text-slate-500 ml-2">({a.learner_code} {a.learner_name})</span>}
              </div>
              <span className="text-slate-400">{new Date(a.at).toLocaleString("en-IN", { hour12: true })}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
