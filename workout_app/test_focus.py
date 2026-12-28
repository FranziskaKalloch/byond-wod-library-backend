import importlib
from datetime import date
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from workout_app import tests as library_tests
from workout_app.constants import FOCUS_OPTIONS
from workout_app.models import Workout, Movement


@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class FocusTests(TestCase):
    setUpTestData = classmethod(library_tests.LibraryTests.setUpTestData.__func__)
    setUp = library_tests.LibraryTests.setUp
    csrf = library_tests.LibraryTests.csrf
    login = library_tests.LibraryTests.login
    write = library_tests.LibraryTests.write
    create = library_tests.LibraryTests.create

    def test_alphabetical_catalogues_and_independent_equipment(self):
        self.login()
        options = self.client.get('/api/options').json()
        for field in ('formats', 'focusOptions'):
            self.assertEqual(options[field], sorted(options[field], key=str.casefold))
        for values in options['equipmentGroups'].values():
            self.assertEqual(values, sorted(values, key=str.casefold))
        response = self.create(equipment=['Ski Erg, Wall Ball', 'Wall Ball', 'Rowert'])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['equipment'], ['Ski Erg', 'Wall Ball', 'Rower'])

    def test_fixed_fourteen_label_catalogue_and_unknown_focus_rejection(self):
        self.login()
        expected = ['Grip Bias','Bodyweight','Gymnastics','Weightlifting','Barbell Cycling','For Max Load',
                    'Strength','Skill','Carries','Midline','Engine','Accessory','Endurance','Functional Bodybuilding']
        self.assertEqual(self.client.get('/api/options').json()['focusOptions'], sorted(expected, key=str.casefold))
        self.assertEqual(self.client.get('/api/options').json()['formatFeatures'], ['Intervals'])
        result = self.create(tags=expected)
        self.assertEqual(result.status_code, 201, result.content)
        self.assertEqual(result.json()['tags'], expected)
        count = Workout.objects.count()
        self.assertEqual(self.create(tags=['Unapproved custom focus']).status_code, 400)
        self.assertEqual(Workout.objects.count(), count)

    def test_retired_focus_moves_structure_to_format_features_and_keeps_primary_format(self):
        self.login()
        response = self.create(collection='main', category='Metabolic Conditioning', format='For Time',
            gymTypes=[], gymTopics=[], tags=['Handstand','Jump Ropes','Shoulder Bias','Mixed Modal Muscular Endurance',
                                            'Intervals','Interruption','Accessory Bias','Grip','Absolute Strength'])
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data['format'], 'For Time')
        self.assertEqual(data['formatFeatures'], ['Intervals'])
        self.assertEqual(data['tags'], ['Gymnastics','Accessory','Grip Bias','Strength'])
        self.assertEqual(data['gymTopics'], [])
        self.assertEqual(data['gymTypes'], [])
        self.login('reader@example.org')
        logged = self.write('post','/api/logs',{'workoutId':data['id'], 'performedOn':str(timezone.localdate()), 'result':'12:00'})
        self.assertEqual(logged.status_code, 201, logged.content)
        self.assertTrue(logged.json()['prescription'].startswith('For Time · Intervals\n'))

    def test_format_feature_validation_partial_update_and_deduplication(self):
        self.login()
        for value in [['Unknown'], 'Intervals', [True], ['Intervals']*3]:
            self.assertEqual(self.create(formatFeatures=value).status_code, 400, value)
        entry = self.create(formatFeatures=['Intervals','Intervals'], tags=['Accessory']).json()
        path = '/api/workouts/'+entry['id']
        self.assertEqual(entry['formatFeatures'], ['Intervals'])
        patched = self.write('patch',path,{'name':'Keep format metadata'}).json()
        self.assertEqual(patched['formatFeatures'], ['Intervals'])
        patched = self.write('patch',path,{'tags':['Intervals','Accessory']}).json()
        self.assertEqual(patched['formatFeatures'], ['Intervals'])
        self.assertEqual(patched['tags'], ['Accessory'])
        patched = self.write('patch',path,{'formatFeatures':[]}).json()
        self.assertEqual(patched['formatFeatures'], [])

    def test_accessory_format_and_new_focus_survive_api_roundtrip(self):
        self.login()
        response = self.create(format='Accessory', tags=['Endurance','Functional Bodybuilding','Accessory'],
                               formatFeatures=['Interruptions','Intervals'])
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data['format'], 'Accessory')
        self.assertEqual(data['tags'], ['Endurance','Functional Bodybuilding','Accessory'])
        self.assertEqual(data['formatFeatures'], ['Intervals'])
        self.assertEqual(self.client.get('/api/workouts/'+data['id']).json(), data)

    def test_remove_interruptions_migration_changes_only_features_and_is_repeatable(self):
        from django.apps import apps
        from types import SimpleNamespace
        from workout_app.models import WorkoutLog, Favorite
        self.login()
        data = self.create(format='For Time', tags=['Engine'], gymTopics=['Handstand Hold']).json()
        workout = Workout.objects.get(pk=data['id'])
        Workout.objects.filter(pk=workout.pk).update(format_features=['Interruptions','Intervals'])
        self.write('post','/api/logs',{'workoutId':data['id'], 'performedOn':str(timezone.localdate()), 'result':'12:00'})
        self.write('put','/api/favorites/'+data['id'],{'favorite':True})
        before = Workout.objects.values().get(pk=workout.pk)
        logs = list(WorkoutLog.objects.values())
        favorites = list(Favorite.objects.values())
        relations = list(workout.gym_topics.values_list('pk',flat=True))
        module = importlib.import_module('workout_app.migrations.0014_accessory_format_focus_options')
        for _ in range(2):
            module.remove_interruptions(apps, SimpleNamespace(connection=connection))
            after = Workout.objects.values().get(pk=workout.pk)
            self.assertEqual(after, {**before, 'format_features':['Intervals']})
            self.assertEqual(list(WorkoutLog.objects.values()), logs)
            self.assertEqual(list(Favorite.objects.values()), favorites)
            self.assertEqual(list(workout.gym_topics.values_list('pk',flat=True)), relations)

    def test_gymnastics_variants_are_independent_movements_with_existing_training_types(self):
        self.login()
        names = ['Ring Muscle-up','Strict Handstand Push-ups','Handstand Hold','Handstand Walk']
        catalogue = [row['name'] for row in self.client.get('/api/movements').json()['movements'] if row['discipline']=='gymnastics']
        handstand_start = catalogue.index('Handstand Push-ups')
        self.assertEqual(catalogue[handstand_start:handstand_start+4], ['Handstand Push-ups','Strict Handstand Push-ups','Handstand Hold','Handstand Walk'])
        for name in names:
            self.assertEqual(Movement.objects.filter(name=name, discipline='gymnastics').count(), 1)
        response = self.create(category='Skill', gymTopics=['Ring Muscle Up','Strict Handstand Push-up','Handstand Hold','Handstand Walk'], gymTypes=['Skill','Strength','Conditioning'])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(set(response.json()['gymTopics']), set(names))
        self.assertEqual(response.json()['gymTypes'], ['Skill','Strength','Conditioning'])
        self.assertEqual(response.json()['category'], 'Skill')
        response = self.create(collection='barbell', gymTypes=[], gymTopics=[], barbellTypes=['Strength'], barbellTopics=['Strict Press'], tags=['Overhead Work'])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['gymTopics'], [])
        self.assertEqual(response.json()['tags'], [])


