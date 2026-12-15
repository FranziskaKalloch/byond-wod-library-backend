# BYOND Workout Library Backend

Django und Django REST Framework für die gemeinsame BYOND Workout Bibliothek. Angemeldete Nutzer lesen und filtern; nur aktive Superuser dürfen Workouts erstellen, bearbeiten und löschen. Kein Docker, kein Supabase, kein Redis erforderlich.

## Lokal starten

Die beiden Projekte liegen nebeneinander:

```text
byond_wod_library/
  wod_app_backend/
  wod_app_frontend/
```

Im Backend-Ordner:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Die bestehende `.env` bitte behalten. Nur bei einer neuen Installation aus der Vorlage kopieren. `SECRET_KEY` durch einen langen zufälligen Wert ersetzen; beispielsweise mit `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`. Für den lokalen Betrieb `DEBUG=true` verwenden.

```sh
python manage.py migrate
python manage.py seed_workouts
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

`createsuperuser` fragt E-Mail und Passwort interaktiv ab. Es gibt keine mitgelieferten Zugangsdaten. Öffne anschließend http://127.0.0.1:8000/ und melde dich mit diesem Konto an. Im DEBUG-Modus liefert Django die freigegebenen öffentlichen Dateien des benachbarten Frontends aus. Alternativ dort „Workoutbibliothek starten.command“ öffnen. Andere Speicherorte lassen sich mit `FRONTEND_DIR` konfigurieren.

Verwaltung: http://127.0.0.1:8000/admin/. Dort kannst du normale Benutzer mit E-Mail und Passwort anlegen; für reine Leser weder Mitarbeiter- noch Superuser-Rechte vergeben. Leser benötigen keine zusätzlichen Django-Berechtigungen.

Die Migrationen legen zwölf Kategorien und zwanzig Bewegungsfokusse an. `seed_workouts` übernimmt die fünf ursprünglichen Workouts und überspringt vorhandene IDs, damit Änderungen erhalten bleiben. Die vorhandenen Browserdaten werden nicht automatisch auf den Server hochgeladen. Sicherungen können angemeldete Admins im Frontend importieren.

## API

Pfade ohne abschließenden Slash. Der ausführliche Vertrag liegt lokal in `.BACKEND-API.md`; diese Datei und `.env` sind gitignoriert.

| Methode | Pfad | Zugriff |
| --- | --- | --- |
| GET | `/api/session` | öffentlich |
| POST | `/api/login` | öffentlich, CSRF erforderlich |
| POST | `/api/logout` | angemeldet, CSRF erforderlich |
| GET | `/api/workouts` | angemeldet, vollständige Library |
| POST | `/api/workouts` | Superuser |
| GET | `/api/workouts/{id}` | angemeldet |
| PATCH / DELETE | `/api/workouts/{id}` | Superuser |
| GET | `/api/categories` | angemeldet |
| GET | `/api/movements` | angemeldet |
| GET | `/api/options` | angemeldet |

Die API verwendet Session-Cookies und den Header `X-CSRF-Token`. `GET /api/session` liefert einen Token; nach Login den neuen Token aus der Antwort verwenden. POST, PATCH und DELETE benötigen ihn. Fehler sind JSON, Antworten werden nicht gecacht. Keine Registrierung und keine Offline-Schreibwarteschlange. Geräte laden alle 15 Sekunden und bei Rückkehr zur App den aktuellen Bestand. Während einer Bearbeitung pausiert der Abruf. Favoriten bleiben lokal pro Browser.

Vier fachliche Models: `User`, `Workout`, `Category`, `Movement`. Fokusbeziehungen verwaltet Django als normale Many-to-many-Tabellen. Es gibt keine zusätzlichen Sync-, Änderungs- oder Klassifikationsmodels. Die Workout-Liste enthält für alle angemeldeten Nutzer denselben Bestand einschließlich des Status „Entwurf“; dieser Status ist keine Sichtbarkeitsfreigabe.

## Prüfen

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Die Tests nutzen eine getrennte Testdatenbank. Sie prüfen Rollen, CSRF, Sessions, CRUD, Feldregeln, Daily-Grenzen, Disziplinzuordnungen, Kataloge und wiederholbaren Import.

## Hosting und Daten

Das Backend ist lokal eingerichtet; es wurde noch nicht bei Netcup bereitgestellt. Vor der Bereitstellung müssen Python-/WSGI-Unterstützung und die verfügbare Python-Version im konkreten Webhosting-Tarif geprüft werden. `passenger_wsgi.py` ist der WSGI-Einstieg für eine passende Passenger-Umgebung, aber keine abgeschlossene Serverkonfiguration.

Für Produktion: eigene Domain in `ALLOWED_HOSTS`, `DEBUG=false`, HTTPS und die tatsächliche HTTPS-Origin in `CSRF_TRUSTED_ORIGINS`. Frontend und API unter derselben Origin ausliefern; die hier eingerichteten Django-Routen verwenden `/api/` an der Domainwurzel. Ein Deployment unter einem Unterpfad benötigt passende Server-/Prefix-Konfiguration. Der Webserver liefert nur Frontend-Dateien und die mit `python manage.py collectstatic` erzeugten Admin-Assets aus, niemals den Backend-Ordner oder die Datenbank.

Bei `DEBUG=false` sind HTTPS-Weiterleitung und sichere Cookies aktiv. TLS-/Proxy-Einstellungen müssen zur Hosting-Konfiguration passen. Kein pauschales Vertrauen in Forwarded-Header. Der vorgeschaltete Webserver muss Login-Anfragen begrenzen; ein verteilter Rate-Limiter ist nicht Teil dieser kleinen lokalen Version.

SQLite ist für den ersten kleinen Betrieb vorgesehen. `db.sqlite3` enthält die persistenten Daten und muss auf dem Server beschreibbar, dauerhaft gespeichert und regelmäßig gesichert werden. `.env`, Datenbank, virtuelle Umgebung und die lokale API-Spezifikation gehören nicht ins Repository. Vor Updates mit laufender Nutzung eine Datenbanksicherung erstellen. Es wurden keine Zugangsdaten erzeugt und keine Änderungen zu GitHub gepusht.
