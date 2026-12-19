from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.modules.learners.models import Enquiry, EnquiryFollowup, Learner
from app.modules.platform.models import (
    AuditLog,
    CustomFieldDef,
    CustomFieldValue,
    ErrorLog,
    SlotWaitlist,
    SystemSetting,
)

def run(db: Session):
    # 1. System settings
    defaults = [
        ("gst_pct", "18", "Default GST percentage applied to taxable courses"),
        ("late_cancel_hours", "3", "Hours before lesson start when cancellation counts as late"),
        ("extra_lesson_price", "450", "Default per-lesson charge in INR for extra classes"),
        ("pickup_buffer_min", "15", "Minutes reserved before lesson start for pick-up"),
    ]
    for k, v, desc in defaults:
        if not db.query(SystemSetting).filter(SystemSetting.key == k).first():
            db.add(SystemSetting(key=k, value=v, description=desc))

    # 2. Custom field definitions across entities
    field_defs = [
        ("learner", "blood_group", "Blood Group", "select", '["A+","A-","B+","B-","O+","O-","AB+","AB-"]'),
        ("learner", "transmission_pref", "Transmission Preference", "select", '["Manual","Automatic","Either"]'),
        ("learner", "emergency_contact", "Emergency Contact", "text", "[]"),
        ("instructor", "rto_badge_no", "RTO Instructor Badge #", "text", "[]"),
        ("instructor", "languages", "Languages Spoken", "text", "[]"),
        ("vehicle", "fastag_id", "FASTag Wallet ID", "text", "[]"),
        ("vehicle", "gps_tracker_id", "GPS Unit ID", "text", "[]"),
        ("staff", "desk_location", "Front Desk / Branch", "select", '["Main Desk Kothrud","Baner Counter","RTO Liaison"]'),
        ("enquiry", "urgency", "Urgency", "select", '["Immediate","This Week","Exploring"]'),
    ]
    for etype, key, label, ftype, opts in field_defs:
        if not db.query(CustomFieldDef).filter(CustomFieldDef.entity_type == etype, CustomFieldDef.field_key == key).first():
            db.add(CustomFieldDef(entity_type=etype, field_key=key, label=label, field_type=ftype, options_json=opts))

    # Sample custom attribute values for first 3 learners
    learners = db.query(Learner).order_by(Learner.id).limit(5).all()
    for idx, l in enumerate(learners):
        for k, v in [("blood_group", ["O+", "A+", "B+"][idx % 3]), ("transmission_pref", "Manual")]:
            if not db.query(CustomFieldValue).filter(CustomFieldValue.entity_type == "learner", CustomFieldValue.entity_id == l.id, CustomFieldValue.field_key == k).first():
                db.add(CustomFieldValue(entity_type="learner", entity_id=l.id, field_key=k, value=v))

    # 3. Enquiry follow-ups for existing enquiries
    enquiries = db.query(Enquiry).order_by(Enquiry.id).limit(6).all()
    for idx, e in enumerate(enquiries):
        e.assigned_to_name = "Priya Kulkarni (Staff)"
        e.next_followup_at = datetime.now(timezone.utc) + timedelta(days=1)
        if e.status == "converted":
            e.trial_outcome = "liked"
        db.add(EnquiryFollowup(
            enquiry_id=e.id,
            staff_name="Priya Kulkarni (Staff)",
            channel="call" if idx % 2 == 0 else "whatsapp",
            outcome="trial_booked" if idx % 3 == 0 else "contacted",
            notes=f"Discussed {e.vehicle_interest} batches and {e.preferred_time or 'morning'} availability.",
            next_followup_at=datetime.now(timezone.utc) + timedelta(days=1),
        ))

    # 4. Priority Waitlist entries
    if learners:
        db.add_all([
            SlotWaitlist(
                learner_id=learners[0].id,
                preferred_date=date.today() + timedelta(days=1),
                preferred_slot="morning",
                vehicle_kind="car",
                priority_label="rto_urgent",
                priority_score=100,
                status="waiting",
                notes="RTO driving test in 4 days — needs 7 AM brush-up slot.",
            ),
            SlotWaitlist(
                learner_id=learners[1].id if len(learners) > 1 else learners[0].id,
                preferred_date=date.today() + timedelta(days=1),
                preferred_slot="morning",
                vehicle_kind="car",
                instructor_gender="female",
                pickup_required=True,
                priority_label="high",
                priority_score=50,
                status="waiting",
                notes="Prefers 7:30 AM female instructor with Kothrud pick-up.",
            ),
        ])

    # 5. Initial Audit & Error log samples
    db.add_all([
        AuditLog(
            actor_name="Priya Kulkarni (Staff)",
            actor_role="staff",
            action="seed.initialized",
            entity_type="platform",
            after_json='{"courses": 4, "learners": 60}',
            reason="Initial school database setup",
        ),
        ErrorLog(
            path="/api/scheduling/lessons",
            method="POST",
            status_code=409,
            error_type="SlotConflict",
            message="Car 7 already booked 07:00-07:45 (prevented by BOOKING_LOCK)",
            resolved=True,
        ),
    ])
