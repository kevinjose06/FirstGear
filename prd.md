# PRD: GearUp, FirstGear Driving School Management System

**Hackathon:** 24 hours | **Team:** 4 developers | **Deadline:** tomorrow 9:00 AM
**Purpose of this document:** one place that tells every teammate *what we are building, how the code is organised, exactly what each person builds, and how we merge without conflicts.*

> Read sections 1 to 5 together as a team (about 20 minutes). After that, each person reads only their own section in 7, plus sections 8 and 9.

---

## 0. TL;DR

| Person | Branch | Owns (backend modules + frontend features) | Role in one line |
|---|---|---|---|
| **Dev 1** | `dev1/enrollment-messaging` | `core`, `accounts`, `learners`, `messaging` | The front door: enquiries, trial, learner profile, documents, e-sign, enrollment, messages and the WhatsApp simulator, plus the backend scaffold |
| **Dev 2** | `dev2/scheduling-fleet` | `fleet`, `scheduling` | The brain: instructors, cars and scooters, lesson booking with zero double-booking, the 7 AM rush replanning, breakdowns and fines |
| **Dev 3** | `dev3/progress-licensing` | `progress`, `licensing`, `vehiclecare` | The outcome: lesson notes, skills, practice tests, readiness, LL and RTO test tracking, vehicle papers, services and fuel |
| **Dev 4** | `dev4/billing-dashboard` | `billing`, `dashboard` + frontend shell | The money: GST bills, instalments, payments, instructor pay, and the owner's dashboard |

**Three rules that make merge conflicts impossible:**
1. **Every person edits only their own folders.** Ownership is in section 6 and enforced by `CODEOWNERS`.
2. **Modules talk through events** (`publish("lesson.completed", ...)`), never by editing each other's files.
3. **Shared files are frozen after the scaffold merge (M0).** The router, DB setup, UI shell and package files are never touched afterwards without telling the team.

---

## 1. Product summary

### 1.1 Problem statement

FirstGear Driving School in Pune trains about 120 new learners a month with 12 dual-control cars, 6 scooters and 10 instructors, across four courses (Two-Wheeler ₹3,500; Car Learner ₹7,500; Car + Licence ₹10,500; Refresher ₹700 per lesson). It still runs on phone calls, WhatsApp, a whiteboard timetable, instructors' memories and plastic folders of photocopies.

| Pain today | Consequence |
|---|---|
| Enquiries arrive by call, walk-in and WhatsApp | They are forgotten; learners are lost before they join |
| Learner details collected again and again; paper folders | Slow enrollment; staff cannot find a learner's history |
| Timetable on a whiteboard, changed by phone each morning | Double-booking, chaos when an instructor is sick or a car is in the garage, no self-service |
| Course lesson count tracked by hand; cancellation rules argued | Lost revenue and disputes |
| Progress lives in the instructor's head | Lost when the instructor changes; parents have no visibility |
| LL and RTO dates on the back of a file | Learner's licences expire unnoticed; test dates missed |
| Vehicle papers, services, fuel and fines not tracked | Breakdowns, lapsed insurance, fines nobody can trace to a driver |
| Payments in cash, card and UPI, half upfront and half before the test | The owner cannot see income per course, cost per car, or who owes money |

**Core problem:** no single system of record that takes a learner from the first call to the day they drive away with a licence, and gives the owner a clear view of the business.

### 1.2 Solution overview

One platform in one codebase, with four kinds of user:

| Interface | Users | Style |
|---|---|---|
| **Learner and parent portal** | learners, parents | Mobile web: book or move lessons, see progress, take practice tests, track licence status, pay |
| **Instructor app** | instructors | Mobile web, big buttons: today's lessons, complete a lesson, rate skills |
| **Staff console** | office team | Desktop web: enquiries, learners, timetable board, licence board, vehicles, bills |
| **Owner dashboard** | owner | Desktop and mobile: income, costs, pass rates, conversion, dues; shareable |

Seven modules from the brief:

| # | Module | What it does |
|---|---|---|
| 1 | Enquiry and enrollment | Captures every enquiry, trial lesson, one-time document collection, e-sign on phone, enrollment, searchable learner history |
| 2 | Lesson scheduling | Self-service booking and moving, conflict-free timetable, 3-hour cancellation rule, lesson countdown, extra lesson pricing, 7 AM replanning |
| 3 | Progress and practice tests | Post-lesson notes and skill ratings, at-a-glance progress for instructors and parents, LL practice tests, test readiness |
| 4 | Licence and RTO tracking | Stage pipeline, 30-day wait and 6-month expiry alerts, test booking with the learner's own car, fail and pass follow-ups |
| 5 | Vehicle management | Papers, services and fuel in one place with reminders; breakdown handling; fines traced to the driver |
| 6 | Billing and payroll | GST bills with government fees shown apart, instalments, payments, instructor pay by hours taught |
| 7 | Owner dashboard | Income, cost per car, first-try pass rate, enquiry conversion, dues; today, week, month; share and export |

### 1.3 Personas

| Persona | Needs | Main screens |
|---|---|---|
| **Learner** (nervous office worker, college student) | Easy booking, reminders, know progress, no repeated forms | Portal, simulator |
| **Parent** (paying for the course) | See progress and bills | Parent view |
| **Instructor** | See today's lessons and a learner's history, record notes in seconds | Instructor app |
| **Office staff** | Find any learner, fix the timetable fast, never miss an RTO date | Staff console |
| **Mechanic or fleet manager** (staff role) | Alerts for breakdown, service, expiring papers | Vehicles screens |
| **Owner** | Income, cost per car, who owes, conversion | Dashboard |

### 1.4 Success criteria (what the judges should see in 5 minutes)

1. A phone enquiry becomes a learner with a trial lesson; the same details carry into enrollment, documents are collected once, and the form is signed on a phone.
2. At 7 AM an instructor calls in sick and a car is in the garage: affected lessons are moved automatically, learners are told, and no instructor or car is ever double-booked.
3. A 20-lesson course counts down by itself; a lesson cancelled under 3 hours before still counts; the 21st lesson is charged ₹450.
4. After a lesson, the instructor's phone notes appear on the parent's view; practice-test results show who is ready for the real test.
5. The licence board shows every learner's stage; a learner's licence expiring in 6 days is flagged red; the test-day car is the one they practised in.
6. Car 7 breaks down at 6:15 AM: its lessons move, learners are told, and a red-light fine is traced to the instructor and learner who were in the car.
7. The owner sees income by course, cost per car, first-try pass rate and enquiry conversion, and shares the numbers.

### 1.5 Non-goals (do not build these in 24 hours)

Real WhatsApp or SMS sending (we **simulate** it), real payment gateway (UPI link and QR plus manual "mark paid"), real RTO or Parivahan integration, real challan lookup, a full driving simulator, multi-branch support, native mobile apps, Marathi or Hindi UI translation (STRETCH only).

### 1.6 Assumptions (not stated in the brief; flag as configurable)

| Assumption | Value | Where configured |
|---|---|---|
| Slot grid | 15 minutes | `scheduling/config.py` |
| Operating hours | 06:00 to 20:00 | same |
| Lesson length | scooter 30 min, car 45 min, refresher 60 min, trial 30 min | same |
| Instructor shifts | morning 06:00 to 13:00, evening 13:00 to 20:00, full 06:00 to 20:00 | same |
| Home pick-up buffer | 15 min blocked before the lesson for instructor and car | same |
| Late cancellation window | under **3 hours** before start counts the lesson | same |
| Extra lesson after the course | ₹450 each | `courses`/`enrollments.extra_lesson_price` |
| Wait after learner's licence (LL) before the driving test | 30 days | `licensing/config.py` |
| LL validity | 6 months | same |
| Re-test wait after a failed driving test | 7 days | same |
| Test-day car reservation | 90 minutes (arrive, warm-up, test) | same |
| GST on school services | 18% (9% CGST + 9% SGST, Maharashtra), course prices **include** GST | `billing/config.py` |
| Government RTO fees | placeholders ₹200 (LL) and ₹350 (test), **verify current fees before demo**; shown as separate non-taxable lines | `billing/config.py` |
| Instructor pay | ₹250 per hour taught; completed and no-show lessons are paid, late cancellations are not | `instructors.hourly_pay`, `billing/config.py` |
| LL practice test | 15 questions, pass mark 60% (9 of 15) | `progress/config.py` |
| "Ready for LL test" | last two practice attempts each ≥ 80% | same |
| "Ready for driving test" | LL valid and 30-day wait over, at least 12 lessons done, and critical skills (reverse parking, hill start, parallel parking, braking, junctions) rated ≥ 4 in their latest notes | same |
| Vehicle papers tracked | insurance, PUC (pollution certificate), RC, fitness | `vehiclecare` |
| Reminders | day-before lesson reminder; papers 30 and 7 days ahead; LL expiry 30 and 7 days ahead | `*/config.py` |

