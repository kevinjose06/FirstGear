import { useEffect, useState } from "react";
import { api } from "../../shared/api";
import { useAuth } from "../../shared/auth";

export default function PracticeTest() {
  const { user } = useAuth();
  const learnerId = user?.learner_id || 1;

  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [attempts, setAttempts] = useState([]);
  const [seconds, setSeconds] = useState(0);
  const [loading, setLoading] = useState(false);

  const loadNewTest = async () => {
    setLoading(true);
    setResult(null);
    setAnswers({});
    setIdx(0);
    setSeconds(0);
    try {
      const res = await api.get("/progress/practice/new?count=15");
      setQuestions(res.data || []);
    } finally {
      setLoading(false);
    }
  };

  const loadAttempts = () => {
    api.get(`/progress/practice/attempts?learner_id=${learnerId}`).then((r) => setAttempts(r.data || []));
  };

  useEffect(() => {
    loadNewTest();
    loadAttempts();
  }, [learnerId]);

  useEffect(() => {
    if (result || questions.length === 0) return;
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [result, questions.length]);

  const handleSubmit = async () => {
    const res = await api.post("/progress/practice/submit", {
      learner_id: learnerId,
      answers,
    });
    setResult(res.data);
    loadAttempts();
  };

  if (loading) return <div className="p-4 text-slate-500">Loading practice test...</div>;

  const current = questions[idx];
  const mins = String(Math.floor(seconds / 60)).padStart(2, "0");
  const secs = String(seconds % 60).padStart(2, "0");

  return (
    <div className="mx-auto max-w-2xl p-4 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">LL Practice Test</h1>
          <p className="text-xs text-slate-500">Pass mark: 60% • Ready for RTO LL: 2 attempts ≥ 80%</p>
        </div>
        {!result && (
          <span className="rounded-lg bg-[#F5F3EE] px-3 py-1 font-mono text-sm font-semibold text-slate-700">
            {mins}:{secs}
          </span>
        )}
      </div>

      {result ? (
        <div className="space-y-4">
          <div
            className={`rounded-xl border p-4 ${
              result.attempt.passed ? "border-emerald-200 bg-emerald-50" : "border-red-200 bg-red-50"
            }`}
          >
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Score: {result.attempt.score_pct}% ({result.attempt.correct}/{result.attempt.total})
                </h2>
                <p className="text-sm text-slate-700">
                  {result.attempt.passed ? "Passed!" : "Keep practising — aim for 60%+"}
                  {result.ready_for_ll ? " • You are ready for the real LL test!" : ""}
                </p>
              </div>
              <button
                onClick={loadNewTest}
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
              >
                Retake
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {result.review.map((r, i) => (
              <div key={r.question_id} className="rounded-xl border border-[#D9D5CC] bg-white p-4">
                <p className="text-sm font-semibold text-slate-900">
                  {i + 1}. {r.text}
                </p>
                <p className={`mt-1 text-xs font-medium ${r.is_correct ? "text-emerald-700" : "text-red-700"}`}>
                  Your answer: {r.options[r.selected_index]} • Correct: {r.options[r.correct_index]}
                </p>
                {r.explanation && <p className="mt-1 text-xs text-slate-500">{r.explanation}</p>}
              </div>
            ))}
          </div>
        </div>
      ) : current ? (
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap gap-1.5">
            {questions.map((q, i) => (
              <button
                key={q.id}
                onClick={() => setIdx(i)}
                className={`h-2.5 w-6 rounded-full transition ${
                  i === idx
                    ? "bg-slate-900"
                    : answers[q.id] !== undefined
                    ? "bg-emerald-400"
                    : "bg-slate-200"
                }`}
              />
            ))}
          </div>

          <div className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            Question {idx + 1} of {questions.length} • {current.category}
          </div>
          <h2 className="text-base font-semibold text-slate-900">{current.text}</h2>

          <div className="space-y-2">
            {current.options.map((opt, optIdx) => {
              const selected = answers[current.id] === optIdx;
              return (
                <button
                  key={optIdx}
                  onClick={() => setAnswers((prev) => ({ ...prev, [current.id]: optIdx }))}
                  className={`w-full rounded-xl border px-4 py-3 text-left text-sm transition ${
                    selected
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-[#D9D5CC] bg-slate-50 text-slate-800 hover:bg-[#F5F3EE]"
                  }`}
                >
                  {opt}
                </button>
              );
            })}
          </div>

          <div className="flex items-center justify-between pt-2">
            <button
              disabled={idx === 0}
              onClick={() => setIdx((i) => i - 1)}
              className="rounded-lg border border-[#CFCABF] px-4 py-2 text-sm font-medium disabled:opacity-40"
            >
              Previous
            </button>
            {idx < questions.length - 1 ? (
              <button
                onClick={() => setIdx((i) => i + 1)}
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
              >
                Next
              </button>
            ) : (
              <button
                onClick={handleSubmit}
                disabled={Object.keys(answers).length === 0}
                className="rounded-lg bg-emerald-600 px-5 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Submit Test
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4 text-sm text-slate-500">
          No practice questions seeded yet.
        </div>
      )}

      {attempts.length > 0 && (
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-4">
          <h3 className="mb-2 text-sm font-semibold text-slate-900">Past Attempts</h3>
          <div className="divide-y divide-slate-100 text-sm">
            {attempts.map((a) => (
              <div key={a.id} className="flex items-center justify-between py-2">
                <span className="text-slate-600">{new Date(a.taken_at).toLocaleDateString("en-IN")}</span>
                <span className="font-semibold">
                  {a.score_pct}% ({a.correct}/{a.total})
                </span>
                <span className={`text-xs font-semibold ${a.passed ? "text-emerald-700" : "text-red-600"}`}>
                  {a.passed ? "PASS" : "FAIL"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
