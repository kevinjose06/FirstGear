import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MessageSquarePlus, CalendarPlus, UserCheck, Clock } from "lucide-react";
import { api } from "../../shared/api";
import { Button } from "../../shared/ui/Button";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";

export default function EnquiriesPage() {
  const nav = useNavigate();
  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [form, setForm] = useState({
    name: "",
    phone: "",
    vehicle_interest: "car",
    area: "",
    source: "walk_in",
    preferred_time: "7:00 AM",
    has_ll: false,
    notes: "",
  });

  const [activeEnq, setActiveEnq] = useState(null);
  const [followups, setFollowups] = useState([]);
  const [fuForm, setFuForm] = useState({ channel: "call", outcome: "contacted", notes: "", new_status: "" });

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
    setForm({
      name: "",
      phone: "",
      vehicle_interest: "car",
      area: "",
      source: "walk_in",
      preferred_time: "7:00 AM",
      has_ll: false,
      notes: "",
    });
    load();
  }

  async function openFollowups(enq) {
    setActiveEnq(enq);
    const res = await api.get(`/learners/enquiries/${enq.id}/followups`);
    setFollowups(res.data);
    setFuForm({ channel: "call", outcome: "contacted", notes: "", new_status: enq.status });
  }

  async function submitFollowup(e) {
    e.preventDefault();
    if (!activeEnq) return;
    await api.post(`/learners/enquiries/${activeEnq.id}/followups`, {
      channel: fuForm.channel,
      outcome: fuForm.outcome,
      notes: fuForm.notes,
      new_status: fuForm.new_status || undefined,
    });
    const res = await api.get(`/learners/enquiries/${activeEnq.id}/followups`);
    setFollowups(res.data);
    setFuForm({ ...fuForm, notes: "" });
    load();
  }

  async function convertAndGo(id, target) {
    const res = await api.post(`/learners/enquiries/${id}/convert`);
    if (target === "trial") {
      await api.patch(`/learners/enquiries/${id}`, { status: "trial_booked", trial_outcome: "pending" });
      nav(`/book?learner_id=${res.data.id}&kind=trial`);
    } else if (target === "enroll") {
      nav(`/enroll/${res.data.id}`);
    } else {
      nav(`/learners/${res.data.id}`);
    }
  }

  async function setTrialOutcome(id, outcome) {
    await api.patch(`/learners/enquiries/${id}`, { trial_outcome: outcome });
    load();
  }

  return (
    <div className="space-y-4">
      <Card title="Capture New Enquiry">
        <form onSubmit={createEnquiry} className="grid grid-cols-1 md:grid-cols-4 gap-2">
          <input
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="Full Name *"
            required
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          />
          <input
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            placeholder="Phone *"
            required
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          />
          <select
            value={form.vehicle_interest}
            onChange={(e) => setForm({ ...form, vehicle_interest: e.target.value })}
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          >
            <option value="scooter">Two-Wheeler (₹3,500 • 10×30m)</option>
            <option value="car">Car Learner (₹7,500 • 20×45m + 4 Sim)</option>
            <option value="car_licence">Car + Licence (₹10,500 • Full RTO)</option>
            <option value="refresher">Refresher (₹700/lesson • 60m)</option>
          </select>
          <input
            value={form.area}
            onChange={(e) => setForm({ ...form, area: e.target.value })}
            placeholder="Area (e.g. Kothrud)"
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          />
          <select
            value={form.source}
            onChange={(e) => setForm({ ...form, source: e.target.value })}
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          >
            <option value="walk_in">Walk-in</option>
            <option value="call">Phone Call</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="web">Website</option>
          </select>
          <input
            value={form.preferred_time}
            onChange={(e) => setForm({ ...form, preferred_time: e.target.value })}
            placeholder="Preferred Slot (e.g. 7:00 AM)"
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          />
          <input
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            placeholder="Initial notes / requirement..."
            className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
          />
          <Button type="submit">+ Add Enquiry</Button>
        </form>
      </Card>

      <Card
        title={`Enquiry & Trial Pipeline (${items.length})`}
        actions={
          <div className="flex gap-1.5 flex-wrap">
            {["", "new", "contacted", "trial_booked", "converted", "lost"].map((st) => (
              <button
                key={st || "all"}
                onClick={() => setStatusFilter(st)}
                className={`px-2.5 py-1 rounded-lg text-xs capitalize border ${
                  statusFilter === st ? "bg-[#1F2328] text-white border-[#1F2328]" : "bg-white text-slate-600 border-[#D9D5CC]"
                }`}
              >
                {st ? st.replace("_", " ") : "All"}
              </button>
            ))}
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b">
                <th className="py-2">Prospect</th>
                <th>Interest & Slot</th>
                <th>Area / Source</th>
                <th>Status</th>
                <th>Trial Outcome</th>
                <th className="text-right">Next Action (CTAs)</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((e) => (
                <tr key={e.id} className="hover:bg-slate-50">
                  <td className="py-2.5">
                    <div className="font-medium text-slate-900">{e.name}</div>
                    <div className="text-xs text-slate-500">{e.phone}</div>
                  </td>
                  <td>
                    <div className="capitalize text-xs font-medium">{e.vehicle_interest}</div>
                    <div className="text-xs text-slate-400">{e.preferred_time || "Any time"}</div>
                  </td>
                  <td>
                    <div className="text-xs">{e.area || "-"}</div>
                    <div className="text-[11px] text-slate-400 uppercase">{e.source}</div>
                  </td>
                  <td>
                    <Badge color={e.status === "converted" ? "green" : e.status === "trial_booked" ? "amber" : e.status === "lost" ? "red" : "indigo"}>
                      {e.status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                    </Badge>
                  </td>
                  <td>
                    <select
                      value={e.trial_outcome || ""}
                      onChange={(ev) => setTrialOutcome(e.id, ev.target.value)}
                      className="text-xs rounded border border-[#D9D5CC] px-1.5 py-1 bg-white"
                    >
                      <option value="">Not tried</option>
                      <option value="pending">Trial Pending</option>
                      <option value="liked">Liked Trial</option>
                      <option value="no_show">No Show</option>
                      <option value="not_interested">Not Interested</option>
                    </select>
                  </td>
                  <td className="text-right">
                    <div className="inline-flex gap-1.5 flex-wrap justify-end">
                      <Button variant="secondary" onClick={() => openFollowups(e)} className="!px-2.5 !py-1 text-xs gap-1">
                        <MessageSquarePlus className="w-3.5 h-3.5" /> Follow-ups
                      </Button>
                      <Button variant="secondary" onClick={() => convertAndGo(e.id, "trial")} className="!px-2.5 !py-1 text-xs gap-1">
                        <CalendarPlus className="w-3.5 h-3.5" /> Book Trial
                      </Button>
                      {e.learner_id ? (
                        <Button onClick={() => nav(`/learners/${e.learner_id}`)} className="!px-2.5 !py-1 text-xs gap-1">
                          <UserCheck className="w-3.5 h-3.5" /> Open Profile
                        </Button>
                      ) : (
                        <Button onClick={() => convertAndGo(e.id, "enroll")} className="!px-2.5 !py-1 text-xs gap-1">
                          Convert & Enroll
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {activeEnq && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-lg p-5 space-y-4 shadow-xl max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between border-b pb-2">
              <div>
                <h3 className="font-bold text-slate-900">Follow-up History: {activeEnq.name}</h3>
                <p className="text-xs text-slate-500">{activeEnq.phone} • {activeEnq.area || "Pune"}</p>
              </div>
              <button onClick={() => setActiveEnq(null)} className="text-xs text-slate-500 hover:text-slate-900">Close</button>
            </div>

            <div className="flex-1 overflow-y-auto space-y-2">
              {followups.length === 0 && <div className="text-xs text-slate-400">No follow-ups logged yet.</div>}
              {followups.map((f) => (
                <div key={f.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                  <div className="flex justify-between font-medium text-slate-800">
                    <span>{f.channel.toUpperCase()} — {f.outcome}</span>
                    <span className="text-slate-400 flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(f.created_at).toLocaleString("en-IN", { hour12: true })}</span>
                  </div>
                  <div className="text-slate-600 mt-1">{f.notes}</div>
                  <div className="text-[11px] text-slate-400 mt-1">By {f.staff_name}</div>
                </div>
              ))}
            </div>

            <form onSubmit={submitFollowup} className="border-t pt-3 space-y-2">
              <div className="grid grid-cols-3 gap-2">
                <select value={fuForm.channel} onChange={(e) => setFuForm({ ...fuForm, channel: e.target.value })} className="rounded-lg border px-2 py-1.5 text-xs">
                  <option value="call">Call</option>
                  <option value="whatsapp">WhatsApp</option>
                  <option value="walk_in">Walk-in</option>
                </select>
                <select value={fuForm.outcome} onChange={(e) => setFuForm({ ...fuForm, outcome: e.target.value })} className="rounded-lg border px-2 py-1.5 text-xs">
                  <option value="contacted">Contacted</option>
                  <option value="callback">Callback Requested</option>
                  <option value="no_answer">No Answer</option>
                  <option value="trial_booked">Trial Booked</option>
                  <option value="lost">Lost</option>
                </select>
                <select value={fuForm.new_status} onChange={(e) => setFuForm({ ...fuForm, new_status: e.target.value })} className="rounded-lg border px-2 py-1.5 text-xs">
                  <option value="contacted">Status: Contacted</option>
                  <option value="trial_booked">Status: Trial Booked</option>
                  <option value="lost">Status: Lost</option>
                </select>
              </div>
              <textarea
                value={fuForm.notes}
                onChange={(e) => setFuForm({ ...fuForm, notes: e.target.value })}
                placeholder="Log call notes or next steps..."
                required
                rows={2}
                className="w-full rounded-lg border px-3 py-1.5 text-xs"
              />
              <Button type="submit" className="w-full">Save Follow-up</Button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