---

## 2. Scope tiers and the cut line

Every feature is tagged **MUST**, **SHOULD** or **STRETCH**.
- **MUST** is the golden demo path. Every MUST must work by hour 19.
- **SHOULD** is built only after your own MUSTs are merged.
- **STRETCH** goes on slides unless time is left over.
- **Cut line at hour 14:** whatever MUST work is unfinished then gets simplified (hard-coded or mocked) so the demo path still flows.

---

## 3. Architecture and codebase walkthrough

### 3.1 Tech stack (fixed; do not debate during the hackathon)

| Layer | Choice | Why |
|---|---|---|
| Backend | **Python 3.11 + FastAPI + SQLAlchemy 2 + Pydantic** | Fast to write, auto API docs at `/docs` |
| Database | **SQLite** (`backend/gearup.db`, git-ignored) | Zero setup; every dev has a local DB rebuilt from seed scripts |
| Frontend | **React 18 + Vite + Tailwind + React Router + Axios + Recharts + date-fns + qrcode.react + lucide-react** | Mobile-first, fast UI |
| Scheduler | **APScheduler** (in-process) | Reminders and expiry alerts |
| Auth | Demo login: phone + fixed OTP `1234`, JWT; roles `learner`, `parent`, `instructor`, `staff`, `owner` | Real enough, no SMS needed |
| Messaging | **Simulated WhatsApp/SMS**: messages stored in the DB and shown on a `/simulator` page | No API approval needed |
| Payments | UPI deep link plus QR, manual "record payment" | No gateway |
| Files | Saved to `backend/uploads/`, served at `/uploads/...` (git-ignored) | Documents, photos, signatures |

**Commands (defined in the scaffold `Makefile`):**
```
make setup   # pip install -r backend/requirements.txt; npm install in frontend
make seed    # rebuilds gearup.db and loads demo data from every seed file
make dev     # backend on :8000 (single worker) and frontend on :5173 (proxies /api and /uploads)
make smoke   # runs scripts/smoke.py against the running backend
```

### 3.2 Repository layout (this is also the ownership map)

```
gearup/
├── prd.md                           # this file
├── Makefile  README.md  .gitignore
├── .github/CODEOWNERS
├── docs/status/dev1.md ... dev4.md  # each dev's own notes, never shared
├── scripts/smoke.py                 # Dev 1: harness; auto-imports smoke_*.py
├── scripts/smoke_<module>.py        # one per module, owned by that module's dev
├── backend/
│   ├── requirements.txt             # FROZEN after M0 (all deps installed up front)
│   ├── app/
│   │   ├── main.py                  # FROZEN: auto-discovers modules
│   │   ├── core/                    # FROZEN (Dev 1): db, config, security, events, scheduler, storage, deps
│   │   └── modules/
│   │       ├── accounts/    (Dev 1)   users, login
│   │       ├── learners/    (Dev 1)   enquiries, learners, documents, courses, enrollments, timeline
│   │       ├── messaging/   (Dev 1)   notifications, templates, simulator, staff alerts
│   │       ├── fleet/       (Dev 2)   instructors, leave, vehicles, downtime, breakdowns, fines
│   │       ├── scheduling/  (Dev 2)   lessons, free slots, booking, moves, cancellations, replanning
│   │       ├── progress/    (Dev 3)   skills, lesson notes, practice tests, readiness
│   │       ├── licensing/   (Dev 3)   LL and RTO test cases, alerts, test day
│   │       ├── vehiclecare/ (Dev 3)   vehicle papers, services, fuel
│   │       ├── billing/     (Dev 4)   invoices, GST, plans, payments, payroll
│   │       └── dashboard/   (Dev 4)   analytics, exports, share links
│   ├── seed/
│   │   ├── run_all.py               # FROZEN: runs seed_*.py in filename order
│   │   ├── seed_10_core.py    (Dev 1)  courses, users, learners, enquiries, enrollments
│   │   ├── seed_20_fleet.py   (Dev 2)  instructors, vehicles, a month of lesson history, fines
│   │   ├── seed_30_progress.py(Dev 3)  skills, 30 questions, licence cases, vehicle papers, services, fuel
│   │   └── seed_40_billing.py (Dev 4)  invoices and payments matching the history
│   └── tests/test_<module>.py       # each dev owns their own
└── frontend/
    ├── package.json                 # FROZEN after M0
    └── src/
        ├── app/                     # FROZEN (Dev 4): App.jsx, layouts, registry, role guards, AlertsBell
        ├── shared/                  # FROZEN (Dev 4): api.js, auth, ui/ (Button, Card, Table, Modal, Badge, Field, SignaturePad, FileCapture)
        └── features/
            ├── auth/ intake/ messaging/            (Dev 1)   `intake` = enquiries, learners, enrollment
            ├── fleet/ scheduling/                  (Dev 2)
            ├── progress/ licensing/ vehiclecare/   (Dev 3)
            └── billing/ dashboard/                 (Dev 4)
```

### 3.3 What each backend module folder contains (same shape everywhere)

```
modules/<name>/
├── __init__.py   # imports models and handlers; exposes `router`
├── models.py     # SQLAlchemy tables owned by this module
├── schemas.py    # Pydantic request and response shapes
├── router.py     # HTTP endpoints, thin: validate, call service, return
├── service.py    # business logic, the real code lives here
├── logic.py      # PURE functions (no DB): slot maths, GST split, date rules. Unit-tested.
├── handlers.py   # event subscribers (`@on("lesson.completed")`)
└── config.py     # constants for this module
```

**Why this shape?** `logic.py` is plain Python, so you can write and test it in the first hours *before the scaffold exists*. `service.py` combines `logic.py` with the DB. `router.py` only translates HTTP to service calls.

### 3.4 How a request flows

```
Learner taps "Book" in the browser (React)
  → axios POST /api/scheduling/lessons                (Vite proxies /api to :8000)
  → FastAPI main.py routes to modules/scheduling/router.py
  → require_roles("learner","staff") checks the JWT role
  → service.book_lesson(db, learner_id, enrollment_id, instructor_id, start_at, ...)
       → logic.is_slot_free(...)                      pure checks for instructor, vehicle, learner
       → with BOOKING_LOCK: re-check, insert Lesson   no double-booking even under concurrency
       → db.commit()
       → publish("lesson.booked", lesson_id=..., learner_id=...)
  → handlers react: messaging sends "Lesson booked", learners adds a timeline entry
  → JSON response goes back to the browser
```

### 3.5 One learner's journey through the code (read this to understand the whole system)

1. **Enquiry.** A call or WhatsApp message arrives. `learners.POST /enquiries` stores it and publishes `enquiry.created`; messaging sends an acknowledgement into the simulator.
2. **Trial.** Staff click "Convert to learner". `learners` creates a `learners` row (status `trial`), carrying name, phone, vehicle interest, LL status and pick-up address. Scheduling books a 30-minute `trial` lesson. The learner does not re-enter anything later.
3. **Enrollment.** Staff pick a course. Documents (ID, address proof, photo) are uploaded once from the phone camera. The learner signs the form on a canvas. `learners` creates an `enrollments` row with `lessons_total` (e.g., 20) and publishes `enrollment.created`.
4. **Reactions to `enrollment.created`.** Billing builds an invoice with GST and a payment plan (full, or half now and half before the test). Licensing opens a `licence_cases` row. Messaging sends the welcome.
5. **Booking lessons.** The learner opens the portal; scheduling's `GET /slots` returns free start times (filtering by woman instructor and pick-up). Booking runs the conflict checks above.
6. **Lesson day.** The instructor taps *Complete* on their phone. Scheduling sets the lesson `completed` and publishes `lesson.completed`. The `learners` handler adds 1 to `enrollments.lessons_used`; billing charges ₹450 if it was beyond the course; the instructor is routed to the notes screen.
7. **Notes.** Progress stores skill ratings and publishes `note.submitted`; messaging sends the parent an update; the parent's progress page and the next instructor's learner page update.
8. **Licence track.** Licensing moves the case through stages, computes `earliest_test_date = LL issue date + 30 days` and `LL expiry = + 6 months`, and a daily job raises alerts.
9. **Test day.** Licensing asks scheduling to reserve the car the learner practised in (`reserve_slot`) and publishes `licence.test_booked`. The result triggers `licence.test_result`: a pass sends a review request and next-course offer; a fail sends a retest plan and an extra-lesson offer, and billing adds the retest line.
10. **Money and owner view.** Payments update invoices; payroll is computed from lessons taught; the dashboard reads everything with read-only queries.

