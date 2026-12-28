# BYOND Workout Library Backend

Django REST API for one shared workout library. Signed-in users can browse; active superusers can create, edit and delete. Six domain models: User, Workout, Category, Movement, Favorite and WorkoutLog. The app is a workout library; the separate BYOND Training project covers training design.

## Classification

One visible **Workout Type**: Skill, Strength, Power, Power Endurance, Muscular Endurance, Metabolic Conditioning, Endurance, Functional Bodybuilding. The existing API key `category` and Category model store this value. The former independent entry type is removed; `entryType` remains an API compatibility value for older clients only.

Collections: Workouts, Metcon of the Week, Gymnastic, Barbell, Erg Only, Bodyweight. Gymnastics and Barbell keep independent Training Types and Movement assignments. Movement focus and Workout Type are independent. Gymnastics Training Type is optional in every collection, including existing Gymnastic entries. Clearing it removes the entry from the Gymnastics view without changing workout content or movement focus. The explicit Barbell collection still requires a Barbell training type. Deadlift is a Barbell Movement.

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

Open http://127.0.0.1:8000/. The DEBUG-only frontend route serves public assets from the neighboring frontend folder; override FRONTEND_DIR for another location. Athletes register themselves using Create Account. Django admin can also create normal accounts without staff or superuser flags. `seed_workouts` adds the original five workouts only when their IDs are absent.

## API

Paths have no trailing slash. Authentication uses Django session cookies. GET `/api/session` provides the CSRF token for header `X-CSRF-Token`; login rotates it. All write operations, including anonymous login, require CSRF.

| Method | Path | Access |
| --- | --- | --- |
| GET | `/api/session` | Public |
| POST | `/api/register` | Public self-registration, CSRF |
| POST | `/api/login` | Public, CSRF |
| POST | `/api/logout` | Signed in, CSRF |
| GET | `/api/workouts` | Signed in, full library |
| POST | `/api/workouts` | Superuser |
| GET | `/api/workouts/{id}` | Signed in |
| PATCH / DELETE | `/api/workouts/{id}` | Superuser |
| GET | `/api/dashboard` | Own summary and recent logs |
| GET | `/api/favorites` | Own favorite IDs |
| PUT | `/api/favorites/{workoutId}` | Own bookmark, CSRF |
| GET / POST | `/api/logs` | Own results, CSRF for writes |
| GET / PATCH / DELETE | `/api/logs/{id}` | Own result, CSRF for writes |
| POST | `/api/password-reset` | Email recovery, currently deferred; CSRF |
| POST | `/api/password-reset/validate` | Validate reset link, CSRF |
| POST | `/api/password-reset/confirm` | Reset password, CSRF |
| GET | `/api/categories` | Signed in, eight Workout Types |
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

Duration From–To describes expected finish time; Time Cap remains a hard stop. Favorites (including Metcon of the Week) and results belong to the signed-in account. My Workout Log supports training date, result, Rx/Scaled, personal notes and editing/deleting results. Workout snapshots preserve the original prescription. Athletes can self-register using Create Account with email, password and password confirmation. Successful registration signs in a normal athlete immediately. Only existing admins may write to the shared library.

Workout Timer provides For Time (counting up, with an optional time cap), Countdown, EMOM, AMRAP with a round counter and optional sets/rest, and Tabata/custom intervals. Time inputs use minutes or min:sec, including 1:15. Pause/resume/reset and optional sound are available. Finish Workout saves the result to the personal log and shows an animated completion screen after a successful save. Standalone timer sessions use a validated timerMode instead of workoutId; the backend assigns their log names. Library workouts keep their existing snapshots. Keep the app visible and phone unlocked while training. Timers do not persist across a page reload. Library export includes workout prescriptions, not personal account history.


### Self-registration

`POST /api/register` creates an active athlete account, hashes the password and returns the signed-in session plus a rotated CSRF token (201). Use `GET /api/session` first and submit `X-CSRF-Token`. Django's password validators apply. Duplicate email checks are case-insensitive; role fields are rejected. Registration is limited to 10 attempts per minute per IP by the current Django cache (process-local by default). No email confirmation step is enabled. Existing account login and admin access are unchanged.


