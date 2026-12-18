# BYOND Workout Library Backend

Django REST API for one shared workout library. Signed-in users can browse; active superusers can create, edit and delete. Four domain models: User, Workout, Category and Movement.

## Classification

One visible **Workout Type**: Workout, Skill, Strength, Conditioning, Endurance, Muscle Endurance. The existing API key `category` and Category model store this value. The former independent entry type is removed; `entryType` remains an API compatibility value for older clients only.

Collections: Workouts, Daily Metcon, Gymnastics, Barbell. Gymnastics and Barbell keep independent Training Types and Movement assignments. A movement focus requires a training type. Deadlift is a Barbell Movement.

Formats: Sets and Reps, For Time, Rounds For Time, Chipper, EMOM, Ladder, AMRAP, Tabata. Rounds For Time requires an integer round count. Historical formats remain readable and editable. Equipment is normalized to English; Focus has presets and custom terms, with DB merged into Dumbbell. Weight is the prescribed load. Score is a preset scoring rule or custom text, not an athlete result.

## Local setup

Keep these projects side by side:

```text
byond_wod_library/
  wod_app_backend/
  wod_app_frontend/
```

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

For a new installation copy `env.example` to `.env`, set a unique SECRET_KEY and use DEBUG=true locally. Keep any existing `.env`.

```sh
python manage.py migrate
python manage.py seed_workouts
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/. The DEBUG-only frontend route serves public assets from the neighboring frontend folder; override FRONTEND_DIR for another location. Create reader accounts at `/admin/`, without staff or superuser flags. No public registration is exposed. `seed_workouts` adds the original five workouts only when their IDs are absent.

## API

Paths have no trailing slash. Authentication uses Django session cookies. GET `/api/session` provides the CSRF token for header `X-CSRF-Token`; login rotates it. All write operations, including anonymous login, require CSRF.

| Method | Path | Access |
| --- | --- | --- |
| GET | `/api/session` | Public |
| POST | `/api/login` | Public, CSRF |
| POST | `/api/logout` | Signed in, CSRF |
| GET | `/api/workouts` | Signed in, full library |
| POST | `/api/workouts` | Superuser |
| GET | `/api/workouts/{id}` | Signed in |
| PATCH / DELETE | `/api/workouts/{id}` | Superuser |
| GET | `/api/categories` | Signed in, six Workout Types |
| GET | `/api/movements` | Signed in |
| GET | `/api/options` | Signed in |

Responses and errors are JSON with no-store caching. The local `.BACKEND-API.md` contains the complete contract and is excluded from Git. Status values remain Entwurf/Bereit internally and display as Draft/Ready. Both are visible to signed-in readers.

## Tests

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Tests use an isolated database and cover roles, CSRF, CRUD, classification, rounds, equipment, Focus, custom scoring, historical data migration, backup-before-migration and release locking.

## Netcup and GitHub Actions

Live app: https://byond-workout.franziska-kalloch.de/

A push to `main` triggers `.github/workflows/deploy.yml`: tests → Linux/Python 3.13 vendor build → private backend upload → admin static assets → Passenger restart → live revision check. Pull requests run validation only. A workflow can also be started manually. GitHub Actions does not commit or push local edits for you.

Required repository secrets: HOST, USERNAME, PASSWORD (Netcup SSH/SFTP details). Do not use your Django login password here. Runtime credentials stay in `.env.netcup` on the server. Passenger App Root is `/wod_app_backend`, startup `passenger_wsgi.py`, Python 3.13, production mode. The server-specific settings module is `core.netcup_settings`.

The release package uses a source allowlist and never includes `.env`, `.env.netcup`, db.sqlite3, private specifications, local virtual environments or Git files. The existing SQLite database stays on Netcup. Once a complete release is uploaded, Passenger applies required migrations once under a file lock. Before migrations it creates a private SQLite snapshot in `backups/before-<revision>.sqlite3`. Keep those backups outside the public directory and manage their retention as needed. Failed migrations do not mark a release complete. Startup failures are written to private `startup-error.log`.

The session endpoint's X-BYOND-Revision header identifies the running release. Check the Actions result after a push. Code reaching GitHub is not proof of a successful deployment.


### Athlete tools

Duration From–To describes expected finish time; Time Cap remains a hard stop. Favorites (including Daily Metcon) and results belong to the signed-in account. My Workout Log supports training date, result, Rx/Scaled, personal notes and editing/deleting results. Workout snapshots preserve the original prescription. Athletes can self-register using Create Account with email, password and password confirmation. Successful registration signs in a normal athlete immediately. Only existing admins may write to the shared library.

Workout Timer provides Stopwatch, Countdown, EMOM and Tabata/custom intervals with pause/resume/reset and optional sound. Keep the app visible and phone unlocked while training. Timers do not persist across a page reload. Library export includes workout prescriptions, not personal account history.


### Self-registration

`POST /api/register` creates an active athlete account, hashes the password and returns the signed-in session plus a rotated CSRF token (201). Use `GET /api/session` first and submit `X-CSRF-Token`. Django's password validators apply. Duplicate email checks are case-insensitive; role fields are rejected. Registration is limited to 10 attempts per minute per IP by the current Django cache (process-local by default). No email confirmation step is enabled. Existing account login and admin access are unchanged.
