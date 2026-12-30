# Decisions

## 2026-12-30 — Organizer role is granted by admin
**Chose:** Everyone signs up as a student; admin promotes organizers.
**Because:** Self-selected roles would let any student publish events.

## 2026-12-30 — Re-registration reuses the cancelled row
**Because:** The unique student+event constraint forbids a second row.

## 2026-12-30 — Lock the last seat (phase 6)
**Chose:** SQLite immediate transactions (`transaction_mode`) around capacity check + save.
**Because:** Two simultaneous registrations must not both get the last seat.

## 2026-12-30 — Built-in User + Profile
**Because:** The spec asks for it; no custom user model.

## 2026-12-30 — No automatic Profile creation
**Chose:** Profile is an inline on the admin User page, no signal.
**Because:** A signal collides with the inline on add. So a user may have no Profile: treat as non-organizer (phase 3 signup creates one).

## 2026-12-30 — Deadline is a datetime; organizer delete is protected
**Because:** "Close registrations" can set the deadline to now; deleting a user must not wipe events. Admin capacity is enforced by `Registration.clean()`.

## 2026-12-30 — Role gates use UserPassesTestMixin
**Chose:** `OrganizerRequiredMixin` / `StudentRequiredMixin` in `accounts/permissions.py`; organizers cannot open student pages.
**Because:** Anonymous goes to login, wrong role gets 403. `user_passes_test` would redirect-loop. No password reset or login rate limit yet.

## 2026-12-30 — Organizers cancel, never delete
**Chose:** Status field covers publish/cancel; "close registration" sets the deadline to now (reopen by editing it).
**Because:** Deleting would cascade to registrations; spec gives delete to admins. `OwnEventsMixin` 404s other organizers' events.

## 2026-12-30 — Public visibility
**Chose:** Lists show published events from today on; detail also serves past published ones; draft/cancelled 404. No pagination yet.
**Because:** Registration history (phase 6) needs to link to past events.

## 2026-12-30 — Cancel allowed until the event starts
**Chose:** Not tied to the deadline. Admin may register past the deadline, never past capacity.
**Because:** "Close registration" moves the deadline and would trap students. SQLite `transaction_mode=IMMEDIATE` is what makes the capacity check safe.

## 2026-12-30 — Demo data command is DEBUG-only
**Chose:** `seed_demo` with a public password in README; rerun resets only `demo_` accounts' data.
**Because:** Dates must be refreshable before a presentation without touching real records.
