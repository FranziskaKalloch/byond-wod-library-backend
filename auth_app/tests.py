import json
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class RegistrationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get('/api/session').json()['csrfToken']
        self.data = {'email':'athlete@example.org', 'password':'Brooklyn-Forest-87!', 'passwordConfirm':'Brooklyn-Forest-87!'}

    def register(self, **changes):
        return self.client.post('/api/register', data=json.dumps(dict(self.data, **changes)), content_type='application/json', HTTP_X_CSRF_TOKEN=self.token)

    def test_registration_signs_in_normal_user_and_rotates_csrf(self):
        previous_cookie = self.client.cookies['csrftoken'].value
        response = self.register(email=' Athlete@Example.ORG ')
        self.assertEqual(response.status_code,201,response.content)
        user = get_user_model().objects.get()
        self.assertEqual(user.email,'athlete@example.org')
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password(self.data['password']))
        self.assertNotEqual(user.password,self.data['password'])
        self.assertFalse(response.json()['user']['isAdmin'])
        self.assertNotEqual(previous_cookie,self.client.cookies['csrftoken'].value)
        self.assertNotEqual(self.token,response.json()['csrfToken'])
        self.assertEqual(response['Cache-Control'],'no-store')
        self.assertNotIn(self.data['password'],response.content.decode())
        self.assertNotIn('password',response.json())
        self.assertEqual(self.client.get('/api/session').json()['user']['id'],user.pk)
        self.assertEqual(self.client.get('/api/workouts').status_code,200)
        self.assertEqual(self.client.get('/api/logs').json(),{'logs':[]})
        self.assertEqual(self.client.get('/api/favorites').json(),{'favorites':[]})
        self.assertEqual(self.client.post('/api/workouts',data='{}',content_type='application/json',HTTP_X_CSRF_TOKEN=response.json()['csrfToken']).status_code,403)
        token=response.json()['csrfToken']
        self.assertEqual(self.client.post('/api/logout',data='{}',content_type='application/json',HTTP_X_CSRF_TOKEN=token).status_code,204)
        self.token=self.client.get('/api/session').json()['csrfToken']
        response=self.client.post('/api/login',data=json.dumps({'email':'ATHLETE@example.org','password':self.data['password']}),content_type='application/json',HTTP_X_CSRF_TOKEN=self.token)
        self.assertEqual(response.status_code,200)

    def test_csrf_required_for_anonymous_signup(self):
        response=self.client.post('/api/register',data=json.dumps(self.data),content_type='application/json')
        self.assertEqual(response.status_code,403)
        self.assertEqual(response.json()['error']['code'],'csrf_failed')
        self.assertFalse(get_user_model().objects.exists())

    def test_email_password_and_confirmation_validation(self):
        for fields,expected in [({'email':'invalid'},'email'),({'email':' '},'email'),({'email':'a'*255+'@example.org'},'email'),({'password':'tiny','passwordConfirm':'tiny'},'password'),({'password':'123456789','passwordConfirm':'123456789'},'password'),({'password':'password123','passwordConfirm':'password123'},'password'),({'passwordConfirm':'different'},'passwordConfirm'),({'password':'x'*129,'passwordConfirm':'x'*129},'password'),({'password':True},'password'),({'email':None},'email')]:
            with self.subTest(fields=fields):
                cache.clear()
                response=self.register(**fields)
                self.assertEqual(response.status_code,400,response.content)
                self.assertIn(expected,response.json()['error']['fields'])
        self.assertFalse(get_user_model().objects.exists())

    def test_duplicate_email_is_case_insensitive(self):
        get_user_model().objects.create_user('athlete@example.org','Existing-pass-937')
        response=self.register(email='ATHLETE@EXAMPLE.ORG')
        self.assertEqual(response.status_code,400)
        self.assertIn('email',response.json()['error']['fields'])
        self.assertEqual(get_user_model().objects.count(),1)

    def test_cannot_assign_roles_or_replace_current_account(self):
        for field in ['is_superuser','is_staff','isAdmin','id','is_active']:
            response=self.register(**{field:True})
            self.assertEqual(response.status_code,400)
            self.assertIn(field,response.json()['error']['fields'])
        self.assertFalse(get_user_model().objects.exists())
        self.assertEqual(self.register().status_code,201)
        self.token=self.client.get('/api/session').json()['csrfToken']
        response=self.register(email='other@example.org')
        self.assertEqual(response.status_code,409)
        self.assertEqual(get_user_model().objects.count(),1)

    def test_invalid_json_and_methods(self):
        self.assertEqual(self.client.get('/api/register').status_code,405)
        for raw in ['{bad','[]','null']:
            response=self.client.post('/api/register',data=raw,content_type='application/json',HTTP_X_CSRF_TOKEN=self.token)
            self.assertEqual(response.status_code,400)
        self.assertEqual(self.client.post('/api/register',data='email=athlete',content_type='text/plain',HTTP_X_CSRF_TOKEN=self.token).status_code,415)
        self.assertEqual(self.register(passwordConfirm=None).status_code,400)

    def test_registration_throttle(self):
        for unused in range(10):
            self.assertEqual(self.register(email='invalid').status_code,400)
        response=self.register(email='invalid')
        self.assertEqual(response.status_code,429)
        self.assertGreaterEqual(int(response['Retry-After']),1)
        self.assertFalse(get_user_model().objects.exists())
