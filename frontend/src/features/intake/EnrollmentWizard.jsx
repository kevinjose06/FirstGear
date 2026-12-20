import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AlertCircle } from "lucide-react";
import { api } from "../../shared/api";
import { showToast } from "../../shared/toast";
import { Card } from "../../shared/ui/Card";
import { Button } from "../../shared/ui/Button";
import { SignaturePad } from "../../shared/ui/SignaturePad";
import { FileCapture } from "../../shared/ui/FileCapture";

export default function EnrollmentWizard() {
  const { learnerId } = useParams();
  const nav = useNavigate();
  const [learner, setLearner] = useState(null);
  const [hasLlDoc, setHasLlDoc] = useState(false);
  const [courses, setCourses] = useState([]);
  const [courseId, setCourseId] = useState("");
  const [plan, setPlan] = useState("full");
  const [enrollment, setEnrollment] = useState(null);
  const [formPreview, setFormPreview] = useState(null);

  async function loadData() {
    const [cRes, lRes, dRes] = await Promise.all([
      api.get("/learners/courses"),
      api.get(`/learners/learners/${learnerId}`),
      api.get(`/learners/learners/${learnerId}/documents`),
    ]);
    setCourses(cRes.data);
    if (cRes.data.length > 0 && !courseId) setCourseId(String(cRes.data[0].id));
    setLearner(lRes.data);
    const docs = dRes.data?.documents || [];
    setHasLlDoc(docs.some((d) => d.kind === "ll_copy"));
  }

  useEffect(() => {
    loadData();
  }, [learnerId]);

  const canEnroll = Boolean(learner?.has_ll || hasLlDoc);

  async function uploadLl(file) {
    const fd = new FormData();
    fd.append("kind", "ll_copy");
    fd.append("file", file);
    await api.post(`/learners/learners/${learnerId}/documents`, fd);
    showToast("Learner's Licence uploaded.", "success");
    await loadData();
  }

  async function createEnrollment(e) {
    e.preventDefault();
    if (!canEnroll) {
      showToast("Please upload the Learner's Licence (LL) before enrolling.", "error");
      return;
    }
    const res = await api.post("/learners/enrollments", {
      learner_id: Number(learnerId),
      course_id: Number(courseId),
      plan,
    });
    setEnrollment(res.data);
    const formRes = await api.get(`/learners/enrollments/${res.data.id}/form`);
    setFormPreview(formRes.data);
  }

  async function handleSign(blob) {
    const fd = new FormData();
    fd.append("file", blob, "signature.png");
    await api.post(`/learners/enrollments/${enrollment.id}/sign`, fd);
    nav(`/learners/${learnerId}`);
  }

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      {!enrollment ? (
        <Card title="Step 1: Choose Course & Payment Plan">
          {learner && !canEnroll && (
            <div className="mb-4 p-3 rounded border border-[#A32A2A] bg-white space-y-3">
              <div className="flex items-start gap-2 text-xs text-[#A32A2A]">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  A valid <strong>Learner&apos;s Licence (LL)</strong> is required before enrolling{" "}
                  <strong>{learner.name}</strong>. Upload a photo or PDF below to continue.
                </span>
              </div>
              <FileCapture label="Upload Learner's Licence (Photo or PDF)" onFile={uploadLl} />
            </div>
          )}

          <form onSubmit={createEnrollment} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#4B5058] mb-1">Course</label>
              <select
                value={courseId}
                onChange={(e) => setCourseId(e.target.value)}
                className="w-full rounded border border-[#CFCABF] px-3 py-2 text-sm bg-white"
              >
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.code}) — ₹{c.price} ({c.lessons_total || "Per"} lessons)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#4B5058] mb-1">Payment Plan</label>
              <select
                value={plan}
                onChange={(e) => setPlan(e.target.value)}
                className="w-full rounded border border-[#CFCABF] px-3 py-2 text-sm bg-white"
              >
                <option value="full">Full Payment</option>
                <option value="half_half">50% Now / 50% Before Test</option>
              </select>
            </div>
            <Button type="submit" disabled={!canEnroll}>
              Create Enrollment & Review Form
            </Button>
          </form>
        </Card>
      ) : (
        <Card title="Step 2: Review & E-Sign Enrollment Form">
          {formPreview && (
            <div className="space-y-4 text-sm">
              <div className="p-3 bg-[#F5F3EE] rounded border border-[#D9D5CC] space-y-1">
                <div><strong>Learner:</strong> {formPreview.learner.name} (<span className="font-mono">{formPreview.learner.code}</span>)</div>
                <div><strong>Course:</strong> {formPreview.course.name} — ₹{formPreview.course.price}</div>
                <div><strong>Lessons:</strong> {formPreview.lessons_total}</div>
              </div>
              <ul className="list-disc pl-5 text-xs text-[#4B5058] space-y-1">
                {formPreview.terms.map((t, i) => <li key={i}>{t}</li>)}
              </ul>
              <div>
                <div className="text-xs font-medium text-[#4B5058] mb-1">Sign below:</div>
                <SignaturePad onSave={handleSign} />
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
