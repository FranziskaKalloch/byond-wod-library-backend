"""Serve only public frontend assets during local Django development."""
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, Http404

ASSETS = {'index.html','app.js','style.css','config.js','api-client.js','server-ui.js','recovery-ui.js','dashboard-ui.js','knowledge-ui.js','athlete-ui.js','timer.js','sw.js','manifest.webmanifest','icons/icon.svg','icons/icon-192.png','icons/icon-512.png'}

def frontend(request, asset='index.html'):
    if not settings.DEBUG or asset not in ASSETS:
        raise Http404
    root = Path(settings.FRONTEND_DIR).resolve()
    target = (root / asset).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise Http404
    response = FileResponse(target.open('rb'))
    response['Cache-Control'] = 'no-cache'
    if asset == 'sw.js':
        response['Service-Worker-Allowed'] = '/'
    return response
