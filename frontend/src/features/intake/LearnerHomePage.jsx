import { useEffect, useState } from "react";
import { useAuth } from "../../shared/auth";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";

export default function LearnerHomePage() {
  const { user } = useAuth();
  const [learner, setLearner] = useState(null);
  const [enrollments, setEnrollments] = useState([]);
  const [timeline, setTimeline] = useState([]);

  useEffect(() => {
    if (!user?.learner_id) return;
    Promise.all([
      api.get(`/learners/learners/${user.learner_id}`),
      api.get(`/learners/enrollments?learner_id=${user.learner_id}`),
      api.get(`/learners/learners/${user.learner_id}/timeline`),
    ]).then(([l, e, t]) => {
      setLearner(l.data);
      setEnrollments(e.data);
      setTimeline(t.data);
    });
  }, [user]);

  if (!user?.learner_id) {
    return <Card title="Welcome">Select a learner or parent account to view course progress.</Card>;
  }

  return (
    <div className="space-y-4">
      {learner && (
        <Card title={`Welcome, ${learner.name}`}>
          <div className="flex gap-3 text-sm">
            <span>Code: <strong>{learner.code}</strong></span>
            <span>Status: <Badge color="indigo">{learner.status}</Badge></span>
          </div>
        </Card>
      )}

      <Card title="My Course">
        {enrollments.length === 0 && <div className="text-sm text-slate-400">No active course yet.</div>}
        {enrollments.map((e) => (
          <div key={e.id} className="p-3 border rounded-lg flex justify-between items-center text-sm">
            <div>
              <div className="font-semibold">Enrollment #{e.id}</div>
              <div className="text-xs text-slate-500">Lessons used: {e.lessons_used} / {e.lessons_total}</div>
            </div>
            <Badge color={e.status === "active" ? "green" : "amber"}>{e.status}</Badge>
          </div>
        ))}
      </Card>

      <Card title="Recent Activity">
        <div className="space-y-2">
          {timeline.slice(0, 8).map((ev) => (
            <div key={ev.id} className="text-sm border-b pb-2 last:border-b-0">
              <div className="font-medium">{ev.title}</div>
              <div className="text-xs text-slate-400">{new Date(ev.at).toLocaleString()}</div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
