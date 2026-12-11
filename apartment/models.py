from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.db.models import Sum

import jdatetime


# ============================================================
# UNIT
# ============================================================

class Unit(models.Model):

    OWNER = 'owner'
    TENANT = 'tenant'
    VACANT = 'vacant'

    RESIDENT_TYPE_CHOICES = [
        (OWNER, 'مالک'),
        (TENANT, 'مستاجر'),
        (VACANT, 'خالی از سکنه'),
    ]

    # --------------------------------------------------------
    # اطلاعات شارژ
    # --------------------------------------------------------

    charge_start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="شروع محاسبه شارژ"
    )

    monthly_charge = models.PositiveBigIntegerField(
        default=1000000,
        verbose_name="شارژ ماهانه"
    )

    # --------------------------------------------------------
    # اطلاعات واحد
    # --------------------------------------------------------

    unit_number = models.PositiveIntegerField(
        verbose_name='شماره واحد',
        unique=True
    )

    first_name = models.CharField(
        max_length=100,
        verbose_name='نام'
    )

    last_name = models.CharField(
        max_length=100,
        verbose_name='نام خانوادگی'
    )

    mobile = models.CharField(
        max_length=15,
        verbose_name='موبایل'
    )

    resident_type = models.CharField(
        max_length=10,
        choices=RESIDENT_TYPE_CHOICES,
        verbose_name='نوع ساکن'
    )

    family_members_count = models.PositiveSmallIntegerField(
        verbose_name='تعداد نفرات خانواده'
    )

    area = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        verbose_name='متراژ'
    )

    bank_card_number = models.CharField(
        max_length=19,
        verbose_name='شماره کارت بانکی'
    )

    # --------------------------------------------------------
    # تاریخ‌های سیستمی
    # --------------------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    # --------------------------------------------------------
    # کاربر مرتبط
    # --------------------------------------------------------

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="کاربر مرتبط"
    )

    class Meta:

        verbose_name = 'واحد'
        verbose_name_plural = 'واحدها'
        ordering = ['unit_number']

    def __str__(self):

        return (
            f'واحد {self.unit_number} - '
            f'{self.first_name} {self.last_name}'
        )


# ============================================================
# UNIT MONTHLY CHARGE
# ============================================================

