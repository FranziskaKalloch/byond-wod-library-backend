import json
from datetime import timedelta
from django.utils import timezone
from django.test import TestCase, override_settings
from workout_app import tests as library_tests
from workout_app.models import Workout, WorkoutLog, Favorite

@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AthleteTests(TestCase):
    setUpTestData = classmethod(library_tests.LibraryTests.setUpTestData.__func__)
    setUp = library_tests.LibraryTests.setUp
    csrf = library_tests.LibraryTests.csrf
    login = library_tests.LibraryTests.login
    write = library_tests.LibraryTests.write
    create = library_tests.LibraryTests.create
    def test_duration_range_and_partial_updates(self):
        self.login()
        for fields in [dict(duration=10,durationMax=15,cap=20),dict(duration=10,durationMax=10),dict(duration=10)]:
            response=self.create(**fields)
            self.assertEqual(response.status_code,201,response.content)
        for fields in [dict(durationMax=10),dict(duration=15,durationMax=10),dict(duration=15,durationMax=20,cap=18),dict(duration=20,cap=15),dict(durationMax=True),dict(durationMax='15')]:
            self.assertEqual(self.create(**fields).status_code,400,fields)
        item=self.create(duration=10,durationMax=15,cap=20).json()
        self.assertEqual(self.write('patch','/api/workouts/'+item['id'],{'duration':16}).status_code,400)
        self.assertEqual(self.write('patch','/api/workouts/'+item['id'],{'durationMax':None,'duration':16}).status_code,200)
        base=dict(collection='daily',gymTypes=[],gymTopics=[],equipment=['Rower'],duration=10,durationMax=20)
        self.assertEqual(self.create(**base).status_code,201)
        self.assertEqual(self.create(**dict(base,durationMax=21)).status_code,201)
        self.assertEqual(self.create(**dict(base,duration=9)).status_code,201)

    def test_favorites_are_private_and_idempotent(self):
        self.login();item=self.create().json();path='/api/favorites/'+item['id']
        self.login('reader@example.org')
        for unused in range(2):self.assertEqual(self.write('put',path,{'favorite':True}).status_code,200)
        self.assertEqual(Favorite.objects.count(),1)
        self.assertEqual(self.client.get('/api/favorites').json()['favorites'],[item['id']])
        self.login();self.assertEqual(self.client.get('/api/favorites').json()['favorites'],[])
        self.assertEqual(self.write('put',path,{'favorite':'true'}).status_code,400)
        self.assertEqual(self.write('put',path,{'favorite':True,'user':self.reader.pk}).status_code,400)
        self.login('reader@example.org');self.assertEqual(self.write('put',path,{'favorite':False}).status_code,200)
        self.assertEqual(Favorite.objects.count(),0)
        self.assertEqual(self.write('put','/api/favorites/missing',{'favorite':True}).status_code,404)

    def test_private_logs_crud_and_snapshots(self):
        self.login();item=self.create().json();self.login('reader@example.org')
        data={'workoutId':item['id'],'performedOn':str(timezone.localdate()),'result':'12:34','scaling':'rx','notes':'Felt good'}
        response=self.write('post','/api/logs',data);self.assertEqual(response.status_code,201,response.content)
        entry=response.json();path='/api/logs/'+entry['id']
        self.assertEqual(entry['workoutName'],item['name']);self.assertEqual(entry['prescription'],item['description'])
        self.assertEqual(self.client.get('/api/logs').json()['logs'][0]['id'],entry['id'])
        self.assertEqual(self.write('patch',path,{'result':'13:00','scaling':'scaled'}).status_code,200)
        self.assertEqual(self.write('patch',path,{'workoutId':item['id']}).status_code,400)
        self.login()
        self.assertEqual(self.client.get('/api/logs').json()['logs'],[])
        for method in ['get','patch','delete']:
            response=self.client.get(path) if method=='get' else self.write(method,path,{'result':'stolen'})
            self.assertEqual(response.status_code,404)
        self.write('patch','/api/workouts/'+item['id'],{'name':'Changed','description':'Different'})
        self.write('delete','/api/workouts/'+item['id'])
        self.login('reader@example.org');saved=self.client.get(path).json()
        self.assertIsNone(saved['workoutId']);self.assertEqual(saved['workoutName'],item['name']);self.assertEqual(saved['prescription'],item['description'])
        self.assertEqual(self.write('patch',path,{'notes':'Still editable'}).status_code,200)
        self.assertEqual(self.write('delete',path).status_code,204)
        self.assertFalse(WorkoutLog.objects.exists())

    def test_log_validation_and_authentication(self):
        for path in ['/api/favorites','/api/logs']:
            self.assertEqual(self.client.get(path).status_code,401)
        self.login();item=self.create().json();self.login('reader@example.org')
        data={'workoutId':item['id'],'performedOn':str(timezone.localdate()),'result':'5 rounds'}
        for changes in [{'result':' '},{'result':123},{'performedOn':str(timezone.localdate()+timedelta(days=1))},{'workoutId':'missing'},{'user':self.admin.pk},{'scaling':'invalid'},{'prescription':'fake'},{'notes':'x'*3001}]:
            response=self.write('post','/api/logs',dict(data,**changes));self.assertEqual(response.status_code,400,changes)
        self.assertEqual(self.client.post('/api/logs',data=json.dumps(data),content_type='application/json').status_code,403)
        self.assertEqual(self.client.put('/api/favorites/'+item['id'],data='{"favorite":true}',content_type='application/json').status_code,403)

    def test_standalone_timer_logs_are_private_editable_and_validated(self):
        self.login('reader@example.org')
        base = {'performedOn': str(timezone.localdate()), 'result': '4 rounds + 5 reps', 'notes': 'Work 10:00', 'scaling': 'scaled'}
        for mode, name in [('stopwatch','For Time'),('countdown','Countdown'),('emom','EMOM'),('amrap','AMRAP'),('intervals','Tabata / Custom Intervals')]:
            response = self.write('post', '/api/logs', dict(base, timerMode=mode))
            self.assertEqual(response.status_code, 201, response.content)
            entry = response.json()
            self.assertIsNone(entry['workoutId'])
            self.assertEqual(entry['workoutName'], name + ' · Timer')
            self.assertEqual(entry['notes'], 'Work 10:00')
            path = '/api/logs/' + entry['id']
            self.assertEqual(self.write('patch', path, {'result':'5 rounds'}).status_code, 200)
            self.assertEqual(self.write('patch', path, {'timerMode':'countdown'}).status_code, 400)
        self.assertEqual(self.client.get('/api/dashboard').json()['summary']['totalLogs'], 5)
        for changes in [{}, {'timerMode':'invalid'}, {'timerMode':None}, {'workoutId':None}, {'timerMode':'amrap','prescription':'fake'}]:
            self.assertEqual(self.write('post', '/api/logs', dict(base, **changes)).status_code, 400, changes)
        self.login()
        self.assertEqual(self.client.get('/api/logs').json()['logs'], [])
        self.assertEqual(self.client.get(path).status_code, 404)
        item = self.create().json()
        self.assertEqual(self.write('post', '/api/logs', dict(base, workoutId=item['id'], timerMode='amrap')).status_code, 400)

    def test_repeated_workout_sessions_are_preserved_and_counted_per_athlete(self):
        self.login()
        workout = self.create().json()
        self.login('reader@example.org')
        data = {'workoutId':workout['id'], 'performedOn':str(timezone.localdate()), 'scaling':'rx'}
        ids = []
        for result in ['13:22', '12:15', '11:32']:
            response = self.write('post', '/api/logs', {**data, 'result':result})
            self.assertEqual(response.status_code, 201, response.content)
            ids.append(response.json()['id'])
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual([row['result'] for row in self.client.get('/api/logs').json()['logs']], ['11:32', '12:15', '13:22'])
        dashboard = self.client.get('/api/dashboard').json()
        self.assertEqual(dashboard['summary']['completedWorkouts'], 1)
        self.assertEqual(dashboard['summary']['totalLogs'], 3)
        self.assertEqual(dashboard['recentCompleted'][0]['completionCount'], 3)
        self.assertEqual(self.write('patch', '/api/logs/'+ids[-1], {'result':'11:30'}).status_code, 200)
        self.assertEqual(self.client.get('/api/dashboard').json()['summary']['totalLogs'], 3)
        self.assertEqual(self.write('delete', '/api/logs/'+ids[0]).status_code, 204)
        self.assertEqual(self.client.get('/api/dashboard').json()['recentCompleted'][0]['completionCount'], 2)
        self.login()
        self.assertEqual(self.client.get('/api/dashboard').json()['summary']['completedWorkouts'], 0)
        self.assertEqual(self.client.get('/api/logs').json()['logs'], [])
