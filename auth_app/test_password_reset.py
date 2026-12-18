import json
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

@override_settings(SECURE_SSL_REDIRECT=False, SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False,
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
    MAILERS={'default':{'BACKEND':'django.core.mail.backends.locmem.EmailBackend'}},
    DEFAULT_FROM_EMAIL='BYOND <support@example.org>', PASSWORD_RESET_EMAIL_READY=True,
    PASSWORD_RESET_BASE_URL='https://byond-workout.franziska-kalloch.de',PASSWORD_RESET_TIMEOUT=3600)
class PasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=get_user_model().objects.create_user('athlete@example.org','Old-Forest-837!')
        self.client=Client(enforce_csrf_checks=True)
        self.csrf=self.client.get('/api/session').json()['csrfToken']
        self.uid=urlsafe_base64_encode(force_bytes(self.user.pk))
        self.token=default_token_generator.make_token(self.user)

    def post(self,path,data,**extra):
        return self.client.post('/api/'+path,data=json.dumps(data),content_type='application/json',HTTP_X_CSRF_TOKEN=self.csrf,**extra)

    def confirm(self,**changes):
        return self.post('password-reset/confirm',dict(uid=self.uid,token=self.token,password='New-Forest-837!',passwordConfirm='New-Forest-837!',**changes))

    def test_request_sends_email_with_fixed_origin_and_fragment(self):
        response=self.post('password-reset',{'email':' ATHLETE@EXAMPLE.ORG '})
        self.assertEqual(response.status_code,202,response.content)
        self.assertEqual(response['Cache-Control'],'no-store')
        self.assertEqual(len(mail.outbox),1)
        message=mail.outbox[0]
        self.assertEqual(message.to,['athlete@example.org'])
        self.assertEqual(message.from_email,'BYOND <support@example.org>')
        self.assertIn('https://byond-workout.franziska-kalloch.de/#reset-password/'+self.uid+'/',message.body)
        self.assertIn('one hour',message.body)
        self.assertNotIn(self.uid+'/',response.content.decode())
        self.assertNotIn(self.token,response.content.decode())
        with self.settings(ALLOWED_HOSTS=['attacker.example']):
            self.post('password-reset',{'email':self.user.email},HTTP_HOST='attacker.example')
        self.assertNotIn('attacker.example',mail.outbox[-1].body)
        self.assertTrue(self.user.check_password('Old-Forest-837!'))

    def test_nonexistent_inactive_and_unusable_accounts_get_same_response(self):
        normal=self.post('password-reset',{'email':self.user.email}).json()
        inactive=get_user_model().objects.create_user('inactive@example.org','Safe-Password-837!',is_active=False)
        unusable=get_user_model().objects.create_user('unusable@example.org',None)
        for email in ['missing@example.org',inactive.email,unusable.email]:
            response=self.post('password-reset',{'email':email})
            self.assertEqual(response.status_code,202)
            self.assertEqual(response.json(),normal)
        self.assertEqual(len(mail.outbox),1)

    def test_reset_is_one_use_and_revokes_old_sessions(self):
        other=Client();other.force_login(self.user)
        self.assertEqual(other.get('/api/workouts').status_code,200)
        self.user.refresh_from_db();self.token=default_token_generator.make_token(self.user)
        self.assertEqual(self.post('password-reset/validate',{'uid':self.uid,'token':self.token}).json(),{'valid':True})
        response=self.confirm()
        self.assertEqual(response.status_code,200,response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('New-Forest-837!'))
        self.assertFalse(self.user.check_password('Old-Forest-837!'))
        self.assertEqual(self.confirm().status_code,400)
        self.assertEqual(self.post('password-reset/validate',{'uid':self.uid,'token':self.token}).status_code,400)
        self.assertEqual(other.get('/api/workouts').status_code,401)
        self.assertIsNone(self.client.get('/api/session').json()['user'])
        self.csrf=self.client.get('/api/session').json()['csrfToken']
        self.assertEqual(self.post('login',{'email':self.user.email,'password':'Old-Forest-837!'}).status_code,401)
        response=self.post('login',{'email':self.user.email,'password':'New-Forest-837!'})
        self.assertEqual(response.status_code,200)
        self.assertFalse(response.json()['user']['isAdmin'])

    def test_expired_modified_deleted_and_inactive_links_fail(self):
        now=default_token_generator._now()
        with patch.object(default_token_generator,'_now',return_value=now-timedelta(hours=2)):
            expired=default_token_generator.make_token(self.user)
        for uid,token in [(self.uid,expired),(self.uid,self.token+'x'),('not-a-user',self.token),('a'*101,self.token),(self.uid,'x'*101)]:
            response=self.post('password-reset/validate',{'uid':uid,'token':token})
            self.assertEqual(response.status_code,400)
            self.assertEqual(response.json()['error']['code'],'invalid_reset_link')
        self.user.is_active=False;self.user.save()
        self.assertEqual(self.confirm().status_code,400)
        self.user.delete()
        self.assertEqual(self.confirm().status_code,400)

    def test_password_validation_preserves_token_and_rejects_role_fields(self):
        for password,confirmation,field in [('short','short','password'),('123456789','123456789','password'),('password123','password123','password'),('Valid-Forest-837!','mismatch','passwordConfirm'),('x'*129,'x'*129,'password')]:
            response=self.post('password-reset/confirm',{'uid':self.uid,'token':self.token,'password':password,'passwordConfirm':confirmation})
            self.assertEqual(response.status_code,400,response.content)
            self.assertIn(field,response.json()['error']['fields'])
        response=self.post('password-reset/confirm',{'uid':self.uid,'token':self.token,'password':'New-Forest-837!','passwordConfirm':'New-Forest-837!','is_superuser':True})
        self.assertEqual(response.status_code,400)
        self.user.refresh_from_db();self.assertTrue(self.user.check_password('Old-Forest-837!'))
        self.assertTrue(default_token_generator.check_token(self.user,self.token))
        self.assertFalse(self.user.is_superuser)

    def test_csrf_json_and_field_validation(self):
        for route,data in [('password-reset',{'email':self.user.email}),('password-reset/validate',{'uid':self.uid,'token':self.token}),('password-reset/confirm',{'uid':self.uid,'token':self.token,'password':'New-Forest-837!','passwordConfirm':'New-Forest-837!'})]:
            response=self.client.post('/api/'+route,data=json.dumps(data),content_type='application/json')
            self.assertEqual(response.status_code,403)
            self.assertEqual(self.client.get('/api/'+route).status_code,405)
        for data in [{'email':'bad'},{'email':123},{'email':' '},{'email':self.user.email,'redirect':'https://evil.example'}]:
            cache.clear();self.assertEqual(self.post('password-reset',data).status_code,400)
        response=self.client.post('/api/password-reset',data='[]',content_type='application/json',HTTP_X_CSRF_TOKEN=self.csrf)
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.post('password-reset/confirm',{'uid':self.uid,'token':self.token}).status_code,400)

    def test_throttle_and_missing_mail_configuration(self):
        with self.settings(PASSWORD_RESET_EMAIL_READY=False):
            self.assertFalse(self.client.get('/api/session').json()['passwordResetAvailable'])
            response=self.post('password-reset',{'email':self.user.email})
            self.assertEqual(response.status_code,503)
        cache.clear()
        for unused in range(5):
            self.assertEqual(self.post('password-reset',{'email':'missing@example.org'}).status_code,202)
        response=self.post('password-reset',{'email':'missing@example.org'})
        self.assertEqual(response.status_code,429)
        self.assertIn('Retry-After',response)

    def test_mail_failure_does_not_disclose_email_or_token(self):
        with patch('auth_app.password_reset.send_mail',side_effect=RuntimeError('sensitive SMTP details')):
            with self.assertLogs('auth_app.password_reset',level='ERROR') as logs:
                response=self.post('password-reset',{'email':self.user.email})
        self.assertEqual(response.status_code,202)
        output=' '.join(logs.output)
        for private in [self.user.email,self.token,'sensitive SMTP details']:
            self.assertNotIn(private,output)
            self.assertNotIn(private,response.content.decode())
