"""Pure analytics, filtering, monthly reporting, and budget tracking functions."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from .models import (
    Budget,
    Expense,
    OVERALL_BUDGET_KEY,
    normalize_category,
    parse_month,
)


@dataclass(slots=True)
class CategoryBreakdownRow:
    category: str
    total: Decimal
    count: int
    share_percent: Decimal


@dataclass(slots=True)
class AnalyticsReport:
    total: Decimal
    count: int
    average: Decimal
    highest_expense: Expense
    lowest_expense: Expense
    top_category: str
    top_category_total: Decimal
    lowest_category: str
    lowest_category_total: Decimal
    category_breakdown: list[CategoryBreakdownRow]
    payment_breakdown: dict[str, Decimal]


@dataclass(slots=True)
class MonthlyReport:
    month: str
    total: Decimal
    count: int
    daily_average: Decimal
    previous_month: str
    previous_total: Decimal
    delta_percent: Decimal | None
    category_breakdown: list[CategoryBreakdownRow]


@dataclass(slots=True)
class BudgetStatusRow:
    category: str
    limit: Decimal
    spent: Decimal
    remaining: Decimal
    percent_used: Decimal
    status: str  # "OK" | "WARNING" | "EXCEEDED"


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def total_spending(expenses: list[Expense]) -> Decimal:
    return _quantize(sum((e.amount for e in expenses), Decimal("0.00")))


def category_breakdown(expenses: list[Expense]) -> list[CategoryBreakdownRow]:
    if not expenses:
        return []
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    counts: dict[str, int] = defaultdict(int)
    grand_total = Decimal("0.00")

    for exp in expenses:
        totals[exp.category] += exp.amount
        counts[exp.category] += 1
        grand_total += exp.amount

    rows: list[CategoryBreakdownRow] = []
    for category, cat_total in totals.items():
        share = (
            _quantize((cat_total / grand_total) * Decimal("100"))
            if grand_total > 0
            else Decimal("0.00")
        )
        rows.append(
            CategoryBreakdownRow(
                category=category,
                total=_quantize(cat_total),
                count=counts[category],
                share_percent=share,
            )
        )
    rows.sort(key=lambda r: (-r.total, r.category))
    return rows


def compute_analytics(expenses: list[Expense]) -> AnalyticsReport | None:
    if not expenses:
        return None

    total = total_spending(expenses)
    count = len(expenses)
    average = _quantize(total / Decimal(count))
    highest_exp = max(expenses, key=lambda e: e.amount)
    lowest_exp = min(expenses, key=lambda e: e.amount)

    breakdown = category_breakdown(expenses)
    top_cat = breakdown[0]
    low_cat = breakdown[-1]

    payment_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for exp in expenses:
        payment_totals[exp.payment_mode] += exp.amount
    payment_sorted = {
        mode: _quantize(amt)
        for mode, amt in sorted(payment_totals.items(), key=lambda kv: (-kv[1], kv[0]))
    }

    return AnalyticsReport(
        total=total,
        count=count,
        average=average,
        highest_expense=highest_exp,
        lowest_expense=lowest_exp,
        top_category=top_cat.category,
        top_category_total=top_cat.total,
        lowest_category=low_cat.category,
        lowest_category_total=low_cat.total,
        category_breakdown=breakdown,
        payment_breakdown=payment_sorted,
    )


def _previous_month_str(year_month: str) -> str:
    dt = datetime.strptime(year_month, "%Y-%m")
    if dt.month == 1:
        return f"{dt.year - 1:04d}-12"
    return f"{dt.year:04d}-{dt.month - 1:02d}"


def _days_in_month(year_month: str) -> int:
    dt = datetime.strptime(year_month, "%Y-%m")
    if dt.month == 12:
        next_month = date(dt.year + 1, 1, 1)
    else:
        next_month = date(dt.year, dt.month + 1, 1)
    return (next_month - date(dt.year, dt.month, 1)).days


def monthly_report(expenses: list[Expense], year_month: str) -> MonthlyReport:
    month = parse_month(year_month)
    prev_month = _previous_month_str(month)

    current_items = [e for e in expenses if e.expense_date.strftime("%Y-%m") == month]
    prev_items = [e for e in expenses if e.expense_date.strftime("%Y-%m") == prev_month]

    total = total_spending(current_items)
    prev_total = total_spending(prev_items)

    delta_pct: Decimal | None = None
    if prev_total > Decimal("0.00"):
        delta_pct = _quantize(((total - prev_total) / prev_total) * Decimal("100"))

    days = _days_in_month(month)
    daily_avg = _quantize(total / Decimal(days))

    return MonthlyReport(
        month=month,
        total=total,
        count=len(current_items),
        daily_average=daily_avg,
        previous_month=prev_month,
        previous_total=prev_total,
        delta_percent=delta_pct,
        category_breakdown=category_breakdown(current_items),
    )


def evaluate_budgets(
    expenses: list[Expense],
    budgets: list[Budget],
    year_month: str,
) -> list[BudgetStatusRow]:
    month = parse_month(year_month)
    month_items = [e for e in expenses if e.expense_date.strftime("%Y-%m") == month]

    overall_spent = total_spending(month_items)
    by_category: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for exp in month_items:
        by_category[exp.category] += exp.amount

    statuses: list[BudgetStatusRow] = []
    for budget in budgets:
        spent = (
            overall_spent
            if budget.category == OVERALL_BUDGET_KEY
            else _quantize(by_category.get(budget.category, Decimal("0.00")))
        )
        remaining = _quantize(budget.monthly_limit - spent)
        pct = _quantize((spent / budget.monthly_limit) * Decimal("100"))
        if pct > Decimal("100"):
            label = "EXCEEDED"
        elif pct >= Decimal("80"):
            label = "WARNING"
        else:
            label = "OK"

        display_name = "Overall Monthly" if budget.category == OVERALL_BUDGET_KEY else budget.category
        statuses.append(
            BudgetStatusRow(
                category=display_name,
                limit=budget.monthly_limit,
                spent=spent,
                remaining=remaining,
                percent_used=pct,
                status=label,
            )
        )
    return statuses


def filter_expenses(
    expenses: list[Expense],
    *,
    query: str | None = None,
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    recurring_only: bool = False,
    sort_by: str = "date_desc",
) -> list[Expense]:
    """Filter and sort expenses across multiple criteria."""
    norm_cat = normalize_category(category) if category and category.strip() else None
    needle = query.strip().lower() if query and query.strip() else None

    results: list[Expense] = []
    for exp in expenses:
        if norm_cat and exp.category != norm_cat:
            continue
        if start_date and exp.expense_date < start_date:
            continue
        if end_date and exp.expense_date > end_date:
            continue
        if min_amount is not None and exp.amount < min_amount:
            continue
        if max_amount is not None and exp.amount > max_amount:
            continue
        if recurring_only and not exp.is_recurring:
            continue
        if needle:
            haystack = f"{exp.category} {exp.description} {exp.payment_mode}".lower()
            if needle not in haystack:
                continue
        results.append(exp)

    if sort_by == "date_asc":
        results.sort(key=lambda e: (e.expense_date, e.created_at))
    elif sort_by == "amount_desc":
        results.sort(key=lambda e: (-e.amount, e.expense_date))
    elif sort_by == "amount_asc":
        results.sort(key=lambda e: (e.amount, e.expense_date))
    else:  # date_desc
        results.sort(key=lambda e: (e.expense_date, e.created_at), reverse=True)

    return results
