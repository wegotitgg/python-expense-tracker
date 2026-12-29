"""Interactive menu and subcommand CLI for Expense Tracker."""

from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
from typing import Callable

from .analytics import (
    category_breakdown,
    compute_analytics,
    evaluate_budgets,
    filter_expenses,
    monthly_report,
    total_spending,
)
from .models import (
    Budget,
    Expense,
    OVERALL_BUDGET_KEY,
    VALID_PAYMENT_MODES,
    normalize_category,
    normalize_payment_mode,
    normalize_text,
    parse_amount,
    parse_date,
    parse_month,
)
from .storage import DEFAULT_DB_PATH, SQLiteStorage

LEGACY_JSON_PATH = Path(__file__).resolve().parent.parent / "expenses.json"


def _fmt_currency(amount: Decimal) -> str:
    return f"₹{amount:,.2f}"


def _bar(percent: Decimal, width: int = 16) -> str:
    clamped = max(Decimal("0"), min(Decimal("100"), percent))
    filled = int((clamped / Decimal("100")) * width)
    return "█" * filled + "░" * (width - filled)


def _prompt_validated(prompt: str, parser: Callable[[str], object]) -> object:
    while True:
        raw = input(prompt)
        try:
            return parser(raw)
        except ValueError as err:
            print(f"  ! {err}")


def _prompt_optional_date(prompt: str, default_date: date | None = None) -> date:
    while True:
        raw = input(prompt).strip()
        if not raw:
            return default_date if default_date is not None else date.today()
        try:
            return parse_date(raw)
        except ValueError as err:
            print(f"  ! {err}")


def _print_expenses_table(expenses: list[Expense], title: str = "EXPENSES") -> None:
    if not expenses:
        print("\nNo matching expenses found.")
        return

    print(f"\n=== {title} ({len(expenses)}) ===")
    header = (
        f"{'#':>3}  {'Date':<10}  {'Category':<14}  {'Description':<24}  "
        f"{'Mode':<10}  {'Rec':<3}  {'Amount':>11}"
    )
    print(header)
    print("-" * len(header))
    for idx, exp in enumerate(expenses, start=1):
        cat = exp.category[:14]
        desc = exp.description[:24]
        mode = exp.payment_mode[:10]
        rec = "Yes" if exp.is_recurring else "No"
        print(
            f"{idx:>3}  {exp.expense_date.isoformat():<10}  {cat:<14}  {desc:<24}  "
            f"{mode:<10}  {rec:<3}  {_fmt_currency(exp.amount):>11}"
        )
    print("-" * len(header))
    print(f"{'Total:':<69}  {_fmt_currency(total_spending(expenses)):>11}")


def _check_budget_alerts(storage: SQLiteStorage, year_month: str) -> None:
    budgets = storage.list_budgets()
    if not budgets:
        return
    statuses = evaluate_budgets(storage.list_expenses(), budgets, year_month)
    for row in statuses:
        if row.status in {"WARNING", "EXCEEDED"}:
            print(
                f"  [Budget {row.status}] {row.category}: "
                f"{_fmt_currency(row.spent)} / {_fmt_currency(row.limit)} "
                f"({row.percent_used}%)"
            )


def _interactive_add(storage: SQLiteStorage) -> None:
    print("\n=== ADD EXPENSE ===")
    amount = _prompt_validated("Amount (₹): ", parse_amount)
    category = _prompt_validated("Category (e.g., Food, Travel): ", normalize_category)
    description = _prompt_validated(
        "Description: ", lambda s: normalize_text(s, "Description")
    )
    exp_date = _prompt_optional_date(
        f"Date (YYYY-MM-DD, Enter for {date.today().isoformat()}): "
    )
    mode_raw = input(
        f"Payment mode ({'/'.join(VALID_PAYMENT_MODES)}, Enter for UPI): "
    ).strip()
    payment_mode = normalize_payment_mode(mode_raw or "UPI")
    rec_raw = input("Recurring monthly expense? (y/N): ").strip().lower()
    is_recurring = rec_raw in {"y", "yes"}

    expense = Expense(
        amount=amount,  # type: ignore[arg-type]
        category=category,  # type: ignore[arg-type]
        description=description,  # type: ignore[arg-type]
        expense_date=exp_date,
        payment_mode=payment_mode,
        is_recurring=is_recurring,
    )
    storage.add_expense(expense)
    print(f"Saved expense [{expense.id}] ({_fmt_currency(expense.amount)}).")
    _check_budget_alerts(storage, exp_date.strftime("%Y-%m"))


