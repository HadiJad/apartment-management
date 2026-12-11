from django.shortcuts import render, redirect, get_object_or_404
from .models import (
    Unit,
    Transaction,
    BuildingExpense,
    UnitMonthlyCharge,
    UnitExpenseShare,
    SiteSettings,
)
import jdatetime
from django.db import transaction as db_transaction
from django.db.models import Count, Sum
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.contrib import messages
from dateutil.relativedelta import relativedelta
from django.urls import reverse_lazy
from django.contrib.auth.views import PasswordChangeView
from .debt_calculator import calculate_unit_debts
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.urls import reverse
# تابع تبدیل ارقام فارسی و عربی به انگلیسی (قرارگیری در بالای فایل views.py)
def clean_persian_numbers(text):
    if not text: 
        return text
    table = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    return str(text).translate(table)


def parse_input_date(value, default=None):
    """
    تبدیل ورودی تاریخ فرم به تاریخ میلادی.

    ورودی می‌تواند یکی از موارد زیر باشد:

    - تاریخ جلالی: 1405/03/12 یا ۱۴۰۵/۰۳/۱۲
    - تاریخ میلادی: 2026-06-02 یا 2026/06/02

    تشخیص بر اساس سال انجام می‌شود:
    سال کمتر از ۱۷۰۰ => جلالی، در غیر این صورت میلادی.
    """
    if value is None:
        return default
    if hasattr(value, 'year') and hasattr(value, 'month') and hasattr(value, 'day'):
        if hasattr(value, 'date'):
            try:
                return value.date()
            except Exception:
                pass
        return value

    text = clean_persian_numbers(str(value)).strip()
    if not text:
        return default

    text = text.replace('-', '/').replace('.', '/')
    parts = [part for part in text.split('/') if part.strip()]
    if len(parts) != 3:
        return default

    try:
        year, month, day = (int(part) for part in parts)
    except (TypeError, ValueError):
        return default

    try:
        if year < 1700:
            return jdatetime.date(year, month, day).togregorian()
        from datetime import date as _date
        return _date(year, month, day)
    except (ValueError, TypeError):
        return default


def localized_date_string(value, fmt_fa='%Y/%m/%d', fmt_en='%Y-%m-%d'):
    """قالب‌بندی تاریخ برای خروجی‌های JSON بر اساس زبان فعال."""
    if not value:
        return ''
    language = (translation.get_language() or 'fa').lower()
    if language.startswith('fa'):
        try:
            formatted = jdatetime.date.fromgregorian(date=value).strftime(fmt_fa)
        except (ValueError, TypeError):
            return ''
        return formatted.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
    try:
        return value.strftime(fmt_en)
    except (AttributeError, ValueError):
        return ''


def localized_number(value):
    """نمایش عدد با جداکننده هزارگان و ارقام مناسب زبان فعال."""
    language = (translation.get_language() or 'fa').lower()
    try:
        number = int(value or 0)
    except (TypeError, ValueError):
        number = 0
    formatted = f"{number:,}"
    if language.startswith('fa'):
        return formatted.replace(',', '٬').translate(
            str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
        )
    return formatted


def to_persian_digits(value):
    """تبدیل ارقام لاتین به فارسی برای نمایش در پیام‌ها."""
    if value is None:
        return ''
    return str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def format_rial_fa(value):
    """قالب‌بندی مبلغ ریالی با جداکننده هزارگان و ارقام فارسی."""
    try:
        number = int(value or 0)
    except (TypeError, ValueError):
        number = 0
    return to_persian_digits(f'{number:,}'.replace(',', '٬'))


def _parse_group_shared_fields(request):
    """دریافت و اعتبارسنجی فیلدهای مشترک پرداخت گروهی."""
    card_number = clean_persian_numbers(
        (request.POST.get('card_number') or '').strip()
    ).replace(' ', '').replace('-', '')
    transaction_date = (request.POST.get('transaction_date') or '').strip()
    transaction_time = (request.POST.get('transaction_time') or '').strip()
    tracking_code_raw = (request.POST.get('tracking_code') or '').strip()
    sms_text = (request.POST.get('sms_text') or '').strip()
    receipt_image = request.FILES.get('receipt_image')

    if not card_number:
        return None, 'شماره کارت واریزی را وارد کنید.'
    if not transaction_date:
        return None, 'تاریخ واریز (شمسی) را وارد کنید.'
    if not transaction_time:
        return None, 'ساعت پرداخت را وارد کنید.'
    if not tracking_code_raw:
        return None, 'شماره پیگیری بانکی را وارد کنید.'
    if not receipt_image:
        return None, 'تصویر رسید بانکی را انتخاب کنید.'

    cleaned_tracking = clean_persian_numbers(tracking_code_raw).strip()
    if not cleaned_tracking.isdigit():
        return None, 'شماره پیگیری بانکی معتبر نیست.'
    clean_tracking_code = int(cleaned_tracking)

    gregorian_date = parse_input_date(transaction_date)
    if gregorian_date is None:
        return None, 'تاریخ تراکنش معتبر نیست.'

    return {
        'card_number': card_number,
        'transaction_date': gregorian_date,
        'transaction_time': transaction_time,
        'tracking_code': clean_tracking_code,
        'sms_text': sms_text,
        'receipt_image': receipt_image,
    }, None


def _build_group_sms_text(debt, total_amount, user_sms_text=''):
    """ساخت متن پیامک/توضیحات اختصاصی هر رکورد در پرداخت گروهی."""
    if debt['kind'] == 'expense':
        prefix = f"پرداخت هزینه {to_persian_digits(debt['title'])}"
        when = ''
        if debt['time_display'] and debt['jalali_date']:
            when = (
                f" {to_persian_digits(debt['time_display'])}"
                f" {to_persian_digits(debt['jalali_date'])}"
            )
        elif debt['jalali_date']:
            when = f" {to_persian_digits(debt['jalali_date'])}"
    else:
        prefix = f"پرداخت {to_persian_digits(debt['title'])}"
        when = (
            f" {to_persian_digits(debt['jalali_date'])}"
            if debt['jalali_date']
            else ''
        )

    note = (
        f"{prefix}{when} | مانده: {format_rial_fa(debt['amount'])} ریال "
        f"بصورت یکجا با تراکنش کلی جمع کل بدهی جاری "
        f"{format_rial_fa(total_amount)} ریال"
    )
    if user_sms_text:
        return f"{user_sms_text}\n{note}"
    return note


def _create_group_payment(request, selected_unit, debt_type):
    """ثبت پرداخت گروهی؛ برای هر بدهی باز یک رکورد جداگانه ایجاد می‌شود."""
    debts = []

    if debt_type == 'expense_share':
        label = 'جمع کل بدهی(هزینه)'
        expense_shares = (
            UnitExpenseShare.objects
            .filter(unit=selected_unit)
            .select_related('expense')
            .prefetch_related('transactions')
            .order_by('expense__date', 'expense__time', 'expense__id')
        )
        for expense_share in expense_shares:
            expense = expense_share.expense
            if expense.split_method == 'direct':
                continue
            share_amount = int(expense_share.share_amount or 0)
            if share_amount <= 0:
                continue
            paid_amount = int(
                expense_share.transactions
                .aggregate(total=Sum('amount'))
                .get('total') or 0
            )
            remaining_amount = max(0, share_amount - paid_amount)
            if remaining_amount <= 0:
                continue
            title = (
                expense.title.strip()
                if expense.title and expense.title.strip()
                else expense.get_expense_type_display()
            )
            debts.append({
                'kind': 'expense',
                'expense_share': expense_share,
                'monthly_charge': None,
                'amount': remaining_amount,
                'title': title,
                'transaction_type': expense.expense_type,
                'jalali_date': (
                    jdatetime.date.fromgregorian(date=expense.date)
                    .strftime('%Y/%m/%d')
                    if expense.date else ''
                ),
                'date_display': localized_date_string(expense.date),
                'time_display': (
                    expense.time.strftime('%H:%M:%S')
                    if expense.time else ''
                ),
            })
    elif debt_type == 'monthly_charge':
        label = 'جمع کل بدهی(شارژ)'
        monthly_charges = (
            UnitMonthlyCharge.objects
            .filter(unit=selected_unit)
            .prefetch_related('transactions')
            .order_by('charge_date', 'id')
        )
        for monthly_charge in monthly_charges:
            charge_amount = int(monthly_charge.amount or 0)
            if charge_amount <= 0:
                continue
            paid_amount = int(
                monthly_charge.transactions
                .aggregate(total=Sum('amount'))
                .get('total') or 0
            )
            remaining_amount = max(0, charge_amount - paid_amount)
            if remaining_amount <= 0:
                continue
            debts.append({
                'kind': 'charge',
                'expense_share': None,
                'monthly_charge': monthly_charge,
                'amount': remaining_amount,
                'title': monthly_charge.title,
                'transaction_type': 'charge',
                'jalali_date': (
                    jdatetime.date.fromgregorian(
                        date=monthly_charge.charge_date
                    ).strftime('%Y/%m/%d')
                    if monthly_charge.charge_date else ''
                ),
                'date_display': localized_date_string(
                    monthly_charge.charge_date
                ),
                'time_display': '',
            })
    else:
        messages.error(request, 'نوع بدهی انتخاب شده معتبر نیست.')
        return redirect('apartment:transaction_create')

    if not debts:
        messages.error(
            request,
            'هیچ بدهی بازی برای پرداخت گروهی وجود ندارد.'
        )
        return redirect('apartment:transaction_create')

    total_remaining = sum(debt['amount'] for debt in debts)

    # --------------------------------------------------------
    # مبلغ پرداختی
    # --------------------------------------------------------
    amount_raw = request.POST.get('amount', '0')
    cleaned_amount_str = (
        clean_persian_numbers(amount_raw)
        .replace(',', '')
        .replace('٬', '')
        .replace(' ', '')
        .strip()
    )
    if not cleaned_amount_str.isdigit():
        messages.error(request, 'مبلغ پرداخت معتبر نیست.')
        return redirect('apartment:transaction_create')

    clean_amount = int(cleaned_amount_str)
    if clean_amount <= 0:
        messages.error(request, 'مبلغ پرداخت باید بزرگ‌تر از صفر باشد.')
        return redirect('apartment:transaction_create')

    if clean_amount > total_remaining:
        messages.error(
            request,
            (
                'مبلغ پرداخت نمی‌تواند بیشتر از جمع کل بدهی باشد. '
                f'جمع کل بدهی: {format_rial_fa(total_remaining)} ریال'
            )
        )
        return redirect('apartment:transaction_create')

    if clean_amount != total_remaining:
        messages.error(
            request,
            (
                'برای پرداخت گروهی، مبلغ پرداختی باید دقیقاً برابر با '
                f'«{label}» باشد. جمع کل بدهی: {format_rial_fa(total_remaining)} ریال'
            )
        )
        return redirect('apartment:transaction_create')

    # --------------------------------------------------------
    # فیلدهای مشترک همه رکوردها
    # --------------------------------------------------------
    shared_fields, error_message = _parse_group_shared_fields(request)
    if error_message:
        messages.error(request, error_message)
        return redirect('apartment:transaction_create')

    # --------------------------------------------------------
    # جلوگیری از ثبت تکراری
    # --------------------------------------------------------
    for debt in debts:
        duplicate_filter = Transaction.objects.filter(
            unit=selected_unit,
            amount=debt['amount'],
            transaction_date=shared_fields['transaction_date'],
            transaction_time=shared_fields['transaction_time'],
            tracking_code=shared_fields['tracking_code'],
        )
        if debt['kind'] == 'expense':
            duplicate_filter = duplicate_filter.filter(
                expense_share=debt['expense_share']
            )
        else:
            duplicate_filter = duplicate_filter.filter(
                monthly_charge=debt['monthly_charge']
            )
        if duplicate_filter.exists():
            messages.error(
                request,
                (
                    'این پرداخت گروهی قبلاً برای همین بدهی‌ها و همین '
                    'شماره پیگیری ثبت شده است.'
                )
            )
            return redirect('apartment:transaction_create')

    # --------------------------------------------------------
    # آماده‌سازی تصویر رسید (یک نسخه برای هر رکورد)
    # --------------------------------------------------------
    receipt_image = shared_fields['receipt_image']
    try:
        receipt_bytes = receipt_image.read()
        receipt_name = receipt_image.name or 'receipt.jpg'
    except Exception:
        messages.error(request, 'خواندن تصویر رسید بانکی ممکن نشد.')
        return redirect('apartment:transaction_create')

    # --------------------------------------------------------
    # ایجاد رکوردها
    # --------------------------------------------------------
    created_count = 0
    try:
        with db_transaction.atomic():
            for debt in debts:
                record_sms_text = _build_group_sms_text(
                    debt,
                    total_remaining,
                    shared_fields['sms_text'],
                )
                transaction = Transaction(
                    unit=selected_unit,
                    expense_share=debt['expense_share'],
                    monthly_charge=debt['monthly_charge'],
                    amount=debt['amount'],
                    transaction_type=debt['transaction_type'],
                    card_number=shared_fields['card_number'],
                    transaction_date=shared_fields['transaction_date'],
                    transaction_time=shared_fields['transaction_time'],
                    tracking_code=shared_fields['tracking_code'],
                    sms_text=record_sms_text,
                    receipt_image=ContentFile(
                        receipt_bytes,
                        name=receipt_name,
                    ),
                )
                transaction.full_clean()
                transaction.save()
                created_count += 1
    except Exception as error:
        messages.error(
            request,
            f'خطا در ثبت پرداخت گروهی: {str(error)}'
        )
        return redirect('apartment:transaction_create')

    messages.success(
        request,
        (
            f'پرداخت گروهی با موفقیت ثبت شد؛ '
            f'{to_persian_digits(created_count)} رکورد برای «{label}» '
            f'به مبلغ {format_rial_fa(total_remaining)} ریال ایجاد شد.'
        )
    )
    return redirect('apartment:transaction_list')


