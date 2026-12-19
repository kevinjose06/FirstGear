import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Button } from "../../shared/ui/Button";
import { SignaturePad } from "../../shared/ui/SignaturePad";

export default function EnrollmentWizard() {
  const { learnerId } = useParams();
  const nav = useNavigate();
  const [courses, setCourses] = useState([]);
  const [courseId, setCourseId] = useState("");
  const [plan, setPlan] = useState("full");
  const [enrollment, setEnrollment] = useState(null);
  const [formPreview, setFormPreview] = useState(null);

  useEffect(() => {
    api.get("/learners/courses").then((r) => {
      setCourses(r.data);
      if (r.data.length > 0) setCourseId(String(r.data[0].id));
    });
  }, []);

  async function createEnrollment(e) {
    e.preventDefault();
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
          <form onSubmit={createEnrollment} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Course</label>
              <select
                value={courseId}
                onChange={(e) => setCourseId(e.target.value)}
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
              >
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.code}) — ₹{c.price} ({c.lessons_total || "Per"} lessons)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Payment Plan</label>
              <select
                value={plan}
                onChange={(e) => setPlan(e.target.value)}
                className="w-full rounded-lg border border-[#CFCABF] px-3 py-2 text-sm"
              >
                <option value="full">Full Payment</option>
                <option value="half_half">50% Now / 50% Before Test</option>
              </select>
            </div>
            <Button type="submit">Create Enrollment & Review Form</Button>
          </form>
        </Card>
      ) : (
        <Card title="Step 2: Review & E-Sign Enrollment Form">
          {formPreview && (
            <div className="space-y-4 text-sm">
              <div className="p-3 bg-slate-50 rounded-lg border space-y-1">
                <div><strong>Learner:</strong> {formPreview.learner.name} ({formPreview.learner.code})</div>
                <div><strong>Course:</strong> {formPreview.course.name} — ₹{formPreview.course.price}</div>
                <div><strong>Lessons:</strong> {formPreview.lessons_total}</div>
              </div>
              <ul className="list-disc pl-5 text-xs text-slate-600 space-y-1">
                {formPreview.terms.map((t, i) => <li key={i}>{t}</li>)}
              </ul>
              <div>
                <div className="text-xs font-medium text-slate-700 mb-1">Sign below:</div>
                <SignaturePad onSave={handleSign} />
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