def _interactive_edit(storage: SQLiteStorage) -> None:
    expenses = storage.list_expenses()
    if not expenses:
        print("\nNo expenses available to edit.")
        return

    _print_expenses_table(expenses, "SELECT EXPENSE TO EDIT")
    raw_idx = input("\nEnter expense # to edit (or Enter to cancel): ").strip()
    if not raw_idx:
        return
    try:
        idx = int(raw_idx)
        if idx < 1 or idx > len(expenses):
            print("Invalid expense number.")
            return
    except ValueError:
        print("Please enter a valid whole number.")
        return

    exp = expenses[idx - 1]
    print("\nLeave blank to keep current value.")

    amt_raw = input(f"Amount ({exp.amount:.2f}): ").strip()
    cat_raw = input(f"Category ({exp.category}): ").strip()
    desc_raw = input(f"Description ({exp.description}): ").strip()
    date_raw = input(f"Date ({exp.expense_date.isoformat()}): ").strip()
    mode_raw = input(f"Payment mode ({exp.payment_mode}): ").strip()
    rec_raw = input(
        f"Recurring ({'yes' if exp.is_recurring else 'no'}, y/n/Enter): "
    ).strip().lower()

    try:
        updated = Expense(
            id=exp.id,
            amount=parse_amount(amt_raw) if amt_raw else exp.amount,
            category=normalize_category(cat_raw) if cat_raw else exp.category,
            description=(
                normalize_text(desc_raw, "Description") if desc_raw else exp.description
            ),
            expense_date=parse_date(date_raw) if date_raw else exp.expense_date,
            payment_mode=(
                normalize_payment_mode(mode_raw) if mode_raw else exp.payment_mode
            ),
            is_recurring=(
                rec_raw in {"y", "yes"} if rec_raw in {"y", "yes", "n", "no"} else exp.is_recurring
            ),
            created_at=exp.created_at,
        )
    except ValueError as err:
        print(f"Update cancelled: {err}")
        return

    storage.update_expense(updated)
    print("Expense updated successfully.")


def _interactive_delete(storage: SQLiteStorage) -> None:
    expenses = storage.list_expenses()
    if not expenses:
        print("\nNo expenses available to delete.")
        return

    _print_expenses_table(expenses, "SELECT EXPENSE TO DELETE")
    raw_idx = input("\nEnter expense # to delete (or Enter to cancel): ").strip()
    if not raw_idx:
        return
    try:
        idx = int(raw_idx)
        if idx < 1 or idx > len(expenses):
            print("Invalid expense number.")
            return
    except ValueError:
        print("Please enter a valid whole number.")
        return

    exp = expenses[idx - 1]
    confirm = input(
        f"Delete {exp.category} expense of {_fmt_currency(exp.amount)} on "
        f"{exp.expense_date.isoformat()}? (y/n): "
    ).strip().lower()
    if confirm in {"y", "yes"}:
        storage.delete_expense(exp.id)
        print("Expense deleted.")
    else:
        print("Deletion cancelled.")


