"""Unit tests for models and validation."""

from datetime import date
from decimal import Decimal
import unittest

from expense_tracker.models import (
    Budget,
    Expense,
    OVERALL_BUDGET_KEY,
    normalize_category,
    parse_amount,
    parse_date,
    parse_month,
)


class ModelsTestCase(unittest.TestCase):
    def test_parse_amount_precision_and_validation(self) -> None:
        self.assertEqual(parse_amount("120.5"), Decimal("120.50"))
        self.assertEqual(parse_amount("0.1") + parse_amount("0.2"), Decimal("0.30"))
        with self.assertRaises(ValueError):
            parse_amount("0")
        with self.assertRaises(ValueError):
            parse_amount("-45")
        with self.assertRaises(ValueError):
            parse_amount("NaN")
        with self.assertRaises(ValueError):
            parse_amount("abc")

    def test_category_normalization(self) -> None:
        self.assertEqual(normalize_category("  food  "), "Food")
        self.assertEqual(normalize_category("TRAVEL &  cabs"), "Travel & Cabs")
        with self.assertRaises(ValueError):
            normalize_category("   ")

    def test_date_and_month_parsing(self) -> None:
        self.assertEqual(parse_date(""), date.today())
        self.assertEqual(parse_date("2026-12-25"), date(2026, 12, 25))
        with self.assertRaises(ValueError):
            parse_date("25-12-2026")
        self.assertEqual(parse_month("2026-12"), "2026-12")
        with self.assertRaises(ValueError):
            parse_month("2026-13")

    def test_expense_and_budget_dataclasses(self) -> None:
        exp = Expense(
            amount="99.995",  # type: ignore[arg-type]
            category="food",
            description="  Dinner  ",
            expense_date="2026-12-20",  # type: ignore[arg-type]
            payment_mode="card",
            is_recurring=True,
        )
        self.assertEqual(exp.amount, Decimal("100.00"))
        self.assertEqual(exp.category, "Food")
        self.assertEqual(exp.description, "Dinner")
        self.assertEqual(exp.payment_mode, "Card")
        self.assertTrue(exp.is_recurring)

        overall = Budget(category=OVERALL_BUDGET_KEY, monthly_limit="5000")  # type: ignore[arg-type]
        self.assertEqual(overall.category, OVERALL_BUDGET_KEY)
        self.assertEqual(overall.monthly_limit, Decimal("5000.00"))


if __name__ == "__main__":
    unittest.main()