### 3.6 The event bus (how modules cooperate without touching each other's files)

`core/events.py` (about 15 lines):
```python
import logging
from collections import defaultdict
log = logging.getLogger("events")
_handlers = defaultdict(list)

def on(event):
    def deco(fn):
        _handlers[event].append(fn)
        return fn
    return deco

def publish(event, **payload):
    for fn in list(_handlers[event]):
        try:
            fn(**payload)
        except Exception:
            log.exception("handler %s failed for %s", fn.__name__, event)
```
**Rules:**
- **Commit first, then publish.** Handlers open their own session (`with SessionLocal() as db:`). Publishing before commit causes "database is locked" in SQLite.
- Payloads carry **ids only** (never ORM objects). **Every learner-related event includes `learner_id`**, so the learner timeline can be written without extra lookups.
- A failing handler never breaks the publisher (it is logged; watch the terminal).
- If nobody subscribes yet (module not merged), `publish` is a harmless no-op. This lets us merge in any order.

### 3.7 Module auto-discovery (why `main.py` never changes)

```python
# backend/app/main.py
import importlib, pkgutil
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.db import Base, engine
from app.core.scheduler import scheduler
from app import modules

app = FastAPI(title="GearUp")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

for m in pkgutil.iter_modules(modules.__path__):
    mod = importlib.import_module(f"app.modules.{m.name}")      # __init__ imports models + handlers
    if hasattr(mod, "router"):
        app.include_router(mod.router, prefix=f"/api/{m.name}", tags=[m.name])

Base.metadata.create_all(engine)
app.mount("/uploads", StaticFiles(directory="uploads", check_dir=False), name="uploads")

@app.on_event("startup")
def _start(): scheduler.start()
```
Every `modules/<name>/__init__.py`:
```python
from . import models, handlers      # registers tables and event handlers
from .router import router           # exposes the API
```
`core/scheduler.py` is just `scheduler = BackgroundScheduler()`; modules add jobs at import time (`scheduler.add_job(fn, "interval", minutes=15)`). A module with an import error crashes the app at start-up, so **always run `make dev` before pushing.**

### 3.8 Frontend auto-discovery (why `App.jsx` never changes)

Each feature folder has a `routes.jsx`:
```jsx
// features/licensing/routes.jsx
import LicenceBoard from "./LicenceBoard";
import MyLicence from "./MyLicence";
export const routes = [
  { path: "/licensing", element: <LicenceBoard />, roles: ["staff", "owner"] },
  { path: "/my-licence", element: <MyLicence />, roles: ["learner", "parent"] },
];
export const nav = [
  { label: "Licence board", path: "/licensing", roles: ["staff", "owner"] },
  { label: "My licence", path: "/my-licence", roles: ["learner", "parent"] },
];
```
The shell collects them:
```js
// src/app/registry.js
const mods = import.meta.glob("../features/*/routes.jsx", { eager: true });
export const routes = Object.values(mods).flatMap((m) => m.routes ?? []);
export const nav = Object.values(mods).flatMap((m) => m.nav ?? []);
```
`App.jsx` renders each route inside a role guard and builds the sidebar (staff, owner) or bottom tab bar (learner, parent, instructor) from `nav`. The shell also contains the **AlertsBell**, which calls `GET /api/messaging/alerts` (Dev 1 provides it) and shows staff and owner alerts.

```js
// src/shared/api.js
import axios from "axios";
export const api = axios.create({ baseURL: "/api" });
api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("token");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});
```

### 3.9 Database conventions

- Table names: plural snake_case, exactly as in section 4. Each table belongs to exactly **one** module.
- **Foreign keys are allowed only to the 7 core tables** (`users, courses, learners, enrollments, instructors, vehicles, lessons`) **or to tables in your own module.** Everything else is a plain integer "soft reference" with no `ForeignKey(...)`. This removes creation-order problems between branches.
- No `relationship()` across modules; use ids and service calls.
- No Alembic. Tables come from `create_all`. If you change your own schema, tell the team and run `make seed` to rebuild.
- After M1, **never rename or drop another module's columns.** Adding columns to your own tables is fine. Others may do **read-only** `SELECT`s on your tables (dashboard, payroll, fine tracing all rely on this).
- Times are stored in UTC `DateTime` and shown in IST in the UI. Money is stored as integer paise or `Numeric(12,2)`. Never use floats for money.
- Uploads go through `core/storage.save_upload(file, subdir) -> "/uploads/<subdir>/<name>"`.

---

## 4. Data model (schema freeze)

Columns listed are the minimum; owners may add columns to their own tables.

### 4.1 Core tables (in the scaffold; FK targets for everyone)

| Table (owner) | Columns |
|---|---|
| `users` (Dev 1) | id, name, phone (unique), role, learner_id?, instructor_id?, active |
| `courses` (Dev 1) | id, code (`TW`, `CL`, `CLL`, `RF`), name, price, vehicle_kind (`scooter`/`car`), lessons_total, lesson_minutes, per_lesson (bool, true for Refresher), includes_pickup, includes_licence_service, sim_sessions, theory_classes |
| `learners` (Dev 1) | id, code (`FG-0001`), name, phone, email, dob, gender, address, lat, lng, parent_name, parent_phone, vehicle_interest, has_ll, ll_number?, ll_issue_date?, source, status (`trial/enrolled/active/completed/dropped`), pickup_required, pickup_address, preferred_instructor_gender?, preferred_instructor_id?, created_at |
| `enrollments` (Dev 1) | id, learner_id, course_id, status (`pending_sign/active/completed/cancelled`), lessons_total, lessons_used, extra_lesson_price (default 450), plan (`full`/`half_half`), signed_at, signature_path, joined_at |
| `instructors` (Dev 2) | id, name, phone, gender, shift (`morning/evening/full`), skills (`scooter,car`), hourly_pay, active |
| `vehicles` (Dev 2) | id, label (e.g., "Car 7"), reg_no, kind (`car/scooter`), model, dual_control, status (`available/garage/breakdown`), odometer, active |
| `lessons` (Dev 2) | id, learner_id, enrollment_id?, instructor_id, vehicle_id, kind (`trial/regular/refresher/rto_test`), start_at, end_at, duration_min, block_start_at (start minus pick-up buffer), status (`booked/completed/cancelled/cancelled_late/no_show`), is_extra, pickup (bool), pickup_address, lesson_no, created_by, cancelled_at, cancel_reason |

### 4.2 Module tables

