"""Views that serve the PWA manifest and service worker from the site root."""

from pathlib import Path

from django.http import HttpResponse
from django.views.decorators.http import require_GET

STATIC_ROOT_DIR = Path(__file__).resolve().parent / 'static' / 'apartment'


@require_GET
def service_worker(request):
    """Serve /sw.js so it can control the whole site scope."""
    content = (STATIC_ROOT_DIR / 'js' / 'sw.js').read_text(encoding='utf-8')
    response = HttpResponse(content, content_type='application/javascript; charset=utf-8')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return response


@require_GET
def pwa_manifest(request):
    """Serve the web app manifest with the correct media type."""
    content = (STATIC_ROOT_DIR / 'manifest.webmanifest').read_text(encoding='utf-8')
    response = HttpResponse(content, content_type='application/manifest+json; charset=utf-8')
    response['Cache-Control'] = 'no-cache'
    return response
