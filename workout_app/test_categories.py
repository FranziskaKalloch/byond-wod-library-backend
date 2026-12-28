import importlib
from datetime import date
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, TestCase, override_settings
from workout_app import tests as library_tests
from workout_app.constants import CATEGORIES, RETIRED_CATEGORIES, CATEGORY_FOCUS
from workout_app.focus import normalize_focus
from workout_app.models import Category


@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class CategoryAPITests(TestCase):
    setUpTestData = classmethod(library_tests.LibraryTests.setUpTestData.__func__)
    setUp = library_tests.LibraryTests.setUp
    csrf = library_tests.LibraryTests.csrf
    login = library_tests.LibraryTests.login
    write = library_tests.LibraryTests.write
    create = library_tests.LibraryTests.create

    def test_exactly_eight_categories_and_legacy_requests_preserve_focus(self):
        self.login()
        self.assertEqual(CATEGORIES, ['Skill', 'Strength', 'Power', 'Power Endurance', 'Muscular Endurance',
                                      'Metabolic Conditioning', 'Endurance', 'Functional Bodybuilding'])
        self.assertEqual(self.client.get('/api/options').json()['workoutTypes'], CATEGORIES)
        self.assertEqual([row['name'] for row in self.client.get('/api/categories').json()['categories']], CATEGORIES)
        self.assertEqual(set(Category.objects.values_list('name', flat=True)), set(CATEGORIES))
        for original, target in RETIRED_CATEGORIES.items():
            with self.subTest(original=original):
                # Old entryType must not override a formerly canonical category.
                response = self.create(category=original, entryType='exercise', tags=['Grip Bias'])
                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()['category'], target)
                self.assertIn('Grip Bias', response.json()['tags'])
                if original in CATEGORY_FOCUS:
                    self.assertTrue(all(tag in response.json()['tags'] for tag in normalize_focus([CATEGORY_FOCUS[original]])[0]))

    def test_old_category_patch_keeps_existing_tags_and_deduplicates(self):
        self.login()
        entry = self.create(category='Power', tags=['Grip Bias', 'Mixed Modal']).json()
        path = '/api/workouts/'+entry['id']
        response = self.write('patch', path, {'category':'Mixed Modal'})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['category'], 'Metabolic Conditioning')
        self.assertEqual(response.json()['tags'], ['Grip Bias'])
        response = self.write('patch', path, {'category':'Strength under Fatigue'})
        self.assertEqual(response.json()['category'], 'Strength')
        self.assertEqual(response.json()['tags'], ['Grip Bias', 'Strength'])
        response = self.write('patch', path, {'tags':['Muscle Endurance', 'Strength Endurance', 'Conditioning', 'MetCon']})
        self.assertEqual(response.json()['tags'], ['Engine'])

    def test_removed_categories_cannot_be_reintroduced_as_new_catalogue_values(self):
        self.login()
        Category.objects.create(name='Unrecognized legacy type')
        self.assertEqual(self.create(category='Unrecognized legacy type').status_code, 400)
        self.assertEqual(len(self.client.get('/api/categories').json()['categories']), 8)


class EightCategoryMigrationTests(TransactionTestCase):
    def test_all_workouts_relations_snapshots_and_timestamps_survive(self):
        previous = [('workout_app', '0010_metabolic_conditioning')]
        executor = MigrationExecutor(connection)
        latest = [('workout_app', '0011_eight_workout_categories')]
        leaf = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(previous)
            apps = executor.loader.project_state(previous).apps
            Workout = apps.get_model('workout_app', 'Workout')
            Category = apps.get_model('workout_app', 'Category')
            Movement = apps.get_model('workout_app', 'Movement')
            Favorite = apps.get_model('workout_app', 'Favorite')
            WorkoutLog = apps.get_model('workout_app', 'WorkoutLog')
            user = get_user_model().objects.create_user('category-migration@example.invalid', 'test-only')
            movement = Movement.objects.get_or_create(name='Toes-to-Bar', discipline='gymnastics')[0]
            names = list(dict.fromkeys([*CATEGORIES, *RETIRED_CATEGORIES]))
            before = {}
            for i, name in enumerate(names):
                category = Category.objects.get_or_create(name=name)[0]
                workout = Workout.objects.create(id='category-'+str(i), name='Keep '+str(i), category=category,
                    collection='daily' if i == 0 else 'main', weekly_number=1 if i == 0 else None,
                    published_on=date(2026, 12, 27) if i == 0 else None, format='AMRAP',
                    format_config={'workSeconds':120, 'sets':3, 'restSeconds':60},
                    description='Original prescription', workout_description='Original coaching',
                    tags=['Grip Bias', 'Custom Focus', 'Muscle Endurance', 'Muscular Endurance', 'Conditioning', 'MetCon'],
                    gym_types=['Conditioning'], equipment=['Rower'], movements=['Row'],
                    load='Prescribed load', score='Total Reps (higher is better)', notes='Original note', status='Bereit')
                workout.gym_topics.add(movement)
                Favorite.objects.create(user_id=user.pk, workout=workout)
                for result in ['50 reps', '60 reps']:
                    WorkoutLog.objects.create(user_id=user.pk, workout=workout, workout_name=workout.name,
                        prescription='Historical prescription', score_type=workout.score,
                        performed_on=date(2026, 12, 20), result=result, scaling='scaled', notes='Private test note')
                before[workout.pk] = (name, Workout.objects.filter(pk=workout.pk).values().get())
            logs_before = list(WorkoutLog.objects.order_by('pk').values())
            favorites_before = list(Favorite.objects.order_by('pk').values())
            executor = MigrationExecutor(connection)
            executor.migrate(latest)
            apps = executor.loader.project_state(latest).apps
            Workout = apps.get_model('workout_app', 'Workout')
            self.assertEqual(Workout.objects.count(), len(before))
            self.assertEqual(set(apps.get_model('workout_app', 'Category').objects.values_list('name', flat=True)), set(CATEGORIES))
            for pk, (original, old) in before.items():
                workout = Workout.objects.get(pk=pk)
                expected = dict(old, category_id=workout.category_id, tags=workout.tags)
                self.assertEqual(Workout.objects.filter(pk=pk).values().get(), expected)
                self.assertEqual(workout.category.name, RETIRED_CATEGORIES.get(original, original))
                self.assertEqual(list(workout.gym_topics.values_list('pk', flat=True)), [movement.pk])
                self.assertEqual(workout.tags[:4], ['Grip Bias', 'Custom Focus', 'Muscular Endurance', 'Metabolic Conditioning'])
                if original in CATEGORY_FOCUS:
                    self.assertEqual(workout.tags.count(CATEGORY_FOCUS[original]), 1)
            self.assertEqual(list(apps.get_model('workout_app', 'WorkoutLog').objects.order_by('pk').values()), logs_before)
            self.assertEqual(list(apps.get_model('workout_app', 'Favorite').objects.order_by('pk').values()), favorites_before)
            # Reapplying the data function is harmless and does not append duplicate tags.
            snapshot = list(Workout.objects.order_by('pk').values())
            module = importlib.import_module('workout_app.migrations.0011_eight_workout_categories')
            with connection.schema_editor() as editor:
                module.consolidate_categories(apps, editor)
            self.assertEqual(list(Workout.objects.order_by('pk').values()), snapshot)
        finally:
            MigrationExecutor(connection).migrate(leaf)