### Password recovery

The sign-in dialog offers Forgot Password. Three CSRF-protected POST endpoints request an email (`/api/password-reset`), validate a link (`/api/password-reset/validate`) and set a new password (`/api/password-reset/confirm`). Django reset tokens expire after one hour and become invalid after a successful reset or login. Password changes invalidate existing sessions. Recovery does not sign in automatically.

Reset links use the fixed production origin and put uid/token in a URL fragment; the frontend removes the fragment immediately and keeps credentials only in memory. Do not copy real reset links into logs or issue reports. All active/unknown/inactive account requests receive the same accepted message. A basic per-IP throttle uses the configured Django cache (process-local by default). SMTP delivery failures are logged without addresses, links, passwords or SMTP details.

Mail delivery must be configured privately on the server before this feature can send messages. Without complete SMTP settings, requests return an explicit 503 rather than claiming delivery. Use the existing Netcup mailbox's outgoing server and credentials in `/wod_app_backend/.env.netcup`:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=your-mailbox-outgoing-server
EMAIL_PORT=465
EMAIL_USE_SSL=true
EMAIL_USE_TLS=false
EMAIL_HOST_USER=your-sender-address
EMAIL_HOST_PASSWORD=your-mailbox-password
DEFAULT_FROM_EMAIL=BYOND <your-sender-address>
```

Restart Passenger after saving the private configuration. For STARTTLS on port 587 use `EMAIL_USE_SSL=false` and `EMAIL_USE_TLS=true`; never enable both. The fixed production reset URL is `https://byond-workout.franziska-kalloch.de`. The SMTP timeout is 15 seconds. Do not commit credentials or add them to frontend configuration. The mailbox password is distinct from the Django SECRET_KEY and the SSH deployment password.


### Athlete dashboard

Signed-in users start on Dashboard: a welcome message, their account email, Completed Workouts (distinct linked library workouts), Total Sessions (all logs, including standalone timers and snapshots of deleted workouts), Favorites and Recently Completed (latest result per workout, up to five). Actions open the workout, edit its result or navigate to favorites, the library, the full log and timer. New accounts get an empty-state invitation to log their first session. Dashboard refreshes with the connected library every 15 seconds and after personal result/bookmark changes. Logging out or changing accounts clears previous dashboard data; stale responses from another account are ignored.

GET `/api/dashboard` requires authentication and returns `summary` (`totalLogs`, `completedWorkouts`, `favorites`, `availableWorkouts`), compatibility `recentLogs` and `recentCompleted` (one latest log per linked workout, with `completionCount`). Only the current user's logs and favorite count are queried. Workout totals reflect the shared library. Deleting a workout preserves its historical log snapshot.


### Project reference

Start new chats from the parent `byond_wod_library` folder and read `../PROJECT_REFERENCE.md`. This is a workout library. BYOND Training is a separate project. Email delivery for password recovery is intentionally deferred until later; no BYOND sender mailbox is configured yet.

## Workout descriptions and draft visibility

Migration `0006_workout_workout_description` adds an optional `workout_description` text field with an empty default. The API exposes it as `workoutDescription` (up to 5,000 characters); `description` remains the required workout prescription. Older clients may omit the new field without clearing it on PATCH. Existing workouts keep their content.

Only active superusers can read Draft workouts. Other members receive Ready workouts only; direct Draft requests return 404, favorites and dashboard counts use the same visibility rule, and logging a Draft is rejected. Existing private log snapshots remain readable by their owner. Deploy this backend before the corresponding frontend.

## Catalog expansion and scheduled weekly release

Migration 0007 adds four Workout Types (Functional Bodybuilding, Mixed Modal, Strength under Fatigue, Strength Endurance), eight Barbell movements, Erg Only/Bodyweight collection choices, Max Unbroken Reps and a unique nullable weekly number. The new Focus presets are Power, MetCon, Conditioning, Endurance and High Rep Workout. Current canonical categories take precedence over their legacy aliases.

