"""Unit tests for analytics, monthly comparison, filtering, and budgets."""

from datetime import date
from decimal import Decimal
import unittest

from expense_tracker.analytics import (
    category_breakdown,
    compute_analytics,
    evaluate_budgets,
    filter_expenses,
    monthly_report,
)
from expense_tracker.models import Budget, Expense, OVERALL_BUDGET_KEY


class AnalyticsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.sample = [
            Expense(Decimal("200"), "Food", "Lunch", date(2026, 12, 1)),
            Expense(Decimal("250"), "food", "Dinner", date(2026, 12, 2)),
            Expense(Decimal("300"), "Travel", "Cab", date(2026, 12, 3)),
            Expense(Decimal("400"), "Utilities", "Internet", date(2026, 11, 20), is_recurring=True),
        ]

    def test_top_category_uses_total_sum_not_single_max_item(self) -> None:
        # Food has 2 items summing to 450 > Utilities (400) > Travel (300)
        report = compute_analytics(self.sample)
        assert report is not None
        self.assertEqual(report.top_category, "Food")
        self.assertEqual(report.top_category_total, Decimal("450.00"))
        self.assertEqual(report.highest_expense.category, "Utilities")
        self.assertEqual(report.total, Decimal("1150.00"))

    def test_monthly_report_with_previous_month_delta(self) -> None:
        rep = monthly_report(self.sample, "2026-12")
        self.assertEqual(rep.total, Decimal("750.00"))
        self.assertEqual(rep.previous_total, Decimal("400.00"))
        self.assertEqual(rep.delta_percent, Decimal("87.50"))
        self.assertEqual(rep.count, 3)

    def test_budget_evaluation_statuses(self) -> None:
        budgets = [
            Budget(OVERALL_BUDGET_KEY, Decimal("900")),
            Budget("Food", Decimal("400")),
            Budget("Travel", Decimal("1000")),
        ]
        statuses = {
            row.category: row
            for row in evaluate_budgets(self.sample, budgets, "2026-12")
        }
        self.assertEqual(statuses["Overall Monthly"].status, "WARNING")  # 750/900 = 83.33%
        self.assertEqual(statuses["Food"].status, "EXCEEDED")  # 450/400
        self.assertEqual(statuses["Travel"].status, "OK")  # 300/1000

    def test_filter_and_sort(self) -> None:
        dec_only = filter_expenses(
            self.sample,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
            sort_by="amount_desc",
        )
        self.assertEqual([e.amount for e in dec_only], [Decimal("300.00"), Decimal("250.00"), Decimal("200.00")])

        rec_only = filter_expenses(self.sample, recurring_only=True)
        self.assertEqual(len(rec_only), 1)
        self.assertEqual(rec_only[0].category, "Utilities")

    def test_category_breakdown_percentages(self) -> None:
        rows = category_breakdown(self.sample)
        self.assertEqual(rows[0].category, "Food")
        self.assertEqual(sum(r.total for r in rows), Decimal("1150.00"))


if __name__ == "__main__":
    unittest.main()
