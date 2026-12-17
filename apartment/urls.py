from django.urls import path
from . import views
from .pwa import pwa_manifest, service_worker
from django.contrib.auth import views as auth_views
from .views import PasswordChangeView

app_name = 'apartment'

urlpatterns = [

    # ============================================================
    # Authentication
    # ============================================================

    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ============================================================
    # Home
    # ============================================================

    path('', views.home, name='home'),

    # ============================================================
    # PWA (manifest + service worker at site root)
    # ============================================================

    path('sw.js', service_worker, name='service_worker'),
    path('manifest.webmanifest', pwa_manifest, name='pwa_manifest'),

    # ============================================================
    # Units
    # ============================================================

    path('units/', views.unit_list_view, name='unit_list'),
    path('units/create/', views.unit_create_view, name='unit_create'),
    path('units/<int:pk>/edit/', views.unit_update_view, name='unit_update'),
    path('units/<int:pk>/delete/', views.unit_delete_view, name='unit_delete'),

    # ============================================================
    # Transactions
    # ============================================================

    path(
        'transactions/',
        views.transaction_list,
        name='transaction_list'
    ),

    path(
        'transactions/create/',
        views.transaction_create,
        name='transaction_create'
    ),

    # ============================================================
    # AJAX - Transaction Card Numbers
    # شماره کارت‌های قبلی یک واحد
    # ============================================================

    path(
        'transactions/api/card-numbers/',
        views.transaction_card_numbers_api,
        name='transaction_card_numbers_api'
    ),

    path(
        'transactions/<int:pk>/edit/',
        views.transaction_update,
        name='transaction_update'
    ),

    path(
        'transactions/<int:pk>/delete/',
        views.transaction_delete,
        name='transaction_delete'
    ),

    # ============================================================
    # AJAX - Unit Card
    # ============================================================

    path(
        'ajax/unit-card/<int:unit_id>/',
        views.get_unit_card,
        name='get_unit_card'
    ),

    # ============================================================
    # AJAX - Transaction Create
    # دریافت هزینه‌های بدهکار یک واحد
    # ============================================================

    path(
    	'transaction-debts/',
    	views.transaction_debts_api,
    	name='transaction_debts_api',
    ),

    # ============================================================
    # Building Expenses
    # ============================================================

    path(
        'expenses/',
        views.expense_list,
        name='expense_list'
    ),

    path(
        'expenses/create/',
        views.add_building_expense,
        name='expense_create'
    ),

    path(
        'expenses/edit/<int:pk>/',
        views.expense_edit,
        name='expense_edit'
    ),

    path(
        'expenses/delete/<int:pk>/',
        views.expense_delete,
        name='expense_delete'
    ),

    # ============================================================
    # Unpaid Reports
    # ============================================================

    path(
        'reports/unpaid/',
        views.unpaid_reports_view,
        name='unpaid_report'
    ),

    path(
        'ajax/unpaid-detail/',
        views.unpaid_detail_api,
        name='unpaid_detail_api'
    ),

    # ============================================================
    # Expense Distribution
    # ============================================================

    path(
        'expenses/<int:expense_id>/distribution/',
        views.expense_distribution_detail,
        name='expense_distribution'
    ),

    # ============================================================
    # Password Change
    # ============================================================

    path(
        'password-change/',
        PasswordChangeView.as_view(),
        name='password_change'
    ),

    path(
        'password-change/done/',
        auth_views.PasswordChangeDoneView.as_view(
            template_name='apartment/password_change_done.html'
        ),
        name='password_change_done'
    ),
    
    # ============================================================
    # ثبت دستی به جدول
    # ============================================================
    

    path(
    	'transaction-allocation/',
	    views.transaction_allocation_view,
	    name='transaction_allocation'
    ),
    path('api/debts/', views.transaction_debts_api, name='transaction_debts_api'),

    path('monthly-charges/create/', views.create_monthly_charges, name='create_monthly_charges'),
    path('monthly-charges/', views.monthly_charge_list, name='monthly_charge_list'),
    path('monthly-charges/delete/<int:pk>/', views.monthly_charge_delete, name='monthly_charge_delete'),

    # ============================================================
    # تنظیمات سایت
    # ============================================================

    path(
        'settings/',
        views.site_settings_view,
        name='site_settings'
    ),

]