class UnitMonthlyCharge(models.Model):
    """
    یک رکورد مستقل برای شارژ هر ماه هر واحد.

    مثال:

    واحد 5
    فروردین 1405
    مبلغ شارژ: 1,000,000 ریال

    واحد 5
    اردیبهشت 1405
    مبلغ شارژ: 1,000,000 ریال

    هر ماه یک بدهی مستقل دارد.

    پرداخت‌های این شارژ فقط از طریق Transaction هایی
    که به همین UnitMonthlyCharge متصل هستند محاسبه می‌شوند.

    بنابراین:

    شارژ فروردین
        ↓
    Transaction های متصل به شارژ فروردین

    شارژ اردیبهشت
        ↓
    Transaction های متصل به شارژ اردیبهشت

    پرداخت یک ماه به ماه دیگر منتقل نمی‌شود.
    """

    # --------------------------------------------------------
    # واحد
    # --------------------------------------------------------

    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name='monthly_charges',
        verbose_name='واحد'
    )

    # --------------------------------------------------------
    # سال شمسی
    # --------------------------------------------------------

    jalali_year = models.PositiveSmallIntegerField(
        verbose_name='سال شارژ'
    )

    # --------------------------------------------------------
    # ماه شمسی
    # --------------------------------------------------------

    jalali_month = models.PositiveSmallIntegerField(
        verbose_name='ماه شارژ'
    )

    # --------------------------------------------------------
    # تاریخ شروع ماه
    #
    # این تاریخ به صورت میلادی در دیتابیس ذخیره می‌شود.
    #
    # مثال:
    #
    # 1405/01/01 شمسی
    #
    # به تاریخ میلادی تبدیل و ذخیره می‌شود.
    # --------------------------------------------------------

    charge_date = models.DateField(
        verbose_name='تاریخ شارژ'
    )

    # --------------------------------------------------------
    # مبلغ شارژ این ماه
    #
    # مقدار monthly_charge در زمان ایجاد این رکورد
    # در این فیلد ذخیره می‌شود.
    #
    # بنابراین تغییر مبلغ شارژ ماهانه در Unit
    # روی ماه‌های قبلی تأثیر نمی‌گذارد.
    # --------------------------------------------------------

    amount = models.PositiveBigIntegerField(
        verbose_name='مبلغ شارژ (ریال)'
    )

    # --------------------------------------------------------
    # تاریخ‌های سیستمی
    # --------------------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بروزرسانی'
    )

    class Meta:

        verbose_name = 'شارژ ماهانه واحد'

        verbose_name_plural = 'شارژهای ماهانه واحدها'

        constraints = [

            models.UniqueConstraint(
                fields=[
                    'unit',
                    'jalali_year',
                    'jalali_month'
                ],
                name='unique_unit_monthly_charge'
            )

        ]

        ordering = [
            'charge_date',
            'unit__unit_number'
        ]

    # --------------------------------------------------------
    # مبلغ پرداخت شده واقعی
    #
    # منبع اصلی اطلاعات پرداخت:
    #
    # Transaction
    #
    # هیچ مبلغ پرداختی به صورت جداگانه در این مدل ذخیره نمی‌شود.
    #
    # بنابراین اگر Transaction حذف یا ویرایش شود،
    # این مقدار همیشه به صورت خودکار صحیح خواهد بود.
    # --------------------------------------------------------

    @property
    def calculated_paid_amount(self):

        return (
            self.transactions.aggregate(
                total=Sum('amount')
            )['total']
            or 0
        )

    # --------------------------------------------------------
    # مبلغ باقی‌مانده بدهی
    # --------------------------------------------------------

    @property
    def remaining_debt(self):

        remaining = (
            self.amount
            - self.calculated_paid_amount
        )

        return max(
            0,
            remaining
        )

    # --------------------------------------------------------
    # آیا کامل تسویه شده؟
    # --------------------------------------------------------

    @property
    def is_paid(self):

        return self.remaining_debt == 0

    # --------------------------------------------------------
    # وضعیت پرداخت
    # --------------------------------------------------------

    @property
    def payment_status(self):

        paid = self.calculated_paid_amount

        if paid <= 0:

            return 'پرداخت نشده'

        if paid < self.amount:

            return 'پرداخت ناقص'

        if paid == self.amount:

            return 'تسویه شده'

        return 'بیش‌پرداخت'

    # --------------------------------------------------------
    # عنوان نمایشی
    # --------------------------------------------------------

    @property
    def title(self):

        return (
            f"شارژ "
            f"{self.jalali_year}/"
            f"{self.jalali_month:02d}"
        )

    # --------------------------------------------------------
    # تاریخ شمسی
    # --------------------------------------------------------

    def get_jalali_date(self):

        if self.charge_date:

            return jdatetime.date.fromgregorian(
                date=self.charge_date
            ).strftime('%Y/%m/%d')

        return ""

    # --------------------------------------------------------
    # نمایش
    # --------------------------------------------------------

    def __str__(self):

        return (
            f"واحد {self.unit.unit_number} - "
            f"{self.title} - "
            f"{self.amount:,} ریال"
        )


# ============================================================
# BUILDING EXPENSE
# ============================================================

