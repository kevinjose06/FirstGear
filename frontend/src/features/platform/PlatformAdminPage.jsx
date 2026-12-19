import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck, Sliders, ListOrdered, Users, AlertOctagon, Settings } from "lucide-react";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { Button } from "../../shared/ui/Button";

export default function PlatformAdminPage() {
  const nav = useNavigate();
  const [tab, setTab] = useState("audit");
  const [audit, setAudit] = useState([]);
  const [fields, setFields] = useState([]);
  const [waitlist, setWaitlist] = useState([]);
  const [users, setUsers] = useState([]);
  const [errors, setErrors] = useState([]);
  const [settings, setSettings] = useState([]);

  const [newField, setNewField] = useState({ entity_type: "learner", field_key: "", label: "", field_type: "text", options: "" });
  const [newUser, setNewUser] = useState({ name: "", phone: "", role: "staff" });

  async function loadTab(t = tab) {
    if (t === "audit") {
      const r = await api.get("/platform/audit?limit=100");
      setAudit(r.data);
    } else if (t === "fields") {
      const r = await api.get("/platform/custom-fields");
      setFields(r.data);
    } else if (t === "waitlist") {
      const r = await api.get("/platform/waitlist");
      setWaitlist(r.data);
    } else if (t === "staff") {
      const r = await api.get("/accounts/users");
      setUsers(r.data);
    } else if (t === "errors") {
      const [eRes, sRes] = await Promise.all([api.get("/platform/errors"), api.get("/platform/settings")]);
      setErrors(eRes.data);
      setSettings(sRes.data);
    }
  }

  useEffect(() => {
    loadTab(tab);
  }, [tab]);

  async function createField(e) {
    e.preventDefault();
    const opts = newField.options ? newField.options.split(",").map((s) => s.trim()).filter(Boolean) : [];
    await api.post("/platform/custom-fields", {
      entity_type: newField.entity_type,
      field_key: newField.field_key,
      label: newField.label,
      field_type: newField.field_type,
      options: opts,
    });
    setNewField({ entity_type: "learner", field_key: "", label: "", field_type: "text", options: "" });
    loadTab("fields");
  }

  async function disableField(id) {
    await api.delete(`/platform/custom-fields/${id}`);
    loadTab("fields");
  }

  async function setWaitlistStatus(id, status) {
    await api.patch(`/platform/waitlist/${id}/status?status=${status}`);
    loadTab("waitlist");
  }

  async function createUser(e) {
    e.preventDefault();
    await api.post("/accounts/users", newUser);
    setNewUser({ name: "", phone: "", role: "staff" });
    loadTab("staff");
  }

  async function toggleUserActive(u) {
    await api.patch(`/accounts/users/${u.id}`, { active: !u.active });
    loadTab("staff");
  }

  async function resolveErr(id) {
    await api.patch(`/platform/errors/${id}/resolve`);
    loadTab("errors");
  }

  async function saveSetting(s, val) {
    await api.put(`/platform/settings/${s.key}`, { value: val, description: s.description });
    loadTab("errors");
  }

  const tabs = [
    { id: "audit", label: "Audit Trail", icon: ShieldCheck },
    { id: "fields", label: "Custom Attributes", icon: Sliders },
    { id: "waitlist", label: "Priority Waitlist", icon: ListOrdered },
    { id: "staff", label: "Staff & Users", icon: Users },
    { id: "errors", label: "Errors & Settings", icon: AlertOctagon },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {tabs.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border ${
                tab === t.id ? "bg-[#1F2328] text-white border-[#1F2328]" : "bg-white text-slate-700 border-[#D9D5CC] hover:bg-slate-50"
              }`}
            >
              <Icon className="w-4 h-4" /> {t.label}
            </button>
          );
        })}
      </div>

      {tab === "audit" && (
        <Card title={`Immutable Audit Logs (${audit.length})`}>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-slate-500 border-b">
                  <th className="py-2">Time</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Changes</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {audit.map((a) => (
                  <tr key={a.id}>
                    <td className="py-2 text-slate-400">{new Date(a.created_at).toLocaleString()}</td>
                    <td className="font-medium">{a.actor_name} <span className="text-slate-400">({a.actor_role})</span></td>
                    <td><Badge color="indigo">{a.action}</Badge></td>
                    <td>{a.entity_type} {a.entity_id ? `#${a.entity_id}` : ""}</td>
                    <td className="font-mono text-[11px] text-slate-600 max-w-xs truncate">{a.after_json || a.reason || "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {tab === "fields" && (
        <div className="space-y-4">
          <Card title="Add Custom Attribute for Learners, Instructors, Vehicles, Staff, or Enquiries">
            <form onSubmit={createField} className="grid grid-cols-1 md:grid-cols-6 gap-2">
              <select value={newField.entity_type} onChange={(e) => setNewField({ ...newField, entity_type: e.target.value })} className="rounded-lg border px-2 py-1.5 text-sm">
                <option value="learner">Learner</option>
                <option value="instructor">Instructor</option>
                <option value="vehicle">Vehicle</option>
                <option value="staff">Office Staff</option>
                <option value="enquiry">Enquiry</option>
              </select>
              <input value={newField.field_key} onChange={(e) => setNewField({ ...newField, field_key: e.target.value })} placeholder="key (e.g. badge_no)" required className="rounded-lg border px-2 py-1.5 text-sm" />
              <input value={newField.label} onChange={(e) => setNewField({ ...newField, label: e.target.value })} placeholder="Label (e.g. Badge No)" required className="rounded-lg border px-2 py-1.5 text-sm" />
              <select value={newField.field_type} onChange={(e) => setNewField({ ...newField, field_type: e.target.value })} className="rounded-lg border px-2 py-1.5 text-sm">
                <option value="text">Text</option>
                <option value="number">Number</option>
                <option value="select">Dropdown</option>
                <option value="date">Date</option>
              </select>
              <input value={newField.options} onChange={(e) => setNewField({ ...newField, options: e.target.value })} placeholder="Options (comma-sep)" className="rounded-lg border px-2 py-1.5 text-sm" />
              <Button type="submit">+ Add Field</Button>
            </form>
          </Card>

          <Card title={`Configured Custom Fields (${fields.length})`}>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
              {fields.map((f) => (
                <div key={f.id} className="p-2.5 border rounded-lg flex items-center justify-between">
                  <div>
                    <Badge color="indigo">{f.entity_type}</Badge> <strong className="ml-1">{f.label}</strong>
                    <div className="text-xs text-slate-400 font-mono">{f.field_key} ({f.field_type})</div>
                  </div>
                  <Button variant="secondary" onClick={() => disableField(f.id)} className="text-xs !py-1">Disable</Button>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "waitlist" && (
        <Card title={`Vehicle & Slot Priority Waitlist (${waitlist.length})`}>
          <div className="space-y-2 text-sm">
            {waitlist.map((w) => (
              <div key={w.id} className="p-3 border rounded-lg flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium">
                    Learner #{w.learner_id} • {w.preferred_date} ({w.preferred_slot}) • <span className="capitalize">{w.vehicle_kind}</span>
                  </div>
                  <div className="text-xs text-slate-500">{w.notes || "No notes"}</div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge color={w.priority_label === "rto_urgent" ? "red" : w.priority_label === "high" ? "amber" : "slate"}>
                    {w.priority_label} ({w.priority_score})
                  </Badge>
                  <Badge color={w.status === "booked" ? "green" : w.status === "notified" ? "indigo" : "amber"}>{w.status}</Badge>
                  <Button variant="secondary" onClick={() => setWaitlistStatus(w.id, "notified")} className="!px-2 !py-1 text-xs">Notify</Button>
                  <Button onClick={() => nav(`/book?learner_id=${w.learner_id}`)} className="!px-2 !py-1 text-xs">Book Now</Button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === "staff" && (
        <div className="space-y-4">
          <Card title="Add Office Staff / Instructor / Owner Account">
            <form onSubmit={createUser} className="grid grid-cols-1 md:grid-cols-4 gap-2">
              <input value={newUser.name} onChange={(e) => setNewUser({ ...newUser, name: e.target.value })} placeholder="Full Name" required className="rounded-lg border px-3 py-1.5 text-sm" />
              <input value={newUser.phone} onChange={(e) => setNewUser({ ...newUser, phone: e.target.value })} placeholder="Phone (Login ID)" required className="rounded-lg border px-3 py-1.5 text-sm" />
              <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })} className="rounded-lg border px-3 py-1.5 text-sm">
                <option value="staff">Office Staff</option>
                <option value="instructor">Instructor</option>
                <option value="owner">Owner</option>
              </select>
              <Button type="submit">+ Create User</Button>
            </form>
          </Card>

          <Card title={`Accounts (${users.length})`}>
            <div className="space-y-2 text-sm">
              {users.map((u) => (
                <div key={u.id} className="p-2.5 border rounded-lg flex items-center justify-between">
                  <div>
                    <span className="font-medium">{u.name}</span> <span className="text-xs text-slate-500">({u.phone})</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge color="indigo">{u.role}</Badge>
                    <Badge color={u.active ? "green" : "red"}>{u.active ? "Active" : "Disabled"}</Badge>
                    <Button variant="secondary" onClick={() => toggleUserActive(u)} className="!px-2 !py-1 text-xs">
                      {u.active ? "Disable" : "Enable"}
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "errors" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Card title={`Error & Conflict Monitor (${errors.length})`}>
            <div className="space-y-2 text-xs max-h-96 overflow-y-auto">
              {errors.map((err) => (
                <div key={err.id} className="p-2.5 border rounded-lg flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold text-[#A32A2A]">{err.status_code} {err.method} {err.path}</div>
                    <div className="text-slate-700">{err.message}</div>
                    <div className="text-slate-400 mt-0.5">{new Date(err.created_at).toLocaleString()}</div>
                  </div>
                  {err.resolved ? (
                    <Badge color="green">Resolved</Badge>
                  ) : (
                    <Button variant="secondary" onClick={() => resolveErr(err.id)} className="!px-2 !py-1 text-xs">Resolve</Button>
                  )}
                </div>
              ))}
            </div>
          </Card>

          <Card title="School Configuration Settings" actions={<Settings className="w-4 h-4 text-slate-400" />}>
            <div className="space-y-3 text-sm">
              {settings.map((s) => (
                <div key={s.key} className="p-2.5 border rounded-lg flex items-center justify-between gap-3">
                  <div>
                    <div className="font-mono text-xs font-semibold">{s.key}</div>
                    <div className="text-xs text-slate-500">{s.description}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <input
                      defaultValue={s.value}
                      onBlur={(e) => e.target.value !== s.value && saveSetting(s, e.target.value)}
                      className="w-24 rounded border px-2 py-1 text-sm text-right"
                    />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
