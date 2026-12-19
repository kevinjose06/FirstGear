import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../../shared/auth";
import { api } from "../../shared/api";
import { showToast } from "../../shared/toast";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { Button } from "../../shared/ui/Button";
import { FileCapture } from "../../shared/ui/FileCapture";

const MAX_FILE_BYTES = 3 * 1024 * 1024; // 3 MB

function formatStatus(status) {
  if (!status) return "";
  const text = String(status).replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-IN", { hour12: true });
}

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("en-IN");
}

function statusColor(status) {
  if (["active", "completed", "paid", "verified", "approved"].includes(status)) return "green";
  if (["pending_sign", "pending", "partial", "booked"].includes(status)) return "amber";
  if (["cancelled", "cancelled_late", "dropped", "overdue"].includes(status)) return "red";
  return "indigo";
}

export default function LearnerHomePage() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const tab = searchParams.get("tab") || "overview";
  const [learner, setLearner] = useState(null);
  const [workflow, setWorkflow] = useState(null);
  const [enrollments, setEnrollments] = useState([]);
  const [courses, setCourses] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [outstanding, setOutstanding] = useState(0);
  const [licenceCases, setLicenceCases] = useState([]);
  const [progress, setProgress] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [docs, setDocs] = useState({ documents: [], checklist: { missing: [], complete: false } });

  const [selectedCourseId, setSelectedCourseId] = useState("");
  const [plan, setPlan] = useState("full");
  const [enrolling, setEnrolling] = useState(false);

  const [docKind, setDocKind] = useState("ll_copy");
  const [pendingDocFile, setPendingDocFile] = useState(null);
  const [uploadingDoc, setUploadingDoc] = useState(false);

  const [signingEnrollmentId, setSigningEnrollmentId] = useState(null);
  const [signImageFile, setSignImageFile] = useState(null);
  const [signImagePreview, setSignImagePreview] = useState(null);
  const [submittingSign, setSubmittingSign] = useState(false);

  const [paymentWall, setPaymentWall] = useState(null);
  const [paymentMethod, setPaymentMethod] = useState("upi");
  const [processingPayment, setProcessingPayment] = useState(false);
  const [paymentResult, setPaymentResult] = useState(null);

  const [changeEnrollmentId, setChangeEnrollmentId] = useState(null);
  const [changeTargetCourseId, setChangeTargetCourseId] = useState("");
  const [changeReason, setChangeReason] = useState("");
  const [submittingChange, setSubmittingChange] = useState(false);
  const [showAllProfile, setShowAllProfile] = useState(false);

  const tomorrowIso = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [slotDate, setSlotDate] = useState(tomorrowIso);
  const [slotKind, setSlotKind] = useState("car");
  const [freeSlots, setFreeSlots] = useState([]);
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [bookingSlot, setBookingSlot] = useState(false);

  async function loadAll() {
    if (!user?.learner_id) return;
    const lid = user.learner_id;
    const [l, w, e, c, les, inv, out, lic, prog, t, d] = await Promise.all([
      api.get(`/learners/learners/${lid}`),
      api.get(`/learners/learners/${lid}/workflow`).catch(() => ({ data: null })),
      api.get(`/learners/enrollments?learner_id=${lid}`),
      api.get("/learners/courses"),
      api.get(`/scheduling/lessons?learner_id=${lid}`).catch(() => ({ data: [] })),
      api.get(`/billing/invoices?learner_id=${lid}`).catch(() => ({ data: [] })),
      api.get(`/billing/outstanding/${lid}`).catch(() => ({ data: { outstanding: 0 } })),
      api.get(`/licensing/cases?learner_id=${lid}`).catch(() => ({ data: [] })),
      api.get(`/progress/learners/${lid}/progress`).catch(() => ({ data: null })),
      api.get(`/learners/learners/${lid}/timeline`),
      api.get(`/learners/learners/${lid}/documents`),
    ]);
    setLearner(l.data);
    setWorkflow(w.data);
    setEnrollments(e.data || []);
    setCourses(c.data || []);
    setLessons(les.data || []);
    setInvoices(inv.data || []);
    setOutstanding(out.data?.outstanding ?? 0);
    setLicenceCases(lic.data || []);
    setProgress(prog.data);
    setTimeline(t.data || []);
    setDocs(d.data || { documents: [], checklist: { missing: [], complete: false } });
    if ((c.data || []).length > 0 && !selectedCourseId) {
      setSelectedCourseId(String(c.data[0].id));
    }
  }

  const courseById = Object.fromEntries(courses.map((c) => [c.id, c]));
  const activeEnrollment = enrollments.find((e) => e.status === "active") || enrollments[0];
  const enrolledCourse = activeEnrollment ? courseById[activeEnrollment.course_id] : null;
  const effectiveSlotKind = enrolledCourse?.vehicle_kind || slotKind;

  useEffect(() => {
    loadAll();
  }, [user]);

  useEffect(() => {
    if (!user?.learner_id || tab !== "overview") return;
    setLoadingSlots(true);
    api
      .get(`/scheduling/slots?date=${slotDate}&kind=${effectiveSlotKind}&learner_id=${user.learner_id}`)
      .then((r) => setFreeSlots(r.data || []))
      .catch(() => setFreeSlots([]))
      .finally(() => setLoadingSlots(false));
  }, [user, tab, slotDate, effectiveSlotKind]);

  async function handleQuickBook(slot) {
    const activeEnr = enrollments.find((e) => e.status === "active") || enrollments[0];
    if (!activeEnr) {
      showToast("Please enroll and activate a course first.", "error");
      return;
    }
    setBookingSlot(true);
    try {
      await api.post("/scheduling/lessons", {
        learner_id: user.learner_id,
        enrollment_id: activeEnr.id,
        instructor_id: slot.instructor.id,
        vehicle_id: slot.instructor.vehicle_id,
        kind: effectiveSlotKind === "trial" ? "trial" : effectiveSlotKind === "refresher" ? "refresher" : "regular",
        start_at: slot.start,
        pickup: Boolean(learner?.pickup_required),
        pickup_address: learner?.pickup_required ? learner?.pickup_address || null : null,
      });
      showToast("Lesson slot booked!", "success");
      loadAll();
    } finally {
      setBookingSlot(false);
    }
  }

  function handleSelectDoc(file) {
    if (file.size > MAX_FILE_BYTES) {
      showToast("File must be 3 MB or smaller.", "error");
      return;
    }
    setPendingDocFile(file);
  }

  async function handleSubmitDoc() {
    if (!pendingDocFile) return;
    setUploadingDoc(true);
    try {
      const fd = new FormData();
      fd.append("kind", docKind);
      fd.append("file", pendingDocFile);
      await api.post(`/learners/learners/${user.learner_id}/documents`, fd);
      showToast("Document uploaded successfully.", "success");
      setPendingDocFile(null);
      loadAll();
    } finally {
      setUploadingDoc(false);
    }
  }

  function resetSignState() {
    setSigningEnrollmentId(null);
    setSignImageFile(null);
    setSignImagePreview(null);
  }

  function handleSelectSignImage(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > MAX_FILE_BYTES) {
      showToast("Signature image must be 3 MB or smaller.", "error");
      return;
    }
    setSignImageFile(file);
    setSignImagePreview(URL.createObjectURL(file));
  }

  async function handleSignEnrollment(enrollmentId, file) {
    if (file.size > MAX_FILE_BYTES) {
      showToast("Signature must be 3 MB or smaller.", "error");
      return;
    }
    setSubmittingSign(true);
    try {
      const fd = new FormData();
      fd.append("file", file, file.name || "signature.png");
      const res = await api.post(`/learners/enrollments/${enrollmentId}/sign`, fd);
      const signedEnr = res.data;
      const course = courses.find((c) => c.id === signedEnr.course_id);
      const fullPrice = course?.price || 0;
      const amountDue = signedEnr.plan === "half_half" ? Math.round(fullPrice / 2) : fullPrice;
      showToast("Enrollment form signed. Please complete payment.", "success");
      resetSignState();
      setPaymentResult(null);
      setPaymentWall({ enrollment: signedEnr, course, amountDue });
      loadAll();
    } finally {
      setSubmittingSign(false);
    }
  }

  async function handleSimulatePayment(shouldFail = false) {
    setProcessingPayment(true);
    setPaymentResult(null);
    try {
      await new Promise((resolve) => setTimeout(resolve, 600));
      if (shouldFail) {
        throw new Error("Payment declined by simulated gateway. Please try again.");
      }
      setPaymentResult({
        type: "success",
        message: `Payment of ₹${Number(paymentWall.amountDue).toLocaleString("en-IN")} via ${paymentMethod.toUpperCase()} succeeded! Your course is now active.`,
      });
      showToast("Payment successful!", "success");
      loadAll();
    } catch (err) {
      const msg = err?.message || "Payment failed. Please try again.";
      setPaymentResult({ type: "error", message: msg });
      showToast(msg, "error");
    } finally {
      setProcessingPayment(false);
    }
  }

  async function handleRequestCourseChange(e) {
    e.preventDefault();
    if (!changeEnrollmentId || !changeTargetCourseId) return;
    setSubmittingChange(true);
    try {
      await api.post(`/learners/enrollments/${changeEnrollmentId}/request-change`, {
        target_course_id: Number(changeTargetCourseId),
        reason: changeReason,
      });
      showToast("Course change request sent to staff.", "success");
      setChangeEnrollmentId(null);
      setChangeReason("");
      loadAll();
    } finally {
      setSubmittingChange(false);
    }
  }

  async function handleEnroll(e) {
    e.preventDefault();
    if (!selectedCourseId) return;
    setEnrolling(true);
    try {
      await api.post("/learners/enrollments", {
        learner_id: user.learner_id,
        course_id: Number(selectedCourseId),
        plan,
      });
      showToast("Enrolled! Please upload your signature to activate.", "success");
      loadAll();
    } finally {
      setEnrolling(false);
    }
  }

  if (!user?.learner_id) {
    return <Card title="Welcome">Select a learner or parent account to view course progress.</Card>;
  }

  const totalLessons = enrollments.reduce((acc, e) => acc + (e.lessons_total || 0) + (e.extra_lessons_purchased || 0), 0);
  const usedLessons = enrollments.reduce((acc, e) => acc + (e.lessons_used || 0), 0);
  const upcomingLessons = lessons.filter((l) => l.status === "booked");
  const pastLessons = lessons.filter((l) => l.status !== "booked");

  return (
    <div className="space-y-4">
      {paymentWall && (
        <Card title="Complete Course Payment (Simulated)">
          <div className="space-y-4 text-sm">
            <div className="p-3 rounded border border-[#D9D5CC] bg-[#F5F3EE] flex flex-wrap justify-between items-center gap-2">
              <div>
                <div className="font-semibold text-[#1A1D21]">
                  {paymentWall.course?.name || `Enrollment #${paymentWall.enrollment.id}`}
                </div>
                <div className="text-xs text-[#6B7078]">
                  Plan: {paymentWall.enrollment.plan === "half_half" ? "50% Now + 50% Later" : "Full Payment"}
                </div>
              </div>
              <div className="text-lg font-semibold text-[#1A1D21] tabular-nums">
                ₹{Number(paymentWall.amountDue).toLocaleString("en-IN")}
              </div>
            </div>

            {paymentResult?.type === "success" ? (
              <div className="space-y-3">
                <div className="p-3 rounded border border-[#2F6B52] bg-white text-[#2F6B52] text-xs font-medium">
                  {paymentResult.message}
                </div>
                <Button size="sm" onClick={() => setPaymentWall(null)}>
                  Continue to My Course
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-[#4B5058] mb-1">Payment Method</label>
                  <select
                    value={paymentMethod}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                    className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm"
                  >
                    <option value="upi">UPI (GPay / PhonePe / Paytm)</option>
                    <option value="card">Credit / Debit Card</option>
                    <option value="netbanking">NetBanking</option>
                  </select>
                </div>

                {paymentResult?.type === "error" && (
                  <div className="p-3 rounded border border-[#A32A2A] bg-white text-[#A32A2A] text-xs font-medium">
                    {paymentResult.message}
                  </div>
                )}

                <div className="flex flex-wrap gap-2">
                  <Button size="sm" disabled={processingPayment} onClick={() => handleSimulatePayment(false)}>
                    {processingPayment ? "Processing..." : `Pay ₹${Number(paymentWall.amountDue).toLocaleString("en-IN")} (Simulate Success)`}
                  </Button>
                  <button
                    type="button"
                    disabled={processingPayment}
                    onClick={() => handleSimulatePayment(true)}
                    className="px-3 py-1.5 rounded border border-[#A32A2A] text-xs font-medium text-[#A32A2A] hover:bg-[#FDF2F2]"
                  >
                    Simulate Failure
                  </button>
                </div>
              </div>
            )}
          </div>
        </Card>
      )}

      {tab === "overview" && learner && (
        <Card title={`Welcome, ${learner.name}`}>
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2 text-xs text-[#4B5058]">
                <span className="font-mono font-semibold text-[#1A1D21]">{learner.code}</span>
                <span>·</span>
                <Badge color={statusColor(learner.status)}>{formatStatus(learner.status)}</Badge>
                <Badge color={learner.has_ll ? "green" : "amber"}>
                  LL: {learner.has_ll ? "Submitted" : "Required"}
                </Badge>
                {workflow?.licence_stage && (
                  <Badge color="indigo">RTO: {formatStatus(workflow.licence_stage)}</Badge>
                )}
              </div>
              <div className="flex items-center gap-4 text-xs text-[#4B5058] tabular-nums">
                <span>
                  Lessons: <strong className="text-[#1A1D21]">{usedLessons} / {totalLessons}</strong>
                </span>
                <span>
                  Due: <strong className={outstanding > 0 ? "text-[#B45309]" : "text-[#2F6B52]"}>₹{Number(outstanding).toLocaleString("en-IN")}</strong>
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-x-4 gap-y-2 pt-3 border-t border-[#E7E3DA] text-xs">
              <div>
                <span className="text-[#6B7078]">Phone: </span>
                <span className="font-medium text-[#1A1D21]">{learner.phone || "—"}</span>
              </div>
              <div className="truncate">
                <span className="text-[#6B7078]">Email: </span>
                <span className="font-medium text-[#1A1D21]">{learner.email || "—"}</span>
              </div>
              <div>
                <span className="text-[#6B7078]">Vehicle: </span>
                <span className="font-medium text-[#1A1D21]">{formatStatus(learner.vehicle_interest)}</span>
              </div>
              <div>
                <span className="text-[#6B7078]">Pickup: </span>
                <span className="font-medium text-[#1A1D21]">
                  {learner.pickup_required ? learner.pickup_address || "Yes" : "No"}
                </span>
              </div>

              {showAllProfile && (
                <>
                  <div>
                    <span className="text-[#6B7078]">DOB: </span>
                    <span className="font-medium text-[#1A1D21]">{formatDate(learner.dob)}</span>
                  </div>
                  <div>
                    <span className="text-[#6B7078]">Gender: </span>
                    <span className="font-medium text-[#1A1D21]">{formatStatus(learner.gender) || "—"}</span>
                  </div>
                  <div>
                    <span className="text-[#6B7078]">LL No: </span>
                    <span className="font-medium text-[#1A1D21] font-mono">{learner.ll_number || "—"}</span>
                  </div>
                  <div>
                    <span className="text-[#6B7078]">LL Issue: </span>
                    <span className="font-medium text-[#1A1D21]">{formatDate(learner.ll_issue_date)}</span>
                  </div>
                  <div>
                    <span className="text-[#6B7078]">Instructor Pref: </span>
                    <span className="font-medium text-[#1A1D21]">{formatStatus(learner.preferred_instructor_gender) || "Any"}</span>
                  </div>
                  <div>
                    <span className="text-[#6B7078]">Joined: </span>
                    <span className="font-medium text-[#1A1D21]">{formatDate(learner.created_at)}</span>
                  </div>
                  {(learner.parent_name || learner.parent_phone) && (
                    <div className="col-span-2">
                      <span className="text-[#6B7078]">Parent: </span>
                      <span className="font-medium text-[#1A1D21]">
                        {learner.parent_name || "—"} {learner.parent_phone ? `(${learner.parent_phone})` : ""}
                      </span>
                    </div>
                  )}
                  <div className="col-span-2 sm:col-span-4">
                    <span className="text-[#6B7078]">Address: </span>
                    <span className="font-medium text-[#1A1D21]">{learner.address || "—"}</span>
                  </div>
                </>
              )}
            </div>

            <div className="flex items-center justify-between pt-1">
              <div className="flex items-center gap-3 text-[11px] text-[#6B7078]">
                <span>Docs: <strong className="text-[#1A1D21]">{workflow?.docs_complete ? "Complete" : "Pending"}</strong></span>
                <span>·</span>
                <span>Form: <strong className="text-[#1A1D21]">{workflow?.enrollment?.signed ? "Signed" : "Pending"}</strong></span>
              </div>
              <button
                type="button"
                onClick={() => setShowAllProfile((v) => !v)}
                className="text-xs text-[#8A6A2E] hover:underline font-medium"
              >
                {showAllProfile ? "Hide details" : "Show all profile details"}
              </button>
            </div>
          </div>
        </Card>
      )}

      {(tab === "overview" || tab === "course" || tab === "documents") && (
      <div className={tab === "overview" ? "grid grid-cols-1 lg:grid-cols-2 gap-4" : "space-y-4"}>
        {(tab === "overview" || tab === "course") && (
        <Card title="My Course & Enrollment">
          {enrollments.length === 0 ? (
            <div className="space-y-3">
              {!learner?.has_ll ? (
                <div className="text-sm text-[#6B7078]">
                  No active course yet. Please submit your Learner&apos;s Licence (LL) to enroll.
                </div>
              ) : (
                <form onSubmit={handleEnroll} className="space-y-3">
                  <div className="text-sm text-[#4B5058]">
                    Select a course and payment plan to enroll:
                  </div>
                  <select
                    value={selectedCourseId}
                    onChange={(e) => setSelectedCourseId(e.target.value)}
                    className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm"
                  >
                    {courses.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.lessons_total} lessons, {c.lesson_minutes}m — ₹{c.price})
                      </option>
                    ))}
                  </select>
                  <select
                    value={plan}
                    onChange={(e) => setPlan(e.target.value)}
                    className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm"
                  >
                    <option value="full">Full Payment</option>
                    <option value="half_half">50% Now + 50% Later</option>
                  </select>
                  <Button type="submit" disabled={enrolling || !selectedCourseId}>
                    {enrolling ? "Enrolling..." : "Enroll in Course"}
                  </Button>
                </form>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {enrollments.map((e) => {
                const course = courseById[e.course_id];
                const total = (e.lessons_total || 0) + (e.extra_lessons_purchased || 0);
                const pct = total > 0 ? Math.min(100, Math.round(((e.lessons_used || 0) / total) * 100)) : 0;
                return (
                  <div key={e.id} className="p-3 border border-[#D9D5CC] rounded text-sm space-y-3">
                    <div className="flex justify-between items-start gap-2">
                      <div>
                        <div className="font-semibold text-[#1A1D21]">
                          {course ? course.name : `Enrollment #${e.id}`}
                        </div>
                        <div className="text-xs text-[#6B7078]">
                          Enrollment #{e.id}
                          {course?.vehicle_kind ? ` · ${formatStatus(course.vehicle_kind)}` : ""}
                          {course?.price ? ` · ₹${course.price.toLocaleString("en-IN")}` : ""}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge color={statusColor(e.status)}>{formatStatus(e.status)}</Badge>
                        {e.status === "pending_sign" && signingEnrollmentId !== e.id && (
                          <Button size="sm" onClick={() => setSigningEnrollmentId(e.id)}>
                            Sign Form
                          </Button>
                        )}
                      </div>
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-xs text-[#4B5058] tabular-nums">
                        <span>Lessons used: {e.lessons_used} / {total}</span>
                        <span>{pct}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-[#EAE6DC] overflow-hidden">
                        <div className="h-full bg-[#2F6B52]" style={{ width: `${pct}%` }} />
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-xs text-[#4B5058] pt-1">
                      <div>Plan: <strong className="text-[#1A1D21]">{e.plan === "half_half" ? "50% + 50%" : "Full"}</strong></div>
                      <div>Joined: <strong className="text-[#1A1D21]">{formatDate(e.joined_at)}</strong></div>
                      {course && (
                        <>
                          <div>Duration: <strong className="text-[#1A1D21]">{course.lesson_minutes} min/lesson</strong></div>
                          <div>
                            Included:{" "}
                            <strong className="text-[#1A1D21]">
                              {course.sim_sessions} simulator · {course.theory_classes} theory classes
                            </strong>
                          </div>
                        </>
                      )}
                      {e.extra_lessons_purchased > 0 && (
                        <div>Extra lessons: <strong className="text-[#1A1D21]">{e.extra_lessons_purchased}</strong></div>
                      )}
                      {e.signed_at && (
                        <div>Signed: <strong className="text-[#1A1D21]">{formatDateTime(e.signed_at)}</strong></div>
                      )}
                    </div>

                    {course && (
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap gap-1.5">
                          {course.includes_pickup && <Badge color="slate">Pickup Included</Badge>}
                          {course.includes_licence_service && <Badge color="slate">Licence Assistance</Badge>}
                        </div>
                        {changeEnrollmentId !== e.id && (e.lessons_used || 0) === 0 && (
                          <button
                            type="button"
                            onClick={() => {
                              setChangeEnrollmentId(e.id);
                              const other = courses.find((c) => c.id !== e.course_id);
                              setChangeTargetCourseId(other ? String(other.id) : String(e.course_id));
                            }}
                            className="text-xs text-[#8A6A2E] hover:underline font-medium"
                          >
                            Request Course Change
                          </button>
                        )}
                        {(e.lessons_used || 0) > 0 && (
                          <span className="text-[11px] text-[#6B7078]">Course locked (classes started)</span>
                        )}
                      </div>
                    )}

                    {changeEnrollmentId === e.id && (
                      <form onSubmit={handleRequestCourseChange} className="pt-2 border-t border-[#E7E3DA] space-y-2">
                        <div className="flex items-center justify-between text-xs text-[#4B5058]">
                          <span className="font-medium">Request Course Change (sent to staff)</span>
                          <button
                            type="button"
                            onClick={() => setChangeEnrollmentId(null)}
                            className="text-[#6B7078] hover:text-[#1A1D21] underline"
                          >
                            Cancel
                          </button>
                        </div>
                        <select
                          value={changeTargetCourseId}
                          onChange={(e) => setChangeTargetCourseId(e.target.value)}
                          className="w-full rounded border border-[#CFCABF] bg-white px-2.5 py-1.5 text-xs"
                        >
                          {courses
                            .filter((c) => c.id !== e.course_id)
                            .map((c) => (
                              <option key={c.id} value={c.id}>
                                {c.name} ({c.lessons_total} lessons — ₹{c.price})
                              </option>
                            ))}
                        </select>
                        <input
                          type="text"
                          value={changeReason}
                          onChange={(e) => setChangeReason(e.target.value)}
                          placeholder="Reason for change (optional)"
                          className="w-full rounded border border-[#CFCABF] bg-white px-2.5 py-1.5 text-xs"
                        />
                        <Button type="submit" size="sm" disabled={submittingChange}>
                          {submittingChange ? "Sending..." : "Submit Request"}
                        </Button>
                      </form>
                    )}

                    {signingEnrollmentId === e.id && (
                      <div className="pt-2 border-t border-[#E7E3DA] space-y-2">
                        <div className="flex items-center justify-between text-xs text-[#4B5058]">
                          <span>Upload your signature image (max 3 MB)</span>
                          <button
                            type="button"
                            onClick={resetSignState}
                            className="text-[#6B7078] hover:text-[#1A1D21] underline"
                          >
                            Cancel
                          </button>
                        </div>
                        <div className="space-y-2 p-3 border border-[#D9D5CC] rounded bg-[#F5F3EE]">
                          <input
                            type="file"
                            accept="image/*"
                            onChange={handleSelectSignImage}
                            className="block w-full text-xs text-[#4B5058] file:mr-3 file:py-1.5 file:px-3 file:rounded-sm file:border file:border-[#1F2328] file:bg-white file:text-[#1F2328] file:text-xs file:font-medium hover:file:bg-[#EFECE5]"
                          />
                          {signImagePreview && (
                            <img
                              src={signImagePreview}
                              alt="Signature preview"
                              className="h-24 rounded-sm object-contain bg-white border border-[#D9D5CC] p-1"
                            />
                          )}
                          {signImageFile && (
                            <Button
                              size="sm"
                              disabled={submittingSign}
                              onClick={() => handleSignEnrollment(e.id, signImageFile)}
                            >
                              {submittingSign ? "Uploading..." : "Confirm & Upload Signature"}
                            </Button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Card>
        )}

        {tab === "documents" && (
        <Card title="Submit Documents & Learner's Licence">
          <div className="space-y-3">
            {docs.checklist?.missing?.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 text-xs text-[#6B7078]">
                <span>Missing:</span>
                {docs.checklist.missing.map((m) => (
                  <Badge key={m} color="amber">{formatStatus(m)}</Badge>
                ))}
              </div>
            )}
            <select
              value={docKind}
              onChange={(e) => setDocKind(e.target.value)}
              className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm"
            >
              <option value="ll_copy">Learner&apos;s Licence (LL) — Photo or PDF</option>
              <option value="id_proof">Aadhaar Card (ID &amp; Address Proof) — Photo or PDF</option>
              <option value="photo">Passport Photo</option>
            </select>
            <FileCapture label="Upload Photo or PDF (max 3 MB)" onFile={handleSelectDoc} />
            {pendingDocFile && (
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs text-[#4B5058] truncate">Ready: {pendingDocFile.name}</span>
                <Button size="sm" disabled={uploadingDoc} onClick={handleSubmitDoc}>
                  {uploadingDoc ? "Submitting..." : "Submit Document"}
                </Button>
              </div>
            )}
            {docs.documents.length > 0 && (
              <div className="space-y-1.5 pt-2 border-t border-[#E7E3DA]">
                {docs.documents.map((d) => (
                  <div key={d.id} className="flex items-center justify-between text-xs">
                    <a href={d.file_path} target="_blank" rel="noreferrer" className="text-[#8A6A2E] hover:underline font-medium">
                      {formatStatus(d.kind)}
                    </a>
                    <Badge color={d.verified ? "green" : "slate"}>{d.verified ? "Verified" : "Submitted"}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
        )}

        {tab === "overview" && (
        <Card title="Book a Slot">
          <div className="space-y-3 text-sm">
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-[#6B7078] mb-1">Date</label>
                <input
                  type="date"
                  value={slotDate}
                  min={new Date().toISOString().slice(0, 10)}
                  onChange={(e) => setSlotDate(e.target.value)}
                  className="w-full rounded border border-[#CFCABF] bg-white px-2.5 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs text-[#6B7078] mb-1">Lesson Type</label>
                {enrolledCourse ? (
                  <div className="w-full rounded border border-[#E7E3DA] bg-[#F5F3EE] px-2.5 py-1.5 text-xs font-medium text-[#1A1D21]">
                    {formatStatus(enrolledCourse.vehicle_kind)} ({enrolledCourse.name})
                  </div>
                ) : (
                  <select
                    value={slotKind}
                    onChange={(e) => setSlotKind(e.target.value)}
                    className="w-full rounded border border-[#CFCABF] bg-white px-2.5 py-1.5 text-xs"
                  >
                    <option value="trial">Trial ({formatStatus(learner?.vehicle_interest || "car")})</option>
                  </select>
                )}
              </div>
            </div>

            {loadingSlots ? (
              <div className="text-xs text-[#6B7078] py-4">Loading available slots...</div>
            ) : freeSlots.length === 0 ? (
              <div className="text-xs text-[#6B7078] py-3">
                No free slots found for this date. Try another date or{" "}
                <Link to="/book" className="text-[#8A6A2E] hover:underline font-medium">
                  open full scheduler
                </Link>
                .
              </div>
            ) : (
              <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
                {freeSlots.slice(0, 6).map((s, idx) => (
                  <div
                    key={`${s.start}-${s.instructor?.id}-${idx}`}
                    className="p-2 border border-[#D9D5CC] rounded flex items-center justify-between gap-2 text-xs"
                  >
                    <div>
                      <div className="font-semibold text-[#1A1D21]">
                        {new Date(s.start).toLocaleTimeString("en-IN", {
                          hour: "2-digit",
                          minute: "2-digit",
                          hour12: true,
                        })}
                      </div>
                      <div className="text-[#6B7078]">
                        {s.instructor?.name} · {s.instructor?.vehicle_label}
                      </div>
                    </div>
                    <Button size="sm" disabled={bookingSlot} onClick={() => handleQuickBook(s)}>
                      Book
                    </Button>
                  </div>
                ))}
              </div>
            )}

            <div className="pt-1 border-t border-[#E7E3DA] flex justify-end">
              <Link to="/book" className="text-xs text-[#8A6A2E] hover:underline font-medium">
                Open full scheduler →
              </Link>
            </div>
          </div>
        </Card>
        )}
      </div>
      )}

      {tab === "overview" && (
        <Card title={`Lessons (${lessons.length})`}>
          {lessons.length === 0 ? (
            <div className="text-sm text-[#6B7078]">No lessons scheduled yet.</div>
          ) : (
            <div className="space-y-2">
              {[...upcomingLessons, ...pastLessons].slice(0, 6).map((l) => (
                <div key={l.id} className="p-2.5 border border-[#D9D5CC] rounded flex justify-between items-center text-xs">
                  <div>
                    <div className="font-semibold text-[#1A1D21]">
                      {formatStatus(l.kind)} Lesson #{l.id} {l.is_extra ? "(Extra)" : ""}
                    </div>
                    <div className="text-[#6B7078]">{formatDateTime(l.start_at)}</div>
                  </div>
                  <Badge color={statusColor(l.status)}>{formatStatus(l.status)}</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {tab === "billing" && (
      <div className="space-y-4">
        <Card title="Billing & Invoices">
          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-[#4B5058]">Outstanding Balance</span>
              <Badge color={outstanding > 0 ? "amber" : "green"}>
                ₹{Number(outstanding).toLocaleString("en-IN")}
              </Badge>
            </div>
            {invoices.length === 0 ? (
              <div className="text-sm text-[#6B7078]">No invoices yet.</div>
            ) : (
              <div className="space-y-2">
                {invoices.map((inv) => (
                  <div key={inv.id} className="p-2.5 border border-[#D9D5CC] rounded flex justify-between items-center text-xs">
                    <div>
                      <div className="font-semibold text-[#1A1D21]">
                        Invoice #{inv.id} · ₹{Number(inv.total_amount ?? inv.amount ?? 0).toLocaleString("en-IN")}
                      </div>
                      <div className="text-[#6B7078]">
                        Paid: ₹{Number(inv.paid_amount ?? 0).toLocaleString("en-IN")} · {formatDateTime(inv.created_at)}
                      </div>
                    </div>
                    <Badge color={statusColor(inv.status)}>{formatStatus(inv.status)}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>
      )}

      {tab === "overview" && (licenceCases.length > 0 || progress) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {licenceCases.length > 0 && (
            <Card title="RTO & Licence Progress">
              <div className="space-y-2">
                {licenceCases.map((lc) => (
                  <div key={lc.id} className="p-2.5 border border-[#D9D5CC] rounded flex justify-between items-center text-xs">
                    <div>
                      <div className="font-semibold text-[#1A1D21]">
                        {formatStatus(lc.application_type || "Licence")} Case #{lc.id}
                      </div>
                      <div className="text-[#6B7078]">
                        {lc.rto_office ? `RTO: ${lc.rto_office}` : "RTO application"}
                      </div>
                    </div>
                    <Badge color={statusColor(lc.stage)}>{formatStatus(lc.stage)}</Badge>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {progress && (
            <Card title="Driving Skill Progress">
              <div className="space-y-2 text-xs">
                <div className="flex justify-between text-sm">
                  <span className="text-[#4B5058]">Overall Readiness</span>
                  <strong className="text-[#1A1D21] tabular-nums">
                    {progress.overall_score ?? progress.readiness_percent ?? 0}%
                  </strong>
                </div>
                {Array.isArray(progress.skills) && progress.skills.length > 0 && (
                  <div className="space-y-1.5 pt-2 border-t border-[#E7E3DA]">
                    {progress.skills.map((s) => (
                      <div key={s.name || s.skill} className="flex justify-between items-center">
                        <span className="text-[#4B5058]">{formatStatus(s.name || s.skill)}</span>
                        <Badge color="indigo">{s.rating ?? s.score ?? "—"}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </Card>
          )}
        </div>
      )}

      {tab === "catalog" && (
        <Card title="Course Catalog">
          {courses.length === 0 ? (
            <div className="text-sm text-[#6B7078]">No courses available.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {courses.map((c) => (
                <div key={c.id} className="p-3 border border-[#D9D5CC] rounded text-sm space-y-2">
                  <div className="flex justify-between items-start gap-2">
                    <div>
                      <div className="font-semibold text-[#1A1D21]">{c.name}</div>
                      <div className="text-xs text-[#6B7078]">
                        {formatStatus(c.vehicle_kind)} · {c.lessons_total} lessons ({c.lesson_minutes} min each)
                      </div>
                    </div>
                    <div className="font-semibold text-[#1A1D21] tabular-nums">
                      ₹{Number(c.price).toLocaleString("en-IN")}
                    </div>
                  </div>
                  <div className="text-xs text-[#4B5058]">
                    Included: {c.sim_sessions} simulator · {c.theory_classes} theory classes
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {c.includes_pickup && <Badge color="slate">Pickup Included</Badge>}
                    {c.includes_licence_service && <Badge color="slate">Licence Assistance</Badge>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {tab === "activity" && (
      <Card title="Recent Activity">
        <div className="space-y-2">
          {timeline.length === 0 && <div className="text-sm text-[#6B7078]">No activity yet.</div>}
          {timeline.slice(0, tab === "activity" ? 30 : 10).map((ev) => (
            <div key={ev.id} className="text-sm border-b border-[#E7E3DA] pb-2 last:border-b-0">
              <div className="font-medium text-[#1A1D21]">{ev.title}</div>
              {ev.detail && <div className="text-xs text-[#4B5058]">{ev.detail}</div>}
              <div className="text-xs text-[#6B7078]">{formatDateTime(ev.at)}</div>
            </div>
          ))}
        </div>
      </Card>
      )}
    </div>
  );
}
