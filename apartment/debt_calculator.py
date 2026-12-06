from django.db.models import Sum
from .models import (
    Unit,
    Transaction,
    UnitMonthlyCharge,
    UnitExpenseShare,
)
import jdatetime
def calculate_unit_debts(unit, start_date=None, end_date=None):
    """
    محاسبه کامل بدهی‌های یک واحد شامل:
    1. شارژهای ماهانه
        - منبع بدهی: UnitMonthlyCharge
        - شروع محاسبه بر اساس Unit.charge_start_date
        - پرداخت‌ها فقط از Transaction.monthly_charge محاسبه می‌شوند.
    2. هزینه‌های ساختمان
        - منبع بدهی: UnitExpenseShare
        - پرداخت‌ها فقط از Transaction.expense_share محاسبه می‌شوند.
        - هزینه‌های direct برای واحد بدهی ایجاد نمی‌کنند.
    نکته مهم:
    پرداخت هر بدهی فقط برای همان بدهی محاسبه می‌شود
    و به بدهی دیگری منتقل نمی‌شود.
    فیلترهای start_date و end_date مربوط به گزارش هستند
    و فقط بدهی‌های داخل محدوده انتخاب‌شده را نمایش می‌دهند.
    برای شارژ ماهانه:
    - اگر Unit.charge_start_date وجود داشته باشد،
      هیچ شارژی قبل از آن تاریخ محاسبه نمی‌شود.
    """
    # ============================================================
    # 1. تابع تبدیل تاریخ
    # ============================================================
    def parse_date(value):
        """
        تبدیل تاریخ ورودی به date میلادی.
        ورودی می‌تواند یکی از موارد زیر باشد:
        - datetime.date
        - رشته میلادی: YYYY-MM-DD
        - رشته شمسی: YYYY/MM/DD
        - اعداد فارسی یا عربی
        """
        if not value:
            return None
        # اگر قبلاً یک date یا datetime باشد
        if hasattr(value, 'year') and hasattr(value, 'month'):
            # datetime را به date تبدیل می‌کنیم
            if hasattr(value, 'date'):
                try:
                    return value.date()
                except Exception:
                    pass
            return value
        if not isinstance(value, str):
            return None
        value = value.strip()
        if not value:
            return None
        try:
            # ----------------------------------------------------
            # تبدیل اعداد فارسی و عربی به انگلیسی
            # ----------------------------------------------------
            translation_table = str.maketrans(
                "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
                "01234567890123456789"
            )
            value = value.translate(translation_table)
            # ----------------------------------------------------
            # تشخیص جداکننده تاریخ
            # ----------------------------------------------------
            if '-' in value:
                parts = value.split('-')
            else:
                parts = value.split('/')
            if len(parts) != 3:
                return None
            year, month, day = map(int, parts)
            # ----------------------------------------------------
            # اگر سال شمسی باشد
            # ----------------------------------------------------
            if year < 1700:
                return jdatetime.date(
                    year,
                    month,
                    day
                ).togregorian()
            # ----------------------------------------------------
            # اگر سال میلادی باشد
            # ----------------------------------------------------
            from datetime import date
            return date(
                year,
                month,
                day
            )
        except (ValueError, TypeError):
            return None
    # ============================================================
    # 2. تبدیل فیلترهای تاریخ گزارش
    # ============================================================
    start_gregorian = parse_date(start_date)
    end_gregorian = parse_date(end_date)
    # ============================================================
    # 3. دریافت تاریخ شروع شارژ مخصوص همین واحد
    # ============================================================
    charge_start_date = getattr(
        unit,
        'charge_start_date',
        None
    )
    # ============================================================
    # 4. لیست نهایی بدهی‌ها
    # ============================================================
    unit_debts = []
    # ============================================================
    # 5. محاسبه شارژهای ماهانه
    # ============================================================
    monthly_charges = list(
        UnitMonthlyCharge.objects
        .filter(
            unit=unit
        )
        .order_by(
            'charge_date',
            'id'
        )
    )
    # --------------------------------------------------------
    # پرداخت‌های همه شارژهای این واحد در یک کوئری
    # --------------------------------------------------------
    monthly_paid_map = dict(
        Transaction.objects
        .filter(
            unit=unit,
            monthly_charge__in=monthly_charges
        )
        .values(
            'monthly_charge_id'
        )
        .annotate(
            total=Sum('amount')
        )
        .values_list(
            'monthly_charge_id',
            'total'
        )
    )
    for monthly_charge in monthly_charges:
        charge_date = monthly_charge.charge_date
        # --------------------------------------------------------
        # اگر تاریخ شروع شارژ واحد مشخص شده باشد،
        # هیچ شارژی قبل از آن نباید بدهی محسوب شود.
        # --------------------------------------------------------
        if charge_start_date:
            if charge_date < charge_start_date:
                continue
        # --------------------------------------------------------
        # فیلتر تاریخ شروع گزارش
        # --------------------------------------------------------
        if start_gregorian:
            if charge_date < start_gregorian:
                continue
        # --------------------------------------------------------
        # فیلتر تاریخ پایان گزارش
        # --------------------------------------------------------
        if end_gregorian:
            if charge_date > end_gregorian:
                continue
        # --------------------------------------------------------
        # محاسبه پرداخت‌های واقعی همین شارژ
        #
        # پرداخت این شارژ فقط از تراکنش‌هایی خوانده می‌شود
        # که به همین UnitMonthlyCharge متصل هستند.
        # --------------------------------------------------------
        paid_amount = int(
            monthly_paid_map.get(
                monthly_charge.id,
                0
            )
            or 0
        )
        # --------------------------------------------------------
        # مبلغ اصلی شارژ
        # --------------------------------------------------------
        total_amount = int(
            monthly_charge.amount
        )
        # --------------------------------------------------------
        # محاسبه مانده بدهی
        # --------------------------------------------------------
        remaining_debt = max(
            0,
            total_amount - paid_amount
        )
        # --------------------------------------------------------
        # عنوان شارژ
        # --------------------------------------------------------
        title = (
            monthly_charge.title
            if monthly_charge.title
            else 'شارژ ساختمان'
        )
        # --------------------------------------------------------
        # اضافه کردن شارژ به لیست بدهی‌ها
        # --------------------------------------------------------
        unit_debts.append({
            # عنوان نمایشی
            'title': title,
            # تاریخ شارژ
            'date': charge_date,
            # مبلغ کل شارژ
            'total_amount': total_amount,
            # سهم واحد
            'share_amount': total_amount,
            # مبلغ پرداخت شده
            'paid_amount': paid_amount,
            # مانده بدهی
            'remaining_debt': remaining_debt,
            # نوع بدهی
            'debt_type': 'monthly_charge',
            # نوع هزینه (برای شارژ ماهانه وجود ندارد)
            'expense_type': None,
            'expense_type_display': None,
            # شناسه شارژ ماهانه
            'monthly_charge_id': monthly_charge.id,
            # شناسه هزینه ساختمان
            'expense_id': None,
            # شناسه سهم هزینه
            'expense_share_id': None,
            # شیء اصلی شارژ
            'monthly_charge': monthly_charge,
            # شیء سهم هزینه
            'expense_share': None,
        })
    # ============================================================
    # 6. محاسبه هزینه‌های ساختمان
    # ============================================================
    expense_shares = list(
        UnitExpenseShare.objects
        .filter(
            unit=unit
        )
        .select_related(
            'expense'
        )
        .order_by(
            'expense__date',
            'expense__time',
            'expense__id'
        )
    )
    # --------------------------------------------------------
    # پرداخت‌های همه سهم‌های هزینه این واحد در یک کوئری
    # --------------------------------------------------------
    expense_paid_map = dict(
        Transaction.objects
        .filter(
            unit=unit,
            expense_share__in=expense_shares
        )
        .values(
            'expense_share_id'
        )
        .annotate(
            total=Sum('amount')
        )
        .values_list(
            'expense_share_id',
            'total'
        )
    )
    for expense_share in expense_shares:
        expense = expense_share.expense
        # --------------------------------------------------------
        # هزینه‌های مستقیم از صندوق
        # برای واحد بدهی ایجاد نمی‌کنند.
        # --------------------------------------------------------
        if expense.split_method == 'direct':
            continue
        expense_date = expense.date
        # --------------------------------------------------------
        # فیلتر تاریخ شروع گزارش
        # --------------------------------------------------------
        if start_gregorian:
            if expense_date < start_gregorian:
                continue
        # --------------------------------------------------------
        # فیلتر تاریخ پایان گزارش
        # --------------------------------------------------------
        if end_gregorian:
            if expense_date > end_gregorian:
                continue
        # --------------------------------------------------------
        # مبلغ سهم واقعی این واحد
        # --------------------------------------------------------
        share_amount = int(
            expense_share.share_amount
        )
        # --------------------------------------------------------
        # اگر سهم صفر باشد، بدهی ایجاد نمی‌شود.
        # --------------------------------------------------------
        if share_amount <= 0:
            continue
        # --------------------------------------------------------
        # محاسبه پرداخت‌های واقعی همین سهم هزینه
        #
        # فقط Transaction هایی که به همین UnitExpenseShare
        # متصل هستند محاسبه می‌شوند.
        # --------------------------------------------------------
        paid_amount = int(
            expense_paid_map.get(
                expense_share.id,
                0
            )
            or 0
        )
        # --------------------------------------------------------
        # محاسبه مانده بدهی
        # --------------------------------------------------------
        remaining_debt = max(
            0,
            share_amount - paid_amount
        )
        # --------------------------------------------------------
        # تعیین عنوان هزینه
        # --------------------------------------------------------
        title = (
            expense.title.strip()
            if expense.title
            and expense.title.strip()
            else expense.get_expense_type_display()
        )
        # --------------------------------------------------------
        # اضافه کردن هزینه به لیست بدهی‌ها
        # --------------------------------------------------------
        unit_debts.append({
            # عنوان هزینه
            'title': title,
            # تاریخ هزینه
            'date': expense_date,
            # مبلغ کل هزینه ساختمان
            'total_amount': int(
                expense.amount
            ),
            # سهم این واحد
            'share_amount': share_amount,
            # مبلغ پرداخت شده
            'paid_amount': paid_amount,
            # مانده بدهی
            'remaining_debt': remaining_debt,
            # نوع بدهی
            'debt_type': 'building_expense',
            # نوع هزینه ساختمان
            'expense_type': expense.expense_type,
            'expense_type_display': expense.get_expense_type_display(),
            # شناسه شارژ ماهانه
            'monthly_charge_id': None,
            # شناسه هزینه ساختمان
            'expense_id': expense.id,
            # شناسه سهم واحد
            'expense_share_id': expense_share.id,
            # شیء شارژ
            'monthly_charge': None,
            # شیء سهم هزینه
            'expense_share': expense_share,
        })
    # ============================================================
    # 7. مرتب‌سازی نهایی بدهی‌ها
    # ============================================================
    unit_debts.sort(
        key=lambda item: (
            item['date'],
            item.get('expense_id') or 0,
            item.get('monthly_charge_id') or 0,
        )
    )
    # ============================================================
    # 8. تولید وضعیت بدهی بر اساس عنوان
    # ============================================================
    all_titles = set(
        debt['title']
        for debt in unit_debts
    )
    status = {}
    for title in all_titles:
        has_debt = any(
            debt['title'] == title
            and debt['remaining_debt'] > 0
            for debt in unit_debts
        )
        status[title] = has_debt
    # ============================================================
    # 9. محاسبه مجموع کل بدهی
    # ============================================================
    total_debt = sum(
        debt['remaining_debt']
        for debt in unit_debts
    )
    # ============================================================
    # 10. نتیجه نهایی
    # ============================================================
    return {
        # تمام بدهی‌های داخل محدوده تاریخ
        'debts': unit_debts,
        # وضعیت بدهی بر اساس عنوان
        'status': status,
        # آیا حداقل یک بدهی وجود دارد؟
        'has_any_debt': total_debt > 0,
        # مجموع کل بدهی
        'total_debt': total_debt,
    }
