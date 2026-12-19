import { useEffect, useState } from "react";
import { useAuth } from "../../shared/auth";
import { api } from "../../shared/api";
import { showToast } from "../../shared/toast";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { FileCapture } from "../../shared/ui/FileCapture";

export default function LearnerHomePage() {
  const { user } = useAuth();
  const [learner, setLearner] = useState(null);
  const [enrollments, setEnrollments] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [docs, setDocs] = useState({ documents: [], checklist: { missing: [], complete: false } });
  const [docKind, setDocKind] = useState("ll_copy");

  async function loadAll() {
    if (!user?.learner_id) return;
    const [l, e, t, d] = await Promise.all([
      api.get(`/learners/learners/${user.learner_id}`),
      api.get(`/learners/enrollments?learner_id=${user.learner_id}`),
      api.get(`/learners/learners/${user.learner_id}/timeline`),
      api.get(`/learners/learners/${user.learner_id}/documents`),
    ]);
    setLearner(l.data);
    setEnrollments(e.data);
    setTimeline(t.data);
    setDocs(d.data);
  }

  useEffect(() => {
    loadAll();
  }, [user]);

  async function handleUpload(file) {
    const fd = new FormData();
    fd.append("kind", docKind);
    fd.append("file", file);
    await api.post(`/learners/learners/${user.learner_id}/documents`, fd);
    showToast("Document uploaded successfully.", "success");
    loadAll();
  }

  if (!user?.learner_id) {
    return <Card title="Welcome">Select a learner or parent account to view course progress.</Card>;
  }

  return (
    <div className="space-y-4">
      {learner && (
        <Card title={`Welcome, ${learner.name}`}>
          <div className="flex flex-wrap gap-3 text-sm text-[#4B5058]">
            <span>Code: <strong className="font-mono text-[#1A1D21]">{learner.code}</strong></span>
            <span>Status: <Badge color="indigo">{learner.status}</Badge></span>
            <span>
              Learner&apos;s Licence:{" "}
              <Badge color={learner.has_ll ? "green" : "amber"}>
                {learner.has_ll ? "Submitted" : "Required to Enroll"}
              </Badge>
            </span>
          </div>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="My Course">
          {enrollments.length === 0 && (
            <div className="text-sm text-[#6B7078]">
              No active course yet. Please submit your Learner&apos;s Licence (LL) below to enroll.
            </div>
          )}
          {enrollments.map((e) => (
            <div key={e.id} className="p-3 border border-[#D9D5CC] rounded flex justify-between items-center text-sm mb-2">
              <div>
                <div className="font-semibold text-[#1A1D21]">Enrollment #{e.id}</div>
                <div className="text-xs text-[#6B7078] tabular-nums">
                  Lessons used: {e.lessons_used} / {e.lessons_total}
                </div>
              </div>
              <Badge color={e.status === "active" ? "green" : "amber"}>{e.status}</Badge>
            </div>
          ))}
        </Card>

        <Card title="Submit Documents & Learner's Licence">
          <div className="space-y-3">
            <select
              value={docKind}
              onChange={(e) => setDocKind(e.target.value)}
              className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm"
            >
              <option value="ll_copy">Learner&apos;s Licence (LL) — Photo or PDF</option>
              <option value="id_proof">Aadhaar Card / ID Proof — Photo or PDF</option>
              <option value="address_proof">Address Proof — Photo or PDF</option>
              <option value="photo">Passport Photo</option>
            </select>
            <FileCapture label="Upload Photo or PDF" onFile={handleUpload} />
            {docs.documents.length > 0 && (
              <div className="space-y-1.5 pt-2 border-t border-[#E7E3DA]">
                {docs.documents.map((d) => (
                  <div key={d.id} className="flex items-center justify-between text-xs">
                    <a href={d.file_path} target="_blank" rel="noreferrer" className="text-[#8A6A2E] hover:underline font-medium">
                      {d.kind.replace(/_/g, " ")}
                    </a>
                    <Badge color={d.verified ? "green" : "slate"}>{d.verified ? "Verified" : "Submitted"}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>

      <Card title="Recent Activity">
        <div className="space-y-2">
          {timeline.length === 0 && <div className="text-sm text-[#6B7078]">No activity yet.</div>}
          {timeline.slice(0, 8).map((ev) => (
            <div key={ev.id} className="text-sm border-b border-[#E7E3DA] pb-2 last:border-b-0">
              <div className="font-medium text-[#1A1D21]">{ev.title}</div>
              <div className="text-xs text-[#6B7078]">{new Date(ev.at).toLocaleString()}</div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
