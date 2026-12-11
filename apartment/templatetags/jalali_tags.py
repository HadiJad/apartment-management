"""
قالب‌بندی تاریخ و اعداد بر اساس زبان فعال پروژه.

قواعد:

- زبان فارسی (fa):
    تاریخ‌ها به تقویم جلالی و با ارقام فارسی نمایش داده می‌شوند.
- زبان انگلیسی (en):
    تاریخ‌ها به تقویم میلادی و با ارقام لاتین نمایش داده می‌شوند.

استفاده در قالب‌ها:

    {% load jalali_tags %}
    {% local_date expense.date %}
    {{ transaction.transaction_time|local_time }}
    {{ transaction.amount|local_digits }}
"""

from django import template
from django.utils import translation

import jdatetime


register = template.Library()

_PERSIAN_DIGITS = str.maketrans(
    '0123456789',
    '۰۱۲۳۴۵۶۷۸۹',
)
_LATIN_DIGITS = str.maketrans(
    '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
    '01234567890123456789',
)


def is_persian():
    """آیا زبان فعال فارسی است؟"""
    return (translation.get_language() or 'fa').lower().startswith('fa')


def _to_persian_digits(value):
    return str(value).translate(_PERSIAN_DIGITS)


def to_latin_digits(value):
    return str(value).translate(_LATIN_DIGITS)


def _as_date(value):
    """تبدیل ورودی به date (میلادی) در صورت امکان."""
    if value is None or value == '':
        return None
    if hasattr(value, 'year') and hasattr(value, 'month') and hasattr(value, 'day'):
        return value
    return None


@register.filter
def to_jalali(value):
    """فیلتر سازگار با گذشته؛ خروجی بر اساس زبان فعال."""
    return format_date(value)


@register.simple_tag
def local_date(value, fmt=None):
    """نمایش تاریخ بر اساس تقویم و زبان فعال."""
    return format_date(value, fmt)


@register.simple_tag
def form_date(value):
    """
    مقدار مناسب برای فیلدهای تاریخ فرم.

    فارسی: 1405/03/12
    انگلیسی: 2026-06-02
    """
    date_value = _as_date(value)
    if date_value is None:
        return ''
    if is_persian():
        try:
            j_date = jdatetime.date.fromgregorian(date=date_value)
        except (ValueError, TypeError):
            return ''
        return _to_persian_digits(
            f'{j_date.year:04d}/{j_date.month:02d}/{j_date.day:02d}'
        )
    return f'{date_value.year:04d}-{date_value.month:02d}-{date_value.day:02d}'


_DJANGO_TIME_TOKENS = {
    'H': '%H',
    'G': '%H',
    'h': '%I',
    'g': '%I',
    'i': '%M',
    's': '%S',
    'A': '%p',
    'a': '%p',
}


def _time_format(fmt):
    """تبدیل قالب Django (H:i:s) به قالب strftime (%H:%M:%S)."""
    if '%' in fmt:
        return fmt
    return ''.join(_DJANGO_TIME_TOKENS.get(char, char) for char in fmt)


@register.filter
def local_time(value, fmt='H:i'):
    """نمایش ساعت بر اساس زبان فعال."""
    if value is None or value == '':
        return ''
    try:
        result = value.strftime(_time_format(fmt))
    except (AttributeError, ValueError):
        result = str(value)
    if is_persian():
        return _to_persian_digits(result)
    return to_latin_digits(result)


@register.filter
def local_intcomma(value):
    """
    نمایش عدد با جداکننده هزارگان و ارقام زبان فعال.

    فارسی: ۳۷٬۴۶۳٬۹۸۰
    انگلیسی: 37,463,980
    """
    if value is None or value == '':
        return value
    try:
        number = int(round(float(value)))
        grouped = f'{number:,}'
    except (TypeError, ValueError, OverflowError):
        return value
    if is_persian():
        return _to_persian_digits(grouped).replace(',', '٬')
    return grouped


@register.filter
def local_digits(value):
    """تبدیل ارقام به ارقام فارسی در حالت فارسی."""
    if value is None:
        return value
    if is_persian():
        return _to_persian_digits(value)
    return to_latin_digits(value)


@register.filter
def latin_digits(value):
    """همیشه ارقام لاتین (برای مقادیر فنی مثل شماره کارت)."""
    if value is None:
        return value
    return to_latin_digits(value)


def format_date(value, fmt=None):
    """پیاده‌سازی مشترک نمایش تاریخ."""
    date_value = _as_date(value)
    if date_value is None:
        return value if value is not None else ''

    if is_persian():
        try:
            j_date = jdatetime.date.fromgregorian(date=date_value)
        except (ValueError, TypeError):
            return ''
        pattern = fmt or '%Y/%m/%d'
        return _to_persian_digits(j_date.strftime(pattern))

    pattern = fmt or '%Y-%m-%d'
    return date_value.strftime(pattern)