class BuildingExpense(models.Model):

    EXPENSE_TYPES = [
        ('water', 'قبض آب'),
        ('electricity', 'قبض برق'),
        ('gas', 'قبض گاز'),
        ('boiler', 'موتورخانه'),
        ('cleaning', 'نظافت'),
        ('charge', 'شارژ ساختمان'),
        ('misc', 'متفرقه'),
    ]

    SPLIT_METHODS = [
        ('equal', 'مساوی'),
        ('area', 'متراژ'),
        ('members', 'تعداد نفرات'),
        ('direct', 'مستقیم (صندوق)'),
    ]

    EXPENSE_TITLES = [
        ('قبض آب', 'قبض آب'),
        ('قبض برق', 'قبض برق'),
        ('قبض گاز', 'قبض گاز'),
        ('موتورخانه', 'موتورخانه'),
        ('نظافت', 'نظافت'),
        ('شارژ ساختمان', 'شارژ ساختمان'),
        ('متفرقه', 'متفرقه'),
    ]

    # --------------------------------------------------------
    # اطلاعات هزینه
    # --------------------------------------------------------

    title = models.CharField(
        max_length=200,
        choices=EXPENSE_TITLES,
        verbose_name="عنوان هزینه"
    )

    amount = models.BigIntegerField(
        validators=[
            MinValueValidator(0)
        ],
        verbose_name="مبلغ کل (ریال)"
    )

    expense_type = models.CharField(
        max_length=20,
        choices=EXPENSE_TYPES,
        verbose_name="نوع هزینه"
    )

    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="توضیحات"
    )

    attachment = models.ImageField(
        upload_to='expenses/',
        null=True,
        blank=True,
        verbose_name="تصویر / پیوست"
    )

    # --------------------------------------------------------
    # تاریخ و زمان هزینه
    # --------------------------------------------------------

    date = models.DateField(
        verbose_name="تاریخ هزینه"
    )

    time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="ساعت هزینه"
    )

    # --------------------------------------------------------
    # روش تقسیم
    # --------------------------------------------------------

    split_method = models.CharField(
        max_length=20,
        choices=SPLIT_METHODS,
        default='equal',
        verbose_name="روش تقسیم"
    )

    # --------------------------------------------------------
    # تاریخ‌های سیستمی
    # --------------------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین بروزرسانی"
    )

    # --------------------------------------------------------
    # تاریخ شمسی
    # --------------------------------------------------------

    def get_jalali_date(self):

        if self.date:

            return jdatetime.date.fromgregorian(
                date=self.date
            ).strftime('%Y/%m/%d')

        return ""

    # --------------------------------------------------------
    # ساعت
    # --------------------------------------------------------

    def get_time(self):

        if self.time:

            return self.time.strftime('%H:%M:%S')

        return "--:--"

    # --------------------------------------------------------
    # نمایش
    # --------------------------------------------------------

    def __str__(self):

        return (
            f"{self.title} - "
            f"{self.amount:,} ریال"
        )


# ============================================================
# UNIT EXPENSE SHARE
# ============================================================

class UnitExpenseShare(models.Model):
    """
    سهم یک واحد از یک هزینه مشخص ساختمان.

    مثال:

    BuildingExpense
        تعمیر موتورخانه شماره 1
        مبلغ کل: 50,000,000 ریال

    UnitExpenseShare
        واحد 1
        سهم: 5,000,000 ریال

    Transaction
        پرداخت: 3,000,000 ریال

    نتیجه:

        سهم: 5,000,000
        پرداخت: 3,000,000
        بدهی: 2,000,000

    نکته بسیار مهم:

    هر BuildingExpense یک UnitExpenseShare مستقل
    برای هر واحد دارد.

    بنابراین پرداخت هر هزینه فقط به همان هزینه
    اختصاص پیدا می‌کند.

    پرداخت موتورخانه شماره 1 هرگز بدهی موتورخانه شماره 2
    را تسویه نمی‌کند.

    پرداخت آب هرگز بدهی برق را تسویه نمی‌کند.
    """

    # --------------------------------------------------------
    # هزینه ساختمان
    # --------------------------------------------------------

    expense = models.ForeignKey(
        BuildingExpense,
        on_delete=models.CASCADE,
        related_name='unit_shares',
        verbose_name="هزینه ساختمان"
    )

    # --------------------------------------------------------
    # واحد
    # --------------------------------------------------------

    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name='expense_shares',
        verbose_name="واحد"
    )

    # --------------------------------------------------------
    # مبلغ سهم واحد
    # --------------------------------------------------------

    share_amount = models.PositiveBigIntegerField(
        default=0,
        verbose_name="سهم واحد (ریال)"
    )
    # --------------------------------------------------------
    # تعداد نفرات هنگام ثبت هزینه
    # --------------------------------------------------------

    members_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="تعداد نفرات هنگام ثبت هزینه"
    )
    
    # --------------------------------------------------------
    # تاریخ ایجاد
    # --------------------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد سهم"
    )

    # --------------------------------------------------------
    # آخرین بروزرسانی
    # --------------------------------------------------------

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین بروزرسانی"
    )

    class Meta:

        verbose_name = "سهم هزینه واحد"

        verbose_name_plural = "سهم هزینه واحدها"

        constraints = [

            models.UniqueConstraint(
                fields=[
                    'expense',
                    'unit'
                ],
                name='unique_unit_expense_share'
            )

        ]

        ordering = [
            'expense__date',
            'unit__unit_number'
        ]

    # --------------------------------------------------------
    # مبلغ پرداخت شده واقعی
    #
    # منبع اصلی:
    #
    # Transaction
    #
    # فقط تراکنش‌هایی که دقیقاً به همین UnitExpenseShare
    # متصل هستند محاسبه می‌شوند.
    # --------------------------------------------------------

    @property
    def calculated_paid_amount(self):

        return (
            self.transactions.aggregate(
                total=Sum('amount')
            )['total']
            or 0
        )

    # --------------------------------------------------------
    # مبلغ باقی‌مانده بدهی
    # --------------------------------------------------------

    @property
    def remaining_debt(self):

        remaining = (
            self.share_amount
            - self.calculated_paid_amount
        )

        return max(
            0,
            remaining
        )

    # --------------------------------------------------------
    # آیا تسویه شده؟
    # --------------------------------------------------------

    @property
    def is_paid(self):

        return self.remaining_debt == 0

    # --------------------------------------------------------
    # وضعیت پرداخت
    # --------------------------------------------------------

    @property
    def payment_status(self):

        paid = self.calculated_paid_amount

        if paid <= 0:

            return 'پرداخت نشده'

        if paid < self.share_amount:

            return 'پرداخت ناقص'

        if paid == self.share_amount:

            return 'تسویه شده'

        return 'بیش‌پرداخت'

    # --------------------------------------------------------
    # عنوان هزینه
    # --------------------------------------------------------

    @property
    def expense_title(self):

        if (
            self.expense.title
            and self.expense.title.strip()
        ):

            return self.expense.title.strip()

        return self.expense.get_expense_type_display()

    # --------------------------------------------------------
    # نمایش
    # --------------------------------------------------------

    def __str__(self):

        return (
            f"واحد {self.unit.unit_number} - "
            f"{self.expense_title} - "
            f"سهم: {self.share_amount:,} ریال"
        )


