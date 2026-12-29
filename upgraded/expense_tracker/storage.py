"""SQLite persistence, legacy JSON migration, and CSV/JSON import-export."""

from __future__ import annotations

import csv
from datetime import date
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Iterable

from .models import (
    Budget,
    Expense,
    OVERALL_BUDGET_KEY,
    normalize_category,
    parse_amount,
    parse_date,
)


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "expenses.db"


class SQLiteStorage:
    """Thread-safe SQLite repository for expenses and monthly budgets."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.is_memory = str(db_path) == ":memory:"
        self.db_path = Path(db_path) if not self.is_memory else Path(":memory:")
        if not self.is_memory:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id TEXT PRIMARY KEY,
                    amount TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    expense_date TEXT NOT NULL,
                    payment_mode TEXT NOT NULL DEFAULT 'UPI',
                    is_recurring INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category)"
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS budgets (
                    category TEXT PRIMARY KEY,
                    monthly_limit TEXT NOT NULL
                )
                """
            )

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> SQLiteStorage:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    @staticmethod
    def _row_to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            id=row["id"],
            amount=parse_amount(row["amount"]),
            category=row["category"],
            description=row["description"],
            expense_date=parse_date(row["expense_date"]),
            payment_mode=row["payment_mode"],
            is_recurring=bool(row["is_recurring"]),
            created_at=row["created_at"],
        )

    def add_expense(self, expense: Expense) -> Expense:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO expenses (
                    id, amount, category, description, expense_date,
                    payment_mode, is_recurring, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    expense.id,
                    f"{expense.amount:.2f}",
                    expense.category,
                    expense.description,
                    expense.expense_date.isoformat(),
                    expense.payment_mode,
                    int(expense.is_recurring),
                    expense.created_at,
                ),
            )
        return expense

    def list_expenses(self) -> list[Expense]:
        cursor = self._conn.execute(
            """
            SELECT id, amount, category, description, expense_date,
                   payment_mode, is_recurring, created_at
            FROM expenses
            ORDER BY expense_date DESC, created_at DESC
            """
        )
        return [self._row_to_expense(row) for row in cursor.fetchall()]

    def get_expense(self, expense_id: str) -> Expense | None:
        cursor = self._conn.execute(
            """
            SELECT id, amount, category, description, expense_date,
                   payment_mode, is_recurring, created_at
            FROM expenses
            WHERE id = ?
            """,
            (expense_id,),
        )
        row = cursor.fetchone()
        return self._row_to_expense(row) if row else None

    def update_expense(self, expense: Expense) -> bool:
        with self._conn:
            cursor = self._conn.execute(
                """
                UPDATE expenses
                SET amount = ?, category = ?, description = ?, expense_date = ?,
                    payment_mode = ?, is_recurring = ?
                WHERE id = ?
                """,
                (
                    f"{expense.amount:.2f}",
                    expense.category,
                    expense.description,
                    expense.expense_date.isoformat(),
                    expense.payment_mode,
                    int(expense.is_recurring),
                    expense.id,
                ),
            )
        return cursor.rowcount > 0

    def delete_expense(self, expense_id: str) -> bool:
        with self._conn:
            cursor = self._conn.execute(
                "DELETE FROM expenses WHERE id = ?", (expense_id,)
            )
        return cursor.rowcount > 0

    def set_budget(self, budget: Budget) -> Budget:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO budgets (category, monthly_limit)
                VALUES (?, ?)
                ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit
                """,
                (budget.category, f"{budget.monthly_limit:.2f}"),
            )
        return budget

    def delete_budget(self, category: str) -> bool:
        key = category if category == OVERALL_BUDGET_KEY else normalize_category(category)
        with self._conn:
            cursor = self._conn.execute(
                "DELETE FROM budgets WHERE category = ?", (key,)
            )
        return cursor.rowcount > 0

    def list_budgets(self) -> list[Budget]:
        cursor = self._conn.execute(
            "SELECT category, monthly_limit FROM budgets ORDER BY category ASC"
        )
        return [
            Budget(
                category=row["category"],
                monthly_limit=parse_amount(row["monthly_limit"]),
            )
            for row in cursor.fetchall()
        ]

    def migrate_legacy_json(self, json_path: str | Path) -> int:
        """Import valid records from a legacy expenses.json file if DB is empty."""
        path = Path(json_path)
        if not path.exists():
            return 0
        if self.list_expenses():
            return 0

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return 0

        if not isinstance(raw, list):
            return 0

        imported = 0
        for item in raw:
            if not isinstance(item, dict):
                continue
            try:
                expense = Expense(
                    amount=item["amount"],
                    category=str(item["category"]),
                    description=str(item["description"]),
                    expense_date=parse_date(item.get("date")),
                    payment_mode=str(item.get("payment_mode", "UPI")),
                    is_recurring=bool(item.get("is_recurring", False)),
                )
                self.add_expense(expense)
                imported += 1
            except (KeyError, TypeError, ValueError):
                continue
        return imported

    @staticmethod
    def export_to_csv(expenses: Iterable[Expense], output_path: str | Path) -> Path:
        """Atomically export expenses to a UTF-8 CSV file."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(
                    fh,
                    fieldnames=[
                        "id",
                        "date",
                        "category",
                        "description",
                        "amount",
                        "payment_mode",
                        "is_recurring",
                        "created_at",
                    ],
                )
                writer.writeheader()
                for exp in expenses:
                    writer.writerow(exp.to_dict())
            os.replace(tmp_name, target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return target

    @staticmethod
    def export_to_json(expenses: Iterable[Expense], output_path: str | Path) -> Path:
        """Atomically export expenses to a UTF-8 JSON file."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = [exp.to_dict() for exp in expenses]
        fd, tmp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=4, ensure_ascii=False)
            os.replace(tmp_name, target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return target

    def import_from_csv(self, csv_path: str | Path) -> tuple[int, int]:
        """Import expenses from CSV; returns (imported_count, skipped_count)."""
        path = Path(csv_path)
        imported = 0
        skipped = 0
        with path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                try:
                    raw_date = row.get("date") or row.get("expense_date") or date.today().isoformat()
                    raw_rec = str(row.get("is_recurring", "")).strip().lower()
                    exp = Expense(
                        amount=row["amount"],
                        category=row["category"],
                        description=row["description"],
                        expense_date=parse_date(raw_date),
                        payment_mode=row.get("payment_mode") or "UPI",
                        is_recurring=raw_rec in {"1", "true", "yes"},
                    )
                    self.add_expense(exp)
                    imported += 1
                except (KeyError, TypeError, ValueError):
                    skipped += 1
        return imported, skipped