def _interactive_search(storage: SQLiteStorage) -> None:
    expenses = storage.list_expenses()
    if not expenses:
        print("\nNo expenses recorded yet.")
        return

    print("\n=== SEARCH & FILTER (press Enter to skip any filter) ===")
    query = input("Keyword (category/description/mode): ").strip() or None
    cat = input("Exact category: ").strip() or None
    start_raw = input("From date (YYYY-MM-DD): ").strip()
    end_raw = input("To date (YYYY-MM-DD): ").strip()
    min_raw = input("Minimum amount (₹): ").strip()
    max_raw = input("Maximum amount (₹): ").strip()
    rec_only = input("Recurring only? (y/N): ").strip().lower() in {"y", "yes"}
    sort_choice = (
        input("Sort [date_desc / date_asc / amount_desc / amount_asc]: ").strip()
        or "date_desc"
    )

    try:
        start_d = parse_date(start_raw) if start_raw else None
        end_d = parse_date(end_raw) if end_raw else None
        min_a = parse_amount(min_raw) if min_raw else None
        max_a = parse_amount(max_raw) if max_raw else None
        if cat:
            cat = normalize_category(cat)
    except ValueError as err:
        print(f"Invalid filter: {err}")
        return

    filtered = filter_expenses(
        expenses,
        query=query,
        category=cat,
        start_date=start_d,
        end_date=end_d,
        min_amount=min_a,
        max_amount=max_a,
        recurring_only=rec_only,
        sort_by=sort_choice,
    )
    _print_expenses_table(filtered, "FILTERED RESULTS")


def _interactive_category_summary(storage: SQLiteStorage) -> None:
    rows = category_breakdown(storage.list_expenses())
    if not rows:
        print("\nNo expenses recorded yet.")
        return

    print("\n=== CATEGORY SUMMARY ===")
    for row in rows:
        print(
            f"{row.category:<16} {_fmt_currency(row.total):>12}  "
            f"({row.count:>2} txns, {row.share_percent:>5}% )  {_bar(row.share_percent)}"
        )


def _interactive_analytics(storage: SQLiteStorage) -> None:
    report = compute_analytics(storage.list_expenses())
    if not report:
        print("\nNo expenses recorded yet.")
        return

    print("\n=== EXPENSE ANALYTICS ===")
    print(f"Total spending:          {_fmt_currency(report.total)}")
    print(f"Transactions:            {report.count}")
    print(f"Average expense:         {_fmt_currency(report.average)}")
    print(
        f"Highest single expense:  {_fmt_currency(report.highest_expense.amount)} "
        f"({report.highest_expense.category} - {report.highest_expense.description})"
    )
    print(
        f"Lowest single expense:   {_fmt_currency(report.lowest_expense.amount)} "
        f"({report.lowest_expense.category} - {report.lowest_expense.description})"
    )
    print(
        f"Top-spending category:   {report.top_category} "
        f"({_fmt_currency(report.top_category_total)})"
    )
    print(
        f"Lowest-spend category:   {report.lowest_category} "
        f"({_fmt_currency(report.lowest_category_total)})"
    )
    print("\nPayment mode breakdown:")
    for mode, amt in report.payment_breakdown.items():
        print(f"  {mode:<14} {_fmt_currency(amt)}")


def _interactive_monthly(storage: SQLiteStorage) -> None:
    expenses = storage.list_expenses()
    if not expenses:
        print("\nNo expenses recorded yet.")
        return

    default_month = date.today().strftime("%Y-%m")
    raw = input(f"Month (YYYY-MM, Enter for {default_month}): ").strip() or default_month
    try:
        report = monthly_report(expenses, raw)
    except ValueError as err:
        print(f"  ! {err}")
        return

    print(f"\n=== MONTHLY SUMMARY: {report.month} ===")
    print(f"Transactions:   {report.count}")
    print(f"Total spending: {_fmt_currency(report.total)}")
    print(f"Daily average:  {_fmt_currency(report.daily_average)}")
    if report.delta_percent is not None:
        sign = "+" if report.delta_percent > 0 else ""
        print(
            f"Vs {report.previous_month}:   {sign}{report.delta_percent}% "
            f"(prev {_fmt_currency(report.previous_total)})"
        )
    else:
        print(f"Vs {report.previous_month}:   No spending recorded in previous month")

    if report.category_breakdown:
        print("\nCategory breakdown:")
        for row in report.category_breakdown:
            print(
                f"  {row.category:<16} {_fmt_currency(row.total):>12} "
                f"({row.share_percent:>5}%)"
            )


