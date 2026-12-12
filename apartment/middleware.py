"""
IP-based default language middleware.

Project rules:

* Persian is the default language of the project.
* A visitor from Iran gets Persian on first open.
* A visitor from any other country gets English on first open.
* An explicit choice made with the language switcher (Django's language
  cookie) always wins and is never overridden.
* Detection is fully offline; see ``apartment.geoip``.
"""

from django.conf import settings
from django.utils import translation

from .geoip import is_iranian_request


class IPLanguageMiddleware:
    """Pick the initial language from the client IP when the user has not
    chosen one yet.

    This middleware must be listed **after** ``LocaleMiddleware`` so that its
    ``translation.activate()`` call overrides whatever ``Accept-Language`` or
    ``LANGUAGE_CODE`` produced before the view runs.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self._apply_language(request)
        return self.get_response(request)

    def _apply_language(self, request):
        if not getattr(settings, 'GEO_LANGUAGE_DETECTION', True):
            return

        # The language switcher stores the user's explicit choice in a cookie.
        # Never override a deliberate choice.
        if request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME):
            return

        language = 'fa' if is_iranian_request(request) else 'en'
        available = {code for code, _label in settings.LANGUAGES}
        if language not in available:
            return

        translation.activate(language)
        request.LANGUAGE_CODE = language
