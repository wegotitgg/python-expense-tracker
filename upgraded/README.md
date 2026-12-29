# Python Expense Tracker

A modular, zero-dependency Python CLI expense tracker backed by **SQLite**, exact **`Decimal`** monetary math, monthly budget alerts, analytics, and CSV/JSON import-export.

## Features

- **Interactive Menu & Direct CLI Subcommands** — Use the guided menu (`python3 main.py`) or scriptable commands (`add`, `list`, `summary`, `export`).
- **SQLite Storage + Legacy JSON Migration** — Stores records safely in `data/expenses.db` with indexed queries and automatically imports any existing `expenses.json` on first run.
- **Exact Financial Precision** — Uses `decimal.Decimal` rounded to 2 decimal places (`ROUND_HALF_UP`) to eliminate floating-point drift.
- **Normalized Categories & Custom Dates** — Normalizes category casing (`"food"` → `"Food"`), supports backdated entries, payment modes (`UPI`, `Card`, `Cash`, `Bank Transfer`), and recurring flags.
- **Accurate Analytics & Month-over-Month Trends** — Computes true top/lowest spending categories by total sum, daily burn rate, payment breakdowns, and percentage change vs. the previous month.
- **Monthly Budgets & Alerts** — Configure overall or per-category monthly limits with `OK`, `WARNING` (`>= 80%`), and `EXCEEDED` (`> 100%`) indicators.
- **Multi-Criteria Search & Atomic CSV/JSON Export** — Filter by keyword, category, date range, amount bounds, or recurring flag, and export/import CSV or JSON safely.

## Project Structure

```text
python-expense-tracker/
├── main.py                     # Thin CLI entry point
├── pyproject.toml              # Package metadata & tooling config
├── expense_tracker/
│   ├── __init__.py
│   ├── models.py               # Expense & Budget dataclasses + strict parsers
│   ├── storage.py              # SQLite repository, JSON migration & CSV/JSON I/O
│   ├── analytics.py            # Pure analytics, monthly reports & budget checks
│   └── cli.py                  # Interactive UI & argparse subcommands
├── tests/                      # unittest suite (models, storage, analytics, CLI)
└── .github/workflows/ci.yml    # GitHub Actions CI across Python 3.11–3.13
```

## Quick Start

Requires **Python 3.11+** (no external packages needed).

### Interactive Mode

```bash
python3 main.py
```

### Direct Subcommands

```bash
# Add an expense (date defaults to today if omitted)
python3 main.py add --amount 240 --category Food --desc "Lunch" --date 2026-12-28 --mode UPI

# List and filter expenses
python3 main.py list --category Food --sort amount_desc

# View overall or monthly summary
python3 main.py summary
python3 main.py summary --month 2026-12

# Export to CSV or JSON
python3 main.py export exports/december.csv
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

Author: **Gargi**