def _interactive_budgets(storage: SQLiteStorage) -> None:
    print("\n=== BUDGET TRACKER ===")
    print("1. View current month budgets")
    print("2. Set/update a budget")
    print("3. Delete a budget")
    choice = input("Choice: ").strip()

    if choice == "1":
        month = date.today().strftime("%Y-%m")
        budgets = storage.list_budgets()
        if not budgets:
            print("No budgets configured yet.")
            return
        rows = evaluate_budgets(storage.list_expenses(), budgets, month)
        print(f"\nBudgets for {month}:")
        for row in rows:
            print(
                f"  {row.category:<16} {_fmt_currency(row.spent):>11} / "
                f"{_fmt_currency(row.limit):>11} ({row.percent_used:>5}%) "
                f"[{row.status}] {_bar(row.percent_used, 12)}"
            )
    elif choice == "2":
        cat_raw = input("Category name (or 'OVERALL' for total monthly budget): ").strip()
        if not cat_raw:
            print("Category cannot be empty.")
            return
        cat_key = OVERALL_BUDGET_KEY if cat_raw.upper() == "OVERALL" else normalize_category(cat_raw)
        limit = _prompt_validated("Monthly limit (₹): ", parse_amount)
        storage.set_budget(Budget(category=cat_key, monthly_limit=limit))  # type: ignore[arg-type]
        print("Budget saved.")
    elif choice == "3":
        cat_raw = input("Category name (or 'OVERALL') to remove: ").strip()
        if not cat_raw:
            return
        key = OVERALL_BUDGET_KEY if cat_raw.upper() == "OVERALL" else cat_raw
        if storage.delete_budget(key):
            print("Budget removed.")
        else:
            print("Budget not found.")
    else:
        print("Invalid choice.")


def _interactive_export_import(storage: SQLiteStorage) -> None:
    print("\n=== IMPORT / EXPORT ===")
    print("1. Export all expenses to CSV")
    print("2. Export all expenses to JSON")
    print("3. Import expenses from CSV")
    choice = input("Choice: ").strip()

    if choice == "1":
        path = input("Output CSV path (Enter for exports/expenses.csv): ").strip() or "exports/expenses.csv"
        out = storage.export_to_csv(storage.list_expenses(), path)
        print(f"Exported to {out}")
    elif choice == "2":
        path = input("Output JSON path (Enter for exports/expenses.json): ").strip() or "exports/expenses.json"
        out = storage.export_to_json(storage.list_expenses(), path)
        print(f"Exported to {out}")
    elif choice == "3":
        path = input("Input CSV path: ").strip()
        if not path or not Path(path).exists():
            print("CSV file not found.")
            return
        imported, skipped = storage.import_from_csv(path)
        print(f"Imported {imported} row(s), skipped {skipped} invalid row(s).")
    else:
        print("Invalid choice.")