`daily` is retained as the API value for Metcon of the Week. Existing records keep their content and timestamps; migration assigns Weekly 1+ numbers in creation order and fills missing release dates from their original creation date. Existing dates are retained. The API assigns `weeklyNumber` automatically (read-only), preserving it during edits; 0 belongs to the static introduction. Ready weekly workouts require `publishedOn`. Normal members see them only on/after their date in Europe/Berlin. `workout_app.visibility.visible_workouts` enforces this for lists, direct reads, favorites, new logs and dashboard counts. Admins can preview planned entries. This requires no scheduler or email service. The old 10–20-minute/equipment limitation is removed for the new weekly format.

Erg Only rejects non-cardio/support equipment and Gymnastics/Barbell assignments. Bodyweight rejects external loads, cardio machines and Barbell assignments. The admin still curates the meaning of free-text movement descriptions. Deploy and verify this backend before the corresponding frontend.

## Air Bike terminology

Migration 0008 groups structured Fan Bike, Echo Bike and Assault Bike labels as **Air Bike (Echo / Assault Bike)** and updates Fan Bike wording in public workout fields without changing edit timestamps. Private workout-log snapshots remain historical. Legacy equipment/movement names are normalized and deduplicated on API writes. Deploy migration 0008 before the corresponding frontend release.

Migration 0009 adds optional `format_config` / API `formatConfig`. AMRAP uses `{workSeconds, sets, restSeconds}`; EMOM uses `{intervalSeconds, totalSeconds}`. Values are strict whole numbers; time ranges and complete EMOM intervals are validated. Empty objects preserve legacy workouts; changing format without supplying configuration clears obsolete timing. New workout-log snapshots include configured timing.


## Personal completion and workout history

Library cards show Completed · N×, the last result with Rx/Scaled and the best parseable Rx result for the latest comparable logged version. Details list all personal sessions newest first, including notes, the saved prescription and Edit Result. Log Workout Again creates an additional session; edits and deletions refresh cards, details and dashboard. Personal data stays in account-scoped memory and is cleared on sign-out/account changes; late fetches cannot overwrite newer refreshes.

PRs and deltas compare only recognizable Rx results with identical saved prescription, score rule and unit. Time ranks lower; reps, weight, distance and rounds/reps rank higher. Rounds/reps compare as a pair; no reps-to-rounds conversion is inferred. Scaled, custom, time-cap and ambiguous free text remain visible without ranking. Different units are not implicitly converted. Personal Best refers to the latest comparable Rx version.

Migration 0010 adds Metabolic Conditioning without reclassifying existing workouts or changing logs. Gymnastics/Barbell movement focus no longer forces a discipline training type on general workouts. Explicit discipline collections and Erg Only/Bodyweight boundaries retain their validation.


## Eight workout categories (migration 0011)

The only current primary categories are Skill, Strength, Power, Power Endurance, Muscular Endurance, Metabolic Conditioning, Endurance and Functional Bodybuilding. Classification follows the intended primary goal; movement choices, format and equipment do not force a category. Existing Gymnastics/Barbell discipline Training Types (Skill/Strength/Conditioning/Mixed) remain independent.

| Former category | Current category | Preserved Focus |
| --- | --- | --- |
| Workout | Metabolic Conditioning | Existing Focus retained |
| Conditioning | Metabolic Conditioning | Existing Focus retained |
| Muscle Endurance | Muscular Endurance | Existing Focus retained |
| Strength Endurance | Muscular Endurance | Existing Focus retained |
| Mixed Modal | Metabolic Conditioning | Mixed Modal |
| Strength under Fatigue | Strength | Strength under Fatigue |

Workout was a general label with no specific goal; Metabolic Conditioning is the explicit migration default. Coaches can choose a more appropriate primary goal afterwards. Migration 0011 retains workout IDs, every non-category/non-Focus field, timestamps, movement relations, favorites and all private logs/snapshots. Focus aliases merge into the current names without dropping custom Focus. Only the six retired category records are removed after their workouts have been reassigned. The merge does not reconstruct former category choices when migrating backwards; keep the private pre-migration SQLite snapshot.

