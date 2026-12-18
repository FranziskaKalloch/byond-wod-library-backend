"""Email-based, expiring password recovery using Django's built-in tokens."""
import json
import logging
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.throttling import SimpleRateThrottle
from core.api import error

logger = logging.getLogger(__name__)
GENERIC_MESSAGE = 'If an active account exists for this email, you will receive a password reset link. Please also check your spam folder.'

class RecoveryThrottle(SimpleRateThrottle):
    scope = 'password_recovery'
    rate = '5/hour'
    def get_cache_key(self, request, view):
        return self.cache_format % {'scope':self.scope, 'ident':self.get_ident(request)}

class ResetTokenThrottle(RecoveryThrottle):
    scope = 'password_reset_token'
    rate = '30/min'


def read_request(request, allowed, throttle_class):
    if request.method != 'POST':
        return None, error('method_not_allowed', 'This method is not allowed.', 405)
    throttle = throttle_class()
    if not throttle.allow_request(request, None):
        response = error('throttled', 'Too many requests. Please try again later.', 429)
        response['Retry-After'] = str(max(1, int(throttle.wait() or 60)))
        return None, response
    if request.content_type != 'application/json':
        return None, error('unsupported_media_type', 'Please send JSON.', 415)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return None, error('validation_error', 'Invalid JSON.', 400)
    if not isinstance(data, dict):
        return None, error('validation_error', 'Expected a JSON object.', 400)
    fields = {key:['Unknown field.'] for key in set(data) - allowed}
    for key in allowed:
        if not isinstance(data.get(key), str) or not data[key]:
            fields[key] = ['This field is required.']
    if fields:
        return None, error('validation_error', 'Please check the highlighted fields.', 400, fields)
    return data, None


def token_user(uid, token, *, lock=False):
    if len(uid) > 100 or len(token) > 100:
        return None
    try:
        pk = urlsafe_base64_decode(uid).decode('utf-8')
        if not pk.isdecimal() or len(pk) > 20:
            return None
        queryset = get_user_model().objects
        if lock:
            queryset = queryset.select_for_update()
        user = queryset.filter(pk=pk, is_active=True).first()
    except (ValueError, OverflowError, UnicodeDecodeError):
        return None
    return user if user and user.has_usable_password() and default_token_generator.check_token(user, token) else None


def invalid_link():
    return error('invalid_reset_link', 'This password reset link is invalid or has expired. Please request a new link.', 400)


def password_reset_request(request):
    data, failure = read_request(request, {'email'}, RecoveryThrottle)
    if failure is not None:
        return failure
    try:
        email = forms.EmailField(max_length=254).clean(data['email']).lower()
    except ValidationError as exc:
        return error('validation_error', 'Please check the highlighted field.', 400, {'email':exc.messages})
    if not settings.PASSWORD_RESET_EMAIL_READY:
        return error('email_not_configured', 'Password reset email is not available yet. Please try again later.', 503)
    user = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
    if user and user.has_usable_password():
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        # A fixed configured origin prevents Host-header poisoning. Fragments stay out of server logs/referrers.
        link = f'{settings.PASSWORD_RESET_BASE_URL}/#reset-password/{uid}/{token}'
        message = (
            'BYOND Workout Library\n\n'
            'A password reset was requested for your account.\n\n'
            f'Choose a new password here:\n{link}\n\n'
            'This link expires in one hour and can only be used once.\n'
            'If you did not request this, you can ignore this email. Your password has not changed.\n'
        )
        try:
            send_mail('Reset your BYOND password', message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        except Exception:
            # Never log recipient addresses, reset links, credentials or SMTP exception details.
            logger.error('Password reset email delivery failed. Check the private mail configuration.')
    return JsonResponse({'message':GENERIC_MESSAGE}, status=202)


def password_reset_validate(request):
    data, failure = read_request(request, {'uid','token'}, ResetTokenThrottle)
    if failure is not None:
        return failure
    if not token_user(data['uid'], data['token']):
        return invalid_link()
    return JsonResponse({'valid':True})


def password_reset_confirm(request):
    data, failure = read_request(request, {'uid','token','password','passwordConfirm'}, ResetTokenThrottle)
    if failure is not None:
        return failure
    with transaction.atomic():
        user = token_user(data['uid'], data['token'], lock=True)
        if not user:
            return invalid_link()
        fields = {}
        for key in ('password','passwordConfirm'):
            if len(data[key]) > 128:
                fields[key] = ['Use no more than 128 characters.']
        if data['password'] != data['passwordConfirm']:
            fields['passwordConfirm'] = ['The passwords do not match.']
        if 'password' not in fields:
            try:
                validate_password(data['password'], user=user)
            except ValidationError as exc:
                fields['password'] = exc.messages
        if fields:
            return error('validation_error', 'Please check the highlighted fields.', 400, fields)
        user.set_password(data['password'])
        user.save(update_fields=['password'])
    # Django checks the password hash in every authenticated session; old sessions become invalid.
    if request.user.is_authenticated and request.user.pk == user.pk:
        logout(request)
    return JsonResponse({'message':'Your password has been updated. Please sign in with your new password.'})
