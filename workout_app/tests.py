import copy
import json
from io import StringIO
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, Client, override_settings
from workout_app.models import Workout, Category, Movement

@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class LibraryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('admin@example.org','test-password')
        cls.reader = get_user_model().objects.create_user('reader@example.org','test-password')
        cls.staff = get_user_model().objects.create_user('staff@example.org','test-password',is_staff=True)
        cls.payload = {'status':'Bereit','name':'T2B Skill','entryType':'exercise','collection':'gymnastics','category':'Gymnastic Bias','format':'Sonstiges','description':'Controlled practice','gymTypes':['Skill'],'gymTopics':['Toes-to-Bar']}

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def csrf(self):
        return self.client.get('/api/session').json()['csrfToken']

    def login(self, email='admin@example.org'):
        response = self.client.post('/api/login',data=json.dumps({'email':email,'password':'test-password'}),content_type='application/json',HTTP_X_CSRF_TOKEN=self.csrf())
        self.assertEqual(response.status_code,200,response.content)
        self.token = response.json()['csrfToken']
        return response

    def write(self, method, path, payload=None):
        return getattr(self.client,method)(path,data=json.dumps(payload or {}),content_type='application/json',HTTP_X_CSRF_TOKEN=self.token)

    def create(self, **changes):
        data = copy.deepcopy(self.payload)
        data.update(changes)
        if data.get('collection') == 'daily' and 'publishedOn' not in changes:
            from django.utils import timezone
            data['publishedOn'] = str(timezone.localdate())
        return self.write('post','/api/workouts',data)

    def test_anonymous_access_denied_and_session_uncached(self):
        response = self.client.get('/api/session')
        self.assertIsNone(response.json()['user'])
        self.assertEqual(response['Cache-Control'],'no-store')
        for path in ['/api/workouts','/api/categories','/api/movements','/api/options']:
            response = self.client.get(path)
            self.assertEqual(response.status_code,401)
            self.assertEqual(response.json()['error']['code'],'not_authenticated')

    def test_csrf_login_rotation_email_and_logout(self):
        response = self.client.post('/api/login',data=json.dumps({'email':'admin@example.org','password':'test-password'}),content_type='application/json')
        self.assertEqual(response.status_code,403)
        self.assertEqual(response.json()['error']['code'],'csrf_failed')
        old = self.client.cookies.get('csrftoken').value if 'csrftoken' in self.client.cookies else None
        self.login('ADMIN@EXAMPLE.ORG')
        self.assertTrue(self.client.get('/api/session').json()['user']['isAdmin'])
        self.assertNotEqual(old,self.client.cookies['csrftoken'].value)
        self.assertEqual(self.client.post('/api/workouts',data=self.payload,content_type='application/json').status_code,403)
        response = self.write('post','/api/logout')
        self.assertEqual(response.status_code,204)
        self.assertEqual(response.content,b'')
        self.assertEqual(self.client.get('/api/workouts').status_code,401)

    def test_wrong_and_inactive_login(self):
        for password in ['wrong','test-password']:
            if password == 'test-password':
                self.admin.is_active=False
                self.admin.save()
            response = self.client.post('/api/login',data=json.dumps({'email':'admin@example.org','password':password}),content_type='application/json',HTTP_X_CSRF_TOKEN=self.csrf())
            self.assertEqual(response.status_code,401)
            self.assertEqual(response.json()['error']['code'],'invalid_credentials')

    def test_admin_crud_and_shared_reader_access(self):
        self.login()
        created = self.create()
        self.assertEqual(created.status_code,201,created.content)
        data = created.json()
        self.assertIsInstance(data['id'],str)
        self.assertEqual(data['publishedOn'],'')
        self.assertIsNone(data['duration'])
        path = '/api/workouts/'+data['id']
        response = self.write('patch',path,{'name':'Updated','gymTopics':['Toes-to-Bar','Rings'],'gymTypes':['Skill','Strength']})
        self.assertEqual(response.status_code,200,response.content)
        self.assertEqual(response.json()['description'],'Controlled practice')
        self.assertEqual(response.json()['gymTopics'],['Toes-to-Bar','Rings'])
        self.login('reader@example.org')
        self.assertEqual(self.client.get(path).json()['name'],'Updated')
        self.assertEqual(len(self.client.get('/api/workouts').json()['workouts']),1)
        self.assertFalse(self.client.get('/api/session').json()['user']['isAdmin'])
        for method,url,payload in [('post','/api/workouts',self.payload),('patch',path,{'name':'No'}),('delete',path,{})]:
            self.assertEqual(self.write(method,url,payload).status_code,403)
        self.login('staff@example.org')
        self.assertEqual(self.create().status_code,403)
        self.login()
        deleted = self.write('delete',path)
        self.assertEqual(deleted.status_code,204)
        self.assertEqual(deleted.content,b'')
        self.assertEqual(self.client.get(path).status_code,404)

    def test_workout_description_is_optional_and_persists_independently(self):
        self.login()
        original = self.create().json()
        self.assertEqual(original['workoutDescription'], '')
        cues = 'Unilateral upper-body pushing & core stability.\nKeep your midline tight to prevent rotation.'
        for collection in ['main', 'daily', 'gymnastics', 'barbell']:
            with self.subTest(collection=collection):
                created = self.create(collection=collection, category='Muscular Endurance',
                                      workoutDescription=cues, duration=15,
                                      gymTopics=[], gymTypes=['Conditioning'] if collection == 'gymnastics' else [],
                                      barbellTopics=[], barbellTypes=['Conditioning'] if collection == 'barbell' else [])
                self.assertEqual(created.status_code, 201, created.content)
                data = created.json()
                path = '/api/workouts/' + data['id']
                self.assertEqual(data['description'], 'Controlled practice')
                self.assertEqual(data['workoutDescription'], cues)
                self.assertEqual(self.client.get(path).json()['workoutDescription'], cues)
                # Older clients omit the optional field when changing a workout.
                response = self.write('patch', path, {'name': 'Updated workout'})
                self.assertEqual(response.json()['workoutDescription'], cues)
                self.assertEqual(self.write('patch', path, {'workoutDescription': ''}).json()['workoutDescription'], '')
        path = '/api/workouts/' + original['id']
        for value in [None, 42, [], 'x' * 5001]:
            response = self.write('patch', path, {'workoutDescription': value})
            self.assertEqual(response.status_code, 400, response.content)
            self.assertIn('workoutDescription', response.json()['error']['fields'])
        self.login('reader@example.org')
        self.assertEqual(self.client.get(path).json()['workoutDescription'], '')
        self.assertEqual(self.write('patch', path, {'workoutDescription': cues}).status_code, 403)

    def test_drafts_are_private_to_admins(self):
        from django.utils import timezone
        from workout_app.models import Favorite
        self.login()
        ready = self.create().json()
        draft = self.create(name='Private draft', status='Entwurf').json()
        draft_path = '/api/workouts/' + draft['id']
        self.assertEqual(len(self.client.get('/api/workouts').json()['workouts']), 2)
        self.assertEqual(self.client.get(draft_path).status_code, 200)
        Favorite.objects.create(user=self.reader, workout_id=draft['id'])
        for email in ['reader@example.org', 'staff@example.org']:
            self.login(email)
            self.assertEqual([w['id'] for w in self.client.get('/api/workouts').json()['workouts']], [ready['id']])
            self.assertEqual(self.client.get(draft_path).status_code, 404)
            self.assertNotIn(draft['id'], self.client.get('/api/favorites').json()['favorites'])
            self.assertEqual(self.write('put', '/api/favorites/' + draft['id'], {'favorite': True}).status_code, 404)
            response = self.write('post', '/api/logs', {'workoutId': draft['id'], 'performedOn': str(timezone.localdate()), 'result': '10:00'})
            self.assertEqual(response.status_code, 400)
            summary = self.client.get('/api/dashboard').json()['summary']
            self.assertEqual(summary['availableWorkouts'], 1)
            self.assertEqual(summary['favorites'], 0)
        self.login()
        self.write('patch', draft_path, {'status': 'Bereit'})
        self.login('reader@example.org')
        self.assertEqual(self.client.get(draft_path).status_code, 200)
        self.assertIn(draft['id'], self.client.get('/api/favorites').json()['favorites'])

    def test_catalogs_match_frontend(self):
        self.login('reader@example.org')
        self.assertEqual(len(self.client.get('/api/categories').json()['categories']),8)
        movements = self.client.get('/api/movements').json()['movements']
        self.assertEqual(len(movements),30)
        self.assertTrue(any(x['name']=='Rings' for x in movements))
        self.assertEqual(self.client.get('/api/options').json()['trainingTypes'],['Skill','Strength','Conditioning','Mixed'])
        focus = self.client.get('/api/options').json()['focusOptions']
        self.assertEqual(len(focus), len(set(focus)))
        for term in ['Accessory', 'Grip Bias', 'Barbell Cycling', 'Gymnastics']:
            self.assertIn(term, focus)

    def test_cross_domain_and_partial_validation(self):
        self.login()
        for changes in [{'gymTopics':['Snatch']},{'category':'Missing'},{'gymTypes':['Skill','Skill']}]:
            self.assertEqual(self.create(**changes).status_code,400,changes)
        response = self.create(barbellTopics=['Snatch'],barbellTypes=['Conditioning'])
        self.assertEqual(response.status_code,201,response.content)
        path = '/api/workouts/'+response.json()['id']
        self.assertEqual(self.write('patch',path,{'gymTypes':[]}).status_code,200)
        self.assertEqual(self.write('patch',path,{'gymTypes':['Strength']}).status_code,200)
        self.assertEqual(self.client.get(path).json()['barbellTypes'],['Conditioning'])

    def test_conditioning_movements_do_not_require_discipline_assignment(self):
        self.login()
        response = self.create(collection='main', category='Metabolic Conditioning', gymTopics=['Toes-to-Bar'], gymTypes=[], barbellTopics=['Snatch'], barbellTypes=[])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['gymTypes'], [])
        self.assertEqual(response.json()['barbellTypes'], [])
        self.assertEqual(response.json()['category'], 'Metabolic Conditioning')
        self.assertEqual(response.json()['gymTopics'], ['Toes-to-Bar'])
        self.assertEqual(self.write('patch', '/api/workouts/'+response.json()['id'], {'collection':'gymnastics'}).status_code, 200)

    def test_gymnastics_type_can_be_left_empty_or_cleared_in_any_general_collection(self):
        self.login()
        for collection in ['main','gymnastics','barbell','bodyweight']:
            with self.subTest(collection=collection):
                response = self.create(collection=collection, gymTypes=[], gymTopics=[],
                    barbellTypes=['Conditioning'] if collection == 'barbell' else [],
                    barbellTopics=[], equipment=['Floor'])
                self.assertEqual(response.status_code, 201, response.content)
                data = response.json()
                self.assertEqual(data['gymTypes'], [])
                path = '/api/workouts/'+data['id']
                assigned = self.write('patch',path,{'gymTypes':['Conditioning']})
                self.assertEqual(assigned.status_code, 200, assigned.content)
                cleared = self.write('patch',path,{'gymTypes':[]})
                self.assertEqual(cleared.status_code, 200, cleared.content)
                self.assertEqual(cleared.json()['gymTypes'], [])
                self.assertEqual(cleared.json()['name'], data['name'])
                self.assertEqual(cleared.json()['description'], data['description'])
                self.assertEqual(self.write('patch',path,{'notes':'Update without Gymnastics'}).status_code, 200)

    def test_field_validation(self):
        self.login()
        for changes in [{'name':123},{'equipment':[123]},{'duration':'10'},{'duration':True},{'duration':0},{'duration':1000},{'description':'  '},{'equipment':['']},{'tags':'test'},{'notes':'x'*5001},{'id':'forged'},{'favorite':True},{'isAdmin':True},{'publishedOn':'2026-02-30'}]:
            with self.subTest(changes=list(changes)):
                self.assertEqual(self.create(**changes).status_code,400)
        self.assertEqual(self.create(duration=10.5).status_code,201)

    def test_weekly_flexible_programming_and_transition(self):
        self.login()
        base = dict(collection='daily',gymTypes=[],gymTopics=[],duration=15,equipment=['Rower','DB'],publishedOn='2026-12-15')
        response = self.create(**base)
        self.assertEqual(response.status_code,201,response.content)
        for changes in [{'equipment':['Langhantel']},{'duration':9},{'duration':21},{'gymTypes':['Skill']},{'barbellTopics':['Snatch'],'barbellTypes':['Conditioning']}]:
            data = dict(base,**changes)
            self.assertEqual(self.create(**data).status_code,201,changes)
        self.assertEqual(self.create(**dict(base,duration=None,cap=20)).status_code,201)
        original = self.create().json()
        path = '/api/workouts/'+original['id']
        self.assertEqual(self.write('patch',path,{'collection':'daily','duration':15}).status_code,400)
        self.assertEqual(self.write('patch',path,base).status_code,200)

    def test_errors_json_and_no_put(self):
        self.login()
        path = '/api/workouts/'+self.create().json()['id']
        self.assertEqual(self.write('put',path,self.payload).status_code,405)
        self.assertEqual(self.client.get('/api/no-such-route').json()['error']['code'],'not_found')
        response = self.client.post('/api/workouts',data='{oops',content_type='application/json',HTTP_X_CSRF_TOKEN=self.token)
        self.assertEqual(response.status_code,400)
        self.assertIn('error',response.json())
        with patch('workout_app.api.views.Options.get',side_effect=RuntimeError('sensitive database details')):
            with self.assertLogs('core.api',level='ERROR'):
                response = self.client.get('/api/options')
        self.assertEqual(response.status_code,500)
        self.assertNotIn('sensitive',response.content.decode())

    def test_seeds_are_repeatable_without_overwriting(self):
        call_command('seed_workouts',stdout=StringIO())
        self.assertEqual(Workout.objects.count(),5)
        Workout.objects.filter(pk='seed-1').update(name='My edit')
        call_command('seed_workouts',stdout=StringIO())
        self.assertEqual(Workout.objects.count(),5)
        self.assertEqual(Workout.objects.get(pk='seed-1').name,'My edit')

    def test_account_creation_form_and_case_insensitive_uniqueness(self):
        from auth_app.admin import AccountCreationForm
        from django.db import IntegrityError, transaction
        form = AccountCreationForm(data={'email':'new@example.org','password1':'long-enough-random-123','password2':'long-enough-random-123'})
        self.assertTrue(form.is_valid(),form.errors)
        account = form.save()
        self.assertFalse(account.is_staff)
        self.assertFalse(account.is_superuser)
        with self.assertRaises(IntegrityError), transaction.atomic():
            get_user_model().objects.create_user('ADMIN@example.org','password')

    @override_settings(DEBUG=True)
    def test_local_frontend_only_serves_allowlisted_assets(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            (Path(directory)/'index.html').write_text('<h1>BYOND</h1>')
            (Path(directory)/'.env').write_text('private')
            with self.settings(FRONTEND_DIR=directory, ROOT_URLCONF='core.urls'):
                # URL module may have been imported before DEBUG was enabled.
                from core.frontend import frontend
                from django.http import Http404
                response = frontend(self.client.get('/api/session').wsgi_request)
                self.assertEqual(response.status_code,200)
                response.close()
                for name in ['.env','../core/settings.py','README.md']:
                    with self.assertRaises(Http404):
                        frontend(self.client.get('/api/session').wsgi_request, name)

    def test_unified_workout_types_and_formats(self):
        self.login()
        types = ['Skill','Strength','Power','Power Endurance','Muscular Endurance','Metabolic Conditioning','Endurance','Functional Bodybuilding']
        self.assertEqual([x['name'] for x in self.client.get('/api/categories').json()['categories']], types)
        for category in types:
            response = self.create(category=category)
            self.assertEqual(response.status_code,201,response.content)
            self.assertEqual(response.json()['category'],category)
        opts = self.client.get('/api/options').json()
        self.assertEqual(opts['workoutTypes'],types)
        self.assertIn('Tabata',opts['formats'])
        self.assertIn('Sets and Reps',opts['formats'])
        self.assertNotIn('Sonstiges',opts['formats'])
        self.assertEqual(len(opts['scoreOptions']),5)

    def test_rounds_are_required_for_rounds_for_time(self):
        self.login()
        for value in [None,0,1.5,True,'3',1001]:
            response = self.create(format='Rounds For Time',rounds=value)
            self.assertEqual(response.status_code,400,(value,response.content))
        response = self.create(format='Rounds For Time',rounds=5)
        self.assertEqual(response.status_code,201,response.content)
        path = '/api/workouts/'+response.json()['id']
        self.assertEqual(self.write('patch',path,{'name':'Retain rounds'}).json()['rounds'],5)
        self.assertIsNone(self.write('patch',path,{'format':'Tabata'}).json()['rounds'])

    def test_english_equipment_and_custom_score(self):
        self.login()
        response = self.create(category='Workout',equipment=['Langhantel','Sandbags','Yoke','D-Balls','Sled'],score='Total Reps (higher is better)')
        self.assertEqual(response.status_code,201,response.content)
        self.assertEqual(response.json()['equipment'],['Barbell','Sandbags','Yoke','D-Balls','Sled'])
        response = self.write('patch','/api/workouts/'+response.json()['id'],{'score':'Custom scoring rule'})
        self.assertEqual(response.json()['score'],'Custom scoring rule')

    def test_complete_equipment_catalog_and_legacy_names(self):
        self.login()
        groups = self.client.get('/api/options').json()['equipmentGroups']
        names = [name for values in groups.values() for name in values]
        required = ['Dumbbells','Kettlebells','Barbell','Box','Wall Ball','Rope','Resistance Bands','Ski Erg','Rower','Assault Runner','Air Bike (Echo / Assault Bike)','Sandbags','D-Balls','Sled','Low Bar','Rings','Dip Bars','Odd Objects']
        for name in required:
            self.assertIn(name,names)
        self.assertEqual(len(names),len(set(names)))
        self.assertFalse(any('Carry weights' in name for name in names))
        response = self.create(equipment=['Carry weights (unspecified)','Odd Objects','Air Runner','Skie Erg','Dip Barren'])
        self.assertEqual(response.status_code,201,response.content)
        self.assertEqual(response.json()['equipment'],['Odd Objects','Assault Runner','Ski Erg','Dip Bars'])

    def test_air_bike_aliases_are_one_equipment_and_movement(self):
        self.login()
        aliases = ['Fan Bike', 'Fan BIke', 'Air Bike', 'Echo Bike', 'Assault Bike', 'Air Bike (Echo / Assault Bike)']
        response = self.create(collection='erg', gymTopics=[], gymTypes=[], equipment=aliases, movements=aliases, description='12cal Fan Bike')
        self.assertEqual(response.status_code, 201, response.content)
        for field in ('equipment', 'movements'):
            self.assertEqual(response.json()[field], ['Air Bike (Echo / Assault Bike)'])
        self.assertEqual(response.json()['description'], '12cal Air Bike (Echo / Assault Bike)')
        names = self.client.get('/api/options').json()['equipmentGroups']['Cardio']
        for old in aliases[:-1]:
            self.assertNotIn(old, names)

    def test_amrap_and_emom_timing_roundtrip_and_validation(self):
        self.login()
        amrap = {'workSeconds': 120, 'sets': 6, 'restSeconds': 60}
        response = self.create(format='AMRAP', formatConfig=amrap)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['formatConfig'], amrap)
        self.assertEqual(Workout.objects.get(pk=response.json()['id']).prescription_snapshot(), "AMRAP 2' × 6 · Rest 1:00 between sets\n" + self.payload['description'])
        path = '/api/workouts/' + response.json()['id']
        self.assertEqual(self.write('patch', path, {'notes': 'Keep timing'}).json()['formatConfig'], amrap)
        emom = {'intervalSeconds': 150, 'totalSeconds': 1200}
        self.assertEqual(self.write('patch', path, {'format': 'EMOM', 'formatConfig': emom}).json()['formatConfig'], emom)
        for config in [[], None, {'intervalSeconds': True, 'totalSeconds': 1200}, {'intervalSeconds': 150, 'totalSeconds': 1000}, {'intervalSeconds': 0, 'totalSeconds': 1200}, {'intervalSeconds': 60}, {**emom, 'extra': 1}]:
            self.assertEqual(self.write('patch', path, {'formatConfig': config}).status_code, 400, config)
        self.assertEqual(self.write('patch', path, {'format': 'For Time'}).json()['formatConfig'], {})
        for config in [{**amrap, 'sets': 0}, {**amrap, 'sets': 1.5}, {**amrap, 'restSeconds': -1}, {**amrap, 'workSeconds': 0}, emom]:
            self.assertEqual(self.create(format='AMRAP', formatConfig=config).status_code, 400, config)
        # Unconfigured legacy records remain readable and editable without guessed timing.
        self.assertEqual(self.create(format='AMRAP').json()['formatConfig'], {})

    def test_amrap_snapshot_time_notation(self):
        for seconds, label in [(1320, "AMRAP 22'"), (150, "AMRAP 2:30'")]:
            workout = Workout(format='AMRAP', format_config={'workSeconds': seconds, 'sets': 1, 'restSeconds': 0}, description='Keep this workout')
            self.assertEqual(workout.prescription_snapshot(), label + '\nKeep this workout')
