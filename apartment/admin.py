from django.contrib import admin
from django.db import models

from .models import SiteSettings, Transaction, Unit
from .widgets import PersianTimeWidget


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = (
        'unit_number',
        'first_name',
        'last_name',
        'resident_type',
        'mobile',
        'area'
    )

    list_filter = (
        'resident_type',
    )

    search_fields = (
        'unit_number',
        'first_name',
        'last_name',
        'mobile',
    )

    ordering = ('unit_number',)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'unit',
        'transaction_type',
        'amount',
        'transaction_date'
    )
    list_filter = ('transaction_type', 'transaction_date')
    search_fields = ('unit__unit_number', 'card_number')

    formfield_overrides = {
        models.TimeField: {'widget': PersianTimeWidget},
    }


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """
    تنظیمات سراسری سایت.

    فقط یک رکورد وجود دارد و امکان افزودن رکورد جدید وجود ندارد.
    """

    list_display = ('show_language_switcher', 'updated_at')

    fieldsets = (
        (
            'زبان و تقویم',
            {
                'fields': ('show_language_switcher',),
                'description': (
                    'با فعال کردن این گزینه، آیکن انتخاب زبان (فارسی/انگلیسی) '
                    'برای همه کاربران نمایش داده می‌شود. در حالت غیرفعال فقط '
                    'مدیران آن را می‌بینند.'
                ),
            },
        ),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
