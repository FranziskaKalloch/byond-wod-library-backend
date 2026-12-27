from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from workout_app.models import Category, Workout, Favorite, WorkoutLog

@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False,
 PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DashboardTests(TestCase):
    def setUp(self):
        User=get_user_model()
        self.athlete=User.objects.create_user('athlete@example.org','Forest-857!')
        self.other=User.objects.create_superuser('other@example.org','Forest-857!')
        self.workouts=[Workout.objects.create(name=name,category=Category.objects.get(name='Metabolic Conditioning'),collection='main',format='For Time',status='Bereit',description='Workout prescription') for name in ['A','B']]
        for number in range(1,7):
            WorkoutLog.objects.create(user=self.athlete,workout=self.workouts[number%2],workout_name='Session '+str(number),prescription='Snapshot',performed_on=date(2026,12,number),result=str(number)+' rounds',scaling='rx')
        WorkoutLog.objects.create(user=self.other,workout=self.workouts[0],workout_name='Private other log',prescription='Private',performed_on=date(2026,12,18),result='Other result')
        for workout in self.workouts:Favorite.objects.create(user=self.athlete,workout=workout)
        Favorite.objects.create(user=self.other,workout=self.workouts[0])

    def test_dashboard_requires_login_and_is_read_only(self):
        self.assertEqual(self.client.get('/api/dashboard').status_code,401)
        self.client.force_login(self.athlete)
        self.assertEqual(self.client.post('/api/dashboard',{},content_type='application/json').status_code,405)

    def test_summary_and_five_latest_logs_are_private(self):
        self.client.force_login(self.athlete)
        response=self.client.get('/api/dashboard')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response['Cache-Control'],'no-store')
        data=response.json()
        self.assertEqual(data['summary'],{'totalLogs':6,'completedWorkouts':2,'favorites':2,'availableWorkouts':2})
        self.assertEqual([entry['workoutName'] for entry in data['recentLogs']],['Session 6','Session 5','Session 4','Session 3','Session 2'])
        self.assertEqual([entry['workoutName'] for entry in data['recentCompleted']], ['Session 6','Session 5'])
        self.assertEqual([entry['completionCount'] for entry in data['recentCompleted']], [3,3])
        self.client.force_login(self.other)
        data=self.client.get('/api/dashboard').json()
        self.assertEqual(data['summary']['totalLogs'],1)
        self.assertEqual(data['summary']['favorites'],1)
        self.assertEqual([entry['workoutName'] for entry in data['recentLogs']],['Private other log'])

    def test_deleted_workouts_keep_log_snapshots_in_dashboard(self):
        self.client.force_login(self.athlete)
        self.workouts[0].delete()
        data=self.client.get('/api/dashboard').json()
        self.assertEqual(data['summary'],{'totalLogs':6,'completedWorkouts':1,'favorites':1,'availableWorkouts':1})
        self.assertIsNone(data['recentLogs'][0]['workoutId'])
        self.assertEqual(data['recentLogs'][0]['workoutName'],'Session 6')

    def test_standalone_sessions_count_only_as_sessions_and_edits_do_not_add_completions(self):
        self.client.force_login(self.athlete)
        entry = WorkoutLog.objects.filter(user=self.athlete).first()
        entry.result = 'Updated result'
        entry.save()
        WorkoutLog.objects.create(user=self.athlete, workout_name='Standalone', prescription='Timer', performed_on=date(2026,12,18), result='10:00')
        data = self.client.get('/api/dashboard').json()
        self.assertEqual(data['summary']['totalLogs'], 7)
        self.assertEqual(data['summary']['completedWorkouts'], 2)
        self.assertEqual(len(data['recentCompleted']), 2)
        self.assertEqual(data['recentCompleted'][0]['result'], 'Updated result')
        entry.delete()
        data = self.client.get('/api/dashboard').json()
        self.assertEqual(data['summary']['totalLogs'], 6)
        self.assertEqual(data['recentCompleted'][1]['completionCount'], 2)
