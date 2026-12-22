from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.contrib.auth import get_user_model


class LibraryMigrationTests(TransactionTestCase):
    def test_existing_library_and_accounts_survive_unified_types(self):
        previous = [('workout_app', '0002_catalogs')]
        current = [('workout_app', '0003_remove_workout_entry_type_workout_rounds_and_more')]
        executor = MigrationExecutor(connection)
        executor.migrate(previous)
        try:
            apps = executor.loader.project_state(previous).apps
            Category = apps.get_model('workout_app','Category')
            Workout = apps.get_model('workout_app','Workout')
            category = Category.objects.create(name='Mixed Modal')
            account = get_user_model().objects.create_user('migration-test@example.invalid','test-only')
            Workout.objects.create(id='old-rounds',name='Original',entry_type='workout',collection='main',category=category,format='For Time',description='5 Rounds For Time\n10 Deadlifts',notes='Keep this note.',equipment=['Langhantel'],tags=['DB','Dumbbell','Grip'],score='Zeit')
            Workout.objects.create(id='old-drill',name='Strict pull-ups',entry_type='exercise',collection='gymnastics',category=category,format='Sätze / Wiederholungen',description='5 x 5',gym_types=['Strength'])
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            apps = executor.loader.project_state(current).apps
            NewWorkout = apps.get_model('workout_app','Workout')
            updated = NewWorkout.objects.get(pk='old-rounds')
            self.assertEqual(updated.format,'Rounds For Time')
            self.assertEqual(updated.rounds,5)
            self.assertEqual(updated.category.name,'Workout')
            self.assertEqual(updated.notes,'Keep this note.')
            self.assertEqual(updated.equipment,['Barbell'])
            self.assertEqual(updated.tags,['Dumbbell','Grip Bias'])
            self.assertEqual(updated.score,'Total Time (lower is better)')
            self.assertEqual(NewWorkout.objects.get(pk='old-drill').category.name,'Strength')
            self.assertTrue(get_user_model().objects.filter(pk=account.pk).exists())
            self.assertEqual(apps.get_model('workout_app','Category').objects.count(),6)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())


class EquipmentMigrationTests(TransactionTestCase):
    def test_equipment_update_preserves_workout_content_and_timestamp(self):
        previous = [('workout_app', '0003_remove_workout_entry_type_workout_rounds_and_more')]
        current = [('workout_app', '0004_normalize_equipment_names')]
        executor = MigrationExecutor(connection)
        executor.migrate(previous)
        try:
            apps = executor.loader.project_state(previous).apps
            Category = apps.get_model('workout_app','Category')
            Workout = apps.get_model('workout_app','Workout')
            workout = Workout.objects.create(id='equipment-migration',name='Keep my workout',category=Category.objects.get_or_create(name='Workout')[0],collection='main',format='EMOM',description='Original prescription',notes='Keep my notes',equipment=['Carry weights (unspecified)','Odd Objects','Air Runner','Skie Erg','Dip Barren','Rope','Rope'])
            timestamp = workout.updated_at
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            apps = executor.loader.project_state(current).apps
            updated = apps.get_model('workout_app','Workout').objects.get(pk=workout.pk)
            self.assertEqual(updated.equipment,['Odd Objects','Assault Runner','Ski Erg','Dip Bars','Rope'])
            self.assertEqual(updated.name,'Keep my workout')
            self.assertEqual(updated.description,'Original prescription')
            self.assertEqual(updated.notes,'Keep my notes')
            self.assertEqual(updated.updated_at,timestamp)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())


class WeeklyMigrationTests(TransactionTestCase):
    def test_existing_weekly_content_dates_and_timestamps_are_preserved(self):
        previous = [('workout_app', '0006_workout_workout_description')]
        current = [('workout_app', '0007_workout_weekly_number_alter_workout_collection_and_more')]
        executor = MigrationExecutor(connection)
        executor.migrate(previous)
        try:
            from datetime import date
            apps = executor.loader.project_state(previous).apps
            Workout = apps.get_model('workout_app', 'Workout')
            Category = apps.get_model('workout_app', 'Category')
            for name in ['Workout', 'Skill', 'Strength', 'Conditioning', 'Endurance', 'Muscle Endurance']:
                Category.objects.get_or_create(name=name)
            first = Workout.objects.create(id='weekly-before', name='Keep my weekly', collection='daily', category=Category.objects.get_or_create(name='Workout')[0], format='AMRAP', description='Original workout', workout_description='Original cues', status='Bereit')
            second = Workout.objects.create(id='weekly-future', name='Future challenge', collection='daily', category=Category.objects.get_or_create(name='Workout')[0], format='For Time', description='Keep this too', published_on=date(2030, 1, 1), status='Bereit')
            timestamp = first.updated_at
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            apps = executor.loader.project_state(current).apps
            Workout = apps.get_model('workout_app', 'Workout')
            first = Workout.objects.get(pk=first.pk)
            self.assertEqual(first.weekly_number, 1)
            self.assertIsNotNone(first.published_on)
            self.assertEqual(first.description, 'Original workout')
            self.assertEqual(first.workout_description, 'Original cues')
            self.assertEqual(first.updated_at, timestamp)
            second = Workout.objects.get(pk=second.pk)
            self.assertEqual(second.weekly_number, 2)
            self.assertEqual(second.published_on, date(2030, 1, 1))
            self.assertEqual(apps.get_model('workout_app', 'Category').objects.count(), 10)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())


class AirBikeMigrationTests(TransactionTestCase):
    def test_air_bike_names_preserve_timestamps_and_other_text(self):
        executor = MigrationExecutor(connection)
        previous = [('workout_app', '0007_workout_weekly_number_alter_workout_collection_and_more')]
        latest = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(previous)
            apps = executor.loader.project_state(previous).apps
            Workout = apps.get_model('workout_app', 'Workout')
            Category = apps.get_model('workout_app', 'Category')
            workout = Workout.objects.create(id='air-bike-migration', name='Fan Bike intervals', category=Category.objects.get_or_create(name='Workout')[0], collection='main', format='For Time', description='21cal Fan Bike', notes='Keep this cue', equipment=['Echo Bike', 'Assault Bike', 'Fan Bike', 'Rower'], movements=['Fan BIke', 'Air Bike'])
            timestamp = workout.updated_at
            executor = MigrationExecutor(connection)
            executor.migrate(latest)
            current = executor.loader.project_state(latest).apps.get_model('workout_app', 'Workout').objects.get(pk=workout.pk)
            self.assertEqual(current.equipment, ['Air Bike (Echo / Assault Bike)', 'Rower'])
            self.assertEqual(current.movements, ['Air Bike (Echo / Assault Bike)'])
            self.assertEqual(current.description, '21cal Air Bike (Echo / Assault Bike)')
            self.assertEqual(current.name, 'Air Bike (Echo / Assault Bike) intervals')
            self.assertEqual(current.notes, 'Keep this cue')
            self.assertEqual(current.updated_at, timestamp)
        finally:
            MigrationExecutor(connection).migrate(latest)
