import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { CalendarPlus, PlusCircle, CheckCircle2, Circle, Sliders } from "lucide-react";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { Button } from "../../shared/ui/Button";
import { FileCapture } from "../../shared/ui/FileCapture";

export default function LearnerProfilePage() {
  const { id } = useParams();
  const nav = useNavigate();
  const [tab, setTab] = useState("overview");
  const [learner, setLearner] = useState(null);
  const [workflow, setWorkflow] = useState(null);
  const [enrollments, setEnrollments] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [docs, setDocs] = useState({ documents: [], checklist: { missing: [], complete: false } });
  const [docKind, setDocKind] = useState("id_proof");

  const [customDefs, setCustomDefs] = useState([]);
  const [customVals, setCustomVals] = useState({});
  const [extraModal, setExtraModal] = useState(null);
  const [extraCount, setExtraCount] = useState(2);
  const [extraReason, setExtraReason] = useState("Needs extra reverse parking & traffic practice");

  async function loadAll() {
    const [lRes, wRes, eRes, tRes, dRes, lesRes, invRes, cfRes, cvRes] = await Promise.all([
      api.get(`/learners/learners/${id}`),
      api.get(`/learners/learners/${id}/workflow`),
      api.get(`/learners/enrollments?learner_id=${id}`),
      api.get(`/learners/learners/${id}/timeline`),
      api.get(`/learners/learners/${id}/documents`),
      api.get(`/scheduling/lessons?learner_id=${id}`).catch(() => ({ data: [] })),
      api.get(`/billing/invoices?learner_id=${id}`).catch(() => ({ data: [] })),
      api.get(`/platform/custom-fields?entity_type=learner`).catch(() => ({ data: [] })),
      api.get(`/platform/custom-values/learner/${id}`).catch(() => ({ data: {} })),
    ]);
    setLearner(lRes.data);
    setWorkflow(wRes.data);
    setEnrollments(eRes.data);
    setTimeline(tRes.data);
    setDocs(dRes.data);
    setLessons(lesRes.data || []);
    setInvoices(invRes.data || []);
    setCustomDefs(cfRes.data || []);
    setCustomVals(cvRes.data || {});
  }

  useEffect(() => {
    loadAll();
  }, [id]);

  async function handleUpload(file) {
    const fd = new FormData();
    fd.append("kind", docKind);
    fd.append("file", file);
    await api.post(`/learners/learners/${id}/documents`, fd);
    loadAll();
  }

  async function verifyDoc(docId) {
    await api.patch(`/learners/documents/${docId}/verify?verified=true`);
    loadAll();
  }

  async function saveCustomAttrs(e) {
    e.preventDefault();
    await api.put(`/platform/custom-values/learner/${id}`, { values: customVals });
    loadAll();
  }

  async function submitExtraClasses(e) {
    e.preventDefault();
    if (!extraModal) return;
    await api.post(`/learners/enrollments/${extraModal.id}/extra-classes`, {
      count: Number(extraCount),
      reason: extraReason,
    });
    setExtraModal(null);
    loadAll();
  }

  if (!learner) return <div className="p-4 text-sm text-slate-500">Loading learner...</div>;

  const stages = workflow
    ? [
        { label: "1. Enquiry", done: Boolean(workflow.enquiry) || workflow.status !== "new" },
        { label: "2. Trial", done: workflow.trial_count > 0 || Boolean(workflow.enrollment), cta: () => nav(`/book?learner_id=${id}&kind=trial`), ctaLabel: "Book Trial" },
        { label: "3. Docs", done: workflow.docs_complete, cta: () => setTab("documents"), ctaLabel: "Upload" },
        { label: "4. Enrolled & Signed", done: Boolean(workflow.enrollment?.signed), cta: () => nav(`/enroll/${id}`), ctaLabel: "Enroll" },
        { label: "5. Classes", done: workflow.lessons_completed > 0, cta: () => nav(`/book?learner_id=${id}`), ctaLabel: "Book Slot" },
        { label: "6. Extra Classes", done: (workflow.enrollment?.extra_lessons_purchased || 0) > 0, cta: () => enrollments[0] && setExtraModal(enrollments[0]), ctaLabel: "+ Add" },
        { label: "7. Licence", done: Boolean(workflow.licence_stage), cta: () => nav("/licensing"), ctaLabel: "RTO Board" },
        { label: "8. Paid", done: workflow.outstanding === 0 && invoices.length > 0, cta: () => setTab("bills"), ctaLabel: "View Bills" },
      ]
    : [];

  return (
    <div className="space-y-4">
      <Card
        title={`${learner.name} (${learner.code})`}
        actions={
          <div className="flex gap-2 flex-wrap">
            <Button variant="secondary" onClick={() => nav(`/book?learner_id=${learner.id}&kind=trial`)} className="gap-1">
              <CalendarPlus className="w-4 h-4" /> Book Trial
            </Button>
            <Button variant="secondary" onClick={() => nav(`/book?learner_id=${learner.id}`)} className="gap-1">
              <CalendarPlus className="w-4 h-4" /> Book Lesson
            </Button>
            <Button onClick={() => nav(`/enroll/${learner.id}`)}>+ New Enrollment</Button>
          </div>
        }
      >
        <div className="flex flex-wrap gap-3 text-sm text-slate-600 mb-4">
          <span>Phone: <strong>{learner.phone}</strong></span>
          <span>Status: <Badge color="indigo">{learner.status}</Badge></span>
          <span>Vehicle: <strong className="capitalize">{learner.vehicle_interest}</strong></span>
          <span>LL: <strong>{learner.has_ll ? learner.ll_number || "Yes" : "No"}</strong></span>
          {workflow && <span>Dues: <Badge color={workflow.outstanding > 0 ? "red" : "green"}>₹{workflow.outstanding}</Badge></span>}
        </div>

        {/* 8-Stage End-to-End Customer Workflow Stepper */}
        {stages.length > 0 && (
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 pt-3 border-t">
            {stages.map((st) => (
              <div key={st.label} className={`rounded-lg p-2 border text-xs ${st.done ? "bg-emerald-50 border-emerald-200" : "bg-slate-50 border-[#D9D5CC]"}`}>
                <div className="flex items-center gap-1 font-semibold text-slate-800">
                  {st.done ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <Circle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
                  <span className="truncate">{st.label}</span>
                </div>
                {st.cta && (
                  <button onClick={st.cta} className="mt-1 text-[11px] text-[#8A6A2E] hover:underline font-medium">
                    {st.ctaLabel} →
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      <div className="flex gap-2 border-b pb-2 flex-wrap">
        {["overview", "lessons", "bills", "documents", "attributes", "timeline"].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 rounded-lg text-sm capitalize ${
              tab === t ? "bg-[#1F2328] text-white" : "bg-white text-slate-600 border"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card title="Profile Details">
            <dl className="text-sm space-y-1.5">
              <div><dt className="inline text-slate-500">Address:</dt> <dd className="inline">{learner.address || "-"}</dd></div>
              <div><dt className="inline text-slate-500">Pick-up:</dt> <dd className="inline">{learner.pickup_required ? learner.pickup_address : "At School"}</dd></div>
              <div><dt className="inline text-slate-500">Parent:</dt> <dd className="inline">{learner.parent_name || "-"} ({learner.parent_phone || "-"})</dd></div>
              <div><dt className="inline text-slate-500">Source:</dt> <dd className="inline capitalize">{learner.source}</dd></div>
            </dl>
          </Card>

          <Card title="Enrollments & Extra Classes">
            {enrollments.length === 0 && <div className="text-sm text-slate-400">No enrollments yet.</div>}
            <div className="space-y-2">
              {enrollments.map((e) => (
                <div key={e.id} className="p-3 rounded-lg border flex items-center justify-between text-sm gap-2">
                  <div>
                    <div className="font-medium">Enrollment #{e.id} ({e.plan})</div>
                    <div className="text-xs text-slate-500">
                      Lessons: {e.lessons_used} / {e.lessons_total}
                      {e.extra_lessons_purchased > 0 && ` (+${e.extra_lessons_purchased} extra)`}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge color={e.status === "active" ? "green" : "amber"}>{e.status}</Badge>
                    <Button variant="secondary" onClick={() => setExtraModal(e)} className="!px-2.5 !py-1 text-xs gap-1">
                      <PlusCircle className="w-3.5 h-3.5" /> Add Extra Classes
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "lessons" && (
        <Card title={`Scheduled & Past Lessons (${lessons.length})`} actions={<Button onClick={() => nav(`/book?learner_id=${learner.id}`)}>+ Book Lesson</Button>}>
          <div className="space-y-2 text-sm">
            {lessons.length === 0 && <div className="text-slate-400">No lessons booked yet.</div>}
            {lessons.map((l) => (
              <div key={l.id} className="p-2.5 border rounded-lg flex justify-between items-center">
                <div>
                  <div className="font-medium capitalize">{l.kind} lesson #{l.id} {l.is_extra ? "(Extra)" : ""}</div>
                  <div className="text-xs text-slate-500">{new Date(l.start_at).toLocaleString("en-IN", { hour12: true })}</div>
                </div>
                <Badge color={l.status === "completed" ? "green" : l.status === "booked" ? "indigo" : "amber"}>{l.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === "bills" && (
        <Card title={`Invoices (${invoices.length})`} actions={<Button variant="secondary" onClick={() => nav("/billing")}>Open Billing</Button>}>
          <div className="space-y-2 text-sm">
            {invoices.length === 0 && <div className="text-slate-400">No invoices issued yet.</div>}
            {invoices.map((inv) => (
              <div key={inv.id} className="p-2.5 border rounded-lg flex justify-between items-center">
                <div>
                  <div className="font-mono font-medium">{inv.number}</div>
                  <div className="text-xs text-slate-500">Total ₹{inv.total} • Paid ₹{inv.paid_amount}</div>
                </div>
                <Badge color={inv.status === "paid" ? "green" : inv.status === "partial" ? "amber" : "red"}>{inv.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === "attributes" && (
        <Card
          title="Custom Learner Attributes"
          actions={<Button variant="secondary" onClick={() => nav("/admin")} className="gap-1 text-xs"><Sliders className="w-3.5 h-3.5" /> Configure Fields</Button>}
        >
          {customDefs.length === 0 ? (
            <div className="text-sm text-slate-400">No custom fields defined for learners yet. Add them in Admin Console.</div>
          ) : (
            <form onSubmit={saveCustomAttrs} className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {customDefs.map((f) => {
                let opts = [];
                try { opts = JSON.parse(f.options_json || "[]"); } catch {}
                return (
                  <div key={f.field_key}>
                    <label className="block text-xs font-medium text-slate-600 mb-1">{f.label}</label>
                    {f.field_type === "select" && opts.length > 0 ? (
                      <select
                        value={customVals[f.field_key] || ""}
                        onChange={(e) => setCustomVals({ ...customVals, [f.field_key]: e.target.value })}
                        className="w-full rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                      >
                        <option value="">-- Select --</option>
                        {opts.map((o) => <option key={o} value={o}>{o}</option>)}
                      </select>
                    ) : (
                      <input
                        type={f.field_type === "number" ? "number" : f.field_type === "date" ? "date" : "text"}
                        value={customVals[f.field_key] || ""}
                        onChange={(e) => setCustomVals({ ...customVals, [f.field_key]: e.target.value })}
                        className="w-full rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                      />
                    )}
                  </div>
                );
              })}
              <div className="md:col-span-2">
                <Button type="submit">Save Custom Attributes</Button>
              </div>
            </form>
          )}
        </Card>
      )}

      {tab === "timeline" && (
        <Card title="Learner Timeline">
          <div className="space-y-3">
            {timeline.length === 0 && <div className="text-sm text-slate-400">No timeline events yet.</div>}
            {timeline.map((ev) => (
              <div key={ev.id} className="flex items-start gap-3 border-l-2 border-[#8A6A2E] pl-3">
                <div>
                  <div className="text-sm font-medium text-slate-800">{ev.title}</div>
                  {ev.detail && <div className="text-xs text-slate-500">{ev.detail}</div>}
                  <div className="text-[11px] text-slate-400">{new Date(ev.at).toLocaleString("en-IN", { hour12: true })}</div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === "documents" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card title="Upload Document">
            <div className="space-y-3">
              <select
                value={docKind}
                onChange={(e) => setDocKind(e.target.value)}
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
              >
                <option value="id_proof">ID Proof</option>
                <option value="address_proof">Address Proof</option>
                <option value="photo">Photo</option>
                <option value="ll_copy">Learner's Licence Copy</option>
              </select>
              <FileCapture label="Capture or choose image" onFile={handleUpload} />
              <div className="text-xs text-slate-600">
                Missing required: {docs.checklist.missing.length ? docs.checklist.missing.join(", ") : "None (Complete!)"}
              </div>
            </div>
          </Card>

          <Card title="Uploaded Documents">
            <div className="space-y-2">
              {docs.documents.map((d) => (
                <div key={d.id} className="flex items-center justify-between p-2 border rounded-lg text-sm">
                  <div>
                    <div className="font-medium">{d.kind}</div>
                    <a href={d.file_path} target="_blank" rel="noreferrer" className="text-xs text-[#8A6A2E] underline">
                      View file
                    </a>
                  </div>
                  {d.verified ? (
                    <Badge color="green">Verified</Badge>
                  ) : (
                    <Button variant="secondary" onClick={() => verifyDoc(d.id)}>Verify</Button>
                  )}
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {extraModal && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-md p-5 space-y-4 shadow-xl">
            <h3 className="font-bold text-slate-900">Add Extra Classes (Enrollment #{extraModal.id})</h3>
            <p className="text-xs text-slate-500">
              Adds additional lessons to the learner's course allowance and appends a taxable charge at ₹{extraModal.extra_lesson_price}/lesson.
            </p>
            <form onSubmit={submitExtraClasses} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Number of Extra Classes</label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={extraCount}
                  onChange={(e) => setExtraCount(e.target.value)}
                  className="w-full rounded-lg border px-3 py-1.5 text-sm"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Reason / Focus Area</label>
                <input
                  value={extraReason}
                  onChange={(e) => setExtraReason(e.target.value)}
                  className="w-full rounded-lg border px-3 py-1.5 text-sm"
                />
              </div>
              <div className="text-xs font-semibold text-[#8A6A2E]">
                Total Charge: ₹{Number(extraCount || 0) * extraModal.extra_lesson_price}
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => setExtraModal(null)}>Cancel</Button>
                <Button type="submit">Confirm & Bill</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
