# Progress

## In Progress / Uncommitted
### 2026-12-30
- Phase 1 done: Django 6.1.4 + Pillow 13 in `.venv`, Bootstrap 5.3.9 (CDN), TIME_ZONE Asia/Kolkata, home page, 1 test passing.
- Run: `.venv\Scripts\python.exe manage.py runserver`; test: `... manage.py test`
- Phase 2 done: `accounts.Profile`, `events.Event`, `events.Registration`, migrations, admin (profile inline on User), media serving in DEBUG; 4 tests passing.
- Phase 3 done: signup (always student), login, POST logout, `/dashboard/` routes by role to stub dashboards, custom 403; gates in `accounts/permissions.py`; 9 tests passing.
- Phase 4 done: organizer create/edit (status covers publish and cancel), close registration, dashboard with counts, participant list, all in `events`; 14 tests passing.
- Phase 5 done: home (next 6), `/events/` with search and category filter, detail with seats left; shared `EventQuerySet` (`with_seats`, `upcoming`); 17 tests passing.
- Phase 6 done: register/cancel (`events/services.py`), locked last-seat check with threaded test, dashboard upcoming list, `/my-events/` history; 23 tests passing (`manage.py test --noinput`).
- Phase 7 done: custom 404/500, collapsing navbar, list layouts for phones, `seed_demo` (loaded into the local db), README; fixed: promoted students can cancel. 27 tests passing.