| Module (owner) | Tables and key columns |
|---|---|
| **learners** (Dev 1) | `enquiries` (id, name, phone, vehicle_interest, has_ll, preferred_time, area, source `call/walk_in/whatsapp/web`, status `new/contacted/trial_booked/converted/lost`, notes, created_at, learner_id?) · `learner_documents` (id, learner_id, kind `id_proof/address_proof/photo/ll_copy/signed_form`, file_path, uploaded_at, verified) · `timeline_events` (id, learner_id, kind, title, detail, at, ref_type, ref_id) |
| **messaging** (Dev 1) | `notifications` (id, learner_id?, user_id?, target `learner/parent/staff/owner/instructor`, phone, template_key, params_json, body, direction `out/in`, severity `info/warn/alert`, created_at, read_at) |
| **fleet** (Dev 2) | `instructor_leave` (id, instructor_id, date_from, date_to, reason) · `vehicle_downtime` (id, vehicle_id, date_from, date_to, reason `garage/service/other`) · `breakdowns` (id, vehicle_id, reported_by, reported_at, description, status `open/resolved`, resolved_at) · `fines` (id, vehicle_id, challan_no, amount, offence, offence_at, status `open/paid/contested`, traced_instructor_id?, traced_learner_id?, traced_lesson_id?, trace_note) |
| **progress** (Dev 3) | `skills` (id, kind `car/scooter`, name, critical, sort) · `lesson_notes` (id, lesson_id, learner_id, instructor_id, ratings_json `{skill_id: 1-5}`, practised_text, comment, created_at) · `questions` (id, category `signs/rules`, text, options_json, correct_index, explanation) · `practice_attempts` (id, learner_id, taken_at, total, correct, score_pct, passed, answers_json) |
| **licensing** (Dev 3) | `licence_cases` (id, learner_id, enrollment_id, stage, ll_number, ll_test_date, ll_issue_date, ll_expiry_date, earliest_test_date, rto_test_date, rto_test_slot, test_vehicle_id, test_lesson_id, attempt_no, school_handles_paperwork, notes, updated_at) · `test_attempts` (id, case_id, attempt_no, test_date, vehicle_id, result `pass/fail`, remarks) · `licence_fees` (id, case_id, kind `ll_fee/test_fee/licence_fee`, amount, paid_on) |
| **vehiclecare** (Dev 3) | `vehicle_documents` (id, vehicle_id, kind `insurance/puc/rc/fitness`, number, issued_on, expires_on, cost, file_path) · `service_records` (id, vehicle_id, kind, done_on, odometer, cost, next_due_on?, next_due_odometer?, notes) · `fuel_logs` (id, vehicle_id, litres, amount, odometer, filled_at, filled_by_instructor_id?) |
| **billing** (Dev 4) | `invoices` (id, learner_id, enrollment_id?, number, issued_at, status `issued/partial/paid`, taxable_total, gst_total, govt_fee_total, total, paid_amount, share_token) · `invoice_lines` (id, invoice_id, kind `course_fee/extra_lesson/refresher/licence_service/govt_fee/retest`, description, qty, rate, taxable_value, cgst, sgst, amount, taxable bool) · `payment_plans` (id, enrollment_id, installment_no, amount, due_trigger `joining/before_test/on_demand`, status `due/paid`) · `payments` (id, invoice_id, learner_id, amount, mode `cash/card/upi`, reference, received_at, received_by) · `instructor_payouts` (id, instructor_id, period_from, period_to, hours, rate, amount, status `draft/paid`) |
| **dashboard** (Dev 4) | `share_snapshots` (id, token, payload_json, created_at, expires_at) |

### 4.3 Licence stages (`licence_cases.stage`)

```
documents_pending → documents_collected → ll_test_scheduled → ll_issued
   → test_eligible (automatic after 30 days) → test_booked → test_passed (licence done)
                                                           ↘ test_failed → (retest) test_booked
ll_issued / test_eligible / test_booked → ll_expired (automatic at 6 months with no pass)
```
Learners who already hold an LL when they enquire start at `ll_issued` with the issue date entered and verified by staff.

---

## 5. Cross-module contracts

### 5.1 Events (the only cross-module write path)

| Event | Published by | Payload | Subscribers and what they do |
|---|---|---|---|
| `enquiry.created` | learners | `enquiry_id` | messaging: `enquiry_received` |
| `enrollment.created` | learners | `enrollment_id, learner_id, course_id` | billing: invoice plus payment plan. licensing: open a licence case (skip for per-lesson refresher). messaging: `welcome` |
| `lesson.booked` | scheduling | `lesson_id, learner_id` | messaging: `lesson_booked` (or `trial_booked`). learners: set status `trial` and timeline |
| `lesson.moved` | scheduling | `lesson_id, learner_id, reason, old_start_at` | messaging: `lesson_moved` |
| `lesson.cancelled` | scheduling | `lesson_id, learner_id, enrollment_id, late, is_extra, reason` | learners: if `late` and not extra, `lessons_used += 1`. billing: if `late` and extra, charge. messaging: `lesson_cancelled` (warns if counted) |
| `lesson.reminder_due` | scheduling | `lesson_id, learner_id` | messaging: `lesson_reminder` |
| `lesson.completed` | scheduling | `lesson_id, learner_id, enrollment_id, is_extra, kind` | learners: if not extra, `lessons_used += 1`, mark enrollment `completed` at the total. billing: extra lesson or refresher charge |
| `note.submitted` | progress | `note_id, lesson_id, learner_id` | messaging: `progress_update` to parent and learner |
| `learner.test_ready` | progress | `learner_id, test_kind` (`ll`/`driving`) | messaging: staff alert `test_ready` |
| `licence.stage_changed` | licensing | `case_id, learner_id, stage` | messaging for key stages; learners timeline |
| `licence.expiring` | licensing | `case_id, learner_id, days_left` | messaging: `ll_expiring` to learner and staff alert |
| `licence.test_eligible` | licensing | `case_id, learner_id` | messaging: `test_eligible` |
| `licence.test_booked` | licensing | `case_id, learner_id, date, vehicle_id` | messaging: `test_booked` |
| `licence.test_result` | licensing | `case_id, learner_id, result, attempt_no` | messaging: `test_pass` (review plus next course) or `test_fail` (retest plan). billing: retest fee on a fail. learners: mark learner `completed` on a pass |
| `licence.fee_recorded` | licensing | `case_id, learner_id, kind, amount` | billing: government fee line (non-taxable) |
| `vehicle.breakdown` | fleet | `vehicle_id, breakdown_id` | scheduling: replan its lessons. messaging: staff alert `vehicle_breakdown` |
| `vehicle.downtime` | fleet | `vehicle_id, date_from, date_to` | scheduling: replan |
| `instructor.unavailable` | fleet | `instructor_id, date_from, date_to` | scheduling: replan |
| `fine.traced` | fleet | `fine_id, instructor_id, learner_id` | messaging: owner alert `fine_traced` |
| `vehicle.document_expiring` | vehiclecare | `vehicle_id, doc_id, days_left` | messaging: staff and owner alert |
| `vehicle.service_due` | vehiclecare | `vehicle_id, kind` | messaging: staff alert |
| `invoice.issued` | billing | `invoice_id, learner_id` | messaging: `invoice_issued` with UPI link |
| `payment.received` | billing | `invoice_id, payment_id, learner_id` | messaging: `payment_received`. learners: timeline |
| `payment.due_soon` | billing | `plan_id, learner_id` | messaging: `payment_due_before_test` |

`learners/handlers.py` also subscribes to **every event above that carries `learner_id`** and writes a `timeline_events` row, which is how staff see a learner's full history.

### 5.2 Public functions (guard calls with `getattr` so an unmerged module does not break you)