# ============================================================
# TRANSACTION
# ============================================================

class Transaction(models.Model):

    TRANSACTION_TYPES = [
        ('water', 'قبض آب'),
        ('electricity', 'قبض برق'),
        ('gas', 'قبض گاز'),
        ('boiler', 'موتورخانه'),
        ('cleaning', 'نظافت'),
        ('charge', 'شارژ ساختمان'),
        ('misc', 'متفرقه'),
    ]

    # --------------------------------------------------------
    # واحد پرداخت‌کننده
    # --------------------------------------------------------

    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='واحد'
    )

    # --------------------------------------------------------
    # سهم هزینه ساختمان
    #
    # برای:
    #
    # موتورخانه
    # آب
    # برق
    # گاز
    # نظافت
    #
    # هر تراکنش دقیقاً به یک UnitExpenseShare
    # متصل می‌شود.
    # --------------------------------------------------------

    expense_share = models.ForeignKey(
        UnitExpenseShare,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='transactions',
        verbose_name='سهم هزینه'
    )

    # --------------------------------------------------------
    # شارژ ماهانه
    #
    # برای پرداخت شارژ ماهانه استفاده می‌شود.
    #
    # هر تراکنش شارژ دقیقاً به یک UnitMonthlyCharge
    # متصل می‌شود.
    # --------------------------------------------------------

    monthly_charge = models.ForeignKey(
        UnitMonthlyCharge,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='transactions',
        verbose_name='شارژ ماهانه'
    )

    # --------------------------------------------------------
    # مبلغ پرداخت
    # --------------------------------------------------------

    amount = models.PositiveBigIntegerField(
        verbose_name='مبلغ (ریال)'
    )

    # --------------------------------------------------------
    # نوع تراکنش
    # --------------------------------------------------------

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES,
        verbose_name='عنوان تراکنش'
    )

    # --------------------------------------------------------
    # شماره کارت
    # --------------------------------------------------------

    card_number = models.CharField(
        max_length=16,
        verbose_name='شماره کارت'
    )

    # --------------------------------------------------------
    # تاریخ تراکنش
    # --------------------------------------------------------

    transaction_date = models.DateField(
        verbose_name='تاریخ تراکنش'
    )

    # --------------------------------------------------------
    # ساعت تراکنش
    # --------------------------------------------------------

    transaction_time = models.TimeField(
        verbose_name='ساعت تراکنش'
    )

    # --------------------------------------------------------
    # تصویر رسید
    # --------------------------------------------------------

    receipt_image = models.ImageField(
        upload_to='transactions/',
        verbose_name='تصویر تراکنش'
    )

    # --------------------------------------------------------
    # شماره پیگیری
    # --------------------------------------------------------

    tracking_code = models.BigIntegerField(
        blank=True,
        null=True,
        verbose_name='شماره پیگیری / مرجع بانکی'
    )

    # --------------------------------------------------------
    # متن پیامک
    # --------------------------------------------------------

    sms_text = models.TextField(
        blank=True,
        null=True,
        verbose_name='متن پیامک'
    )

    # --------------------------------------------------------
    # تاریخ ثبت سیستمی
    # --------------------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # --------------------------------------------------------
    # تاریخ شمسی
    # --------------------------------------------------------

    def get_jalali_date(self):

        if self.transaction_date:

            return jdatetime.date.fromgregorian(
                date=self.transaction_date
            ).strftime('%Y/%m/%d')

        return ""

    # --------------------------------------------------------
    # اعتبارسنجی تراکنش
    # --------------------------------------------------------

    def clean(self):

        # ====================================================
        # 1. تراکنش نباید هم‌زمان به دو نوع بدهی متصل باشد
        # ====================================================

        if (
            self.expense_share
            and self.monthly_charge
        ):

            raise ValidationError(
                "یک تراکنش نمی‌تواند هم‌زمان به "
                "هزینه ساختمان و شارژ ماهانه متصل باشد."
            )

        # ====================================================
        # 2. تراکنش باید دقیقاً به یک بدهی متصل باشد
        # ====================================================

        if (
            not self.expense_share
            and not self.monthly_charge
        ):

            raise ValidationError(
                "تراکنش باید به یک هزینه ساختمان "
                "یا یک شارژ ماهانه متصل باشد."
            )

        # ====================================================
        # 3. بررسی واحد در هزینه ساختمان
        # ====================================================

        if self.expense_share:

            if (
                self.unit_id
                != self.expense_share.unit_id
            ):

                raise ValidationError({

                    'unit': (
                        'واحد تراکنش باید با واحد '
                        'سهم هزینه یکسان باشد.'
                    )

                })

        # ====================================================
        # 4. بررسی نوع تراکنش با نوع هزینه ساختمان
        # ====================================================

        if self.expense_share:

            expense_type = (
                self.expense_share
                .expense
                .expense_type
            )

            if (
                self.transaction_type
                != expense_type
            ):

                raise ValidationError({

                    'transaction_type': (
                        'نوع تراکنش با نوع هزینه '
                        'انتخاب شده مطابقت ندارد.'
                    )

                })

        # ====================================================
        # 5. بررسی واحد در شارژ ماهانه
        # ====================================================

        if self.monthly_charge:

            if (
                self.unit_id
                != self.monthly_charge.unit_id
            ):

                raise ValidationError({

                    'unit': (
                        'واحد تراکنش باید با واحد '
                        'شارژ یکسان باشد.'
                    )

                })

        # ====================================================
        # 6. تراکنش شارژ باید transaction_type = charge باشد
        # ====================================================

        if self.monthly_charge:

            if self.transaction_type != 'charge':

                raise ValidationError({

                    'transaction_type': (
                        'پرداخت متصل به شارژ ماهانه '
                        'باید از نوع شارژ باشد.'
                    )

                })

    # --------------------------------------------------------
    # نمایش
    # --------------------------------------------------------

    def __str__(self):

        return (
            f"{self.get_transaction_type_display()} - "
            f"واحد {self.unit.unit_number} - "
            f"{self.amount:,} ریال"
        )


