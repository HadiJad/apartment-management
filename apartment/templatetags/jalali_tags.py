from django import template
import jdatetime

register = template.Library()

@register.filter
def to_jalali(value):
    if not value:
        return ""
    # تبدیل تاریخ میلادی به شمسی
    return jdatetime.date.fromgregorian(date=value).strftime('%Y/%m/%d')