Old category names remain accepted on API writes and version 1–4 JSON imports, mapped to the same current categories and preserved Focus. PATCH with an old category and omitted tags retains existing Focus. Canonical category choices take precedence over legacy entryType. Up to 101 Focus labels allow preserving one former category Focus on an existing 100-label record. Export/import round trips do not duplicate derived Focus.

Power Endurance is maintaining or repeating high power output as fatigue builds; it is also available as a secondary Focus. Training Guide and Training Knowledge use the agreed eight-category terminology. Asset version eight-categories-1, service-worker cache workoutbibliothek-v32. Deploy backend migration 0011 before the matching frontend.


## Fixed Focus, Gymnastics variants and time ranges (migration 0012)

Focus now uses fourteen fixed labels: Grip Bias, Bodyweight, Gymnastics, Weightlifting, Barbell Cycling, For Max Load, Strength, Skill, Carries, Midline, Engine, Accessory, Endurance, Functional Bodybuilding. The editor shows checkboxes and no free-text entry. The filter always exposes the complete list. New API writes reject unknown Focus; recognized historical labels normalize to current choices or retire. Version 1–4 imports keep workout records while cleaning unsupported tags. Old Handstand Focus becomes Gymnastics, with specific variants selected through Gymnastics Movements. Shoulder Bias, Jump Rope(s) and Mixed Modal Muscle/Muscular Endurance are removed from Focus; equipment, movement prescriptions and all historical logs remain unchanged.

Gymnastics Movements add Strict Handstand Push-ups and Handstand Hold. Ring Muscle-up and Handstand Walk already existed and remain. Singular/common spelling variants normalize to canonical movement names. Skill, Strength, Conditioning and Mixed training types remain independent. Neither a generic Focus label nor overhead work infers a specific movement or assigns a discipline training type.

`formatFeatures` is an optional list with Intervals; duplicates normalize away and unknown values are rejected. The editor places these beside the primary format; cards, detail headings, search, JSON import/export and new log snapshots preserve them. The Format filter matches primary formats and features. Existing Intervals Focus labels move into formatFeatures without overwriting the primary format. Interruptions is retired; old imports/API payloads discard that feature. Migration 0014 removes it from existing feature lists without changing workout text, timestamps, relations or historical logs. Accessory is also available as a primary format. Intervals also becomes a current primary format; existing timer presets still depend on the primary format and explicit formatConfig, not on features.

The Time Range selector replaces manual Max. Time entry with Under 5 min, 5–10 min, 10–20 min and Over 20 min. Boundaries: <5; 5≤t<10; 10≤t≤20; >20. It uses configured total duration including set rests, then upper/fixed Duration, then Time Cap. Unknown durations are excluded only with an active time filter. Personal scores do not affect the selection, and duration does not automatically assign Endurance.

Migration 0012 adds format_features, ensures the Gymnastics catalogue entries and normalizes Focus. Workout IDs, category, primary format, content, timestamps, M2M relations, favorites and logs remain untouched. Unrecognized or retired old free-text tags are intentionally removed from Focus; the private pre-migration SQLite snapshot retains the original state. Reverse data migration does not reconstruct the old tags. Apply the backend migration before the matching frontend. Asset version focus-gymnastics-1, service-worker cache workoutbibliothek-v33; no new public files.


### Selection order and equipment normalization

Public Format and Focus catalogues and Equipment groups are alphabetical. Migration 0013 records the reordered Format choices without rewriting workout metadata or historical logs. Equipment writes split comma-separated values, normalize legacy spellings and deduplicate them; the existing individual equipment options remain available. Catalogue reviews of actual workouts are private admin data edits and are not embedded into public migrations or source files.

Gymnastics Training Type is optional in the editor, API and JSON import, including entries whose stored collection is `gymnastics`. An empty Gymnastics type list excludes the entry from the Gymnastics view while keeping it in Workouts. No automatic type is assigned from movements or equipment.