def run_interactive(storage: SQLiteStorage) -> None:
    while True:
        print("\n========== EXPENSE TRACKER ==========")
        print("1.  Add Expense")
        print("2.  View All Expenses")
        print("3.  Search & Filter Expenses")
        print("4.  Edit Expense")
        print("5.  Delete Expense")
        print("6.  Category Summary")
        print("7.  Monthly Summary")
        print("8.  Expense Analytics")
        print("9.  Budgets & Alerts")
        print("10. Import / Export (CSV / JSON)")
        print("11. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            _interactive_add(storage)
        elif choice == "2":
            _print_expenses_table(storage.list_expenses(), "ALL EXPENSES")
        elif choice == "3":
            _interactive_search(storage)
        elif choice == "4":
            _interactive_edit(storage)
        elif choice == "5":
            _interactive_delete(storage)
        elif choice == "6":
            _interactive_category_summary(storage)
        elif choice == "7":
            _interactive_monthly(storage)
        elif choice == "8":
            _interactive_analytics(storage)
        elif choice == "9":
            _interactive_budgets(storage)
        elif choice == "10":
            _interactive_export_import(storage)
        elif choice == "11":
            print("Thank you for using Expense Tracker!")
            break
        else:
            print("Invalid choice! Please select 1-11.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description="CLI Expense Tracker with SQLite storage, budgets, and analytics.",
    )
    parser.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="Path to SQLite database file.",
    )
    sub = parser.add_subparsers(dest="command")

    add_p = sub.add_parser("add", help="Add a new expense.")
    add_p.add_argument("--amount", required=True, help="Positive amount")
    add_p.add_argument("--category", required=True, help="Expense category")
    add_p.add_argument("--desc", required=True, help="Expense description")
    add_p.add_argument("--date", default="", help="Date YYYY-MM-DD (defaults to today)")
    add_p.add_argument("--mode", default="UPI", help="Payment mode (UPI/Card/Cash)")
    add_p.add_argument("--recurring", action="store_true", help="Mark as recurring")

    list_p = sub.add_parser("list", help="List expenses with optional filters.")
    list_p.add_argument("--category", default=None)
    list_p.add_argument("--query", default=None)
    list_p.add_argument("--sort", default="date_desc")

    sum_p = sub.add_parser("summary", help="Show monthly or overall analytics.")
    sum_p.add_argument("--month", default=None, help="YYYY-MM month")

    exp_p = sub.add_parser("export", help="Export expenses to CSV or JSON.")
    exp_p.add_argument("output", help="Output path ending in .csv or .json")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    with SQLiteStorage(args.db) as storage:
        migrated = storage.migrate_legacy_json(LEGACY_JSON_PATH)
        if migrated:
            print(f"Migrated {migrated} legacy expense(s) from expenses.json into SQLite.")

        if args.command is None:
            run_interactive(storage)
            return 0

        if args.command == "add":
            try:
                exp = Expense(
                    amount=args.amount,
                    category=args.category,
                    description=args.desc,
                    expense_date=parse_date(args.date),
                    payment_mode=args.mode,
                    is_recurring=args.recurring,
                )
            except ValueError as err:
                print(f"Error: {err}", file=sys.stderr)
                return 2
            storage.add_expense(exp)
            print(f"Added {exp.id}: {_fmt_currency(exp.amount)} ({exp.category})")
            _check_budget_alerts(storage, exp.expense_date.strftime("%Y-%m"))
            return 0

        if args.command == "list":
            items = filter_expenses(
                storage.list_expenses(),
                category=args.category,
                query=args.query,
                sort_by=args.sort,
            )
            _print_expenses_table(items)
            return 0

        if args.command == "summary":
            expenses = storage.list_expenses()
            if args.month:
                try:
                    m_rep = monthly_report(expenses, parse_month(args.month))
                except ValueError as err:
                    print(f"Error: {err}", file=sys.stderr)
                    return 2
                print(
                    f"Month {m_rep.month}: {_fmt_currency(m_rep.total)} "
                    f"({m_rep.count} txns, daily avg {_fmt_currency(m_rep.daily_average)})"
                )
                return 0
            rep = compute_analytics(expenses)
            if not rep:
                print("No expenses recorded.")
                return 0
            print(
                f"Total: {_fmt_currency(rep.total)} | Count: {rep.count} | "
                f"Top category: {rep.top_category} ({_fmt_currency(rep.top_category_total)})"
            )
            return 0

        if args.command == "export":
            expenses = storage.list_expenses()
            out_path = Path(args.output)
            if out_path.suffix.lower() == ".json":
                storage.export_to_json(expenses, out_path)
            else:
                storage.export_to_csv(expenses, out_path)
            print(f"Exported {len(expenses)} expense(s) to {out_path}")
            return 0

    return 0
