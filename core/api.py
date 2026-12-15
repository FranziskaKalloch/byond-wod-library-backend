import logging
from django.http import JsonResponse
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied

logger = logging.getLogger(__name__)

def error(code, message, status, fields=None):
    payload = {'error': {'code': code, 'message': message}}
    if fields is not None:
        payload['error']['fields'] = fields
    return JsonResponse(payload, status=status, json_dumps_params={'ensure_ascii':False, 'indent':2})

class LibrarySessionAuthentication(SessionAuthentication):
    def authenticate_header(self, request):
        return 'Session'

    def enforce_csrf(self, request):
        try:
            super().enforce_csrf(request)
        except PermissionDenied as exc:
            exc.library_csrf = True
            raise

def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler
    response = exception_handler(exc, context)
    if response is None:
        logger.exception('Unhandled library API error')
        return error('server_error', 'Ein interner Serverfehler ist aufgetreten.', 500)
    status = response.status_code
    codes = {400:'validation_error',401:'not_authenticated',403:'permission_denied',404:'not_found',405:'method_not_allowed',415:'unsupported_media_type',429:'throttled'}
    code = 'csrf_failed' if getattr(exc, 'library_csrf', False) else codes.get(status,'request_error')
    message = {400:'Bitte überprüfe deine Angaben.',401:'Bitte melde dich an.',403:'Keine Berechtigung für diese Aktion.',404:'Eintrag nicht vorhanden.',405:'Diese Methode ist nicht vorgesehen.'}.get(status, 'Die Anfrage konnte nicht verarbeitet werden.')
    result = error(code, message, status, response.data if status == 400 else None)
    for key, value in response.items():
        if key.lower() not in ('content-type', 'content-length'):
            result[key] = value
    return result

def csrf_failure(request, reason=''):
    return error('csrf_failed', 'Die Sicherheitsprüfung ist fehlgeschlagen. Bitte lade die Sitzung neu.', 403)

def not_found(request, *args, **kwargs):
    return error('not_found', 'Endpunkt nicht vorhanden.', 404)

class ApiResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        try:
            response = self.get_response(request)
        except Exception:
            if not request.path.startswith('/api/'):
                raise
            logger.exception('Unhandled API error')
            response = error('server_error', 'Ein interner Serverfehler ist aufgetreten.', 500)
        if request.path.startswith('/api/'):
            if response.status_code >= 400 and not response.get('Content-Type','').startswith('application/json'):
                response = error('server_error' if response.status_code >= 500 else 'request_error', 'Die Anfrage konnte nicht verarbeitet werden.', response.status_code)
            response['Cache-Control'] = 'no-store'
            if response.get('Content-Type','').startswith('application/json'):
                response['Content-Type'] = 'application/json; charset=utf-8'
        return response
