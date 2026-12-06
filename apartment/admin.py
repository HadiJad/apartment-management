from django.contrib import admin
from django.db import models
from .models import Unit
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


from .models import Unit, Transaction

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
