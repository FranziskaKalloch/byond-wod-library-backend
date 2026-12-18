"""Apply a complete GitHub release once, preserving the persistent SQLite library."""
import fcntl
import json
import re
import sqlite3
from pathlib import Path
from django.core.management import call_command
from django.db import connections
from django.db.migrations.executor import MigrationExecutor


def prepare_release(root):
    root = Path(root)
    manifest = root / 'deployment.json'
    if not manifest.exists():
        return
    revision = json.loads(manifest.read_text())['revision']
    if not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40,64}', revision):
        raise ValueError('Invalid deployment revision.')
    marker = root / '.deployed-revision'
    with (root / '.deploy.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if marker.exists() and marker.read_text().strip() == revision:
            return
        executor = MigrationExecutor(connections['default'])
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            database = root / 'db.sqlite3'
            if database.exists() and database.stat().st_size:
                backups = root / 'backups'
                backups.mkdir(mode=0o700, exist_ok=True)
                backup = backups / f'before-{revision}.sqlite3'
                if not backup.exists():
                    backup.touch(mode=0o600, exist_ok=False)
                    try:
                        with sqlite3.connect(f'file:{database}?mode=ro', uri=True) as original:
                            with sqlite3.connect(backup) as snapshot:
                                original.backup(snapshot)
                    except Exception:
                        backup.unlink(missing_ok=True)
                        raise
            call_command('migrate', interactive=False, verbosity=0)
        temporary = root / '.deployed-revision.next'
        temporary.write_text(revision + '\n')
        temporary.replace(marker)
