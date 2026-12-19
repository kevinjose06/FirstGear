TEMPLATES: dict[str, tuple[tuple[str, ...], str]] = {
    "enquiry_received": (
        ("learner",),
        "Hi {name}, thanks for contacting FirstGear Driving School! We will call you shortly. Want a trial lesson? Just reply YES.",
    ),
    "trial_booked": (
        ("learner",),
        "Hi {name}, your trial lesson is booked for {date} at {time} with {instructor}. {pickup} See you there!",
    ),
    "welcome": (
        ("learner", "parent"),
        "Welcome to FirstGear, {name}! You joined {course} ({lessons} lessons). Please sign your enrollment form: {form_link}",
    ),
    "lesson_booked": (
        ("learner",),
        "Lesson booked: {date}, {time}, with {instructor} in {vehicle}. Pick-up: {pickup}. Free changes up to 3 hours before.",
    ),
    "lesson_reminder": (
        ("learner",),
        "Reminder: lesson tomorrow at {time} with {instructor}. You have {remaining} lessons left in your course.",
    ),
    "lesson_moved": (
        ("learner",),
        "Hi {name}, because of {reason}, your lesson is now {new_date} at {new_time} with {instructor} in {vehicle}. Tap to change: {link}",
    ),
    "lesson_cancelled": (
        ("learner",),
        "Your lesson was cancelled. {counted}",
    ),
    "progress_update": (
        ("parent", "learner"),
        "Lesson {lesson_no} done for {name}. Practised: {practised}. Instructor note: {comment}",
    ),
    "test_ready": (
        ("staff",),
        "{name} looks ready for the {test_kind} test.",
    ),
    "ll_expiring": (
        ("learner", "staff"),
        "{name}'s learner's licence expires in {days_left} days ({date}). Book the driving test now.",
    ),
    "test_eligible": (
        ("learner",),
        "Good news {name}! The 30-day wait is over. You can take your driving test from {date}.",
    ),
    "test_booked": (
        ("learner",),
        "Your RTO driving test is on {date} at {slot}. You will drive {vehicle}, the car you practised in.",
    ),
    "test_pass": (
        ("learner", "parent"),
        "Congratulations {name}, you passed! Please rate us: {review_link}. Next step: {next_course}",
    ),
    "test_fail": (
        ("learner",),
        "Don't worry {name}. Your next test can be on {retest_date}. We have set aside extra lessons for you.",
    ),
    "invoice_issued": (
        ("learner", "parent"),
        "Bill {invoice_no}: total ₹{total} (incl. GST). Balance ₹{balance}. Pay by UPI: {upi_link}",
    ),
    "payment_received": (
        ("learner",),
        "Thanks {name}! Received ₹{amount} for bill {invoice_no}.",
    ),
    "payment_due_before_test": (
        ("learner",),
        "{name}, ₹{amount} is due before your test.",
    ),
    "vehicle_breakdown": (
        ("staff",),
        "{vehicle} is down: {issue}. {affected} lessons need moving.",
    ),
    "vehicle_document_expiring": (
        ("staff", "owner"),
        "{doc} for {vehicle} expires in {days_left} days.",
    ),
    "vehicle_service_due": (
        ("staff",),
        "{vehicle} service due: {kind}.",
    ),
    "fine_traced": (
        ("owner",),
        "Fine {challan_no} on {vehicle} traced to {instructor} (learner: {learner}).",
    ),
}

def render(key: str, **params) -> str:
    if key not in TEMPLATES:
        raise KeyError(f"Unknown template key: {key}")
    _, text = TEMPLATES[key]
    return text.format(**params)
