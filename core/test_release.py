import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.test import SimpleTestCase
from core.release import prepare_release


class ReleaseTests(SimpleTestCase):
    def test_backup_before_migration_and_once_per_revision(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            revision = 'a'*40
            (root/'deployment.json').write_text(json.dumps({'revision':revision}))
            with sqlite3.connect(root/'db.sqlite3') as database:
                database.execute('CREATE TABLE original (value TEXT)')
                database.execute("INSERT INTO original VALUES ('preserved')")
            with patch('core.release.MigrationExecutor') as executor, patch('core.release.call_command') as migrate:
                executor.return_value.migration_plan.return_value = [('pending',False)]
                def check_backup(*args, **kwargs):
                    with sqlite3.connect(root/'backups'/f'before-{revision}.sqlite3') as backup:
                        self.assertEqual(backup.execute('SELECT value FROM original').fetchone()[0],'preserved')
                migrate.side_effect = check_backup
                prepare_release(root)
                prepare_release(root)
                self.assertEqual(migrate.call_count,1)
                self.assertEqual((root/'.deployed-revision').read_text().strip(),revision)

    def test_failed_migration_does_not_mark_release_complete(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'deployment.json').write_text(json.dumps({'revision':'b'*40}))
            with patch('core.release.MigrationExecutor') as executor, patch('core.release.call_command',side_effect=RuntimeError('test failure')):
                executor.return_value.migration_plan.return_value = [('pending',False)]
                with self.assertRaises(RuntimeError):
                    prepare_release(root)
                self.assertFalse((root/'.deployed-revision').exists())

    def test_local_start_without_release_manifest_does_nothing(self):
        with TemporaryDirectory() as folder, patch('core.release.call_command') as migrate:
            prepare_release(Path(folder))
            migrate.assert_not_called()
