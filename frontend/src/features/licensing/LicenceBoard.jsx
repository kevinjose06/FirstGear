import { useEffect, useState } from "react";
import { api } from "../../shared/api";

const STAGE_LABELS = {
  documents_pending: "Docs Pending",
  documents_collected: "Docs Collected",
  ll_test_scheduled: "LL Scheduled",
  ll_issued: "LL Issued",
  test_eligible: "Test Eligible",
  test_booked: "Test Booked",
  test_passed: "Passed",
  test_failed: "Failed",
  ll_expired: "LL Expired",
};

const alertBadge = (level, days) => {
  if (days === null || days === undefined) return null;
  const cls =
    level === "red"
      ? "bg-red-100 text-red-700"
      : level === "amber"
      ? "bg-amber-100 text-amber-800"
      : "bg-[#F5F3EE] text-slate-600";
  return (
    <span className={`rounded px-2 py-0.5 text-[11px] font-semibold ${cls}`}>
      {days < 0 ? `Expired ${Math.abs(days)}d ago` : `LL expires in ${days}d`}
    </span>
  );
};

export default function LicenceBoard() {
  const [board, setBoard] = useState(null);
  const [stageFilter, setStageFilter] = useState("documents_pending");
  const [selected, setSelected] = useState(null);
  const [llNumber, setLlNumber] = useState("");
  const [llIssueDate, setLlIssueDate] = useState("");
  const [testDate, setTestDate] = useState("");
  const [testSlot, setTestSlot] = useState("09:00");
  const [overrideDues, setOverrideDues] = useState(false);
  const [feeKind, setFeeKind] = useState("test_fee");
  const [feeAmount, setFeeAmount] = useState("350");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadBoard = () => {
    api.get("/licensing/board").then((r) => setBoard(r.data));
  };

  useEffect(() => {
    loadBoard();
  }, []);

  const openCase = (c) => {
    setSelected(c);
    setLlNumber(c.ll_number || "");
    setLlIssueDate(c.ll_issue_date || "");
    setTestDate(c.rto_test_date || c.earliest_test_date || "");
    setMsg("");
    setErr("");
  };

  const handleSaveDates = async () => {
    setErr("");
    setMsg("");
    try {
      const res = await api.patch(`/licensing/cases/${selected.id}`, {
        ll_number: llNumber || undefined,
        ll_issue_date: llIssueDate || undefined,
      });
      setSelected(res.data);
      setMsg("Case updated.");
      loadBoard();
    } catch (e) {
      setErr(e?.response?.data?.detail || "Update failed");
    }
  };

  const handleBookTest = async () => {
    setErr("");
    setMsg("");
    try {
      const res = await api.post(`/licensing/cases/${selected.id}/book-test`, {
        test_date: testDate,
        slot: testSlot,
        override_dues: overrideDues,
      });
      setSelected(res.data);
      setMsg("Driving test booked & vehicle reserved.");
      loadBoard();
    } catch (e) {
      setErr(e?.response?.data?.detail || "Could not book test");
    }
  };

  const handleResult = async (result) => {
    setErr("");
    setMsg("");
    try {
      const res = await api.post(`/licensing/cases/${selected.id}/result`, {
        result,
        remarks: result === "pass" ? "Passed RTO test" : "Needs extra practice",
      });
      setSelected(res.data);
      setMsg(
        result === "pass"
          ? `Marked PASSED.${res.data.next_course ? ` Suggested next: ${res.data.next_course}` : ""}`
          : `Marked FAILED. Proposed retest: ${res.data.proposed_retest_date}`
      );
      loadBoard();
    } catch (e) {
      setErr(e?.response?.data?.detail || "Could not record result");
    }
  };

  const handleFee = async () => {
    setErr("");
    setMsg("");
    try {
      await api.post(`/licensing/cases/${selected.id}/fees`, {
        kind: feeKind,
        amount: Number(feeAmount),
      });
      setMsg("Government fee recorded.");
    } catch (e) {
      setErr(e?.response?.data?.detail || "Fee entry failed");
    }
  };

  if (!board) return <div className="p-4 text-slate-500">Loading licence board...</div>;

  return (
    <div className="p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Licence &amp; RTO Board</h1>
          <p className="text-sm text-slate-500">30-day LL wait &amp; 6-month expiry tracked automatically.</p>
        </div>
        <button
          onClick={() => api.post("/licensing/run-checks").then(loadBoard)}
          className="rounded-lg border border-[#CFCABF] bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50"
        >
          Run Daily Checks
        </button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 bg-white rounded border border-[#D9D5CC] p-3">
        <div className="flex items-center gap-2">
          <label className="text-xs font-semibold uppercase tracking-wide text-[#4B5058]">Stage:</label>
          <select
            value={stageFilter}
            onChange={(e) => setStageFilter(e.target.value)}
            className="rounded border border-[#CFCABF] bg-white px-3 py-1.5 text-sm font-medium text-[#1A1D21] focus:border-[#8A6A2E] focus:outline-none"
          >
            <option value="all">
              All Stages ({Object.values(board.columns).reduce((sum, arr) => sum + (arr?.length || 0), 0)})
            </option>
            {Object.entries(STAGE_LABELS).map(([stage, label]) => (
              <option key={stage} value={stage}>
                {label} ({(board.columns[stage] || []).length})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="space-y-4">
        {Object.entries(STAGE_LABELS)
          .filter(([stage]) => stageFilter === "all" || stageFilter === stage)
          .map(([stage, label]) => {
            const cards = board.columns[stage] || [];
            return (
              <div key={stage} className="rounded border border-[#D9D5CC] bg-white p-4">
                <div className="mb-3 flex items-center justify-between border-b border-[#E7E3DA] pb-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-[#4B5058]">{label}</span>
                  <span className="rounded-sm bg-[#F0EEE8] border border-[#D9D5CC] px-2 py-0.5 text-xs font-semibold text-[#1A1D21] tabular-nums">
                    {cards.length}
                  </span>
                </div>
                {cards.length === 0 ? (
                  <div className="text-xs text-[#8B857A] py-2">No learners in this stage.</div>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    {cards.map((c) => (
                      <button
                        key={c.id}
                        onClick={() => openCase(c)}
                        className="w-full rounded border border-[#D9D5CC] bg-[#F5F3EE] p-3 text-left hover:bg-[#EFECE5] hover:border-[#8A6A2E] transition-colors"
                      >
                        <p className="font-semibold text-[#1A1D21]">{c.learner_name || `Learner #${c.learner_id}`}</p>
                        {c.ll_number && <p className="text-xs font-mono text-[#6B7078] mt-0.5">LL: {c.ll_number}</p>}
                        {c.earliest_test_date && (
                          <p className="mt-1 text-xs text-[#4B5058]">Eligible: {c.earliest_test_date}</p>
                        )}
                        <div className="mt-1.5">{alertBadge(c.alert_level, c.days_left)}</div>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
      </div>

      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-5 shadow-xl space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  {selected.learner_name || `Learner #${selected.learner_id}`}
                </h2>
                <p className="text-xs text-slate-500">Stage: {STAGE_LABELS[selected.stage] || selected.stage}</p>
              </div>
              <button onClick={() => setSelected(null)} className="text-sm font-semibold text-slate-500">
                Close
              </button>
            </div>

            {msg && <div className="rounded-lg bg-emerald-50 p-2.5 text-sm text-emerald-700">{msg}</div>}
            {err && <div className="rounded-lg bg-red-50 p-2.5 text-sm text-red-700">{err}</div>}

            <div className="space-y-2 rounded-xl border border-[#D9D5CC] p-3">
              <h3 className="text-sm font-semibold text-slate-800">Learner&apos;s Licence Details</h3>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  placeholder="LL Number"
                  value={llNumber}
                  onChange={(e) => setLlNumber(e.target.value)}
                  className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                />
                <input
                  type="date"
                  value={llIssueDate}
                  onChange={(e) => setLlIssueDate(e.target.value)}
                  className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                />
              </div>
              <button
                onClick={handleSaveDates}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white"
              >
                Save LL Dates
              </button>
            </div>

            <div className="space-y-2 rounded-xl border border-[#D9D5CC] p-3">
              <h3 className="text-sm font-semibold text-slate-800">Book Driving Test</h3>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="date"
                  value={testDate}
                  onChange={(e) => setTestDate(e.target.value)}
                  className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                />
                <input
                  type="text"
                  value={testSlot}
                  onChange={(e) => setTestSlot(e.target.value)}
                  placeholder="09:00"
                  className="rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                />
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={overrideDues}
                  onChange={(e) => setOverrideDues(e.target.checked)}
                />
                Override outstanding balance check
              </label>
              <div className="flex gap-2">
                <button
                  onClick={handleBookTest}
                  className="rounded-lg bg-[#1F2328] px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Book Test &amp; Reserve Car
                </button>
                <button
                  onClick={() => handleResult("pass")}
                  className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Mark Pass
                </button>
                <button
                  onClick={() => handleResult("fail")}
                  className="rounded-lg bg-red-600 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Mark Fail
                </button>
              </div>
            </div>

            <div className="space-y-2 rounded-xl border border-[#D9D5CC] p-3">
              <h3 className="text-sm font-semibold text-slate-800">Record RTO Government Fee</h3>
              <div className="flex gap-2">
                <select
                  value={feeKind}
                  onChange={(e) => setFeeKind(e.target.value)}
                  className="rounded-lg border border-[#CFCABF] px-2 py-1.5 text-sm"
                >
                  <option value="ll_fee">LL Fee</option>
                  <option value="test_fee">Test Fee</option>
                  <option value="licence_fee">Licence Fee</option>
                </select>
                <input
                  type="number"
                  value={feeAmount}
                  onChange={(e) => setFeeAmount(e.target.value)}
                  className="w-24 rounded-lg border border-[#CFCABF] px-2 py-1.5 text-sm"
                />
                <button
                  onClick={handleFee}
                  className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Add Fee
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
