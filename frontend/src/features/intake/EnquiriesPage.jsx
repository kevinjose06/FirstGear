import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../shared/api";
import { Button } from "../../shared/ui/Button";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";

export default function EnquiriesPage() {
  const nav = useNavigate();
  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [form, setForm] = useState({ name: "", phone: "", vehicle_interest: "car", area: "", source: "walk_in", has_ll: false });

  async function load() {
    const q = statusFilter ? `?status=${statusFilter}` : "";
    const res = await api.get(`/learners/enquiries${q}`);
    setItems(res.data);
  }

  useEffect(() => {
    load();
  }, [statusFilter]);

  async function createEnquiry(e) {
    e.preventDefault();
    await api.post("/learners/enquiries", form);
    setForm({ name: "", phone: "", vehicle_interest: "car", area: "", source: "walk_in", has_ll: false });
    load();
  }

  async function convert(id) {
    const res = await api.post(`/learners/enquiries/${id}/convert`);
    nav(`/learners/${res.data.id}`);
  }

  return (
    <div className="space-y-4">
      <Card title="New Enquiry">
        <form onSubmit={createEnquiry} className="grid grid-cols-1 md:grid-cols-6 gap-2">
          <input
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="Name"
            required
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          />
          <input
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            placeholder="Phone"
            required
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          />
          <select
            value={form.vehicle_interest}
            onChange={(e) => setForm({ ...form, vehicle_interest: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="car">Car</option>
            <option value="scooter">Scooter</option>
          </select>
          <input
            value={form.area}
            onChange={(e) => setForm({ ...form, area: e.target.value })}
            placeholder="Area (e.g. Kothrud)"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          />
          <select
            value={form.source}
            onChange={(e) => setForm({ ...form, source: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="walk_in">Walk-in</option>
            <option value="call">Call</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="web">Web</option>
          </select>
          <Button type="submit">Add Enquiry</Button>
        </form>
      </Card>

      <Card
        title="Enquiries"
        actions={
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-2 py-1 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="new">New</option>
            <option value="contacted">Contacted</option>
            <option value="trial_booked">Trial Booked</option>
            <option value="converted">Converted</option>
            <option value="lost">Lost</option>
          </select>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b">
                <th className="py-2">Name</th>
                <th>Phone</th>
                <th>Interest</th>
                <th>Area</th>
                <th>Source</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((e) => (
                <tr key={e.id}>
                  <td className="py-2 font-medium">{e.name}</td>
                  <td>{e.phone}</td>
                  <td className="capitalize">{e.vehicle_interest}</td>
                  <td>{e.area || "-"}</td>
                  <td>{e.source}</td>
                  <td>
                    <Badge color={e.status === "converted" ? "green" : e.status === "new" ? "indigo" : "slate"}>
                      {e.status}
                    </Badge>
                  </td>
                  <td className="text-right">
                    {e.learner_id ? (
                      <Button variant="secondary" onClick={() => nav(`/learners/${e.learner_id}`)}>
                        View Learner
                      </Button>
                    ) : (
                      <Button onClick={() => convert(e.id)}>Convert to Learner</Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
