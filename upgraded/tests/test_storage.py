"""Unit tests for SQLite persistence, migration, and CSV/JSON import-export."""

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from expense_tracker.models import Budget, Expense, OVERALL_BUDGET_KEY
from expense_tracker.storage import SQLiteStorage


class StorageTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp_dir.name)
        self.storage = SQLiteStorage(self.root / "test.db")

    def tearDown(self) -> None:
        self.storage.close()
        self.tmp_dir.cleanup()

    def test_crud_cycle(self) -> None:
        exp = Expense(
            amount=Decimal("250.00"),
            category="food",
            description="Lunch",
            expense_date=date(2026, 12, 10),
        )
        self.storage.add_expense(exp)
        fetched = self.storage.get_expense(exp.id)
        self.assertIsNotNone(fetched)
        assert fetched is not None
        self.assertEqual(fetched.category, "Food")

        updated = Expense(
            id=exp.id,
            amount=Decimal("310.50"),
            category="Dining",
            description="Lunch & coffee",
            expense_date=date(2026, 12, 11),
            payment_mode="Card",
            is_recurring=False,
            created_at=exp.created_at,
        )
        self.assertTrue(self.storage.update_expense(updated))
        after = self.storage.get_expense(exp.id)
        assert after is not None
        self.assertEqual(after.amount, Decimal("310.50"))
        self.assertEqual(after.expense_date, date(2026, 12, 11))

        self.assertTrue(self.storage.delete_expense(exp.id))
        self.assertIsNone(self.storage.get_expense(exp.id))

    def test_budgets_crud(self) -> None:
        self.storage.set_budget(Budget(OVERALL_BUDGET_KEY, Decimal("10000")))
        self.storage.set_budget(Budget("food", Decimal("3000")))
        self.storage.set_budget(Budget("Food", Decimal("3500")))

        budgets = {b.category: b.monthly_limit for b in self.storage.list_budgets()}
        self.assertEqual(budgets[OVERALL_BUDGET_KEY], Decimal("10000.00"))
        self.assertEqual(budgets["Food"], Decimal("3500.00"))
        self.assertTrue(self.storage.delete_budget("food"))

    def test_legacy_json_migration_skips_invalid_rows(self) -> None:
        legacy = self.root / "expenses.json"
        legacy.write_text(
            json.dumps(
                [
                    {
                        "amount": 150,
                        "category": "food",
                        "description": "Breakfast",
                        "date": "2026-12-01",
                    },
                    {"amount": -20, "category": "Bad", "description": "Invalid"},
                    "not-a-dict",
                ]
            ),
            encoding="utf-8",
        )
        count = self.storage.migrate_legacy_json(legacy)
        self.assertEqual(count, 1)
        items = self.storage.list_expenses()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].category, "Food")

    def test_csv_and_json_roundtrip(self) -> None:
        exp = Expense(
            amount=Decimal("499.00"),
            category="Utilities",
            description="Fiber internet",
            expense_date=date(2026, 12, 5),
            is_recurring=True,
        )
        self.storage.add_expense(exp)

        csv_path = self.root / "out.csv"
        json_path = self.root / "out.json"
        self.storage.export_to_csv(self.storage.list_expenses(), csv_path)
        self.storage.export_to_json(self.storage.list_expenses(), json_path)

        self.assertTrue(csv_path.exists())
        self.assertTrue(json_path.exists())

        with SQLiteStorage(":memory:") as second:
            imported, skipped = second.import_from_csv(csv_path)
            self.assertEqual((imported, skipped), (1, 0))
            loaded = second.list_expenses()
            self.assertEqual(loaded[0].amount, Decimal("499.00"))
            self.assertTrue(loaded[0].is_recurring)


if __name__ == "__main__":
    unittest.main()
