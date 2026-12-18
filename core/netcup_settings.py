"""Production settings for the BYOND library on Netcup Passenger."""
from pathlib import Path
from dotenv import load_dotenv

# Load the server-specific file before settings.py reads SECRET_KEY.
load_dotenv(Path(__file__).resolve().parent.parent / '.env.netcup')
from .settings import *  # noqa: F403, E402

DEBUG = False
PASSWORD_RESET_BASE_URL = 'https://byond-workout.franziska-kalloch.de'
ALLOWED_HOSTS = ['byond-workout.franziska-kalloch.de']
CSRF_TRUSTED_ORIGINS = ['https://byond-workout.franziska-kalloch.de']
CORS_ALLOWED_ORIGINS = []
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SECURE_SSL_REDIRECT = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # noqa: F405

if not SECRET_KEY or SECRET_KEY == 'replace-with-a-long-random-secret':  # noqa: F405
    raise ValueError('Set a unique SECRET_KEY in the private .env.netcup file.')

# SQLite waits briefly for a concurrent request while a release is applied.
DATABASES['default']['OPTIONS'] = {'timeout': 30}
DEPLOYMENT_REVISION = ''
_manifest = BASE_DIR / 'deployment.json'
if _manifest.exists():
    import json
    DEPLOYMENT_REVISION = json.loads(_manifest.read_text()).get('revision', '')