@login_required(login_url='apartment:login')
def home(request):
    context = {'today_date': jdatetime.datetime.now().strftime('%Y/%m/%d')}
    # فقط اگر مدیر است، محاسبات را انجام بده
    if request.user.is_superuser:
        total_units_income = (
            Transaction.objects.aggregate(Sum('amount'))['amount__sum'] or 0
        )
        # محاسبه بدهی واقعی هر واحد بر اساس شارژها و سهم هزینه‌های پرداخت‌نشده
        total_unit_debt = 0
        for unit in Unit.objects.all():
            result = calculate_unit_debts(unit)
            total_unit_debt += result.get('total_debt', 0) or 0

        # موجودی صندوق = خالص درآمد منهای بدهی‌ها
        net_balance = total_units_income - total_unit_debt

        context.update({
            'total_units': Unit.objects.count(),
            'total_residents': Unit.objects.aggregate(Sum('family_members_count'))['family_members_count__sum'] or 0,
            'total_expenses': BuildingExpense.objects.aggregate(Sum('amount'))['amount__sum'] or 0,
            'total_income': total_units_income,
            'total_balance': net_balance,
            'total_debt': total_unit_debt,
        })
    return render(request, 'apartment/home.html', context)
@login_required(login_url='apartment:login')
def unit_list_view(request):
    units = Unit.objects.all().order_by('unit_number')
    for unit in units:
        result = calculate_unit_debts(unit)
        debt = result.get('total_debt', 0) or 0
        # گرد کردن به نزدیک‌ترین ریال و حذف مقادیر منفی
        unit.current_debt = max(0, round(debt))
        # برای سازگاری با قالب‌های قبلی
        unit.debt = unit.current_debt
    return render(request, 'apartment/unit_list.html', {'units': units})
@login_required(login_url='apartment:login')
def unit_create_view(request):
    if request.method == 'POST':
        Unit.objects.create(
            unit_number=request.POST.get('unit_number'),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            mobile=request.POST.get('mobile'),
            resident_type=request.POST.get('resident_type'),
            family_members_count=request.POST.get('family_members_count'),
            area=request.POST.get('area'),
            bank_card_number=request.POST.get('bank_card_number'),
        )
        return redirect('apartment:unit_list')
    existing_units = Unit.objects.values_list('unit_number', flat=True)
    available_numbers = [i for i in range(1, 31) if i not in existing_units]
    return render(request, 'apartment/unit_create.html', {'available_numbers': available_numbers})
@login_required(login_url='apartment:login')
def unit_update_view(request, pk):
    unit = get_object_or_404(Unit, pk=pk)
    if request.method == 'POST':
        unit.unit_number = request.POST.get('unit_number')
        unit.first_name = request.POST.get('first_name')
        unit.last_name = request.POST.get('last_name')
        unit.mobile = request.POST.get('mobile')
        unit.resident_type = request.POST.get('resident_type')
        unit.family_members_count = request.POST.get('family_members_count')
        unit.area = request.POST.get('area')
        unit.bank_card_number = request.POST.get('bank_card_number')
        unit.save()
        return redirect('apartment:unit_list')
    return render(request, 'apartment/unit_update.html', {'unit': unit})
@staff_member_required(login_url='apartment:login')
def unit_delete_view(request, pk):
    unit = get_object_or_404(Unit, pk=pk)
    if request.method == 'POST':
        unit.delete()
    return redirect('apartment:unit_list')

