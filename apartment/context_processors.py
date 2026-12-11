"""
Context processorهای سراسری پروژه.

این فایل اطلاعات مشترک مورد نیاز همه قالب‌ها را فراهم می‌کند:

- settings سایت (SiteSettings)
- زبان فعال و جهت متن (RTL / LTR)
- نمایش یا عدم نمایش آیکن انتخاب زبان
"""

from django.utils import translation


LANGUAGE_META = {
    'fa': {
        'code': 'fa',
        'label': 'فارسی',
        'label_en': 'Persian',
        'short': 'FA',
        'flag': 'apartment/img/flag-ir.svg',
        'dir': 'rtl',
        'calendar': 'jalali',
    },
    'en': {
        'code': 'en',
        'label': 'English',
        'label_en': 'English',
        'short': 'EN',
        'flag': 'apartment/img/flag-gb.svg',
        'dir': 'ltr',
        'calendar': 'gregorian',
    },
}


def _get_site_settings():
    """دریافت تنظیمات سایت با تحمل خطا (قبل از اجرای migrate)."""
    try:
        from .models import SiteSettings
        return SiteSettings.get_solo()
    except Exception:
        return None


def site_settings(request):
    language_code = (translation.get_language() or 'fa').lower()
    if language_code not in LANGUAGE_META:
        language_code = 'fa'

    meta = LANGUAGE_META[language_code]
    settings_obj = _get_site_settings()

    # مدیران همیشه آیکن زبان را می‌بینند تا بتوانند تنظیمات را
    # بررسی کنند؛ سایر کاربران فقط در صورت فعال بودن گزینه.
    is_staff = bool(
        getattr(request, 'user', None)
        and request.user.is_authenticated
        and request.user.is_staff
    )
    enabled = bool(
        settings_obj and settings_obj.show_language_switcher
    )

    return {
        'site_settings': settings_obj,
        'show_language_switcher': enabled or is_staff,
        'language_switcher_enabled': enabled,
        'current_language': language_code,
        'current_language_meta': meta,
        'is_rtl': meta['dir'] == 'rtl',
        'active_calendar': meta['calendar'],
        'language_options': [
            LANGUAGE_META['fa'],
            LANGUAGE_META['en'],
        ],
    }
