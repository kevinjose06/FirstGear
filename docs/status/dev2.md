# Dev 2 Status — Fleet & Scheduling (`dev2/scheduling-fleet`)

## Scope
Owns:
- `backend/app/modules/fleet/**`
- `backend/app/modules/scheduling/**`
- `backend/seed/seed_20_fleet.py`
- `frontend/src/features/fleet/**`
- `frontend/src/features/scheduling/**`
- `backend/tests/test_fleet.py`, `backend/tests/test_scheduling.py`
- `scripts/smoke_fleet.py`, `scripts/smoke_scheduling.py`

## Progress
- [x] Step 1 (H0–H1.5): `fleet/models.py`, `scheduling/models.py`, `scheduling/config.py`, `scheduling/logic.py`, unit tests in `backend/tests/test_scheduling.py`
- [x] Step 2 (H1.5–H4): Fleet `config.py`, `logic.py`, `schemas.py`, `service.py`, `handlers.py`, `router.py`, `__init__.py`, `seed_20_fleet.py`, unit tests in `backend/tests/test_fleet.py`
- [x] Step 3 (H4–H8): Scheduling core (`schemas.py`, `service.py`, `router.py`, `__init__.py`) with `BOOKING_LOCK`, `build_busy`, `find_free_slots`, `reserve_slot`, 3-hour cancellation rule, move/complete/no-show, balance, board, reminders
- [x] Step 4 (H8–H12): 7 AM rush replanning handlers (`vehicle.breakdown`, `vehicle.downtime`, `instructor.unavailable`) + fine tracing (`POST /fleet/fines/{id}/trace`)
- [x] Step 5 (H8–H14): Frontend (`BookLesson.jsx`, `MyLessons.jsx` with Move + Cancel, `InstructorToday.jsx`, `TimetableBoard.jsx` with Click-to-move, `FleetPage.jsx` with Add Instructor/Vehicle/Fine + Breakdown/Trace, `routes.jsx`)
- [x] Step 6: SHOULD items (APScheduler 15-min reminder job, Haversine distance-based pick-up buffer, max 1 lesson/day limit), smoke scripts (`scripts/smoke_fleet.py`, `scripts/smoke_scheduling.py`), verification, and status documentation

## Notes for Integration (after M0 scaffold merges)
- **Zero shared files touched:** only Dev 2's owned folders were created.
- **Dependencies needed when M0 merges:** `fastapi`, `sqlalchemy`, `pydantic`, `pytest` (installed by Dev 1's `backend/requirements.txt`); React + Tailwind + `lucide-react` + `react-router-dom` + `axios` + `src/shared/api.js` (provided by Dev 4's frontend shell).
- **DB-backed concurrency test:** once `sqlalchemy` and Dev 1's `core/db.py` are merged, run a 30-thread test against `scheduling.service.book_lesson` to verify exactly 1 succeeds and 29 raise `SlotConflict`.
