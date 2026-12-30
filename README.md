# Campus Event & Registration Portal

A Django app where students find and register for college events and organizers manage them.

## Setup (Windows PowerShell)

Needs Python 3.12 or newer.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py createsuperuser
.venv\Scripts\python.exe manage.py runserver
```

Open http://localhost:8000 (admin at http://localhost:8000/admin/).

On macOS or Linux use `.venv/bin/python` instead of `.venv\Scripts\python.exe`.

## Roles

- **Student:** everyone who signs up.
- **Organizer:** an admin opens the user under Users in Django Admin and sets Role in the Profile section.
- **Administrator:** a superuser, managing everything in Django Admin.

## Demo data

```powershell
.venv\Scripts\python.exe manage.py seed_demo
```

| Username | Role |
|---|---|
| `demo_organizer` | Organizer |
| `demo_asha`, `demo_ravi`, `demo_meera` | Students |

Password for all of them: `demo-campus-2026`. The command only runs with `DEBUG` on.
Run it again before a presentation to refresh the dates. **That deletes everything created under the `demo_` accounts**, including other people's registrations for their events.

## Tests

```powershell
.venv\Scripts\python.exe manage.py test --noinput
```

## Rules

- Students see published events only. Events leave the list the day after they happen.
- One registration per student and event, never more than the capacity, none after the deadline.
- Students can cancel until the event starts.
- An event with registrations cannot go back to draft (cancel it), or drop its capacity below the number registered. Admins may register someone after the deadline, not beyond capacity.
- Organizers manage only their own events. They cancel events; only admins delete them.

## Layout

| Path | Contents |
|---|---|
| `config/` | Settings and root URLs |
| `accounts/` | Profile model, signup, login, role checks |
| `events/` | Event and Registration models, pages, registration rules (`services.py`), demo data |
| `templates/` | HTML |

## Known limits

- No password reset page (an admin resets passwords), no login rate limit, no email notifications.
- Bootstrap loads from a CDN, so pages are unstyled without internet.
- SQLite, for a small college community.
- **Not ready to put online:** first change `SECRET_KEY`, set `DEBUG = False` and `ALLOWED_HOSTS`, and serve static and uploaded files from a web server. The custom 404 and 500 pages appear only with `DEBUG` off.
