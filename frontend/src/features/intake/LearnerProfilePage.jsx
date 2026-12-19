import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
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
  const [enrollments, setEnrollments] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [docs, setDocs] = useState({ documents: [], checklist: { missing: [], complete: false } });
  const [docKind, setDocKind] = useState("id_proof");

  async function loadAll() {
    const [lRes, eRes, tRes, dRes] = await Promise.all([
      api.get(`/learners/learners/${id}`),
      api.get(`/learners/enrollments?learner_id=${id}`),
      api.get(`/learners/learners/${id}/timeline`),
      api.get(`/learners/learners/${id}/documents`),
    ]);
    setLearner(lRes.data);
    setEnrollments(eRes.data);
    setTimeline(tRes.data);
    setDocs(dRes.data);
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

  if (!learner) return <div className="p-4 text-sm text-slate-500">Loading learner...</div>;

  return (
    <div className="space-y-4">
      <Card
        title={`${learner.name} (${learner.code})`}
        actions={
          <Button onClick={() => nav(`/enroll/${learner.id}`)}>+ New Enrollment</Button>
        }
      >
        <div className="flex flex-wrap gap-3 text-sm text-slate-600">
          <span>Phone: <strong>{learner.phone}</strong></span>
          <span>Status: <Badge color="indigo">{learner.status}</Badge></span>
          <span>Vehicle: <strong className="capitalize">{learner.vehicle_interest}</strong></span>
          <span>LL: <strong>{learner.has_ll ? learner.ll_number || "Yes" : "No"}</strong></span>
        </div>
      </Card>

      <div className="flex gap-2 border-b pb-2">
        {["overview", "timeline", "documents"].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 rounded-lg text-sm capitalize ${
              tab === t ? "bg-indigo-600 text-white" : "bg-white text-slate-600 border"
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
            </dl>
          </Card>

          <Card title="Enrollments">
            {enrollments.length === 0 && <div className="text-sm text-slate-400">No enrollments yet.</div>}
            <div className="space-y-2">
              {enrollments.map((e) => (
                <div key={e.id} className="p-3 rounded-lg border flex items-center justify-between text-sm">
                  <div>
                    <div className="font-medium">Enrollment #{e.id} ({e.plan})</div>
                    <div className="text-xs text-slate-500">Lessons: {e.lessons_used} / {e.lessons_total}</div>
                  </div>
                  <Badge color={e.status === "active" ? "green" : "amber"}>{e.status}</Badge>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "timeline" && (
        <Card title="Learner Timeline">
          <div className="space-y-3">
            {timeline.length === 0 && <div className="text-sm text-slate-400">No timeline events yet.</div>}
            {timeline.map((ev) => (
              <div key={ev.id} className="flex items-start gap-3 border-l-2 border-indigo-300 pl-3">
                <div>
                  <div className="text-sm font-medium text-slate-800">{ev.title}</div>
                  {ev.detail && <div className="text-xs text-slate-500">{ev.detail}</div>}
                  <div className="text-[11px] text-slate-400">{new Date(ev.at).toLocaleString()}</div>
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
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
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
                    <a href={d.file_path} target="_blank" rel="noreferrer" className="text-xs text-indigo-600 underline">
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
    </div>
  );
}