class FocusMigrationTests(TransactionTestCase):
    def test_migration_preserves_workout_data_and_logs_and_moves_old_format_focus(self):
        executor = MigrationExecutor(connection)
        previous = [('workout_app','0011_eight_workout_categories')]
        latest = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(previous)
            apps = executor.loader.project_state(previous).apps
            Category = apps.get_model('workout_app','Category')
            Workout = apps.get_model('workout_app','Workout')
            Movement = apps.get_model('workout_app','Movement')
            Log = apps.get_model('workout_app','WorkoutLog')
            Favorite = apps.get_model('workout_app','Favorite')
            category = Category.objects.get_or_create(name='Metabolic Conditioning')[0]
            ring = Movement.objects.get_or_create(name='Ring Muscle-up', discipline='gymnastics')[0]
            workout = Workout.objects.create(id='focus-migration', name='Preserved workout',category=category,
                collection='main',format='For Time',description='Original prescription',workout_description='Original cues',
                tags=['Grip','Handstand','Shoulder Bias','Jump Rope','Mixed Modal Muscular Endurance','Intervals','Interruptions','Accessory Bias','Unknown old custom label'],
                equipment=['Jump Rope','Rings'], movements=['Double Under'], gym_types=['Conditioning'], notes='Original note', score='Total Time (lower is better)')
            workout.gym_topics.add(ring)
            user = get_user_model().objects.create_user('focus-migration@example.invalid','test-only')
            Favorite.objects.create(user_id=user.pk,workout=workout)
            for result in ['12:00','11:30']:
                Log.objects.create(user_id=user.pk,workout=workout,workout_name=workout.name,prescription='Private historical snapshot',score_type=workout.score,result=result,performed_on=date(2026,12,20))
            before = Workout.objects.values().get(pk=workout.pk)
            logs = list(Log.objects.order_by('pk').values())
            favorites = list(Favorite.objects.order_by('pk').values())
            executor = MigrationExecutor(connection)
            target = [('workout_app','0012_focus_format_features_gymnastics')]
            executor.migrate(target)
            apps = executor.loader.project_state(target).apps
            Updated = apps.get_model('workout_app','Workout')
            current = Updated.objects.get(pk=workout.pk)
            after = Updated.objects.values().get(pk=workout.pk)
            self.assertEqual({key:value for key,value in after.items() if key not in ('tags','format_features')}, {key:value for key,value in before.items() if key!='tags'})
            self.assertEqual(current.tags, ['Grip Bias','Gymnastics','Accessory'])
            self.assertEqual(current.format_features, ['Intervals','Interruptions'])
            self.assertEqual(list(current.gym_topics.values_list('pk',flat=True)), [ring.pk])
            self.assertEqual(list(apps.get_model('workout_app','WorkoutLog').objects.order_by('pk').values()), logs)
            self.assertEqual(list(apps.get_model('workout_app','Favorite').objects.order_by('pk').values()), favorites)
            for name in ['Ring Muscle-up','Strict Handstand Push-ups','Handstand Hold']:
                self.assertEqual(apps.get_model('workout_app','Movement').objects.filter(name=name,discipline='gymnastics').count(),1)
            module = importlib.import_module('workout_app.migrations.0012_focus_format_features_gymnastics')
            with connection.schema_editor() as editor:
                module.update_catalogue(apps, editor)
            self.assertEqual(Updated.objects.values().get(pk=workout.pk), after)
        finally:
            MigrationExecutor(connection).migrate(latest)

    def test_preservation_guard_rolls_back_if_a_log_is_changed(self):
        from unittest.mock import patch
        from django.db.models.query import QuerySet
        executor = MigrationExecutor(connection)
        previous = [('workout_app','0011_eight_workout_categories')]
        latest = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(previous)
            apps = executor.loader.project_state(previous).apps
            Workout = apps.get_model('workout_app','Workout')
            Category = apps.get_model('workout_app','Category')
            Log = apps.get_model('workout_app','WorkoutLog')
            user = get_user_model().objects.create_user('guard-test@example.invalid','test-only')
            workout = Workout.objects.create(id='guard-workout',name='Guard fixture',category=Category.objects.get_or_create(name='Metabolic Conditioning')[0],collection='main',format='For Time',description='Keep prescription',tags=['Grip'])
            log = Log.objects.create(user_id=user.pk,workout=workout,workout_name=workout.name,prescription='Keep snapshot',score_type='Custom',performed_on=date(2026,12,20),result='Keep result')
            original_update = QuerySet.update
            def accidental_log_write(queryset, **kwargs):
                if 'tags' in kwargs and 'format_features' in kwargs:
                    Log.objects.filter(pk=log.pk).update(result='Unexpected mutation')
                return original_update(queryset, **kwargs)
            with patch.object(QuerySet, 'update', accidental_log_write):
                with self.assertRaisesRegex(RuntimeError, 'preservation check failed'):
                    MigrationExecutor(connection).migrate(latest)
            self.assertEqual(Log.objects.get(pk=log.pk).result, 'Keep result')
            self.assertEqual(Workout.objects.get(pk=workout.pk).tags, ['Grip'])
        finally:
            MigrationExecutor(connection).migrate(latest)
