import { useEffect, useState } from "react";
import { api } from "../../shared/api";
import { useAuth } from "../../shared/auth";

export default function MyLicence() {
  const { user } = useAuth();
  const learnerId = user?.learner_id || 1;
  const [cases, setCases] = useState([]);

  useEffect(() => {
    api.get(`/licensing/cases?learner_id=${learnerId}`).then((r) => setCases(r.data || []));
  }, [learnerId]);

  return (
    <div className="mx-auto max-w-2xl p-4 space-y-4">
      <h1 className="text-xl font-bold text-slate-900">My Licence Status</h1>
      {cases.length === 0 ? (
        <div className="rounded-xl border border-[#D9D5CC] bg-white p-6 text-sm text-slate-500">
          No active licence case yet.
        </div>
      ) : (
        cases.map((c) => (
          <div key={c.id} className="rounded-xl border border-[#D9D5CC] bg-white p-4 shadow-sm space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold uppercase text-slate-800">{c.stage.replaceAll("_", " ")}</span>
              {c.days_left !== null && (
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    c.alert_level === "red"
                      ? "bg-red-100 text-red-700"
                      : c.alert_level === "amber"
                      ? "bg-amber-100 text-amber-800"
                      : "bg-emerald-100 text-emerald-700"
                  }`}
                >
                  {c.days_left} days left on LL
                </span>
              )}
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm text-slate-600">
              <div>LL Number: {c.ll_number || "Pending"}</div>
              <div>LL Issue: {c.ll_issue_date || "Pending"}</div>
              <div>Test Eligible: {c.earliest_test_date || "—"}</div>
              <div>LL Expiry: {c.ll_expiry_date || "—"}</div>
              {c.rto_test_date && (
                <div className="col-span-2 font-medium text-[#8A6A2E]">
                  RTO Test: {c.rto_test_date} at {c.rto_test_slot}
                </div>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  );
}
