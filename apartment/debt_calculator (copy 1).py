from collections import defaultdict

from django.db.models import Sum

from .models import (
    BuildingExpense,
    Transaction,
    Unit,
)


def calculate_unit_debts(
    unit,
    start_date=None,
    end_date=None,
):
    """
    محاسبه کامل بدهی‌های یک واحد با الگوریتم FIFO

    خروجی:
    {
        "details": [...],
        "summary": {...}
    }
    """

    result = {
        "details": [],
        "summary": {}
    }

    # --------------------------
    # اطلاعات ساختمان
    # --------------------------

    total_units = Unit.objects.count() or 1

    total_area = (
        Unit.objects.aggregate(
            Sum("area")
        )["area__sum"]
        or 1
    )

    total_members = (
        Unit.objects.aggregate(
            Sum("family_members_count")
        )["family_members_count__sum"]
        or 1
    )

    # --------------------------
    # همه هزینه‌ها
    # --------------------------

    expenses = (
        BuildingExpense.objects
        .exclude(split_method="direct")
        .order_by("date", "id")
    )

    if start_date:
        expenses = expenses.filter(
            date__gte=start_date
        )

    if end_date:
        expenses = expenses.filter(
            date__lte=end_date
        )

    # --------------------------
    # تاریخ شروع واحد
    # --------------------------

    if unit.charge_start_date:

        expenses = expenses.filter(
            date__gte=unit.charge_start_date
        )

    # --------------------------
    # پرداخت‌ها
    # --------------------------

    payments = (
        Transaction.objects
        .filter(unit=unit)
        .order_by(
            "transaction_date",
            "id"
        )
    )

    if unit.charge_start_date:

        payments = payments.filter(
            transaction_date__gte=unit.charge_start_date
        )

    # --------------------------
    # تبدیل نوع هزینه
    # --------------------------

    def get_transaction_type(title):

        if "برق" in title:
            return "electricity"

        if "آب" in title:
            return "water"

        if "گاز" in title:
            return "gas"

        if "نظافت" in title:
            return "cleaning"

        if "موتورخانه" in title:
            return "boiler"

        return "charge"

    # --------------------------
    # دسته‌بندی پرداخت‌ها
    # --------------------------

    payment_pool = defaultdict(list)

    for pay in payments:

        payment_pool[
            pay.transaction_type
        ].append({
            "remaining": float(pay.amount),
            "date": pay.transaction_date
        })

    # --------------------------
    # خلاصه
    # --------------------------

    summary = defaultdict(
        lambda: {
            "has_debt": False,
            "debt": 0
        }
    )

    # --------------------------
    # شروع FIFO
    # --------------------------

    for exp in expenses:

        # محاسبه سهم واحد

        if exp.split_method == "equal":

            share = (
                float(exp.amount)
                / total_units
            )

        elif exp.split_method == "area":

            share = (
                float(exp.amount)
                / float(total_area)
            ) * float(unit.area)

        elif exp.split_method == "members":

            share = (
                float(exp.amount)
                / float(total_members)
            ) * float(unit.family_members_count)

        else:

            share = float(exp.amount)

        share = round(share)

        tx_type = get_transaction_type(
            exp.title
        )

        remain = share

        # ----------------------
        # FIFO
        # ----------------------

        for payment in payment_pool[tx_type]:

            if payment["remaining"] <= 0:
                continue

            used = min(
                remain,
                payment["remaining"]
            )

            payment["remaining"] -= used

            remain -= used

            if remain <= 0:
                break

        # ----------------------
        # اگر بدهکار است
        # ----------------------

        if remain > 10:

            result["details"].append({

                "title": exp.title,

                "date": exp.date,

                "total_amount": int(exp.amount),

                "share_amount": share,

                "remaining_debt": int(remain),

                "transaction_type": tx_type,

            })

            summary[
                exp.title
            ]["has_debt"] = True

            summary[
                exp.title
            ]["debt"] += int(remain)
            
            result["summary"] = summary
            
            result["dynamic_columns"] = sorted(
                    summary.keys()
            )
            if "شارژ ساختمان" not in result["dynamic_columns"]:
                result["dynamic_columns"].insert(
                        0,
                        "شارژ ساختمان"
                        )
            return result
