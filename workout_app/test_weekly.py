from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.utils import timezone
from workout_app import tests as library_tests
from workout_app.models import Workout, Favorite


@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class WeeklyAndCatalogTests(TestCase):
    setUpTestData = classmethod(library_tests.LibraryTests.setUpTestData.__func__)
    setUp = library_tests.LibraryTests.setUp
    csrf = library_tests.LibraryTests.csrf
    login = library_tests.LibraryTests.login
    write = library_tests.LibraryTests.write
    create = library_tests.LibraryTests.create

    def test_scheduled_release_applies_to_every_member_entry_point(self):
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        self.login()
        ready = self.create(collection='daily', publishedOn=str(today)).json()
        future = self.create(collection='daily', publishedOn=str(tomorrow)).json()
        draft = self.create(collection='daily', publishedOn=str(today), status='Entwurf').json()
        self.assertEqual([ready['weeklyNumber'], future['weeklyNumber'], draft['weeklyNumber']], [1, 2, 3])
        path = '/api/workouts/' + future['id']
        self.assertEqual(self.client.get(path).status_code, 200)
        Favorite.objects.create(user=self.reader, workout_id=future['id'])
        for email in ['reader@example.org', 'staff@example.org']:
            self.login(email)
            self.assertEqual([w['id'] for w in self.client.get('/api/workouts').json()['workouts']], [ready['id']])
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(self.client.get('/api/favorites').json()['favorites'], [])
            self.assertEqual(self.write('put', '/api/favorites/' + future['id'], {'favorite': True}).status_code, 404)
            self.assertEqual(self.write('post', '/api/logs', {'workoutId': future['id'], 'performedOn': str(today), 'result': '12:00'}).status_code, 400)
            self.assertEqual(self.client.get('/api/dashboard').json()['summary']['availableWorkouts'], 1)
        with patch('workout_app.visibility.timezone.localdate', return_value=tomorrow):
            self.assertEqual(self.client.get(path).status_code, 200)
            self.assertEqual(len(self.client.get('/api/workouts').json()['workouts']), 2)
            self.assertEqual(self.client.get('/api/workouts/' + draft['id']).status_code, 404)

    def test_weekly_numbers_are_stable_and_release_date_is_required(self):
        self.login()
        self.assertEqual(self.create(collection='daily', publishedOn='').status_code, 400)
        draft = self.create(collection='daily', publishedOn='', status='Entwurf').json()
        path = '/api/workouts/' + draft['id']
        changed = self.write('patch', path, {'name': 'Weekly challenge', 'publishedOn': str(timezone.localdate()), 'status': 'Bereit'}).json()
        self.assertEqual(changed['weeklyNumber'], draft['weeklyNumber'])
        self.assertEqual(self.write('patch', path, {'weeklyNumber': 0}).status_code, 400)
        self.assertEqual(self.write('patch', path, {'collection': 'main', 'publishedOn': ''}).json()['weeklyNumber'], None)
        # Weekly programming is no longer restricted to 10–20 minutes or dumbbells.
        self.assertEqual(self.create(collection='daily', duration=30, equipment=['Barbell']).status_code, 201)

    def test_expanded_types_movements_focus_and_unbroken_format(self):
        self.login()
        for category in ['Skill', 'Strength', 'Power', 'Power Endurance', 'Muscular Endurance', 'Metabolic Conditioning', 'Endurance', 'Functional Bodybuilding']:
            response = self.create(category=category, format='Max Unbroken Reps')
            self.assertEqual(response.status_code, 201, response.content)
            self.assertEqual(response.json()['category'], category)
        topics = ['Power Clean', 'Power Snatch', 'Hang Power Clean', 'Hang Power Snatch', 'Push Jerk', 'Split Jerk', 'Hang Clean', 'Hang Snatch']
        response = self.create(collection='barbell', barbellTopics=topics, barbellTypes=['Skill'])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(set(response.json()['barbellTopics']), set(topics))
        for term in ['Power', 'Power Endurance', 'Mixed Modal', 'Metabolic Conditioning', 'Endurance', 'High Rep Workout']:
            self.assertIn(term, self.client.get('/api/options').json()['focusOptions'])

    def test_erg_and_bodyweight_collection_boundaries(self):
        self.login()
        erg = dict(collection='erg', gymTopics=[], gymTypes=[], equipment=['Rower'])
        self.assertEqual(self.create(**erg).status_code, 201)
        self.assertEqual(self.create(**dict(erg, equipment=['Barbell'])).status_code, 400)
        self.assertEqual(self.create(**dict(erg, gymTypes=['Skill'])).status_code, 400)
        body = dict(collection='bodyweight', gymTopics=['Pull-up'], gymTypes=['Strength'], equipment=['High Bar'])
        self.assertEqual(self.create(**body).status_code, 201)
        for equipment in [['Dumbbells'], ['Weight Vest'], ['Rower']]:
            self.assertEqual(self.create(**dict(body, equipment=equipment)).status_code, 400)
