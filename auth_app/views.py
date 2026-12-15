import json
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse, HttpResponse
from django.middleware.csrf import get_token
from core.api import error

def session_data(request):
    user = request.user
    return {'user': {'id':user.pk,'email':user.email,'isAdmin':bool(user.is_active and user.is_superuser)} if user.is_authenticated else None, 'csrfToken':get_token(request)}

def session_view(request):
    if request.method != 'GET':
        return error('method_not_allowed','Diese Methode ist nicht vorgesehen.',405)
    return JsonResponse(session_data(request))

def login_view(request):
    if request.method != 'POST':
        return error('method_not_allowed','Diese Methode ist nicht vorgesehen.',405)
    if request.content_type != 'application/json':
        return error('unsupported_media_type','Bitte JSON senden.',415)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return error('validation_error','Ungültiges JSON.',400)
    if not isinstance(data,dict) or set(data) != {'email','password'} or not all(isinstance(data[k],str) and data[k] for k in ('email','password')):
        return error('validation_error','E-Mail und Passwort sind erforderlich.',400)
    if len(data['email']) > 254 or len(data['password']) > 4096:
        return error('invalid_credentials','E-Mail oder Passwort ist falsch.',401)
    user = authenticate(request, email=data['email'].strip().lower(), password=data['password'])
    if user is None:
        return error('invalid_credentials','E-Mail oder Passwort ist falsch.',401)
    login(request,user)
    return JsonResponse(session_data(request))

def logout_view(request):
    if request.method != 'POST':
        return error('method_not_allowed','Diese Methode ist nicht vorgesehen.',405)
    if not request.user.is_authenticated:
        return error('not_authenticated','Bitte melde dich an.',401)
    logout(request)
    return HttpResponse(status=204)
