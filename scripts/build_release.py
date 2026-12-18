"""Build a release allowlist. Secrets, databases and local specifications are excluded."""
import argparse
import json
import os
import shutil
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--revision', required=True)
parser.add_argument('--vendor', required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
output = root / 'dist' / 'backend'
output.mkdir(parents=True, exist_ok=True)
for name in ['core', 'auth_app', 'workout_app']:
    shutil.copytree(root / name, output / name, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.log'))
for name in ['manage.py', 'passenger_wsgi.py', 'requirements.txt']:
    shutil.copy2(root / name, output / name)
shutil.copytree(Path(args.vendor), output / 'vendor', dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
(output / 'deployment.json').write_text(json.dumps({'revision': args.revision}, indent=2)+'\n')
restart = root / 'dist' / 'restart'
restart.mkdir(parents=True, exist_ok=True)
(restart / 'restart.txt').write_text(args.revision+'\n')
# Admin assets go to the public static directory, separately from the private backend.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
import sys
sys.path.insert(0, str(root))
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
settings.STATIC_ROOT = root / 'dist' / 'admin'
call_command('collectstatic', interactive=False, verbosity=0)
for path in output.rglob('*'):
    if path.name.startswith('.env') or path.name.startswith('db.sqlite3') or path.name in ('.BACKEND-API.md','BACKEND-API.md'):
        raise RuntimeError(f'Private file in release: {path.name}')
print('Built backend code, vendored packages, admin assets and restart marker.')