# ============================================================
# SITE SETTINGS
# تنظیمات سراسری سایت (تک‌رکوردی)
# ============================================================

class SiteSettings(models.Model):
    """
    تنظیمات سراسری پروژه.

    این مدل تنها یک رکورد (pk=1) دارد و از پنل مدیریت یا
    صفحه «تنظیمات سایت» قابل تغییر است.

    show_language_switcher
        اگر فعال باشد، آیکن انتخاب زبان (فارسی / انگلیسی)
        برای همه کاربران نمایش داده می‌شود.
        پیش‌فرض: غیرفعال (فقط مدیر ارشد آن را می‌بیند).
    """

    show_language_switcher = models.BooleanField(
        default=False,
        verbose_name="نمایش آیکن زبان برای همه کاربران",
        help_text=(
            "اگر فعال باشد، همه کاربران می‌توانند بین فارسی و "
            "انگلیسی جابه‌جا شوند. در حالت غیرفعال، فقط مدیر "
            "ارشد آیکن را می‌بیند."
        ),
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین بروزرسانی",
    )

    class Meta:
        verbose_name = "تنظیمات سایت"
        verbose_name_plural = "تنظیمات سایت"

    def save(self, *args, **kwargs):
        # همیشه فقط یک رکورد داشته باشیم
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _created = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "تنظیمات سایت"
