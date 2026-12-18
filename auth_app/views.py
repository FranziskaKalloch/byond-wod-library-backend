import json
from django.conf import settings
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework.throttling import SimpleRateThrottle
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse, HttpResponse
from django.middleware.csrf import get_token
from core.api import error

def session_data(request):
    user = request.user
    return {'user': {'id':user.pk,'email':user.email,'isAdmin':bool(user.is_active and user.is_superuser)} if user.is_authenticated else None, 'csrfToken':get_token(request), 'passwordResetAvailable':settings.PASSWORD_RESET_EMAIL_READY}

def session_view(request):
    if request.method != 'GET':
        return error('method_not_allowed','This method is not allowed.',405)
    return JsonResponse(session_data(request))

def login_view(request):
    if request.method != 'POST':
        return error('method_not_allowed','This method is not allowed.',405)
    if request.content_type != 'application/json':
        return error('unsupported_media_type','Please send JSON.',415)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return error('validation_error','Invalid JSON.',400)
    if not isinstance(data,dict) or set(data) != {'email','password'} or not all(isinstance(data[k],str) and data[k] for k in ('email','password')):
        return error('validation_error','Email and password are required.',400)
    if len(data['email']) > 254 or len(data['password']) > 4096:
        return error('invalid_credentials','Email or password is incorrect.',401)
    user = authenticate(request, email=data['email'].strip().lower(), password=data['password'])
    if user is None:
        return error('invalid_credentials','Email or password is incorrect.',401)
    login(request,user)
    return JsonResponse(session_data(request))

def logout_view(request):
    if request.method != 'POST':
        return error('method_not_allowed','This method is not allowed.',405)
    if not request.user.is_authenticated:
        return error('not_authenticated','Please sign in.',401)
    logout(request)
    return HttpResponse(status=204)



class RegistrationThrottle(SimpleRateThrottle):
    scope = 'registration'
    rate = '10/min'
    def get_cache_key(self, request, view):
        return self.cache_format % {'scope':self.scope, 'ident':self.get_ident(request)}


def register_view(request):
    """Create a normal athlete account and sign it in; never accept role fields."""
    if request.method != 'POST':
        return error('method_not_allowed', 'This method is not allowed.', 405)
    if request.user.is_authenticated:
        return error('already_authenticated', 'You are already signed in.', 409)
    throttle = RegistrationThrottle()
    if not throttle.allow_request(request, None):
        response = error('throttled', 'Too many registration attempts. Please try again in a minute.', 429)
        response['Retry-After'] = str(max(1, int(throttle.wait() or 60)))
        return response
    if request.content_type != 'application/json':
        return error('unsupported_media_type', 'Please send JSON.', 415)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return error('validation_error', 'Invalid JSON.', 400)
    if not isinstance(data, dict):
        return error('validation_error', 'Expected a JSON object.', 400)
    allowed = {'email', 'password', 'passwordConfirm'}
    fields = {key:['Unknown field.'] for key in set(data) - allowed}
    for key in allowed:
        if not isinstance(data.get(key), str) or not data[key]:
            fields[key] = ['This field is required.']
    email = ''
    if 'email' not in fields:
        try:
            email = forms.EmailField(max_length=254).clean(data['email']).lower()
        except ValidationError as exc:
            fields['email'] = exc.messages
    for key in ('password', 'passwordConfirm'):
        if key not in fields and len(data[key]) > 128:
            fields[key] = ['Use no more than 128 characters.']
    User = get_user_model()
    if email and User.objects.filter(email__iexact=email).exists():
        fields['email'] = ['An account with this email already exists. Please sign in.']
    if 'password' not in fields:
        try:
            validate_password(data['password'], user=User(email=email))
        except ValidationError as exc:
            fields['password'] = exc.messages
    if not fields.get('passwordConfirm') and data.get('password') != data['passwordConfirm']:
        fields['passwordConfirm'] = ['The passwords do not match.']
    if fields:
        return error('validation_error', 'Please check the highlighted fields.', 400, fields)
    try:
        with transaction.atomic():
            user = User.objects.create_user(email=email, password=data['password'], is_staff=False, is_superuser=False, is_active=True)
    except IntegrityError:
        return error('validation_error', 'Please check the highlighted fields.', 400,
                     {'email':['An account with this email already exists. Please sign in.']})
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    return JsonResponse(session_data(request), status=201)