@login_required(login_url='apartment:login')
def transaction_create(request, *args, **kwargs):
    """
    ثبت پرداخت برای یک بدهی مشخص.
    انواع بدهی:
    1. UnitMonthlyCharge
        پرداخت شارژ ماهانه
    2. UnitExpenseShare
        پرداخت سهم یک واحد از یک هزینه ساختمان
    هر Transaction فقط به یکی از این دو متصل می‌شود.
    """
    # ============================================================
    # 1. تعیین واحد
    # ============================================================
    if request.user.is_superuser:
        selected_unit_id = (
            request.POST.get('unit')
            if request.method == 'POST'
            else request.GET.get('unit')
        )
        if selected_unit_id:
            try:
                selected_unit = Unit.objects.get(
                    id=selected_unit_id
                )
            except (
                Unit.DoesNotExist,
                ValueError,
                TypeError
            ):
                selected_unit = None
        else:
            selected_unit = None
    else:
        try:
            selected_unit = request.user.unit
        except Unit.DoesNotExist:
            selected_unit = None
        if selected_unit is None:
            messages.error(
                request,
                "حساب کاربری شما به هیچ واحدی متصل نیست و امکان ثبت تراکنش ندارید."
            )
            return redirect(
                'apartment:transaction_list'
            )
    # ============================================================
    # 2. ساخت لیست بدهی‌های قابل پرداخت
    #
    # شامل:
    # - شارژهای ماهانه
    # - سهم هزینه‌های ساختمان
    # ============================================================
    available_expenses = []
    if selected_unit:
        # ========================================================
        # 2-A. شارژهای ماهانه
        # ========================================================
        monthly_charges = (
            UnitMonthlyCharge.objects
            .filter(unit=selected_unit)
            .order_by('charge_date', 'id')
        )

        for monthly_charge in monthly_charges:
            charge_amount = int(monthly_charge.amount or 0)

            # 1. پرداخت‌های متصل به این شارژ
            paid_connected = (
                Transaction.objects
                .filter(monthly_charge=monthly_charge)
                .aggregate(total=Sum('amount'))['total']
                or 0
            )

            # 2. تراکنش‌های شارژ بدون اتصال در همان ماه و سال
            #    (برای پشتیبانی از تراکنش‌های قدیمی که به شارژ متصل نشده‌اند)
            charge_year = monthly_charge.charge_date.year
            charge_month = monthly_charge.charge_date.month

            unlinked_transactions = Transaction.objects.filter(
                unit=selected_unit,
                transaction_type='charge',
                monthly_charge__isnull=True,
                transaction_date__year=charge_year,
                transaction_date__month=charge_month
            )
            paid_unlinked = (
                unlinked_transactions.aggregate(total=Sum('amount'))['total']
                or 0
            )

            total_paid = paid_connected + paid_unlinked
            remaining_amount = max(0, charge_amount - total_paid)

            # فقط بدهی‌های باز را نمایش بده
            if remaining_amount <= 0:
                continue

            available_expenses.append({
                'id': monthly_charge.id,
                'debt_type': 'monthly_charge',
                'monthly_charge_id': monthly_charge.id,
                'expense_share_id': None,
                'title': monthly_charge.title,
                'expense_type': 'charge',
                'expense_type_display': 'شارژ',
                'date': monthly_charge.charge_date,
                'time': None,
                'total_amount': charge_amount,
                'share_amount': charge_amount,
                'paid_amount': total_paid,
                'remaining_amount': remaining_amount,
                'split_method': None,
                'split_method_display': None,
                'jalali_year': monthly_charge.jalali_year,
                'jalali_month': monthly_charge.jalali_month,
            })
        # ========================================================
        # 2-B. سهم هزینه‌های ساختمان
        # ========================================================
        expense_shares = (
            UnitExpenseShare.objects
            .filter(
                unit=selected_unit
            )
            .select_related(
                'expense'
            )
            .prefetch_related(
                'transactions'
            )
            .order_by(
                'expense__date',
                'expense__time',
                'expense__id'
            )
        )
        for expense_share in expense_shares:
            expense = expense_share.expense
            # هزینه مستقیم از صندوق
            if expense.split_method == 'direct':
                continue
            share_amount = int(
                expense_share.share_amount or 0
            )
            if share_amount <= 0:
                continue
            paid_amount = (
                expense_share.transactions
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )
            paid_amount = int(
                paid_amount
            )
            remaining_amount = max(
                0,
                share_amount - paid_amount
            )
            # فقط بدهی‌های باز
            if remaining_amount <= 0:
                continue
            title = (
                expense.title.strip()
                if expense.title
                and expense.title.strip()
                else expense.get_expense_type_display()
            )
            available_expenses.append({
                'id': expense_share.id,
                # نوع بدهی
                'debt_type': 'expense_share',
                # شناسه UnitExpenseShare
                'expense_share_id': expense_share.id,
                # شناسه BuildingExpense
                'expense_id': expense.id,
                'monthly_charge_id': None,
                'title': title,
                'expense_type': expense.expense_type,
                'expense_type_display': (
                    expense.get_expense_type_display()
                ),
                'date': expense.date,
                'time': expense.time,
                'total_amount': int(
                    expense.amount
                ),
                'share_amount': share_amount,
                'paid_amount': paid_amount,
                'remaining_amount': remaining_amount,
                'split_method': expense.split_method,
                'split_method_display': (
                    expense.get_split_method_display()
                ),
            })
    # ============================================================
    # 3. پردازش POST
    # ============================================================
    if request.method == 'POST':
        # --------------------------------------------------------
        # تعیین مجدد واحد
        # --------------------------------------------------------
        if request.user.is_superuser:
            unit_id = request.POST.get(
                'unit'
            )
            if not unit_id:
                messages.error(
                    request,
                    "لطفاً واحد مربوط به تراکنش را انتخاب کنید."
                )
                return render(
                    request,
                    'apartment/transaction_create.html',
                    {
                        'units': Unit.objects.all().order_by(
                            'unit_number'
                        ),
                        'transaction_types': (
                            Transaction.TRANSACTION_TYPES
                        ),
                        'available_expenses': available_expenses,
                        'selected_unit': selected_unit,
                        'today': timezone.now(),
                    }
                )
            try:
                selected_unit = Unit.objects.get(
                    id=unit_id
                )
            except (
                Unit.DoesNotExist,
                ValueError,
                TypeError
            ):
                messages.error(
                    request,
                    "واحد انتخاب شده معتبر نیست."
                )
                return redirect(
                    'apartment:transaction_create'
                )
        else:
            try:
                selected_unit = request.user.unit
            except Unit.DoesNotExist:
                selected_unit = None
            if selected_unit is None:
                messages.error(
                    request,
                    "حساب کاربری شما به هیچ واحدی متصل نیست."
                )
                return redirect(
                    'apartment:transaction_list'
                )
        # ========================================================
        # 4. دریافت نوع بدهی و شناسه بدهی
        #
        # انتظار:
        #
        # debt_type:
        #   monthly_charge
        #   expense_share
        #
        # debt_id:
        #   شناسه UnitMonthlyCharge
        #   یا UnitExpenseShare
        # ========================================================
        debt_type = request.POST.get(
            'debt_type'
        )
        debt_id = request.POST.get(
            'debt_id'
        )
        if not debt_type or not debt_id:
            messages.error(
                request,
                "لطفاً بدهی موردنظر برای پرداخت را انتخاب کنید."
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 4-A. پرداخت گروهی (جمع کل بدهی)
        #
        # اگر کاربر گزینه «جمع کل بدهی(هزینه)» یا
        # «جمع کل بدهی(شارژ)» را انتخاب کرده باشد، برای هر بدهی
        # باز یک رکورد جداگانه با همان اطلاعات مشترک ثبت می‌شود.
        # ========================================================
        if debt_id == '__total__':
            return _create_group_payment(
                request,
                selected_unit,
                debt_type,
            )
        # ========================================================
        # 5. واکشی بدهی انتخاب شده
        # ========================================================
        monthly_charge = None
        expense_share = None
        if debt_type == 'monthly_charge':
            try:
                monthly_charge = (
                    UnitMonthlyCharge.objects
                    .select_related('unit')
                    .get(
                        id=debt_id,
                        unit=selected_unit
                    )
                )
            except (
                UnitMonthlyCharge.DoesNotExist,
                ValueError,
                TypeError
            ):
                messages.error(
                    request,
                    "شارژ ماهانه انتخاب شده معتبر نیست."
                )
                return redirect(
                    'apartment:transaction_create'
                )
            debt_amount = int(
                monthly_charge.amount
            )
            paid_amount = (
                Transaction.objects
                .filter(
                    monthly_charge=monthly_charge
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )
            transaction_type = 'charge'
            debt_title = monthly_charge.title
        elif debt_type == 'expense_share':
            try:
                expense_share = (
                    UnitExpenseShare.objects
                    .select_related(
                        'unit',
                        'expense'
                    )
                    .get(
                        id=debt_id,
                        unit=selected_unit
                    )
                )
            except (
                UnitExpenseShare.DoesNotExist,
                ValueError,
                TypeError
            ):
                messages.error(
                    request,
                    "سهم هزینه انتخاب شده معتبر نیست."
                )
                return redirect(
                    'apartment:transaction_create'
                )
            if (
                expense_share.expense.split_method
                == 'direct'
            ):
                messages.error(
                    request,
                    "این هزینه مستقیم و از صندوق پرداخت شده است."
                )
                return redirect(
                    'apartment:transaction_create'
                )
            debt_amount = int(
                expense_share.share_amount
            )
            paid_amount = (
                Transaction.objects
                .filter(
                    expense_share=expense_share
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )
            transaction_type = (
                expense_share.expense.expense_type
            )
            debt_title = (
                expense_share.expense_title
            )
        else:
            messages.error(
                request,
                "نوع بدهی انتخاب شده معتبر نیست."
            )
            return redirect(
                'apartment:transaction_create'
            )
        paid_amount = int(
            paid_amount or 0
        )
        remaining_amount = max(
            0,
            debt_amount - paid_amount
        )
        # ========================================================
        # 6. جلوگیری از پرداخت بدهی تسویه شده
        # ========================================================
        if remaining_amount <= 0:
            messages.error(
                request,
                "این بدهی قبلاً به طور کامل تسویه شده است."
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 7. دریافت مبلغ پرداخت
        # ========================================================
        amount_raw = request.POST.get(
            'amount',
            '0'
        )
        cleaned_amount_str = (
            clean_persian_numbers(
                amount_raw
            )
            .replace(',', '')
            .replace('٬', '')
            .strip()
        )
        clean_amount = 0
        if cleaned_amount_str.isdigit():
            clean_amount = int(
                cleaned_amount_str
            )
        if clean_amount <= 0:
            messages.error(
                request,
                "مبلغ پرداخت باید بزرگ‌تر از صفر باشد."
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 8. جلوگیری از پرداخت بیشتر از بدهی
        # ========================================================
        if clean_amount > remaining_amount:
            messages.error(
                request,
                (
                    f"مبلغ پرداخت نمی‌تواند بیشتر از مانده بدهی باشد. "
                    f"مانده بدهی: {remaining_amount:,} ریال"
                )
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 9. اطلاعات تراکنش
        # ========================================================
        card_number = request.POST.get(
            'card_number'
        )
        transaction_date = request.POST.get(
            'transaction_date'
        )
        transaction_time = request.POST.get(
            'transaction_time'
        )
        tracking_code_raw = request.POST.get(
            'tracking_code'
        )
        sms_text = request.POST.get(
            'sms_text'
        )
        receipt_image = request.FILES.get(
            'receipt_image'
        )
        # ========================================================
        # 10. تبدیل تاریخ
        # ========================================================
        gregorian_date = timezone.now().date()
        if transaction_date:
            gregorian_date = parse_input_date(transaction_date)
            if gregorian_date is None:
                messages.error(
                    request,
                    "تاریخ تراکنش معتبر نیست."
                )
                return redirect(
                    'apartment:transaction_create'
                )
        # ========================================================
        # 11. ساعت
        # ========================================================
        final_time = (
            transaction_time
            if transaction_time
            else timezone.now().time()
        )
        # ========================================================
        # 12. شماره پیگیری
        # ========================================================
        clean_tracking_code = None
        if tracking_code_raw:
            cleaned_tracking_str = (
                clean_persian_numbers(
                    tracking_code_raw
                )
                .strip()
            )
            if cleaned_tracking_str.isdigit():
                clean_tracking_code = int(
                    cleaned_tracking_str
                )
        # ========================================================
        # 13. جلوگیری از ثبت تراکنش تکراری
        # ========================================================
        duplicate_filter = Transaction.objects.filter(
            unit=selected_unit,
            amount=clean_amount,
            transaction_date=gregorian_date,
            transaction_time=final_time
        )
        if monthly_charge:
            duplicate_filter = (
                duplicate_filter.filter(
                    monthly_charge=monthly_charge
                )
            )
        elif expense_share:
            duplicate_filter = (
                duplicate_filter.filter(
                    expense_share=expense_share
                )
            )
        if (
            tracking_code_raw
            and clean_tracking_code is not None
        ):
            duplicate_filter = (
                duplicate_filter.filter(
                    tracking_code=clean_tracking_code
                )
            )
        if duplicate_filter.exists():
            messages.error(
                request,
                "این پرداخت قبلاً برای همین بدهی و همین واحد ثبت شده است."
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 14. ساخت Transaction
        # ========================================================
        transaction = Transaction(
            unit=selected_unit,
            expense_share=expense_share,
            monthly_charge=monthly_charge,
            amount=clean_amount,
            transaction_type=transaction_type,
            card_number=card_number,
            transaction_date=gregorian_date,
            transaction_time=final_time,
            tracking_code=clean_tracking_code,
            sms_text=sms_text,
            receipt_image=receipt_image,
        )
        # ========================================================
        # 15. اجرای Validation مدل
        # ========================================================
        try:
            transaction.full_clean()
            transaction.save()
        except Exception as e:
            messages.error(
                request,
                f"خطا در ثبت تراکنش: {str(e)}"
            )
            return redirect(
                'apartment:transaction_create'
            )
        # ========================================================
        # 16. پیام موفقیت
        # ========================================================
        new_paid_amount = (
            paid_amount
            + clean_amount
        )
        new_remaining_amount = max(
            0,
            debt_amount
            - new_paid_amount
        )
        if new_remaining_amount <= 0:
            messages.success(
                request,
                (
                    f"پرداخت با موفقیت ثبت شد و "
                    f"«{debt_title}» برای واحد "
                    f"{selected_unit.unit_number} "
                    f"به طور کامل تسویه شد."
                )
            )
        else:
            messages.success(
                request,
                (
                    f"پرداخت با موفقیت ثبت شد. "
                    f"مانده بدهی «{debt_title}» "
                    f"برای واحد "
                    f"{selected_unit.unit_number}: "
                    f"{new_remaining_amount:,} ریال"
                )
            )
        return redirect(
            'apartment:transaction_list'
        )
    # ============================================================
    # 17. نمایش فرم
    # ============================================================
    context = {
        'units': (
            Unit.objects
            .all()
            .order_by('unit_number')
            if request.user.is_superuser
            else []
        ),
        'transaction_types': (
            Transaction.TRANSACTION_TYPES
        ),
        'available_expenses': (
            available_expenses
        ),
        'selected_unit': (
            selected_unit
        ),
        'today': timezone.now(),
    }
    return render(
        request,
        'apartment/transaction_create.html',
        context
    )

@login_required(login_url='apartment:login')
def transaction_update(request, pk):
    transaction = get_object_or_404(
        Transaction,
        pk=pk
    )
    # ============================================================
    # 1. بررسی دسترسی
    # ============================================================
    if not request.user.is_superuser:
        try:
            if transaction.unit != request.user.unit:
                raise PermissionDenied(
                    "شما اجازه ویرایش تراکنش‌های سایر واحدها را ندارید."
                )
        except Unit.DoesNotExist:
            raise PermissionDenied(
                "شما به هیچ واحدی متصل نیستید."
            )
    # ============================================================
    # 2. واحدها
    # ============================================================
    units = Unit.objects.all()
    # ============================================================
    # 3. POST
    # ============================================================
    if request.method == 'POST':
        # --------------------------------------------------------
        # مبلغ
        # --------------------------------------------------------
        raw_amount = request.POST.get(
            'amount',
            '0'
        )
        clean_amount_str = (
            clean_persian_numbers(
                raw_amount
            )
            .replace(',', '')
            .replace('٬', '')
            .strip()
        )
        clean_amount = (
            int(clean_amount_str)
            if clean_amount_str.isdigit()
            else 0
        )
        if clean_amount <= 0:
            messages.error(
                request,
                "مبلغ پرداخت باید بزرگ‌تر از صفر باشد."
            )
            return redirect(
                'apartment:transaction_update',
                pk=pk
            )
        # --------------------------------------------------------
        # تاریخ
        # --------------------------------------------------------
        persian_date = request.POST.get(
            'transaction_date'
        )
        gregorian_date = (
            transaction.transaction_date
        )
        if persian_date:
            parsed_date = parse_input_date(persian_date)
            if parsed_date is None:
                messages.error(
                    request,
                    "تاریخ تراکنش معتبر نیست."
                )
                return redirect(
                    'apartment:transaction_update',
                    pk=pk
                )
            gregorian_date = parsed_date
        # --------------------------------------------------------
        # شماره پیگیری
        # --------------------------------------------------------
        tracking_code_raw = request.POST.get(
            'tracking_code'
        )
        clean_tracking_code = None
        if tracking_code_raw:
            cleaned_tracking_str = (
                clean_persian_numbers(
                    tracking_code_raw
                )
                .strip()
            )
            if cleaned_tracking_str.isdigit():
                clean_tracking_code = int(
                    cleaned_tracking_str
                )
        # ========================================================
        # 4. بررسی سقف بدهی
        #
        # مبلغ جدید نباید بیشتر از سهم بدهی باشد.
        # تراکنش فعلی از مجموع پرداخت‌ها حذف می‌شود.
        # ========================================================
        if transaction.monthly_charge:
            debt_amount = int(
                transaction.monthly_charge.amount
            )
            paid_by_others = (
                Transaction.objects
                .filter(
                    monthly_charge=transaction.monthly_charge
                )
                .exclude(
                    pk=transaction.pk
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )
        elif transaction.expense_share:
            debt_amount = int(
                transaction.expense_share.share_amount
            )
            paid_by_others = (
                Transaction.objects
                .filter(
                    expense_share=transaction.expense_share
                )
                .exclude(
                    pk=transaction.pk
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )
        else:
            messages.error(
                request,
                "این تراکنش به هیچ بدهی معتبری متصل نیست."
            )
            return redirect(
                'apartment:transaction_list'
            )
        paid_by_others = int(
            paid_by_others or 0
        )
        max_allowed_amount = max(
            0,
            debt_amount - paid_by_others
        )
        if clean_amount > max_allowed_amount:
            messages.error(
                request,
                (
                    f"مبلغ جدید نمی‌تواند بیشتر از "
                    f"مانده بدهی باشد. "
                    f"حداکثر مبلغ مجاز: "
                    f"{max_allowed_amount:,} ریال"
                )
            )
            return redirect(
                'apartment:transaction_update',
                pk=pk
            )
        # ========================================================
        # 5. بروزرسانی اطلاعات
        #
        # اتصال به بدهی دست نخورده باقی می‌ماند.
        # ========================================================
        transaction.amount = clean_amount
        transaction.transaction_date = (
            gregorian_date
        )
        transaction.transaction_time = (
            request.POST.get(
                'transaction_time'
            )
            or transaction.transaction_time
        )
        transaction.card_number = (
            request.POST.get(
                'card_number'
            )
        )
        transaction.tracking_code = (
            clean_tracking_code
        )
        transaction.sms_text = (
            request.POST.get(
                'sms_text'
            )
        )
        if request.FILES.get(
            'receipt_image'
        ):
            transaction.receipt_image = (
                request.FILES.get(
                    'receipt_image'
                )
            )
        # ========================================================
        # 6. نوع تراکنش را از بدهی تعیین می‌کنیم
        # ========================================================
        if transaction.monthly_charge:
            transaction.transaction_type = (
                'charge'
            )
        elif transaction.expense_share:
            transaction.transaction_type = (
                transaction
                .expense_share
                .expense
                .expense_type
            )
        # ========================================================
        # 7. اعتبارسنجی و ذخیره
        # ========================================================
        try:
            transaction.full_clean()
            transaction.save()
            messages.success(
                request,
                "تراکنش با موفقیت ویرایش شد."
            )
        except Exception as e:
            messages.error(
                request,
                f"خطا در ویرایش تراکنش: {str(e)}"
            )
            return redirect(
                'apartment:transaction_update',
                pk=pk
            )
        return redirect(
            'apartment:transaction_list'
        )
    # ============================================================
    # 8. GET
    # ============================================================
    formatted_j_date = localized_date_string(
        transaction.transaction_date
    )
    return render(
        request,
        'apartment/transaction_edit.html',
        {
            'transaction': transaction,
            'units': units,
            'formatted_j_date': formatted_j_date,
        }
    )

@login_required(login_url='apartment:login')
def transaction_delete(request, pk):
    """
    حذف تراکنش بدون تأثیر بر بدهی‌های مرتبط (شارژ ماهانه یا سهم هزینه).
    """
    transaction = get_object_or_404(Transaction, pk=pk)

    # بررسی دسترسی
    if not request.user.is_superuser:
        try:
            if transaction.unit != request.user.unit:
                raise PermissionDenied("شما اجازه حذف تراکنش‌های سایر واحدها را ندارید.")
        except Unit.DoesNotExist:
            raise PermissionDenied("شما به هیچ واحدی متصل نیستید.")

    if request.method == 'POST':
        # فقط خود تراکنش را حذف می‌کنیم، بدون هیچ گونه حذف خودکار بدهی
        transaction.delete()
        messages.success(request, "تراکنش با موفقیت حذف شد.")

    return redirect('apartment:transaction_list')
    
@login_required(login_url='apartment:login')
def transaction_list(request):
    # ۱. واکشی اولیه تراکنش‌ها بر اساس سطح دسترسی (مدیر یا کاربر عادی)
    if request.user.is_superuser:
        transactions = Transaction.objects.select_related('unit').all()
    else:
        if not hasattr(request.user, 'unit'):
            transactions = Transaction.objects.none()
        else:
            transactions = Transaction.objects.select_related('unit').filter(unit=request.user.unit)
    # ۲. دریافت پارامترهای فیلتر از متد GET
    unit_id = request.GET.get('unit')
    transaction_type = request.GET.get('transaction_type')
    min_amount = request.GET.get('min_amount')
    max_amount = request.GET.get('max_amount')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    # ۳. اعمال فیلتر واحد (فقط برای مدیر، چون کاربر عادی محدود به واحد خودش است)
    if request.user.is_superuser and unit_id:
        transactions = transactions.filter(unit_id=unit_id)
    # ۴. اعمال فیلتر نوع تراکنش
    if transaction_type:
        transactions = transactions.filter(transaction_type=transaction_type)
    # ۵. اعمال فیلتر حداقل مبلغ
    if min_amount:
        min_amount = clean_persian_numbers(min_amount)
        if min_amount.isdigit():
            transactions = transactions.filter(amount__gte=int(min_amount))
    # ۶. اعمال فیلتر حداکثر مبلغ
    if max_amount:
        max_amount = clean_persian_numbers(max_amount)
        if max_amount.isdigit():
            transactions = transactions.filter(amount__lte=int(max_amount))
    # ۷. اعمال فیلتر تاریخ شروع (پشتیبانی از شمسی و میلادی)
    gregorian_start = parse_input_date(start_date)
    if gregorian_start:
        transactions = transactions.filter(transaction_date__gte=gregorian_start)
    # ۸. اعمال فیلتر تاریخ پایان (پشتیبانی از شمسی و میلادی)
    gregorian_end = parse_input_date(end_date)
    if gregorian_end:
        transactions = transactions.filter(transaction_date__lte=gregorian_end)
    # مرتب‌سازی تراکنش‌ها از جدیدترین به قدیمی‌ترین
    transactions = transactions.order_by('-transaction_date', '-transaction_time')
    # ۹. ارسال داده‌ها و مقادیر جاری فیلترها به تمپلیت برای باقی ماندن مقدار داخل فیلدها
    units = Unit.objects.all()
    context = {
        'transactions': transactions, 
        'units': units, 
        'filters': request.GET, # ارسال مستقیم request.GET برای نمایش مقادیر پر شده
        'transaction_types': Transaction.TRANSACTION_TYPES,
        'start_date_display': localized_date_string(gregorian_start) if gregorian_start else '',
        'end_date_display': localized_date_string(gregorian_end) if gregorian_end else '',
    }
    return render(request, 'apartment/transaction_list.html', context)

@login_required(login_url='apartment:login')
def get_unit_card(request, unit_id):
    try:
        unit = Unit.objects.get(id=unit_id)
        return JsonResponse({'card_number': unit.bank_card_number})
    except:
        return JsonResponse({'card_number': ''}, status=404)


@login_required(login_url='apartment:login')
def transaction_card_numbers_api(request):
    """
    شماره کارت‌های استفاده‌شده در تراکنش‌های یک واحد.

    خروجی:
        {"card_numbers": ["6037...", "6219...", ...]}

    ترتیب:
        جدیدترین تراکنش‌ها اول

    قوانین دسترسی:
        - کاربر عادی فقط برای واحد خودش
        - مدیر برای هر واحدی
    """

    # =========================================================
    # 1. دریافت unit_id
    # =========================================================

    unit_id = request.GET.get('unit_id')

    if not unit_id:
        return JsonResponse(
            {
                'error': 'شناسه واحد ارسال نشده است.'
            },
            status=400
        )

    # =========================================================
    # 2. واکشی واحد
    # =========================================================

    try:
        unit = Unit.objects.get(id=unit_id)
    except (
        Unit.DoesNotExist,
        ValueError,
        TypeError
    ):
        return JsonResponse(
            {
                'error': 'واحد موردنظر پیدا نشد.'
            },
            status=404
        )

    # =========================================================
    # 3. بررسی دسترسی کاربر
    # =========================================================

    try:
        user_unit = request.user.unit
    except Unit.DoesNotExist:
        user_unit = None

    if not request.user.is_superuser:

        if user_unit is None:
            return JsonResponse(
                {
                    'error':
                        'حساب کاربری شما به هیچ واحدی متصل نیست.'
                },
                status=403
            )

        if user_unit.id != unit.id:
            return JsonResponse(
                {
                    'error':
                        'شما اجازه دسترسی به این واحد را ندارید.'
                },
                status=403
            )

    # =========================================================
    # 4. واکشی شماره کارت‌ها
    #
    # فقط شماره کارت‌های تراکنش‌های همین واحد
    # =========================================================

    card_rows = (
        Transaction.objects
        .filter(unit=unit)
        .exclude(card_number__isnull=True)
        .exclude(card_number='')
        .order_by(
            '-transaction_date',
            '-transaction_time',
            '-id'
        )
        .values_list('card_number', flat=True)
    )

    seen = set()
    card_numbers = []

    for card_number in card_rows:

        normalized = (card_number or '').strip()

        if not normalized or normalized in seen:
            continue

        seen.add(normalized)
        card_numbers.append(normalized)

    return JsonResponse(
        {
            'card_numbers': card_numbers
        }
    )


@login_required(login_url='apartment:login')
def expense_list(request):
    expenses = BuildingExpense.objects.all().order_by('-date', '-id')
    return render(request, 'apartment/expense_list.html', {
        'expenses': expenses,
        'expense_types': BuildingExpense.EXPENSE_TYPES,
        'split_methods': BuildingExpense.SPLIT_METHODS,
    })


@login_required(login_url='apartment:login')
def expense_edit(request, pk):
    """
    ویرایش هزینه ساختمان.

    منطق محاسبه سهم واحدها دقیقاً مطابق add_building_expense است.

    روش‌های تقسیم:
    1. equal   -> تقسیم مساوی
    2. area    -> بر اساس متراژ
    3. members -> بر اساس تعداد نفرات واردشده برای همین هزینه
    4. direct  -> پرداخت از صندوق

    در روش members:
    تعداد نفرات از فرم خوانده شده و در UnitExpenseShare.members_count
    ذخیره می‌شود.

    سپس share_amount تمام واحدها مجدداً محاسبه و ذخیره می‌شود.
    """

    # ============================================================
    # 1. دریافت هزینه
    # ============================================================

    expense = get_object_or_404(
        BuildingExpense,
        pk=pk
    )

    # ============================================================
    # POST
    # ============================================================

    if request.method == "POST":

        # ========================================================
        # 2. مبلغ کل
        # ========================================================

        amount_str = (
            request.POST
            .get('amount', '0')
            .replace(',', '')
            .replace('٬', '')
            .replace(' ', '')
        )

        # --------------------------------------------------------
        # تبدیل اعداد فارسی و عربی به انگلیسی
        # --------------------------------------------------------

        amount_str = (
            amount_str
            .translate(
                str.maketrans(
                    '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
                    '01234567890123456789'
                )
            )
        )

        try:

            total_amount = int(
                amount_str
            )

        except (
            ValueError,
            TypeError
        ):

            total_amount = 0

        # ========================================================
        # 3. روش تقسیم
        # ========================================================

        split_method = request.POST.get(
            'split_method'
        )

        # ========================================================
        # 4. تاریخ شمسی
        # ========================================================

        persian_date = request.POST.get(
            'transaction_date'
        )

        gregorian_date = parse_input_date(
            persian_date,
            default=expense.date,
        )

        # ========================================================
        # 5. ساعت
        # ========================================================

        transaction_time = request.POST.get(
            'transaction_time'
        )

        # ========================================================
        # 6. اطلاعات اصلی هزینه
        # ========================================================

        expense_title = (
            request.POST.get('title') or ''
        ).strip()

        valid_titles = [
            value
            for value, label in BuildingExpense.EXPENSE_TITLES
        ]

        # عنوان‌های قدیمی خارج از لیست فقط در صورتی مجازند
        # که بدون تغییر باقی بمانند (برای حفظ داده‌های قبلی).
        current_title = (
            expense.title or ''
        ).strip()

        if (
            expense_title not in valid_titles
            and expense_title != current_title
        ):
            messages.error(
                request,
                "لطفاً عنوان هزینه را از لیست انتخاب کنید."
            )
            return redirect(
                'apartment:expense_edit',
                pk=pk
            )

        expense.title = expense_title

        expense.amount = total_amount

        expense.expense_type = request.POST.get(
            'expense_type'
        )

        expense.split_method = split_method

        expense.description = request.POST.get(
            'description'
        )

        expense.date = gregorian_date

        expense.time = transaction_time

        # ========================================================
        # 7. فایل جدید
        #
        # اگر فایل جدید ارسال شده باشد جایگزین می‌شود.
        # در غیر این صورت فایل قبلی حفظ می‌شود.
        # ========================================================

        new_attachment = request.FILES.get(
            'attachment'
        )

        if new_attachment:

            expense.attachment = (
                new_attachment
            )

        # ========================================================
        # 8. ذخیره خود هزینه
        # ========================================================

        expense.save()

        # ========================================================
        # 9. دریافت تمام واحدها
        # ========================================================

        units = (
            Unit.objects
            .all()
            .order_by(
                'unit_number'
            )
        )

        # ========================================================
        # 10. مبناهای محاسبه
        # ========================================================

        # --------------------------------------------------------
        # تعداد واحدها
        # --------------------------------------------------------

        total_units = units.count()

        # --------------------------------------------------------
        # مجموع متراژ
        # --------------------------------------------------------

        total_area = (
            units
            .aggregate(
                total=Sum('area')
            )['total']
            or 0
        )

        # ========================================================
        # 11. تعداد نفرات
        #
        # فقط برای روش members
        # ========================================================

        total_members = 0

        members_by_unit = {}

        if split_method == 'members':

            for unit in units:

                # ------------------------------------------------
                # دریافت مقدار نفرات از فرم
                # ------------------------------------------------

                members_value = request.POST.get(
                    f'members_{unit.id}',
                    '0'
                )

                # ------------------------------------------------
                # تبدیل اعداد فارسی و عربی
                # ------------------------------------------------

                members_value = (
                    str(
                        members_value
                    )
                    .translate(
                        str.maketrans(
                            '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
                            '01234567890123456789'
                        )
                    )
                )

                try:

                    members_count = int(
                        members_value
                    )

                except (
                    ValueError,
                    TypeError
                ):

                    members_count = 0

                # ------------------------------------------------
                # جلوگیری از عدد منفی
                # ------------------------------------------------

                members_count = max(
                    0,
                    members_count
                )

                # ------------------------------------------------
                # ذخیره تعداد نفرات در دیکشنری
                # ------------------------------------------------

                members_by_unit[
                    unit.id
                ] = members_count

                # ------------------------------------------------
                # مجموع نفرات
                # ------------------------------------------------

                total_members += (
                    members_count
                )

        # ========================================================
        # 12. محاسبه و ذخیره سهم تمام واحدها
        # ========================================================

        for unit in units:

            # ----------------------------------------------------
            # مقدار اولیه
            # ----------------------------------------------------

            share_amount = 0

            members_count = None

            # ====================================================
            # روش مساوی
            # ====================================================

            if split_method == 'equal':

                if total_units:

                    share_amount = (
                        total_amount
                        / total_units
                    )

            # ====================================================
            # روش بر اساس متراژ
            # ====================================================

            elif split_method == 'area':

                if total_area:

                    share_amount = (
                        total_amount
                        / float(
                            total_area
                        )
                    ) * float(
                        unit.area or 0
                    )

            # ====================================================
            # روش بر اساس تعداد نفرات
            # ====================================================

            elif split_method == 'members':

                # ------------------------------------------------
                # تعداد نفرات همین واحد
                # ------------------------------------------------

                members_count = (
                    members_by_unit.get(
                        unit.id,
                        0
                    )
                )

                # ------------------------------------------------
                # محاسبه سهم
                # ------------------------------------------------

                if total_members:

                    share_amount = (
                        total_amount
                        / total_members
                    ) * members_count

                else:

                    share_amount = 0

            # ====================================================
            # روش مستقیم
            # ====================================================

            elif split_method == 'direct':

                share_amount = 0

            # ====================================================
            # 13. پیدا کردن سهم قبلی واحد
            # ====================================================

            expense_share = (
                UnitExpenseShare.objects
                .filter(
                    expense=expense,
                    unit=unit
                )
                .first()
            )

            # ====================================================
            # 14. اگر سهم قبلی وجود نداشت
            # ایجاد شود
            # ====================================================

            if expense_share is None:

                UnitExpenseShare.objects.create(

                    expense=expense,

                    unit=unit,

                    share_amount=int(
                        round(
                            share_amount
                        )
                    ),

                    members_count=(
                        members_count
                        if split_method == 'members'
                        else None
                    )
                )

            # ====================================================
            # 15. اگر سهم قبلی وجود داشت
            # بروزرسانی شود
            # ====================================================

            else:

                expense_share.share_amount = (
                    int(
                        round(
                            share_amount
                        )
                    )
                )

                expense_share.members_count = (

                    members_count

                    if split_method == 'members'

                    else None
                )

                expense_share.save(
                    update_fields=[
                        'share_amount',
                        'members_count'
                    ]
                )

        # ========================================================
        # 16. بازگشت به لیست هزینه‌ها
        # ========================================================

        return redirect(
            'apartment:expense_list'
        )

    # ============================================================
    # GET
    # ============================================================

    # ============================================================
    # 17. تبدیل تاریخ میلادی به شمسی
    # ============================================================

    formatted_j_date = localized_date_string(
        expense.date
    )

    # ============================================================
    # 18. دریافت تمام واحدها
    # ============================================================

    units = (
        Unit.objects
        .all()
        .order_by(
            'unit_number'
        )
    )

    # ============================================================
    # 19. دریافت سهم‌های ثبت‌شده همین هزینه
    # ============================================================

    expense_shares = (
        UnitExpenseShare.objects
        .filter(
            expense=expense
        )
        .select_related(
            'unit'
        )
    )

    # ============================================================
    # 20. ساخت دیکشنری تعداد نفرات
    #
    # unit_id -> members_count
    # ============================================================

    members_by_unit = {

        share.unit_id: (

            share.members_count

            if share.members_count is not None

            else 0

        )

        for share in expense_shares
    }

    # ============================================================
    # 21. قراردادن تعداد نفرات در هر Unit
    #
    # این قسمت برای template است.
    #
    # بنابراین در HTML می‌توانیم بنویسیم:
    #
    # {{ unit.expense_members_count|default:0 }}
    # ============================================================

    for unit in units:

        unit.expense_members_count = (
            members_by_unit.get(
                unit.id,
                0
            )
        )

    # ============================================================
    # 22. Context
    # ============================================================

    context = {

        'expense': expense,

        'formatted_j_date':
            formatted_j_date,

        'units':
            units,

        'members_by_unit':
            members_by_unit,

        'expense_title_values': [
            value
            for value, label in BuildingExpense.EXPENSE_TITLES
        ],
    }

    # ============================================================
    # 23. نمایش صفحه ویرایش
    # ============================================================

    return render(
        request,
        'apartment/expense_edit.html',
        context
    )

@staff_member_required(login_url='apartment:login')
def expense_delete(request, pk):
    expense = get_object_or_404(BuildingExpense, pk=pk)
    if request.method == "POST":
        expense.delete()
        return redirect('apartment:expense_list')
    return render(request, 'apartment/expense_confirm_delete.html', {'expense': expense})

@login_required(login_url='apartment:login')
def add_building_expense(request):
    # ============================================================
    # نمایش فرم
    # ============================================================
    if request.method == "GET":
        units = Unit.objects.all().order_by('unit_number')

        return render(
            request,
            'apartment/expense_create.html',
            {
                'units': units,
            }
        )

    # ============================================================
    # دریافت اطلاعات فرم
    # ============================================================
    if request.method == "POST":

        # --------------------------------------------------------
        # مبلغ
        # --------------------------------------------------------
        amount_str = (
            request.POST.get('amount', '0')
            .replace(',', '')
            .replace('٬', '')
            .replace(' ', '')
        )

        # تبدیل اعداد فارسی و عربی به انگلیسی
        amount_str = (
            amount_str
            .translate(
                str.maketrans(
                    '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
                    '01234567890123456789'
                )
            )
        )

        try:
            total_amount = int(amount_str)
        except (ValueError, TypeError):
            total_amount = 0

        # --------------------------------------------------------
        # روش تقسیم
        # --------------------------------------------------------
        split_method = request.POST.get('split_method')

        # --------------------------------------------------------
        # تاریخ شمسی
        # --------------------------------------------------------
        persian_date = request.POST.get(
            'transaction_date'
        )

        gregorian_date = parse_input_date(
            persian_date,
            default=timezone.now().date(),
        )

        # --------------------------------------------------------
        # ساعت
        # --------------------------------------------------------
        transaction_time = request.POST.get(
            'transaction_time'
        )

        # --------------------------------------------------------
        # عنوان هزینه
        #
        # فقط عناوین مجاز از لیست انتخاب می‌شوند.
        # --------------------------------------------------------
        expense_title = (
            request.POST.get('title') or ''
        ).strip()

        valid_titles = [
            value
            for value, label in BuildingExpense.EXPENSE_TITLES
        ]

        if expense_title not in valid_titles:
            messages.error(
                request,
                "لطفاً عنوان هزینه را از لیست انتخاب کنید."
            )
            return render(
                request,
                'apartment/expense_create.html',
                {
                    'units': (
                        Unit.objects
                        .all()
                        .order_by('unit_number')
                    ),
                }
            )

        # ========================================================
        # ایجاد هزینه ساختمان
        # ========================================================
        expense = BuildingExpense.objects.create(
            title=expense_title,
            amount=total_amount,
            expense_type=request.POST.get('expense_type'),
            split_method=split_method,
            description=request.POST.get('description'),
            date=gregorian_date,
            time=transaction_time,
            attachment=request.FILES.get('attachment')
        )

        # ========================================================
        # دریافت تمام واحدها
        # ========================================================
        units = Unit.objects.all().order_by(
            'unit_number'
        )

        # ========================================================
        # مبناهای محاسبه
        # ========================================================

        # تعداد واحدها
        total_units = units.count()

        # مجموع متراژ
        total_area = (
            units.aggregate(
                total=Sum('area')
            )['total']
            or 0
        )

        # ========================================================
        # برای روش members:
        #
        # تعداد نفرات از فرم خوانده می‌شود.
        #
        # نه از Unit.family_members_count
        #
        # و همان مقدار در UnitExpenseShare.members_count
        # ذخیره می‌شود.
        # ========================================================
        total_members = 0

        members_by_unit = {}

        if split_method == 'members':

            for unit in units:

                members_value = request.POST.get(
                    f'members_{unit.id}',
                    '0'
                )

                try:
                    members_value = (
                        members_value
                        .translate(
                            str.maketrans(
                                '۰۱۲۳۴۵۶۷۸۹',
                                '0123456789'
                            )
                        )
                    )

                    members_count = int(
                        members_value
                    )

                except (
                    ValueError,
                    TypeError
                ):
                    members_count = 0

                # جلوگیری از عدد منفی
                members_count = max(
                    0,
                    members_count
                )

                members_by_unit[
                    unit.id
                ] = members_count

                total_members += members_count

        # ========================================================
        # ایجاد UnitExpenseShare برای تمام واحدها
        # ========================================================
        for unit in units:

            share_amount = 0
            members_count = None

            # ====================================================
            # تقسیم مساوی
            # ====================================================
            if split_method == 'equal':

                if total_units:

                    share_amount = (
                        total_amount
                        / total_units
                    )

            # ====================================================
            # تقسیم بر اساس متراژ
            # ====================================================
            elif split_method == 'area':

                if total_area:

                    share_amount = (
                        total_amount
                        / float(total_area)
                    ) * float(
                        unit.area or 0
                    )

            # ====================================================
            # تقسیم بر اساس تعداد نفرات
            #
            # تعداد نفرات از فرم گرفته شده است.
            #
            # مقدار آن در UnitExpenseShare ذخیره می‌شود.
            # ====================================================
            elif split_method == 'members':

                members_count = (
                    members_by_unit.get(
                        unit.id,
                        0
                    )
                )

                if total_members:

                    share_amount = (
                        total_amount
                        / total_members
                    ) * members_count

                else:

                    share_amount = 0

            # ====================================================
            # هزینه مستقیم
            # ====================================================
            elif split_method == 'direct':

                share_amount = 0

            # ====================================================
            # ذخیره سهم واحد
            # ====================================================
            UnitExpenseShare.objects.create(

                expense=expense,

                unit=unit,

                share_amount=int(
                    round(
                        share_amount
                    )
                ),

                members_count=(
                    members_count
                    if split_method == 'members'
                    else None
                )
            )

        # ========================================================
        # بازگشت به لیست هزینه‌ها
        # ========================================================
        return redirect(
            'apartment:expense_list'
        )

    # ============================================================
    # حالت پیش‌فرض
    # ============================================================
    units = Unit.objects.all().order_by(
        'unit_number'
    )

    return render(
        request,
        'apartment/expense_create.html',
        {
            'units': units,
        }
    )

from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
    else:
        form = AuthenticationForm()

    # برچسب‌ها، راهنماها و پیام‌های فرم ورود به فارسی
    form.fields['username'].label = 'نام کاربری'
    form.fields['password'].label = 'رمز عبور'
    form.fields['username'].widget.attrs.update({
        'class': 'form-control',
        'placeholder': 'نام کاربری خود را وارد کنید',
        'title': 'نام کاربری خود را وارد کنید',
        'autocomplete': 'username',
        'autofocus': True,
    })
    form.fields['password'].widget.attrs.update({
        'class': 'form-control',
        'placeholder': 'رمز عبور خود را وارد کنید',
        'title': 'رمز عبور خود را وارد کنید',
        'autocomplete': 'current-password',
    })
    form.fields['username'].error_messages['required'] = 'وارد کردن نام کاربری الزامی است.'
    form.fields['password'].error_messages['required'] = 'وارد کردن رمز عبور الزامی است.'
    form.error_messages = {
        **form.error_messages,
        'invalid_login': 'نام کاربری یا رمز عبور اشتباه است. لطفاً دوباره تلاش کنید.',
        'inactive': 'این حساب کاربری غیرفعال است.',
    }

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('apartment:home')

    return render(request, 'apartment/login.html', {'form': form})
def logout_view(request):
    logout(request)
    return redirect('apartment:login')
    

@login_required(login_url='apartment:login')
def transaction_debts_api(request):
    """
    API دریافت بدهی‌های یک واحد.

    منابع اصلی بدهی:

    1. UnitMonthlyCharge
       پرداخت‌ها فقط از Transaction.monthly_charge

    2. UnitExpenseShare
       پرداخت‌ها فقط از Transaction.expense_share

    قوانین:

    - پرداخت شارژ ماهانه فقط همان شارژ را تسویه می‌کند.
    - پرداخت هزینه ساختمان فقط همان UnitExpenseShare را تسویه می‌کند.
    - پرداخت یک هزینه ساختمان به هزینه دیگر منتقل نمی‌شود.
    - پرداخت شارژ به هزینه ساختمان منتقل نمی‌شود.
    - پرداخت هزینه ساختمان به شارژ منتقل نمی‌شود.
    - هیچ FIFO یا انتقال خودکار بین بدهی‌ها انجام نمی‌شود.
    - فقط بدهی‌های باز نمایش داده می‌شوند.
    """

    # =========================================================
    # 1. دریافت unit_id
    # =========================================================

    unit_id = request.GET.get('unit_id')

    if not unit_id:
        return JsonResponse(
            {
                'error': 'شناسه واحد ارسال نشده است.'
            },
            status=400
        )

    # =========================================================
    # 2. واکشی واحد
    # =========================================================

    try:

        unit = Unit.objects.get(
            id=unit_id
        )

    except (
        Unit.DoesNotExist,
        ValueError,
        TypeError
    ):

        return JsonResponse(
            {
                'error': 'واحد موردنظر پیدا نشد.'
            },
            status=404
        )

    # =========================================================
    # 3. بررسی دسترسی کاربر
    # =========================================================

    if not request.user.is_superuser:

        try:

            user_unit = request.user.unit

        except Unit.DoesNotExist:

            return JsonResponse(
                {
                    'error':
                        'حساب کاربری شما به هیچ واحدی متصل نیست.'
                },
                status=403
            )

        if user_unit.id != unit.id:

            return JsonResponse(
                {
                    'error':
                        'شما اجازه دسترسی به این واحد را ندارید.'
                },
                status=403
            )

    # =========================================================
    # 4. بدهی‌های هزینه ساختمان
    #
    # منبع بدهی:
    # UnitExpenseShare
    #
    # منبع پرداخت:
    # Transaction.expense_share
    #
    # نکته:
    # هر UnitExpenseShare کاملاً مستقل است.
    # =========================================================

    building_expenses = []

    expense_shares = (
        UnitExpenseShare.objects
        .filter(
            unit=unit
        )
        .select_related(
            'expense'
        )
        .prefetch_related(
            'transactions'
        )
        .order_by(
            'expense__date',
            'expense__time',
            'expense__id'
        )
    )

    # جمع کل سهم هزینه‌ها
    total_building_share = 0

    # جمع کل پرداخت هزینه‌ها
    total_building_paid = 0

    # جمع کل مانده بدهی هزینه‌ها
    total_building_remaining = 0

    for expense_share in expense_shares:

        expense = expense_share.expense

        # =====================================================
        # هزینه مستقیم از صندوق
        #
        # این نوع هزینه بدهی واحد نیست.
        # =====================================================

        if expense.split_method == 'direct':

            continue

        # =====================================================
        # مبلغ سهم واحد
        # =====================================================

        share_amount = int(
            expense_share.share_amount or 0
        )

        # سهم صفر، بدهی محسوب نمی‌شود
        if share_amount <= 0:

            continue

        # =====================================================
        # پرداخت‌های متصل مستقیم به همین UnitExpenseShare
        #
        # بسیار مهم:
        #
        # فقط این تراکنش‌ها محاسبه می‌شوند:
        #
        # Transaction.expense_share_id
        # == expense_share.id
        #
        # هیچ تراکنش دیگری وارد محاسبه نمی‌شود.
        # =====================================================

        paid_amount = (
            expense_share.transactions
            .aggregate(
                total=Sum('amount')
            )
            .get('total')
            or 0
        )

        paid_amount = int(
            paid_amount
        )

        # =====================================================
        # محاسبه مانده بدهی
        # =====================================================

        remaining_amount = max(
            0,
            share_amount - paid_amount
        )

        # =====================================================
        # جمع کلی
        # =====================================================

        total_building_share += share_amount

        total_building_paid += paid_amount

        total_building_remaining += remaining_amount

        # =====================================================
        # اگر تسویه شده است نمایش نده
        # =====================================================

        if remaining_amount <= 0:

            continue

        # =====================================================
        # عنوان هزینه
        # =====================================================

        title = (
            expense.title.strip()
            if expense.title
            and expense.title.strip()
            else expense.get_expense_type_display()
        )

        # =====================================================
        # افزودن بدهی به خروجی
        # =====================================================

        building_expenses.append(
            {
                # شناسه UnitExpenseShare
                'id': expense_share.id,

                'expense_share_id': (
                    expense_share.id
                ),

                # شناسه BuildingExpense
                'expense_id': (
                    expense.id
                ),

                # عنوان هزینه
                'title': title,

                # نوع هزینه
                'expense_type': (
                    expense.expense_type
                ),

                # عنوان فارسی نوع هزینه
                'expense_type_display': (
                    expense.get_expense_type_display()
                ),

                # تاریخ
                'date': (
                    expense.date.strftime('%Y-%m-%d')
                    if expense.date
                    else ''
                ),

                # ساعت
                'time': (
                    expense.time.strftime('%H:%M:%S')
                    if expense.time
                    else ''
                ),

                # سهم کل واحد
                'share_amount': share_amount,

                # پرداخت شده
                'paid_amount': paid_amount,

                # مانده بدهی
                'remaining_amount': (
                    remaining_amount
                ),

                # نام‌های سازگار با API قبلی
                'share': share_amount,

                'paid': paid_amount,

                'remaining': remaining_amount,
            }
        )

    # =========================================================
    # 5. بدهی‌های شارژ ماهانه
    #
    # منبع بدهی:
    # UnitMonthlyCharge
    #
    # منبع پرداخت:
    # Transaction.monthly_charge
    #
    # هر شارژ ماهانه مستقل است.
    # =========================================================

    charge_debts = []

    monthly_charges = (
        UnitMonthlyCharge.objects
        .filter(
            unit=unit
        )
        .prefetch_related(
            'transactions'
        )
        .order_by(
            'charge_date',
            'id'
        )
    )

    # جمع کل شارژها
    total_charge_share = 0

    # جمع کل پرداخت شارژ
    total_charge_paid = 0

    # جمع کل مانده شارژ
    total_charge_remaining = 0

    for monthly_charge in monthly_charges:

        # =====================================================
        # مبلغ شارژ
        # =====================================================

        charge_amount = int(
            monthly_charge.amount or 0
        )

        # =====================================================
        # پرداخت‌های متصل مستقیم به همین UnitMonthlyCharge
        #
        # فقط تراکنش‌هایی که:
        #
        # Transaction.monthly_charge_id
        # == monthly_charge.id
        #
        # هستند محاسبه می‌شوند.
        # =====================================================

        paid_amount = (
            monthly_charge.transactions
            .aggregate(
                total=Sum('amount')
            )
            .get('total')
            or 0
        )

        paid_amount = int(
            paid_amount
        )

        # =====================================================
        # محاسبه مانده بدهی
        # =====================================================

        remaining_amount = max(
            0,
            charge_amount - paid_amount
        )

        # =====================================================
        # جمع کلی
        # =====================================================

        total_charge_share += charge_amount

        total_charge_paid += paid_amount

        total_charge_remaining += (
            remaining_amount
        )

        # =====================================================
        # اگر شارژ تسویه شده است نمایش نده
        # =====================================================

        if remaining_amount <= 0:

            continue

        # =====================================================
        # افزودن بدهی شارژ به خروجی
        # =====================================================

        charge_debts.append(
            {
                # شناسه UnitMonthlyCharge
                'id': monthly_charge.id,

                'monthly_charge_id': (
                    monthly_charge.id
                ),

                # عنوان شارژ
                'title': (
                    monthly_charge.title
                ),

                # مبلغ کل شارژ
                'share_amount': (
                    charge_amount
                ),

                # مبلغ پرداخت شده
                'paid_amount': (
                    paid_amount
                ),

                # مانده بدهی
                'remaining_amount': (
                    remaining_amount
                ),

                # نام‌های سازگار با API قبلی
                'share': charge_amount,

                'paid': paid_amount,

                'remaining': remaining_amount,

                # سال شمسی
                'jalali_year': (
                    monthly_charge.jalali_year
                ),

                # ماه شمسی
                'jalali_month': (
                    monthly_charge.jalali_month
                ),

                # تاریخ میلادی
                'charge_date': (
                    monthly_charge.charge_date.strftime(
                        '%Y-%m-%d'
                    )
                    if monthly_charge.charge_date
                    else ''
                ),
            }
        )

    # =========================================================
    # 6. پاسخ نهایی API
    # =========================================================

    return JsonResponse(
        {
            # =================================================
            # اطلاعات واحد
            # =================================================

            'unit_id': unit.id,

            'unit_number': unit.unit_number,

            # =================================================
            # هزینه‌های ساختمان
            # =================================================

            'building_expenses': (
                building_expenses
            ),

            'building_expenses_summary': {

                'share': (
                    total_building_share
                ),

                'paid': (
                    total_building_paid
                ),

                'remaining': (
                    total_building_remaining
                ),
            },

            # =================================================
            # شارژهای ماهانه
            # =================================================

            'charge': {

                'share': (
                    total_charge_share
                ),

                'paid': (
                    total_charge_paid
                ),

                'remaining': (
                    total_charge_remaining
                ),

                'debts': (
                    charge_debts
                ),
            },

            # =================================================
            # وضعیت کلی بدهی
            # =================================================

            'has_building_expense_debt': (
                bool(building_expenses)
            ),

            'has_charge_debt': (
                bool(charge_debts)
            ),

            'has_any_debt': (
                bool(building_expenses)
                or bool(charge_debts)
            ),

            'total_debt': (
                total_building_remaining
                + total_charge_remaining
            ),
        }
    )

#unpaid: ********************************************************************
@login_required(login_url='apartment:login')
def unpaid_reports_view(request):
    """
    گزارش وضعیت بدهی واحدها.

    منبع اصلی محاسبه بدهی:
        calculate_unit_debts()

    شامل:

    1. شارژهای ماهانه
        UnitMonthlyCharge

    2. هزینه‌های ساختمان
        UnitExpenseShare

    نکته:

    تمام محاسبات پرداخت و بدهی در
    apartment/debt_calculator.py
    انجام می‌شود.

    این View فقط نتیجه محاسبه را برای نمایش
    در جدول گزارش آماده می‌کند.
    """
    # ============================================================
    # 1. دریافت واحدها بر اساس سطح دسترسی
    # ============================================================
    units = Unit.objects.none()
    if request.user.is_superuser:
        units = (
            Unit.objects
            .all()
            .order_by('unit_number')
        )
    else:
        if (
            hasattr(request.user, 'unit')
            and request.user.unit
        ):
            units = (
                Unit.objects
                .filter(
                    id=request.user.unit.id
                )
            )
    # ============================================================
    # 2. دریافت فیلتر تاریخ گزارش
    # ============================================================
    start_str = request.GET.get(
        "start_date"
    )
    end_str = request.GET.get(
        "end_date"
    )
    # ============================================================
    # 3. آماده‌سازی خروجی
    # ============================================================
    report_data = []
    # ============================================================
    # 4. تعریف ستون‌های گزارش
    # ============================================================
    dynamic_columns = set()
    # ------------------------------------------------------------
    # ستون ثابت شارژ ساختمان
    #
    # تمام UnitMonthlyCharge ها در این ستون قرار می‌گیرند.
    # ------------------------------------------------------------
    dynamic_columns.add(
        'شارژ ساختمان'
    )
    # ============================================================
    # 5. دریافت عنوان هزینه‌های ساختمان
    # ============================================================
    all_expense_titles = (
        BuildingExpense.objects
        .values_list(
            'title',
            flat=True
        )
        .distinct()
    )
    for title in all_expense_titles:
        if title and title.strip():
            dynamic_columns.add(
                title.strip()
            )
    # ============================================================
    # 6. دریافت نوع هزینه‌های ساختمان
    # ============================================================
    all_expense_types = (
        BuildingExpense.objects
        .values_list(
            'expense_type',
            flat=True
        )
        .distinct()
    )
    type_map = dict(
        BuildingExpense.EXPENSE_TYPES
    )
    type_label_map = {
        label: code
        for code, label in BuildingExpense.EXPENSE_TYPES
    }
    for expense_type in all_expense_types:
        if expense_type in type_map:
            dynamic_columns.add(
                type_map[expense_type]
            )
    # ------------------------------------------------------------
    # ستون «متفرقه» همیشه نمایش داده شود، حتی بدون هزینه ثبت‌شده
    # (در انتهای ستون‌ها قرار می‌گیرد)
    # ------------------------------------------------------------
    misc_label = type_map.get('misc')
    if misc_label:
        dynamic_columns.discard(misc_label)
    # ============================================================
    # 7. مرتب‌سازی ستون‌ها
    # ============================================================
    dynamic_columns = sorted(
        list(dynamic_columns)
    )
    if misc_label:
        dynamic_columns.append(misc_label)
    # ============================================================
    # 8. محاسبه بدهی هر واحد
    # ============================================================
    for unit in units:
        # --------------------------------------------------------
        # محاسبه تمام بدهی‌های واحد
        #
        # منبع اصلی:
        # debt_calculator.py
        # --------------------------------------------------------
        calc_result = calculate_unit_debts(
            unit=unit,
            start_date=start_str,
            end_date=end_str
        )
        # --------------------------------------------------------
        # وضعیت ستون‌ها
        # --------------------------------------------------------
        debts_status = {}
        # ========================================================
        # بررسی هر ستون
        # ========================================================
        for column in dynamic_columns:
            # ----------------------------------------------------
            # ستون شارژ ساختمان
            #
            # تمام بدهی‌های نوع monthly_charge
            # در این ستون تجمیع می‌شوند.
            # ----------------------------------------------------
            if column == 'شارژ ساختمان':
                has_monthly_charge_debt = any(
                    debt["debt_type"]
                    == "monthly_charge"
                    and debt["remaining_debt"]
                    > 0.01
                    for debt
                    in calc_result["debts"]
                )
                debts_status[column] = (
                    has_monthly_charge_debt
                )
                continue
            # ----------------------------------------------------
            # سایر هزینه‌های ساختمان
            #
            # تطبیق با عنوان هزینه یا نوع هزینه (برای ستون‌های نوع)
            # ----------------------------------------------------
            column_type_code = type_label_map.get(column)
            has_expense_debt = any(
                debt["debt_type"]
                == "building_expense"
                and debt["remaining_debt"]
                > 0.01
                and (
                    debt["title"] == column
                    or (
                        column_type_code
                        and debt.get("expense_type")
                        == column_type_code
                    )
                )
                for debt
                in calc_result["debts"]
            )
            debts_status[column] = (
                has_expense_debt
            )
        # ========================================================
        # افزودن اطلاعات واحد به گزارش
        # ========================================================
        report_data.append({
            "unit": unit,
            "zipped_debts": zip(
                dynamic_columns,
                [
                    debts_status.get(
                        column,
                        False
                    )
                    for column
                    in dynamic_columns
                ]
            ),
            "has_any_debt": (
                calc_result["has_any_debt"]
            ),
        })
    # ============================================================
    # 9. Context
    # ============================================================
    parsed_start = parse_input_date(start_str)
    parsed_end = parse_input_date(end_str)
    context = {
        "report_data": report_data,
        "dynamic_columns": dynamic_columns,
        "start_date": start_str,
        "end_date": end_str,
        "start_date_display": (
            localized_date_string(parsed_start) if parsed_start else ''
        ),
        "end_date_display": (
            localized_date_string(parsed_end) if parsed_end else ''
        ),
    }
    # ============================================================
    # 10. نمایش صفحه
    # ============================================================
    return render(
        request,
        "apartment/unpaid_report.html",
        context
    )

@login_required(login_url='apartment:login')
def unpaid_detail_api(request):
    """
    API نمایش جزئیات بدهی‌های پرداخت‌نشده یک واحد.

    منبع اصلی محاسبات:
        calculate_unit_debts()

    قوانین:

    1. شارژ ماهانه:
        UnitMonthlyCharge
        +
        Transaction.monthly_charge

    2. هزینه ساختمان:
        UnitExpenseShare
        +
        Transaction.expense_share

    3. پرداخت هر بدهی فقط برای همان بدهی محاسبه می‌شود.

    4. پرداخت یک شارژ ماهانه به شارژ ماه بعد منتقل نمی‌شود.

    5. شارژهای قبل از Unit.charge_start_date
        توسط calculate_unit_debts حذف می‌شوند.
    """
    # ============================================================
    # 1. دریافت پارامترهای درخواست
    # ============================================================
    unit_id = request.GET.get("unit_id")
    category = request.GET.get("category")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    # ============================================================
    # 2. بررسی سطح دسترسی
    # ============================================================
    if not request.user.is_superuser:
        if (
            not hasattr(request.user, "unit")
            or not request.user.unit
            or str(request.user.unit.id) != str(unit_id)
        ):
            return JsonResponse(
                {
                    "error": "عدم دسترسی"
                },
                status=403
            )
    # ============================================================
    # 3. دریافت واحد
    # ============================================================
    unit = get_object_or_404(
        Unit,
        id=unit_id
    )
    # ============================================================
    # 4. محاسبه تمام بدهی‌های واحد
    #
    # تمام منطق محاسبات در debt_calculator.py انجام می‌شود.
    # ============================================================
    result = calculate_unit_debts(
        unit=unit,
        start_date=start_date,
        end_date=end_date
    )
    # ============================================================
    # 5. متغیرهای خروجی
    # ============================================================
    unpaid_items = []
    grand_total_debt = 0
    # ------------------------------------------------------------
    # نقشه عنوان فارسی نوع هزینه به کد آن
    # ------------------------------------------------------------
    type_label_map = {
        label: code
        for code, label in BuildingExpense.EXPENSE_TYPES
    }
    selected_type_code = type_label_map.get(
        category
    )
    # ============================================================
    # 6. بررسی بدهی‌ها
    # ============================================================
    for debt in result["debts"]:
        remaining = debt["remaining_debt"]
        # --------------------------------------------------------
        # فقط بدهی‌های پرداخت‌نشده
        # --------------------------------------------------------
        if remaining <= 0.01:
            continue
        # --------------------------------------------------------
        # تعیین تطابق دسته‌بندی
        # --------------------------------------------------------
        debt_matches_category = False
        # --------------------------------------------------------
        # حالت نمایش همه بدهی‌ها
        # --------------------------------------------------------
        if category == "all":
            debt_matches_category = True
        # --------------------------------------------------------
        # حالت ستون شارژ ساختمان
        #
        # تمام UnitMonthlyCharge ها باید در این دسته باشند.
        # --------------------------------------------------------
        elif category == "شارژ ساختمان":
            if debt["debt_type"] == "monthly_charge":
                debt_matches_category = True
        # --------------------------------------------------------
        # حالت هزینه ساختمان
        #
        # تطبیق بر اساس عنوان هزینه یا نوع هزینه
        # --------------------------------------------------------
        else:
            if (
                debt["debt_type"] == "building_expense"
                and (
                    debt["title"] == category
                    or (
                        selected_type_code
                        and debt.get("expense_type")
                        == selected_type_code
                    )
                )
            ):
                debt_matches_category = True
        # --------------------------------------------------------
        # اگر بدهی مربوط به دسته انتخاب‌شده نیست
        # --------------------------------------------------------
        if not debt_matches_category:
            continue
        # ========================================================
        # تبدیل تاریخ میلادی به شمسی
        # ========================================================
        j_date = localized_date_string(debt["date"])
        # ========================================================
        # جمع کل بدهی
        # ========================================================
        grand_total_debt += remaining
        # ========================================================
        # افزودن به لیست خروجی
        # ========================================================
        unpaid_items.append({
            "title": translation.gettext(debt["title"]),
            "date": j_date,
            "total_amount": localized_number(
                debt.get('total_amount', 0)
            ),
            "share_amount": localized_number(
                debt.get('share_amount', 0)
            ),
            "remaining_debt": localized_number(remaining),
        })
    # ============================================================
    # 7. مرتب‌سازی جزئیات بر اساس تاریخ
    # ============================================================
    unpaid_items.sort(
        key=lambda item: item["date"]
    )
    # ============================================================
    # 8. ارسال پاسخ JSON
    # ============================================================
    return JsonResponse({
        "unit_number": unit.unit_number,
        "unpaid_items": unpaid_items,
        "grand_total_debt": localized_number(grand_total_debt),
    })

@login_required(login_url='apartment:login')
def expense_distribution_detail(request, expense_id):
    """
    نمایش دقیق جدول سهم واحدها از یک هزینه خاص.

    منبع اصلی محاسبه:
    UnitExpenseShare

    نکته مهم:
    مقدار تعداد نفرات، متراژ و سهم مالی
    از زمان ثبت هزینه ذخیره شده است
    و دیگر از Unit خوانده نمی‌شود.
    """
    expense = get_object_or_404(
        BuildingExpense,
        id=expense_id
    )
    # =====================================================
    # دریافت سهم‌های ذخیره شده
    # =====================================================
    shares = (
        UnitExpenseShare.objects
        .filter(
            expense=expense
        )
        .select_related(
            'unit'
        )
        .order_by(
            'unit__unit_number'
        )
    )
    distribution_list = []
    for share in shares:
        unit = share.unit
        # ---------------------------------------------
        # متن مبنای محاسبه
        # ---------------------------------------------
        if expense.split_method == 'equal':
            basis_text = (
                "تقسیم مساوی بین واحدها"
            )
        elif expense.split_method == 'area':
            basis_text = (
                f"متراژ واحد "
                f"({unit.area} متر)"
            )
        elif expense.split_method == 'members':
            basis_text = (
                f"تعداد نفرات هنگام ثبت هزینه "
                f"({share.members_count} نفر)"
            )
        elif expense.split_method == 'direct':
            basis_text = (
                "پرداخت از صندوق ساختمان"
            )
        else:
            basis_text = "-"
        distribution_list.append({
            'unit_number':
                unit.unit_number,
            'owner_name':
                f"{unit.first_name} {unit.last_name}",
            'basis_text':
                basis_text,
            'share_amount':
                share.share_amount,
            # اطلاعات اضافی در صورت نیاز در template
            'members_count':
                share.members_count,
            'area':
                unit.area
        })
    context = {
        'expense':
            expense,
        'distribution_list':
            distribution_list,
    }
    return render(
        request,
        'apartment/expense_distribution.html',
        context
    )
        


#دستی
@login_required(login_url='apartment:login')
def transaction_allocation_view(request):
    """
    تخصیص دستی Transaction موجود به بدهی واقعی واحد.

    یک Transaction جدید ایجاد نمی‌شود.

    فقط یکی از این دو ارتباط ایجاد می‌شود:

        Transaction.expense_share
            یا
        Transaction.monthly_charge

    هر Transaction فقط می‌تواند به یک بدهی متصل باشد.
    """

    # ============================================================
    # 1. واحدهای قابل دسترسی کاربر
    # ============================================================

    if request.user.is_superuser:

        units = (
            Unit.objects
            .all()
            .order_by('unit_number')
        )

    else:

        try:
            user_unit = request.user.unit

        except Unit.DoesNotExist:
            user_unit = None

        if not user_unit:

            messages.error(
                request,
                "حساب کاربری شما به هیچ واحدی متصل نیست."
            )

            return redirect(
                'apartment:transaction_list'
            )

        units = (
            Unit.objects
            .filter(
                id=user_unit.id
            )
        )

    # ============================================================
    # 2. تشخیص واحد انتخاب شده
    # ============================================================

    selected_unit_id = request.GET.get(
        'unit_id'
    )

    if request.method == 'POST':

        selected_unit_id = request.POST.get(
            'unit_id'
        )

    selected_unit = None

    if selected_unit_id:

        try:

            selected_unit = units.get(
                id=int(selected_unit_id)
            )

        except (
            Unit.DoesNotExist,
            ValueError,
            TypeError
        ):

            selected_unit = None

    # ============================================================
    # اگر واحد انتخاب نشده باشد
    # ============================================================

    if request.method == 'POST' and not selected_unit:

        messages.error(
            request,
            "واحد انتخاب شده معتبر نیست."
        )

        return redirect(
            'apartment:transaction_allocation'
        )

    # ============================================================
    # 3. پردازش POST
    # ============================================================

    if request.method == 'POST':

        transaction_id = request.POST.get(
            'transaction_id'
        )

        allocation_type = request.POST.get(
            'allocation_type'
        )

        allocation_id = request.POST.get(
            'allocation_id'
        )

        # ========================================================
        # بررسی Transaction
        # ========================================================

        if not transaction_id:

            messages.error(
                request,
                "ابتدا یک پرداخت را انتخاب کنید."
            )

            return redirect(
                f"{reverse('apartment:transaction_allocation')}"
                f"?unit_id={selected_unit.id}"
            )

        try:

            transaction = (
                Transaction.objects
                .select_related(
                    'unit',
                    'expense_share',
                    'expense_share__expense',
                    'monthly_charge',
                )
                .get(
                    id=int(transaction_id),
                    unit=selected_unit
                )
            )

        except (
            Transaction.DoesNotExist,
            ValueError,
            TypeError
        ):

            messages.error(
                request,
                "پرداخت انتخاب شده معتبر نیست."
            )

            return redirect(
                f"{reverse('apartment:transaction_allocation')}"
                f"?unit_id={selected_unit.id}"
            )

        # ========================================================
        # تراکنش نباید قبلاً تخصیص داده شده باشد
        # ========================================================

        if (
            transaction.expense_share_id
            or transaction.monthly_charge_id
        ):

            messages.error(
                request,
                (
                    "این پرداخت قبلاً به یک بدهی متصل شده است. "
                    "برای تغییر مقصد، ابتدا باید تخصیص قبلی حذف شود."
                )
            )

            return redirect(
                f"{reverse('apartment:transaction_allocation')}"
                f"?unit_id={selected_unit.id}"
            )

        # ========================================================
        # بررسی انتخاب نوع بدهی
        # ========================================================

        if allocation_type not in [
            'expense_share',
            'monthly_charge'
        ]:

            messages.error(
                request,
                "نوع بدهی انتخاب شده معتبر نیست."
            )

            return redirect(
                f"{reverse('apartment:transaction_allocation')}"
                f"?unit_id={selected_unit.id}"
            )

        # ========================================================
        # بررسی انتخاب مقصد
        # ========================================================

        if not allocation_id:

            messages.error(
                request,
                "ابتدا مقصد پرداخت را انتخاب کنید."
            )

            return redirect(
                f"{reverse('apartment:transaction_allocation')}"
                f"?unit_id={selected_unit.id}"
            )

        # ============================================================
        # 4. تخصیص به UnitExpenseShare
        # ============================================================

        if allocation_type == 'expense_share':

            try:

                expense_share = (
                    UnitExpenseShare.objects
                    .select_related(
                        'unit',
                        'expense'
                    )
                    .get(
                        id=int(allocation_id),
                        unit=selected_unit
                    )
                )

            except (
                UnitExpenseShare.DoesNotExist,
                ValueError,
                TypeError
            ):

                messages.error(
                    request,
                    "سهم هزینه انتخاب شده معتبر نیست."
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # نوع Transaction باید با نوع هزینه یکی باشد
            # ========================================================

            if (
                transaction.transaction_type
                != expense_share.expense.expense_type
            ):

                messages.error(
                    request,
                    (
                        "نوع پرداخت با نوع هزینه انتخاب شده "
                        "مطابقت ندارد."
                    )
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # مجموع پرداخت‌های قبلی
            # ========================================================

            existing_paid = (
                Transaction.objects
                .filter(
                    expense_share=expense_share
                )
                .exclude(
                    id=transaction.id
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )

            remaining = max(
                0,
                expense_share.share_amount
                - existing_paid
            )

            # ========================================================
            # جلوگیری از بیش پرداخت
            # ========================================================

            if transaction.amount > remaining:

                messages.error(
                    request,
                    (
                        "مبلغ پرداخت بیشتر از مانده بدهی این هزینه است. "
                        f"مانده بدهی: {remaining:,} ریال"
                    )
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # تخصیص
            # ========================================================

            transaction.expense_share = expense_share
            transaction.monthly_charge = None

            try:

                transaction.full_clean()

                transaction.save(
                    update_fields=[
                        'expense_share',
                        'monthly_charge'
                    ]
                )

            except ValidationError as e:

                messages.error(
                    request,
                    f"خطا در تخصیص پرداخت: {e}"
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            messages.success(
                request,
                (
                    f"پرداخت {transaction.amount:,} ریالی "
                    f"با موفقیت به هزینه "
                    f"«{expense_share.expense_title}» "
                    f"واحد {selected_unit.unit_number} "
                    f"متصل شد."
                )
            )

        # ============================================================
        # 5. تخصیص به UnitMonthlyCharge
        # ============================================================

        elif allocation_type == 'monthly_charge':

            try:

                monthly_charge = (
                    UnitMonthlyCharge.objects
                    .select_related(
                        'unit'
                    )
                    .get(
                        id=int(allocation_id),
                        unit=selected_unit
                    )
                )

            except (
                UnitMonthlyCharge.DoesNotExist,
                ValueError,
                TypeError
            ):

                messages.error(
                    request,
                    "شارژ ماهانه انتخاب شده معتبر نیست."
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # Transaction باید از نوع charge باشد
            # ========================================================

            if transaction.transaction_type != 'charge':

                messages.error(
                    request,
                    (
                        "این پرداخت از نوع شارژ ماهانه نیست "
                        "و نمی‌تواند به شارژ ماهانه متصل شود."
                    )
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # محاسبه پرداخت‌های قبلی
            # ========================================================

            existing_paid = (
                Transaction.objects
                .filter(
                    monthly_charge=monthly_charge
                )
                .exclude(
                    id=transaction.id
                )
                .aggregate(
                    total=Sum('amount')
                )
                .get('total')
                or 0
            )

            remaining = max(
                0,
                monthly_charge.amount
                - existing_paid
            )

            # ========================================================
            # جلوگیری از بیش پرداخت
            # ========================================================

            if transaction.amount > remaining:

                messages.error(
                    request,
                    (
                        "مبلغ پرداخت بیشتر از مانده شارژ این ماه است. "
                        f"مانده شارژ: {remaining:,} ریال"
                    )
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            # ========================================================
            # اتصال Transaction به شارژ ماهانه
            # ========================================================

            transaction.monthly_charge = monthly_charge
            transaction.expense_share = None

            try:

                transaction.full_clean()

                transaction.save(
                    update_fields=[
                        'monthly_charge',
                        'expense_share'
                    ]
                )

            except ValidationError as e:

                messages.error(
                    request,
                    f"خطا در تخصیص پرداخت: {e}"
                )

                return redirect(
                    f"{reverse('apartment:transaction_allocation')}"
                    f"?unit_id={selected_unit.id}"
                )

            messages.success(
                request,
                (
                    f"پرداخت {transaction.amount:,} ریالی "
                    f"با موفقیت به "
                    f"«{monthly_charge.title}» "
                    f"واحد {selected_unit.unit_number} "
                    f"متصل شد."
                )
            )

        # ========================================================
        # Redirect بعد از تخصیص
        # ========================================================

        return redirect(
            f"{reverse('apartment:transaction_allocation')}"
            f"?unit_id={selected_unit.id}"
        )

    # ============================================================
    # 6. تراکنش‌های بدون تخصیص
    # ============================================================

    unallocated_transactions = []

    if selected_unit:

        unallocated_transactions = (
            Transaction.objects
            .filter(
                unit=selected_unit,
                expense_share__isnull=True,
                monthly_charge__isnull=True
            )
            .order_by(
                'transaction_date',
                'transaction_time',
                'id'
            )
        )

    # ============================================================
    # 7. سهم هزینه‌های واحد
    # ============================================================

    expense_shares = []

    if selected_unit:

        expense_shares = (
            UnitExpenseShare.objects
            .filter(
                unit=selected_unit
            )
            .select_related(
                'expense'
            )
            .order_by(
                'expense__date',
                'expense__id'
            )
        )

    # ============================================================
    # 8. شارژهای ماهانه واحد
    # ============================================================

    monthly_charges = []

    if selected_unit:

        monthly_charges = (
            UnitMonthlyCharge.objects
            .filter(
                unit=selected_unit
            )
            .order_by(
                'charge_date',
                'id'
            )
        )

    # ============================================================
    # 9. Context
    # ============================================================

    context = {

        'units': units,

        'selected_unit': selected_unit,

        'unallocated_transactions': (
            unallocated_transactions
        ),

        'expense_shares': (
            expense_shares
        ),

        'monthly_charges': (
            monthly_charges
        ),

    }

    return render(
        request,
        'apartment/transaction_allocation.html',
        context
    )

@login_required(login_url='apartment:login')
def create_monthly_charges(request):
    """
    ایجاد شارژ ماهانه برای تمام واحدها برای یک ماه مشخص.
    """
    if request.method == 'POST':
        try:
            year = int(clean_persian_numbers(request.POST.get('year')))
            month = int(clean_persian_numbers(request.POST.get('month')))
        except (TypeError, ValueError):
            messages.error(request, "تاریخ وارد شده معتبر نیست.")
            return redirect('apartment:create_monthly_charges')
        # مقدار شارژ را از تنظیمات هر واحد یا یک مقدار ثابت
        # می‌توان از input دریافت کرد
        charge_amount_per_unit = request.POST.get('charge_amount')
        # اگر مدیر مبلغ را وارد نکرده باشد، از مقدار پیش‌فرض هر واحد استفاده می‌شود
        use_unit_default = not charge_amount_per_unit or charge_amount_per_unit.strip() == ''

        # در حالت انگلیسی، ورودی سال/ماه میلادی است.
        # در حالت فارسی (یا سال جلالی) ورودی شمسی است.
        language = (translation.get_language() or 'fa').lower()
        try:
            if language.startswith('en') or year >= 1700:
                from datetime import date as _greogrian_date
                gregorian_date = _greogrian_date(year, month, 1)
                jdate = jdatetime.date.fromgregorian(date=gregorian_date)
            else:
                jdate = jdatetime.date(year, month, 1)
                gregorian_date = jdate.togregorian()
        except (ValueError, TypeError):
            messages.error(request, "تاریخ وارد شده معتبر نیست.")
            return redirect('apartment:create_monthly_charges')

        j_year = jdate.year
        j_month = jdate.month

        units = Unit.objects.all()
        created_count = 0
        for unit in units:
            # اگر تاریخ شروع شارژ تعیین شده و این ماه قبل از آن است، ایجاد نکن
            if unit.charge_start_date:
                # تبدیل charge_start_date به شمسی برای مقایسه
                start_jdate = jdatetime.date.fromgregorian(date=unit.charge_start_date)
                if (j_year < start_jdate.year) or (j_year == start_jdate.year and j_month < start_jdate.month):
                    continue
            
            # تعیین مبلغ شارژ
            if use_unit_default:
                amount = unit.monthly_charge
            else:
                try:
                    amount = int(charge_amount_per_unit.replace(',', '').strip())
                except:
                    amount = unit.monthly_charge
            
            # ایجاد یا دریافت رکورد
            obj, created = UnitMonthlyCharge.objects.get_or_create(
                unit=unit,
                jalali_year=j_year,
                jalali_month=j_month,
                defaults={
                    'charge_date': gregorian_date,
                    'amount': amount,
                }
            )
            if created:
                created_count += 1

        messages.success(
            request,
            f"شارژ ماه {j_month} سال {j_year} برای {created_count} واحد ایجاد شد."
        )
        return redirect('apartment:monthly_charge_list')

    # GET: نمایش فرم
    language = (translation.get_language() or 'fa').lower()
    now = timezone.now()
    if language.startswith('en'):
        current_year = now.year
        current_month = now.month
    else:
        current_jdate = jdatetime.datetime.now().date()
        current_year = current_jdate.year
        current_month = current_jdate.month
    context = {
        'current_year': current_year,
        'current_month': current_month,
        'units': Unit.objects.all(),
    }
    return render(request, 'apartment/create_monthly_charges.html', context)

@login_required(login_url='apartment:login')
def monthly_charge_list(request):
    charges = UnitMonthlyCharge.objects.select_related('unit').order_by('-charge_date', 'unit__unit_number')
    return render(request, 'apartment/monthly_charge_list.html', {'charges': charges})

@staff_member_required(login_url='apartment:login')
def monthly_charge_delete(request, pk):
    charge = get_object_or_404(UnitMonthlyCharge, pk=pk)
    if request.method == 'POST':
        # حذف همه تراکنش‌های متصل به این شارژ
        Transaction.objects.filter(monthly_charge=charge).delete()
        # سپس خود شارژ حذف می‌شود
        charge.delete()
        messages.success(request, "شارژ و تراکنش‌های مرتبط با آن حذف شدند.")
    return redirect('apartment:monthly_charge_list')


# ============================================================
# SITE SETTINGS
# تنظیمات سراسری سایت (فقط مدیر ارشد)
# ============================================================

@login_required(login_url='apartment:login')
def site_settings_view(request):
    """
    صفحه تنظیمات سایت.

    تنها مدیر ارشد (superuser) به این صفحه دسترسی دارد.
    """
    if not request.user.is_superuser:
        raise PermissionDenied

    settings_obj = SiteSettings.get_solo()

    if request.method == 'POST':
        settings_obj.show_language_switcher = (
            request.POST.get('show_language_switcher') == 'on'
        )
        settings_obj.save()
        messages.success(
            request,
            "تنظیمات سایت با موفقیت ذخیره شد."
        )
        return redirect('apartment:site_settings')

    return render(
        request,
        'apartment/site_settings.html',
        {'site_settings': settings_obj},
    )