| Function | Owner | Used by |
|---|---|---|
| `learners.service.get_learner(db, id)`, `get_enrollment(db, id)` returns `lessons_total, lessons_used, status` | Dev 1 | scheduling, licensing, billing |
| `messaging.service.notify(db, *, learner_id=None, target="learner", template_key, **params)` | Dev 1 | everyone (most calls live in messaging's own handlers) |
| `scheduling.service.find_free_slots(db, learner_id, date, kind, pickup, instructor_gender)` | Dev 2 | the learner portal, licensing |
| `scheduling.service.reserve_slot(db, *, learner_id, vehicle_id, instructor_id, start_at, end_at, kind)` returns lesson id or raises `SlotConflict` | Dev 2 | licensing (test-day car) |
| `billing.service.outstanding_for_learner(db, learner_id)` returns rupees due | Dev 4 | licensing (block test booking until the balance is cleared; staff can override) |

> **Read-only SQL rule:** Dev 4 (dashboard and payroll) and Dev 2 (fine tracing) may `SELECT` from other modules' tables. Nobody else has to expose anything for them.

### 5.3 Message templates (English; owned by Dev 1 in `messaging/templates.py`)

Dev 1 implements **all** of these in the first 4 hours so nobody waits. Parameters are fixed here.

| Key | Target | Parameters | Text |
|---|---|---|---|
| `enquiry_received` | learner | name | Hi {name}, thanks for contacting FirstGear Driving School! We will call you shortly. Want a trial lesson? Just reply YES. |
| `trial_booked` | learner | name, date, time, instructor, pickup | Hi {name}, your trial lesson is booked for {date} at {time} with {instructor}. {pickup} See you there! |
| `welcome` | learner, parent | name, course, lessons, form_link | Welcome to FirstGear, {name}! You joined {course} ({lessons} lessons). Please sign your enrollment form: {form_link} |
| `lesson_booked` | learner | name, date, time, instructor, vehicle, pickup | Lesson booked: {date}, {time}, with {instructor} in {vehicle}. Pick-up: {pickup}. Free changes up to 3 hours before. |
| `lesson_reminder` | learner | name, time, instructor, remaining | Reminder: lesson tomorrow at {time} with {instructor}. You have {remaining} lessons left in your course. |
| `lesson_moved` | learner | name, reason, new_date, new_time, instructor, vehicle | Hi {name}, because of {reason}, your lesson is now {new_date} at {new_time} with {instructor} in {vehicle}. Tap to change: {link} |
| `lesson_cancelled` | learner | name, counted | Your lesson was cancelled. {counted} |
| `progress_update` | parent, learner | name, lesson_no, practised, comment | Lesson {lesson_no} done for {name}. Practised: {practised}. Instructor note: {comment} |
| `test_ready` | staff | name, test_kind | {name} looks ready for the {test_kind} test. |
| `ll_expiring` | learner, staff | name, days_left, date | {name}'s learner's licence expires in {days_left} days ({date}). Book the driving test now. |
| `test_eligible` | learner | name, date | Good news {name}! The 30-day wait is over. You can take your driving test from {date}. |
| `test_booked` | learner | name, date, slot, vehicle | Your RTO driving test is on {date} at {slot}. You will drive {vehicle}, the car you practised in. |
| `test_pass` | learner, parent | name, review_link, next_course | Congratulations {name}, you passed! Please rate us: {review_link}. Next step: {next_course} |
| `test_fail` | learner | name, retest_date | Don't worry {name}. Your next test can be on {retest_date}. We have set aside extra lessons for you. |
| `invoice_issued` | learner, parent | name, invoice_no, total, balance, upi_link | Bill {invoice_no}: total ₹{total} (incl. GST). Balance ₹{balance}. Pay by UPI: {upi_link} |
| `payment_received` | learner | name, amount, invoice_no | Thanks {name}! Received ₹{amount} for bill {invoice_no}. |
| `payment_due_before_test` | learner | name, amount | {name}, ₹{amount} is due before your test. |
| `vehicle_breakdown` | staff | vehicle, issue, affected | {vehicle} is down: {issue}. {affected} lessons need moving. |
| `vehicle_document_expiring` | staff, owner | vehicle, doc, days_left | {doc} for {vehicle} expires in {days_left} days. |
| `fine_traced` | owner | challan_no, vehicle, instructor, learner | Fine {challan_no} on {vehicle} traced to {instructor} (learner: {learner}). |

---

## 6. Ownership and workload

### 6.1 Folder ownership (enforced by CODEOWNERS)

| Path | Owner |
|---|---|
| `backend/app/core/**`, `backend/app/main.py`, `backend/requirements.txt`, `Makefile`, `scripts/smoke.py`, `.github/**`, `backend/seed/run_all.py` | Dev 1 (frozen after M0) |
| `backend/app/modules/{accounts,learners,messaging}/**`, `backend/seed/seed_10_*`, `frontend/src/features/{auth,intake,messaging}/**` | Dev 1 |
| `backend/app/modules/{fleet,scheduling}/**`, `backend/seed/seed_20_*`, `frontend/src/features/{fleet,scheduling}/**` | Dev 2 |
| `backend/app/modules/{progress,licensing,vehiclecare}/**`, `backend/seed/seed_30_*`, `frontend/src/features/{progress,licensing,vehiclecare}/**` | Dev 3 |
| `backend/app/modules/{billing,dashboard}/**`, `backend/seed/seed_40_*`, `frontend/src/features/{billing,dashboard}/**` | Dev 4 |
| `frontend/src/app/**`, `frontend/src/shared/**`, `frontend/package*.json`, `frontend/vite.config.js`, `tailwind.config.js` | Dev 4 (frozen after M0) |
| `backend/tests/test_<module>.py`, `scripts/smoke_<module>.py`, `docs/status/devN.md` | that module's owner |

### 6.2 Effort estimate (hours of focused work)

| | Dev 1 | Dev 2 | Dev 3 | Dev 4 |
|---|---|---|---|---|
| MUST | ~11 | ~11.5 | ~11 | ~11.5 |
| SHOULD | ~4 | ~3.5 | ~4 | ~4 |
| Integration, QA, demo | ~3 | ~3 | ~3 | ~3 |
| **Total** | **~18** | **~18** | **~18** | **~18.5** |

Over 24 hours this leaves about 5 hours each for meals, a 2-hour nap and slack. Anyone who finishes early helps by **reviewing and testing**, not by editing someone else's files.

---

## 7. Developer sections

Each section lists: *owns, depends on, publishes and subscribes, API, steps with time-boxes, acceptance tests, cut line.* "H" means hours since kickoff.

---

### 7.1 Dev 1: Enrollment, Messaging, Accounts (+ backend scaffold)

**Branch:** `dev1/enrollment-messaging`
**Owns:** `core`, `accounts`, `learners`, `messaging`, `seed_10_core.py`, frontend `auth`, `intake`, `messaging`.
**Depends on:** nobody. Everyone depends on you, so the scaffold must be fast.

**API (prefix `/api/<module>`):**

| Module | Endpoint | Purpose |
|---|---|---|
| accounts | `POST /login` {phone, otp}, `GET /me` | Demo auth; parents log in with the parent phone |
| learners | `POST /enquiries`, `GET /enquiries?status=`, `PATCH /enquiries/{id}` | Nothing is forgotten |
| learners | `POST /enquiries/{id}/convert` | Creates the learner (status `trial`) from the enquiry details |
| learners | `GET /learners/search?q=` (name, phone, code), `GET /learners/{id}`, `POST/PATCH /learners` | Find anyone fast |
| learners | `GET /learners/{id}/timeline` | Full history |
| learners | `POST /learners/{id}/documents` (multipart kind, file), `GET /learners/{id}/documents`, `PATCH /documents/{id}/verify` | Collect once |
| learners | `GET /courses`, `POST /enrollments` {learner_id, course_id, plan}, `GET /enrollments/{id}` | Enroll |
| learners | `GET /enrollments/{id}/form`, `POST /enrollments/{id}/sign` (multipart PNG) | E-sign on phone |
| messaging | `GET /notifications?learner_id=`, `GET /thread/{phone}` | Feeds the simulator |
| messaging | `POST /simulator/send` {phone, text} | Learner-side message into the system |
| messaging | `GET /alerts` | Staff and owner alert feed for the bell |

**Steps:**

1. **H0 to H1.5: Scaffold (critical path).** Create the repo, `.gitignore`, `Makefile`, `requirements.txt` with **all** dependencies: `fastapi uvicorn[standard] sqlalchemy pydantic python-multipart python-jose[cryptography] httpx pytest apscheduler python-dateutil qrcode[pil] reportlab faker`. Write `core/{db,config,security,events,scheduler,storage,deps}.py` and `main.py` (3.7), and `seed/run_all.py`.
   ```python
   # core/db.py
   from sqlalchemy import create_engine, event
   from sqlalchemy.orm import sessionmaker, declarative_base
   engine = create_engine("sqlite:///./gearup.db", connect_args={"check_same_thread": False})
   @event.listens_for(engine, "connect")
   def _pragmas(conn, _):
       cur = conn.cursor(); cur.execute("PRAGMA foreign_keys=ON"); cur.execute("PRAGMA journal_mode=WAL"); cur.close()
   SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
   Base = declarative_base()
   def get_db():
       db = SessionLocal()
       try: yield db
       finally: db.close()
   ```
   Create **empty module packages** for all 10 modules (`__init__.py` with an empty `APIRouter()`) so teammates just fill them. Write models for `users, courses, learners, enrollments`. Dev 2 pushes `fleet/models.py` and `scheduling/models.py` (instructors, vehicles, lessons) and Dev 4 pushes `frontend/` to the same temporary `scaffold` branch (different folders, no clash). Add `CODEOWNERS`. **Merge to main (M0).**
2. **H1.5 to H4: Accounts and learners backend.** Login with seeded users (one per role, plus a parent). Enquiry CRUD plus `convert` (copies fields, sets status `trial`, publishes nothing yet). Learner search (`ILIKE` on name, phone, code). Documents upload using `storage` with a checklist endpoint (`required = id_proof, address_proof, photo`). `seed_10_core.py`: 4 courses, 60 learners at mixed stages (some trial, some enrolled with 12 of 20 lessons used, some with LL), 15 enquiries, users and parents.
3. **H4 to H6: Enrollment and timeline.** `POST /enrollments` creates the row (`pending_sign`), commits, publishes `enrollment.created`. `sign` stores the PNG and sets `signed_at` and status `active`. `get_enrollment` service function. `timeline` handler: subscribe to every learner event and write a `timeline_events` row. `lessons_used` handlers on `lesson.completed` and `lesson.cancelled` (rules in 5.1). **Merge M1.**
4. **H3.5 to H6: Messaging.** `templates.py` with all templates in 5.3 and `render(key, **params)`. `notify()` saves a `notifications` row (direction `out`, with target and severity). `handlers.py` maps every event whose subscriber is "messaging" in 5.1 to a template (the handler looks up learner, lesson, instructor, vehicle details itself). `GET /alerts` returns staff or owner targeted notifications. Unit-test `render` for every key.
5. **H6 to H10: Frontend.**
   - *Staff:* `/enquiries` list with "Convert" and "Book trial" actions; `/learners` search box with instant results; learner profile page with tabs (Overview, Timeline, Documents, Lessons, Bills, Licence), where the other tabs call other modules' endpoints with `?learner_id=`.
   - *Enrollment wizard:* pick course, upload documents with `FileCapture` (camera), review form, `SignaturePad` on the phone, confirm.
   - *WhatsApp simulator `/simulator`:* phone-frame UI; choose a learner phone; chat bubbles for notifications; a text box to send "YES" or a question; a "missed call" button that creates an enquiry. **This is the demo's centrepiece, so make it look good.**
   - *Login page and learner home.*
6. **H10 to H14 (SHOULD):** inbound keyword handler in the simulator ("YES" confirms a trial, "CANCEL" cancels the next lesson through `scheduling`), duplicate-phone detection on enquiries, enquiry follow-up reminders, parent notifications.
7. **H14 onwards:** QA owner for the golden path, writes `scripts/smoke.py` (harness plus the enquiry-to-enrollment steps), keeps `README.md` and the demo script current, and reviews Dev 2's PRs.

**Acceptance tests:**
- A walk-in enquiry converts to a learner and a trial in two clicks; the phone, vehicle interest and LL status carry over.
- Searching "98" or "FG-00" finds learners instantly; the timeline shows enquiry, trial, enrollment, lessons, notes and payments in order.
- Documents are uploaded once and the checklist shows what is missing; the enrollment form is signed on a phone and `signed_at` is set.
- Creating an enrollment makes a `welcome` message appear in the simulator within a second.

**Cut line:** if behind at H14, drop the keyword replies and duplicate detection; keep search, documents, e-sign and the simulator.

---

### 7.2 Dev 2: Fleet and Scheduling

**Branch:** `dev2/scheduling-fleet`
**Owns:** `fleet`, `scheduling`, `seed_20_fleet.py`, frontend `fleet`, `scheduling`.
**Depends on:** `learners`, `enrollments` (core tables). Everything else is by events.
**This is the algorithmically hardest module. Write the pure logic first.**

**Publishes:** `lesson.booked`, `lesson.moved`, `lesson.cancelled`, `lesson.reminder_due`, `lesson.completed`, `vehicle.breakdown`, `vehicle.downtime`, `instructor.unavailable`, `fine.traced`. **Subscribes:** `vehicle.breakdown`, `vehicle.downtime`, `instructor.unavailable`.

**API:**

| Module | Endpoint | Purpose |
|---|---|---|
| fleet | `GET/POST /instructors`, `PATCH /instructors/{id}`, `POST /instructors/{id}/leave` | Master data and sick leave (publishes `instructor.unavailable`) |
| fleet | `GET/POST /vehicles`, `PATCH /vehicles/{id}`, `POST /vehicles/{id}/downtime` | Cars, scooters, garage booking |
| fleet | `POST /breakdowns`, `PATCH /breakdowns/{id}`, `GET /breakdowns/stats` | Breakdown flow and count per vehicle |
| fleet | `GET/POST /fines`, `POST /fines/{id}/trace`, `PATCH /fines/{id}` | Fine tracing |
| scheduling | `GET /slots?date=&kind=&learner_id=&pickup=&instructor_gender=` | Free start times with instructor options |
| scheduling | `POST /lessons` | Book (learner or staff) |
| scheduling | `POST /lessons/{id}/move`, `POST /lessons/{id}/cancel` {waive_late?, reason?} | Self-service changes, 3-hour rule |
| scheduling | `POST /lessons/{id}/complete`, `POST /lessons/{id}/no-show` | Instructor actions |
| scheduling | `GET /lessons?learner_id=&instructor_id=&date=&status=` | Lists |
| scheduling | `GET /board?date=` | Day timetable: instructors and vehicles by time |
| scheduling | `GET /instructor/today` | Instructor's own lessons |
| scheduling | `GET /balance/{enrollment_id}` | Total, used, booked, remaining |
| scheduling | `POST /run-reminders` | Manual trigger for the demo |

**Core logic (write first, purely, with pytest) in `scheduling/logic.py`:**
```python
from datetime import timedelta

def overlaps(a_start, a_end, b_start, b_end):
    return a_start < b_end and a_end > b_start

def is_late_cancel(now, lesson_start, hours=3):
    return (lesson_start - now) < timedelta(hours=hours)

def lesson_block(start, duration_min, pickup, buffer_min=15):
    """Interval blocked for instructor and vehicle (includes the pick-up drive)."""
    block_start = start - timedelta(minutes=buffer_min) if pickup else start
    return block_start, start + timedelta(minutes=duration_min)

def free_starts(day_start, day_end, duration_min, busy, step_min=15, pickup=False, buffer_min=15):
    """busy = list of (start, end) already taken by ALL of: instructor, vehicle, learner."""
    out, t = [], day_start
    while t + timedelta(minutes=duration_min) <= day_end:
        b0, b1 = lesson_block(t, duration_min, pickup, buffer_min)
        if not any(overlaps(b0, b1, s, e) for s, e in busy):
            out.append(t)
        t += timedelta(minutes=step_min)
    return out
```
Also `rank_pairs(...)`: given free instructor and vehicle options, prefer the learner's usual instructor (progress continuity) and the car they used last, then the least-loaded instructor.

**Steps:**

1. **H0 to H1.5 (before the scaffold exists):** write `fleet/models.py` (instructors, vehicles) and `scheduling/models.py` (lessons) and push them to the `scaffold` branch. Write `scheduling/logic.py` and its pytest file: overlap, late-cancel boundary (2h59 counts, 3h01 does not), pick-up block, free starts.
2. **H1.5 to H4: Fleet.** CRUD plus leave and downtime. `seed_20_fleet.py`: 12 cars labelled "Car 1" to "Car 12" (MH12 plates, dual-control), 6 scooters, 10 instructors (at least 3 women; mixed shifts; hourly pay ₹250), and about a month of past lessons for the seeded learners so history, payroll and fine tracing have data. **Merge M1 (fleet).**
3. **H4 to H8: Scheduling core.**
   - `build_busy(db, start, end)` loads lessons (status `booked` and `completed` blocks), instructor leave, vehicle downtime and garage status into per-resource busy lists.
   - `find_free_slots(db, learner_id, date, kind, pickup, gender)`:
     ```
     duration = DURATION[kind]
     for each qualified instructor (skill matches, on shift ∩ operating hours, not on leave, gender filter):
        for each vehicle of the right kind (car must be dual_control, status available, no downtime):
           starts = free_starts(shift_window, duration, busy[instructor] + busy[vehicle] + busy[learner])
     group by start time -> [{start, instructors:[{id, name, gender, vehicle_id}]}]
     ```
   - `book_lesson(...)`: wrapped in a **process-wide `threading.Lock`**; re-check all three resources, enforce remaining balance (the `balance` is `lessons_total - used - booked`; if 0 the booking is marked `is_extra=True` and the UI warns "₹450 extra lesson"), insert the lesson (compute `lesson_no`), commit, publish `lesson.booked`.
   - `cancel_lesson`: if `is_late_cancel` and not waived, status `cancelled_late`, publish `lesson.cancelled(late=True)`; else status `cancelled`, `late=False`. `waive_late` needs a reason and staff role.
   - `move_lesson`: allowed freely when 3 or more hours ahead (cancel and rebook with no counting); under 3 hours the UI warns it will be counted.
   - `complete_lesson`: only the lesson's instructor or staff; status `completed`; publish `lesson.completed`.
   - **Concurrency test:** 30 threads try to book the same instructor and car at the same start; exactly one succeeds. **Merge M2 (scheduling backend).**
4. **H8 to H12: Replanning (the 7 AM rush).** Handlers for `instructor.unavailable`, `vehicle.breakdown` and `vehicle.downtime`: take the affected `booked` lessons in start-time order and, for each, try in order:
   1. same slot, **another vehicle** of the same kind (same instructor): `lesson.moved(reason="vehicle")`
   2. same slot, **another instructor** (respect the learner's gender preference and car skills): `lesson.moved(reason="instructor")`
   3. nearest free slot the same day within ±2 hours
   4. otherwise cancel **without counting**, with a rebook link in the message.
   Fines tracing: `POST /fines/{id}/trace` finds the lesson whose `block_start_at..end_at` window contains `offence_at` for that vehicle, then sets the instructor and learner, publishes `fine.traced`; with no match it sets `trace_note="no lesson found: unscheduled use"` so the owner sees it.
5. **H8 to H14: Frontend.** *Learner portal (mobile-first):* date strip, filters (woman instructor, pick-up toggle), slot list, confirm sheet showing remaining lessons and any extra-lesson charge; *My lessons* with Move and Cancel (cancel dialog shows "counts as used" under 3 hours); countdown ring "12 of 20". *Instructor app:* today's lessons, call and map links, Complete and No-show buttons, then navigation to Dev 3's notes page. *Staff board `/scheduling/board`:* grid of instructors by time with coloured blocks; click to move; "Mark instructor sick" and "Car to garage" buttons that call the fleet endpoints and show how many lessons moved. *Fleet pages:* instructors, vehicles, breakdowns, fines with a "Trace driver" button.
6. **H14 to H18 (SHOULD):** day-before reminders (APScheduler every 15 minutes, publish `lesson.reminder_due` for lessons 20 to 28 hours ahead), distance-based pick-up buffer (haversine on learner and previous lesson location), max one lesson per learner per day, per-instructor workload balance, theory classes and simulator sessions as capacity-limited sessions (STRETCH).

**Acceptance tests:**
- 15 morning requests, 10 instructors, 12 cars: no two lessons ever share an instructor, car or learner at the same time.
- A lesson cancelled 2 h 50 m before start becomes `cancelled_late` and consumes a lesson; 3 h 10 m before it does not.
- A 20-lesson course after 20 used or booked shows "extra ₹450" on the next booking.
- Marking one instructor sick at 6:00 AM and one car in the garage moves lessons with reasons, learners get messages, and the board has no conflicts.
- Car 7 breakdown at 6:15 AM: lessons move to another car with the same instructor where possible.
- A fine at 08:12 on Car 7 traces to the 07:45 to 08:30 lesson's instructor and learner.

**Cut line:** if behind at H14, drop reminders and pick-up distance maths; keep booking, 3-hour rule, conflict checks, breakdown replanning and fine tracing.

---

### 7.3 Dev 3: Progress, Licensing, Vehicle Care

**Branch:** `dev3/progress-licensing`
**Owns:** `progress`, `licensing`, `vehiclecare`, `seed_30_progress.py`, frontend `progress`, `licensing`, `vehiclecare`.
**Depends on:** lessons (soft reference), learners, vehicles (core tables). `scheduling.service.reserve_slot` is called through `getattr` and falls back to "no reservation" until Dev 2 has merged.

**Publishes:** `note.submitted`, `learner.test_ready`, `licence.stage_changed`, `licence.expiring`, `licence.test_eligible`, `licence.test_booked`, `licence.test_result`, `licence.fee_recorded`, `vehicle.document_expiring`, `vehicle.service_due`. **Subscribes:** `enrollment.created` (open a licence case).

**API:**

| Module | Endpoint | Purpose |
|---|---|---|
| progress | `GET /skills?kind=` | Skill list |
| progress | `POST /lessons/{lesson_id}/note` {ratings, practised, comment} | Instructor notes |
| progress | `GET /learners/{id}/progress` | Skill matrix, trend, lessons done, readiness |
| progress | `GET /practice/new?count=15` | Random questions (no answers) |
| progress | `POST /practice/submit` {answers} | Score, explanations, pass or fail |
| progress | `GET /practice/attempts?learner_id=` | History |
| progress | `GET /readiness?kind=ll\|driving` | Who is ready for each test |
| licensing | `GET /cases?stage=&expiring_in=` | Pipeline list |
| licensing | `GET /board` | Kanban counts and cards by stage |
| licensing | `PATCH /cases/{id}` | Update stage, LL number, dates |
| licensing | `POST /cases/{id}/book-test` {date, slot} | Test booking with car reservation |
| licensing | `POST /cases/{id}/result` {result, remarks} | Pass or fail |
| licensing | `POST /cases/{id}/fees` | Record government fee |
| licensing | `GET /alerts` | Expiring, eligible, docs missing |
| vehiclecare | `GET/POST /documents`, `GET /due?days=30`, `POST /services`, `POST /fuel` | Papers, services, fuel |
| vehiclecare | `GET /vehicles/{id}/summary`, `GET /costs?from=&to=` | One page per vehicle; cost totals |

**Core logic (write first, purely, with pytest):**
```python
# licensing/logic.py
from datetime import date
from dateutil.relativedelta import relativedelta

WAIT_DAYS, VALID_MONTHS, RETEST_WAIT_DAYS = 30, 6, 7

def earliest_test_date(ll_issue: date) -> date:
    return ll_issue + relativedelta(days=WAIT_DAYS)

def ll_expiry(ll_issue: date) -> date:
    return ll_issue + relativedelta(months=VALID_MONTHS)

def days_left(expiry: date, today: date) -> int:
    return (expiry - today).days

def alert_level(days):            # red under 8 days, amber under 31
    return "red" if days <= 7 else "amber" if days <= 30 else "ok"

def can_book_test(ll_issue, test_date, today):
    return earliest_test_date(ll_issue) <= test_date <= ll_expiry(ll_issue) and test_date >= today
```
```python
# progress/logic.py
def score(correct, total):            return round(correct / total * 100)
def ready_for_ll(last_scores):        return len(last_scores) >= 2 and all(s >= 80 for s in last_scores[-2:])
def latest_ratings(notes):            # notes sorted oldest to newest -> {skill_id: latest rating}
    r = {}
    for n in notes: r.update(n["ratings"])
    return r
def ready_for_driving(lessons_done, ratings, critical_ids, ll_ok):
    return ll_ok and lessons_done >= 12 and all(ratings.get(s, 0) >= 4 for s in critical_ids)
```

**Steps:**

1. **H0 to H2:** write both `logic.py` files and their tests (pure, no scaffold needed). Draft 30 practice questions (road signs and traffic rules, four options, one correct, one-line explanation) as `seed_30_progress.py` data. Example item format:
   ```python
   {"category": "rules", "text": "What does a red traffic light mean?",
    "options": ["Slow down", "Stop and wait", "Go if the road is clear", "Honk and proceed"],
    "correct_index": 1, "explanation": "Red means stop completely behind the line until it turns green."}
   ```
2. **H2 to H5: Licensing backend.** Models, `enrollment.created` handler (create a case at `documents_pending`, or at `ll_issued` if the learner already has an LL). `PATCH /cases/{id}` recalculates `earliest_test_date` and `ll_expiry_date` whenever `ll_issue_date` changes; stage changes publish `licence.stage_changed`. A daily APScheduler job (every 15 minutes in demo mode) raises `licence.expiring` at 30 and 7 days, moves `ll_issued` to `test_eligible` once the 30 days pass (publishing `licence.test_eligible`), and moves cases to `ll_expired` when the date is gone. Seed cases at varied points: one expiring in 6 days, one eligible in 5 days, several `ll_test_scheduled`.
3. **H5 to H8: Test booking and results.** `book-test` checks `can_book_test`, checks `billing.service.outstanding_for_learner` (via `getattr`; block with a message unless staff override), picks the car the learner practised in (`SELECT vehicle_id, count(*) FROM lessons WHERE learner_id=? GROUP BY vehicle_id ORDER BY count DESC`), calls `reserve_slot` for a 90-minute window, saves `test_vehicle_id`, publishes `licence.test_booked`. `result`: `test_attempts` row; **pass** sets `test_passed` (`licence.test_result` with the next course suggestion: Two-Wheeler to Car Learner; Car to Refresher); **fail** sets `test_failed`, proposes `retest_date = today + 7 days` and publishes the event. Fee recording publishes `licence.fee_recorded`.
4. **H5 to H8: Progress backend.** Skill seed (car: clutch control, steering, braking, gear shifting, reverse parking, parallel parking, hill start, lane discipline, junctions, roundabouts, traffic sense; scooter: balance, braking, turning, U-turn, traffic sense). `POST note` stores ratings and publishes `note.submitted`. `GET progress` returns the skill matrix with the latest rating and last three ratings, lessons done, and readiness flags. Practice: `new` returns 15 random questions without answers; `submit` grades, stores the attempt, and, if `ready_for_ll`, publishes `learner.test_ready`. **Merge M3 (all backends).**
5. **H8 to H12: Vehicle care backend.** Document CRUD with `expires_on`; `GET /due?days=30` returns documents and services coming due; a scheduled job publishes `vehicle.document_expiring` at 30 and 7 days and `vehicle.service_due` by date or odometer. Fuel logs and `costs` totals per vehicle. `seed_30` adds papers (a scooter insurance expiring in 7 days), services and a month of fuel logs.
6. **H8 to H15: Frontend.**
   - *Instructor:* notes screen opened after *Complete*: one row per skill with five tap-friendly stars, a "what we practised" text box, a comment, and Save. Learner progress page: skill bars, trend arrows, last notes.
   - *Learner and parent:* progress page with skill bars and instructor comments; **practice test** screen (one question per page, progress dots, timer, result with explanations) and attempts history.
   - *Staff:* readiness list (two tabs: LL test, driving test), `/licensing` **kanban board** with a card per learner (name, LL expiry chip red or amber, "eligible from" date), case detail page with dates and fee entry, "Book test" and "Record result" dialogs, and `/vehicles` (staff) with a vehicle summary page (papers with expiry badges, services, fuel, breakdown count and cost totals).
7. **H15 to H18 (SHOULD):** question bank admin page, per-skill trend sparkline, test-day checklist printout, mock driving test form for the instructor, service due by odometer, "review request" link stored on pass.

**Acceptance tests:**
- LL issued today gives earliest test +30 days and expiry +6 months; booking a test on day 29 is rejected; booking after expiry is rejected.
- A case expiring in 6 days appears red on the board and in staff alerts.
- Two practice attempts at 80% or above put the learner on the "ready for LL test" list and fire a staff alert.
- A note with reverse parking 2 and hill start 2 shows those skills in amber or red on the parent's view; the next instructor sees the same matrix.
- Booking the test reserves the car the learner used most; the same car cannot be booked for two tests at once.
- Failing a test proposes a retest date 7 days out; passing sends the review request and next-course offer.
- A scooter insurance expiring in 7 days shows in the due list and sends an alert.

**Cut line:** if behind at H15, skip the question-bank admin, sparklines and service-by-odometer; keep notes, skill view, practice tests, readiness, the licence board with alerts, test booking and papers expiry.

---

### 7.4 Dev 4: Billing, Payroll, Dashboard (+ frontend shell)

**Branch:** `dev4/billing-dashboard`
**Owns:** `billing`, `dashboard`, `seed_40_billing.py`, frontend `src/app`, `src/shared`, `features/billing`, `features/dashboard`.
**Depends on:** events from Dev 1, 2 and 3; read-only SQL on everyone's tables.

**Publishes:** `invoice.issued`, `payment.received`, `payment.due_soon`. **Subscribes:** `enrollment.created`, `lesson.completed`, `lesson.cancelled`, `licence.test_result`, `licence.fee_recorded`.

**API:**

| Module | Endpoint | Purpose |
|---|---|---|
| billing | `GET /invoices?learner_id=&status=`, `GET /invoices/{id}` | Bills with GST breakdown |
| billing | `POST /invoices/manual` {learner_id, lines[]} | One-off lines (licence service, retest) |
| billing | `POST /payments` {invoice_id, amount, mode, reference} | Cash, card, UPI; partial allowed |
| billing | `GET /plans/{enrollment_id}` | Instalments (joining, before test) |
| billing | `GET /dues` | Outstanding by learner, flag "due before test" |
| billing | `GET /statement/{learner_id}` | All bills and payments |
| billing | `GET /payroll?from=&to=`, `POST /payroll/{id}/pay` | Instructor pay by hours taught |
| billing | `GET /config` | GST rate and fees (for the UI) |
| dashboard | `GET /summary?range=today\|week\|month` | Headline numbers |
| dashboard | `GET /income-by-course`, `GET /income-by-source`, `GET /income-by-mode` | Income splits |
| dashboard | `GET /vehicle-costs?range=` | Cost per car |
| dashboard | `GET /pass-rate?range=`, `GET /funnel?range=` | First-try pass rate, enquiry conversion |
| dashboard | `GET /dues`, `POST /share`, `GET /public/{token}`, `GET /export.csv` | Dues, share, export |

**Billing logic (pure, in `billing/pricing.py`):**
```python
from decimal import Decimal, ROUND_HALF_UP
GST = Decimal("0.18")
def q(x): return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def split_inclusive(price):                       # price already includes GST
    price = Decimal(price)
    taxable = q(price / (1 + GST))
    gst = q(price - taxable)
    cgst = q(gst / 2)
    return dict(taxable=taxable, cgst=cgst, sgst=gst - cgst, total=price)

def instalments(total, plan):                     # "full" or "half_half"
    if plan == "full":
        return [("joining", total)]
    first = q(Decimal(total) / 2)
    return [("joining", first), ("before_test", Decimal(total) - first)]

def hours_taught(lessons):                        # completed + no_show are paid; late cancellations are not
    return sum(l.duration_min for l in lessons if l.status in ("completed", "no_show")) / 60
```
Government fees (LL, test) are **never** taxed: they appear as `govt_fee` lines and are listed in their own section of the bill, below the taxable school fees.

**Steps:**

1. **H0 to H1.5: Frontend shell (on the `scaffold` branch).** `npm create vite`, install every frontend dependency (3.1), Tailwind, `src/shared/api.js`, auth context (`useAuth`), `ui/` primitives (Button, Card, Table, Modal, Badge, Field, Spinner), **`SignaturePad`** (canvas with pointer events, `toBlob()` to PNG) and **`FileCapture`** (`<input type="file" accept="image/*" capture>` with preview) because Dev 1 needs them by H6, `src/app/registry.js`, `App.jsx` with sidebar (staff, owner) and bottom tabs (learner, parent, instructor), role guard, `AlertsBell`, `vite.config.js` proxying `/api` and `/uploads` to `localhost:8000`, and a placeholder `features/_example/routes.jsx` plus a short README on adding a page. **Merge M0.**
2. **H1.5 to H3:** write `pricing.py` (above) with tests: ₹7,500 gives taxable ₹6,355.93 and GST ₹1,144.07; ₹450 gives ₹381.36 and ₹68.64; ₹700 gives ₹593.22 and ₹106.78; CGST plus SGST always equals GST. Tests for `instalments` and `hours_taught`.
3. **H3 to H8: Billing backend.** Models. `enrollment.created` handler: read the course price (or `per_lesson`), `split_inclusive`, create an invoice with a `course_fee` line (for Car + Licence add a `licence_service` line only if priced separately; assume it is included), create `payment_plans` rows (`full` or `half_half`), publish `invoice.issued`. Invoice numbers `FG-2026-0001`. `lesson.completed` handler: if `is_extra`, add an `extra_lesson` invoice at `enrollments.extra_lesson_price` (₹450); if the course is per-lesson, add a `refresher` invoice at the course price. `lesson.cancelled` handler: same charges when `late=True`. `licence.fee_recorded` handler: add a `govt_fee` line to the learner's open invoice (or create one). `licence.test_result` fail: add a retest line. Payments: update `paid_amount`, mark plan rows paid in order, set invoice `partial` or `paid`, publish `payme