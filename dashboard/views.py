from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from budgets.models import Budget
from expenses.models import Category, Transaction


@login_required
def home(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    if month_start.month == 12:
        next_month = month_start.replace(year=month_start.year + 1, month=1)
    else:
        next_month = month_start.replace(month=month_start.month + 1)

    transactions = Transaction.objects.filter(
        user=request.user,
        transaction_date__gte=month_start,
        transaction_date__lte=today,
    )
    totals = transactions.values("transaction_type").annotate(total=Sum("amount"))
    totals_by_type = {item["transaction_type"]: item["total"] for item in totals}
    zero = 0
    income_total = totals_by_type.get("income", zero)
    expense_total = totals_by_type.get("expense", zero)

    all_time_totals = (
        Transaction.objects.filter(user=request.user, transaction_date__lte=today)
        .values("transaction_type")
        .annotate(total=Sum("amount"))
    )
    all_time_by_type = {
        item["transaction_type"]: item["total"] for item in all_time_totals
    }

    income_sources = list(
        transactions.filter(transaction_type="income")
        .values("category__name", "category__color")
        .annotate(actual=Sum("amount"))
        .order_by("-actual")
    )
    spending_by_category = {
        item["category_id"]: item
        for item in transactions.filter(transaction_type="expense")
        .values("category_id", "category__name", "category__color")
        .annotate(actual=Sum("amount"))
    }
    budget_by_category = {
        budget.category_id: budget
        for budget in Budget.objects.filter(
            user=request.user,
            month=month_start,
        ).select_related("category")
    }
    expense_categories = []
    for category in Category.objects.filter(
        user=request.user,
        category_type="expense",
    ):
        spending = spending_by_category.get(category.pk, {})
        budget = budget_by_category.get(category.pk)
        actual = spending.get("actual", zero)
        budgeted = budget.monthly_limit if budget else zero
        remaining = budgeted - actual
        expense_categories.append(
            {
                "name": category.name,
                "color": category.color,
                "actual": actual,
                "budgeted": budgeted,
                "remaining": remaining,
                "progress": min(
                    100,
                    round(float(actual / budgeted * 100)) if budgeted else 0,
                ),
                "has_budget": budget is not None,
            }
        )
    expense_categories.sort(key=lambda item: item["actual"], reverse=True)

    trend_months = []
    month_cursor = month_start
    for _ in range(5):
        if month_cursor.month == 1:
            month_cursor = month_cursor.replace(
                year=month_cursor.year - 1, month=12
            )
        else:
            month_cursor = month_cursor.replace(month=month_cursor.month - 1)
    for _ in range(6):
        if month_cursor.month == 12:
            month_end = month_cursor.replace(year=month_cursor.year + 1, month=1)
        else:
            month_end = month_cursor.replace(month=month_cursor.month + 1)
        period_end = min(month_end, today + timedelta(days=1))
        month_totals = (
            Transaction.objects.filter(
                user=request.user,
                transaction_date__gte=month_cursor,
                transaction_date__lt=period_end,
            )
            .values("transaction_type")
            .annotate(total=Sum("amount"))
        )
        by_type = {item["transaction_type"]: item["total"] for item in month_totals}
        trend_months.append(
            {
                "label": month_cursor.strftime("%b"),
                "income": float(by_type.get("income", zero)),
                "expenses": float(by_type.get("expense", zero)),
            }
        )
        month_cursor = month_end

    chart_data = {
        "trend": trend_months,
        "categories": [
            {
                "name": item["name"],
                "value": float(item["actual"]),
                "color": item["color"],
            }
            for item in expense_categories
            if item["actual"]
        ],
    }
    recent_transactions = (
        Transaction.objects.filter(user=request.user)
        .select_related("category")[:5]
    )
    return render(
        request,
        "dashboard/home.html",
        {
            "month_start": month_start,
            "income_total": income_total,
            "expense_total": expense_total,
            "monthly_savings": income_total - expense_total,
            "current_balance": (
                all_time_by_type.get("income", zero)
                - all_time_by_type.get("expense", zero)
            ),
            "income_sources": income_sources,
            "expense_categories": expense_categories,
            "chart_data": chart_data,
            "recent_transactions": recent_transactions,
        },
    )
