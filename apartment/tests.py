import datetime
import os
import tempfile

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    BuildingExpense,
    Transaction,
    Unit,
    UnitExpenseShare,
    UnitMonthlyCharge,
)


class BaseApartmentTestCase(TestCase):

    def create_unit(self, number, user=None):

        return Unit.objects.create(
            unit_number=number,
            first_name='نام',
            last_name='خانوادگی',
            mobile='09120000000',
            resident_type=Unit.OWNER,
            family_members_count=2,
            area=100,
            bank_card_number='6037000000000000',
            user=user,
        )

    def create_expense(self, title='قبض آب', amount=1000000):

        return BuildingExpense.objects.create(
            title=title,
            amount=amount,
            expense_type='water',
            date=datetime.date(2026, 1, 1),
        )

    def create_transaction(
        self,
        unit,
        expense_share,
        amount,
        card_number,
        date=datetime.date(2026, 1, 1),
    ):

        return Transaction.objects.create(
            unit=unit,
            expense_share=expense_share,
            amount=amount,
            transaction_type='water',
            card_number=card_number,
            transaction_date=date,
            transaction_time=datetime.time(12, 0),
            receipt_image='transactions/test.jpg',
        )


class CardNumbersApiTests(BaseApartmentTestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username='resident',
            password='test-pass-123',
        )
        self.unit = self.create_unit(1, user=self.user)
        self.other_unit = self.create_unit(2)

        self.expense = self.create_expense()
        self.share = UnitExpenseShare.objects.create(
            expense=self.expense,
            unit=self.unit,
            share_amount=1000000,
        )
        self.other_share = UnitExpenseShare.objects.create(
            expense=self.expense,
            unit=self.other_unit,
            share_amount=1000000,
        )

        self.create_transaction(
            self.unit,
            self.share,
            100000,
            '6037111111111111',
            datetime.date(2026, 1, 1),
        )
        self.create_transaction(
            self.unit,
            self.share,
            100000,
            '6037222222222222',
            datetime.date(2026, 2, 1),
        )
        self.create_transaction(
            self.unit,
            self.share,
            100000,
            '6037111111111111',
            datetime.date(2026, 3, 1),
        )
        self.create_transaction(
            self.unit,
            self.share,
            100000,
            '',
            datetime.date(2026, 4, 1),
        )
        self.create_transaction(
            self.other_unit,
            self.other_share,
            100000,
            '6037999999999999',
            datetime.date(2026, 5, 1),
        )

    def test_requires_login(self):

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api'),
            {'unit_id': self.unit.id},
        )

        self.assertEqual(response.status_code, 302)

    def test_requires_unit_id(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api')
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_unit_returns_404(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api'),
            {'unit_id': 999999},
        )

        self.assertEqual(response.status_code, 404)

    def test_returns_distinct_card_numbers_most_recent_first(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api'),
            {'unit_id': self.unit.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()['card_numbers'],
            [
                '6037111111111111',
                '6037222222222222',
            ],
        )

    def test_cannot_read_another_units_card_numbers(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api'),
            {'unit_id': self.other_unit.id},
        )

        self.assertEqual(response.status_code, 403)

    def test_superuser_can_read_any_unit(self):

        admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.client.force_login(admin)

        response = self.client.get(
            reverse('apartment:transaction_card_numbers_api'),
            {'unit_id': self.other_unit.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()['card_numbers'],
            ['6037999999999999'],
        )


class TransactionDebtsApiTests(BaseApartmentTestCase):

    def setUp(self):

        self.admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.unit = self.create_unit(1)
        self.expense = self.create_expense()
        self.share = UnitExpenseShare.objects.create(
            expense=self.expense,
            unit=self.unit,
            share_amount=1000000,
        )
        self.create_transaction(
            self.unit,
            self.share,
            300000,
            '6037111111111111',
        )

    def test_remaining_amount_matches_unit_expense_share(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('apartment:transaction_debts_api'),
            {'unit_id': self.unit.id},
        )

        self.assertEqual(response.status_code, 200)
        debts = response.json()['building_expenses']
        self.assertEqual(len(debts), 1)
        self.assertEqual(debts[0]['share'], 1000000)
        self.assertEqual(debts[0]['paid'], 300000)
        self.assertEqual(debts[0]['remaining'], 700000)
        self.assertEqual(
            debts[0]['remaining'],
            self.share.remaining_debt,
        )


class MonthlyChargeDebtsApiTests(BaseApartmentTestCase):

    def setUp(self):

        self.admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.unit = self.create_unit(1)
        self.charge = UnitMonthlyCharge.objects.create(
            unit=self.unit,
            jalali_year=1405,
            jalali_month=1,
            charge_date=datetime.date(2026, 3, 21),
            amount=1500000,
        )
        Transaction.objects.create(
            unit=self.unit,
            monthly_charge=self.charge,
            amount=500000,
            transaction_type='charge',
            card_number='6037111111111111',
            transaction_date=datetime.date(2026, 4, 1),
            transaction_time=datetime.time(12, 0),
            receipt_image='transactions/test.jpg',
        )

    def test_remaining_amount_matches_unit_monthly_charge(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('apartment:transaction_debts_api'),
            {'unit_id': self.unit.id},
        )

        self.assertEqual(response.status_code, 200)
        debts = response.json()['charge']['debts']
        self.assertEqual(len(debts), 1)
        self.assertEqual(debts[0]['id'], self.charge.id)
        self.assertEqual(debts[0]['share'], 1500000)
        self.assertEqual(debts[0]['paid'], 500000)
        self.assertEqual(debts[0]['remaining'], 1000000)
        self.assertEqual(
            debts[0]['remaining'],
            self.charge.remaining_debt,
        )


class ExpenseTitleTests(BaseApartmentTestCase):

    def setUp(self):

        self.admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.client.force_login(self.admin)

    def test_create_form_renders_title_select_with_seven_options(self):

        response = self.client.get(
            reverse('apartment:expense_create')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="title"')
        self.assertContains(response, 'class="form-select custom-input"')

        for title in [
            'قبض آب',
            'قبض برق',
            'قبض گاز',
            'موتورخانه',
            'نظافت',
            'شارژ ساختمان',
            'متفرقه',
        ]:
            self.assertContains(response, f'value="{title}"')

    def test_create_rejects_empty_title(self):

        response = self.client.post(
            reverse('apartment:expense_create'),
            {
                'title': '',
                'amount': '1000000',
                'expense_type': 'water',
                'split_method': 'equal',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'عنوان هزینه را از لیست انتخاب کنید')
        self.assertEqual(BuildingExpense.objects.count(), 0)

    def test_create_accepts_valid_title(self):

        response = self.client.post(
            reverse('apartment:expense_create'),
            {
                'title': 'قبض آب',
                'amount': '1000000',
                'expense_type': 'water',
                'split_method': 'equal',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
            },
        )

        self.assertRedirects(
            response,
            reverse('apartment:expense_list'),
        )
        self.assertEqual(BuildingExpense.objects.count(), 1)
        self.assertEqual(
            BuildingExpense.objects.get().title,
            'قبض آب',
        )

    def test_edit_rejects_title_outside_the_list(self):

        expense = self.create_expense(title='قبض آب')

        response = self.client.post(
            reverse('apartment:expense_edit', args=[expense.id]),
            {
                'title': 'تعمیر پمپ',
                'amount': '1000000',
                'expense_type': 'water',
                'split_method': 'equal',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
            },
        )

        self.assertRedirects(
            response,
            reverse('apartment:expense_edit', args=[expense.id]),
        )
        expense.refresh_from_db()
        self.assertEqual(expense.title, 'قبض آب')

    def test_edit_displays_legacy_title(self):

        expense = self.create_expense(title='تعمیر پمپ')

        response = self.client.get(
            reverse('apartment:expense_edit', args=[expense.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'value="تعمیر پمپ" selected',
        )

    def test_edit_allows_keeping_legacy_title(self):

        expense = self.create_expense(title='تعمیر پمپ')

        response = self.client.post(
            reverse('apartment:expense_edit', args=[expense.id]),
            {
                'title': 'تعمیر پمپ',
                'amount': '2000000',
                'expense_type': 'water',
                'split_method': 'equal',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
            },
        )

        self.assertRedirects(
            response,
            reverse('apartment:expense_list'),
        )
        expense.refresh_from_db()
        self.assertEqual(expense.title, 'تعمیر پمپ')
        self.assertEqual(expense.amount, 2000000)


class TransactionCreateTemplateTests(BaseApartmentTestCase):

    def setUp(self):

        self.admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.client.force_login(self.admin)

    def test_card_number_field_is_free_text_with_datalist(self):

        response = self.client.get(
            reverse('apartment:transaction_create')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'list="cardNumberOptions"')
        self.assertContains(
            response,
            '<datalist id="cardNumberOptions"></datalist>',
        )


@override_settings(
    MEDIA_ROOT=os.path.join(
        tempfile.gettempdir(),
        'apartment_test_media',
    )
)
class TransactionCreatePostTests(BaseApartmentTestCase):

    def setUp(self):

        self.admin = User.objects.create_superuser(
            username='admin',
            password='test-pass-123',
        )
        self.client.force_login(self.admin)
        self.unit = self.create_unit(1)
        self.expense = self.create_expense()
        self.share = UnitExpenseShare.objects.create(
            expense=self.expense,
            unit=self.unit,
            share_amount=1000000,
        )

    def test_manually_typed_new_card_number_is_saved(self):

        from django.core.files.uploadedfile import SimpleUploadedFile

        receipt = SimpleUploadedFile(
            'receipt.gif',
            (
                b'GIF89a\x01\x00\x01\x00\x80\x00\x00'
                b'\x00\x00\x00\xff\xff\xff!\xf9\x04\x01'
                b'\x00\x00\x00\x00,\x00\x00\x00\x00\x01'
                b'\x00\x01\x00\x00\x02\x02D\x01\x00;'
            ),
            content_type='image/gif',
        )

        response = self.client.post(
            reverse('apartment:transaction_create'),
            {
                'unit': self.unit.id,
                'debt_type': 'expense_share',
                'debt_id': self.share.id,
                'amount': '100,000',
                'card_number': '6037000011112222',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
                'tracking_code': '123456',
                'sms_text': '',
                'receipt_image': receipt,
            },
        )

        self.assertRedirects(
            response,
            reverse('apartment:transaction_list'),
        )

        transaction = Transaction.objects.get()
        self.assertEqual(
            transaction.card_number,
            '6037000011112222',
        )
        self.assertEqual(transaction.amount, 100000)

    def test_monthly_charge_payment_can_be_submitted(self):

        from django.core.files.uploadedfile import SimpleUploadedFile

        charge = UnitMonthlyCharge.objects.create(
            unit=self.unit,
            jalali_year=1405,
            jalali_month=1,
            charge_date=datetime.date(2026, 3, 21),
            amount=1500000,
        )

        receipt = SimpleUploadedFile(
            'receipt.gif',
            (
                b'GIF89a\x01\x00\x01\x00\x80\x00\x00'
                b'\x00\x00\x00\xff\xff\xff!\xf9\x04\x01'
                b'\x00\x00\x00\x00,\x00\x00\x00\x00\x01'
                b'\x00\x01\x00\x00\x02\x02D\x01\x00;'
            ),
            content_type='image/gif',
        )

        response = self.client.post(
            reverse('apartment:transaction_create'),
            {
                'unit': self.unit.id,
                'debt_type': 'monthly_charge',
                'debt_id': charge.id,
                'amount': '1,000,000',
                'card_number': '6037000011112222',
                'transaction_date': '1405/01/01',
                'transaction_time': '12:00',
                'tracking_code': '123456',
                'sms_text': '',
                'receipt_image': receipt,
            },
        )

        self.assertRedirects(
            response,
            reverse('apartment:transaction_list'),
        )

        transaction = Transaction.objects.get()
        self.assertEqual(transaction.monthly_charge_id, charge.id)
        self.assertEqual(transaction.amount, 1000000)


class PwaTests(TestCase):

    def test_manifest_is_served_from_root(self):
        response = self.client.get('/manifest.webmanifest')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/manifest+json', response['Content-Type'])
        data = response.json()
        self.assertEqual(data['start_url'], '/')
        self.assertEqual(data['scope'], '/')
        self.assertEqual(data['display'], 'standalone')
        self.assertTrue(any(icon['sizes'] == '192x192' for icon in data['icons']))
        self.assertTrue(any(icon['sizes'] == '512x512' for icon in data['icons']))

    def test_service_worker_is_served_with_root_scope(self):
        response = self.client.get('/sw.js')
        self.assertEqual(response.status_code, 200)
        self.assertIn('javascript', response['Content-Type'])
        self.assertEqual(response['Service-Worker-Allowed'], '/')
        self.assertIn("request.mode === 'navigate'", response.content.decode())

    def test_login_page_links_pwa_manifest_and_registration(self):
        response = self.client.get(reverse('apartment:login'))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn('/manifest.webmanifest', body)
        self.assertIn('apartment/js/pwa.js', body)

