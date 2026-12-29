"""Domain models and strict validation helpers for Expense Tracker."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import uuid

VALID_PAYMENT_MODES = ("UPI", "Card", "Cash", "Bank Transfer", "Other")
OVERALL_BUDGET_KEY = "__OVERALL__"


def normalize_category(raw: str) -> str:
    """Normalize category text so 'food', 'Food', and ' FOOD ' map identically."""
    cleaned = re.sub(r"\s+", " ", raw.strip())
    if not cleaned:
        raise ValueError("Category cannot be empty.")
    return cleaned.title()


def normalize_text(raw: str, field_name: str = "Value") -> str:
    """Strip and validate non-empty text."""
    cleaned = re.sub(r"\s+", " ", raw.strip())
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty.")
    return cleaned


def normalize_payment_mode(raw: str) -> str:
    """Normalize payment mode while remaining permissive for custom labels."""
    cleaned = raw.strip()
    if not cleaned:
        return "UPI"
    for mode in VALID_PAYMENT_MODES:
        if mode.lower() == cleaned.lower():
            return mode
    return cleaned.title()


def parse_amount(raw: str | int | float | Decimal) -> Decimal:
    """Parse a positive monetary amount rounded to 2 decimal places."""
    if isinstance(raw, bool):
        raise ValueError("Amount must be a valid number.")
    try:
        dec = Decimal(str(raw).strip())
    except InvalidOperation as exc:
        raise ValueError("Invalid amount! Please enter a numeric value.") from exc

    if not dec.is_finite():
        raise ValueError("Amount must be a finite number.")
    if dec <= Decimal("0"):
        raise ValueError("Amount must be greater than zero.")

    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def parse_date(raw: str | date | None) -> date:
    """Parse YYYY-MM-DD date string; returns today's date when None or blank."""
    if raw is None:
        return date.today()
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    text = str(raw).strip()
    if not text:
        return date.today()
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Invalid date format! Use YYYY-MM-DD.") from exc


def parse_month(raw: str) -> str:
    """Validate and return a YYYY-MM month string."""
    text = raw.strip()
    try:
        parsed = datetime.strptime(text, "%Y-%m")
    except ValueError as exc:
        raise ValueError("Invalid month format! Use YYYY-MM.") from exc
    return parsed.strftime("%Y-%m")


@dataclass(slots=True)
class Expense:
    """Represents a single expense record."""

    amount: Decimal
    category: str
    description: str
    expense_date: date = field(default_factory=date.today)
    payment_mode: str = "UPI"
    is_recurring: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )

    def __post_init__(self) -> None:
        self.amount = parse_amount(self.amount)
        self.category = normalize_category(self.category)
        self.description = normalize_text(self.description, "Description")
        self.expense_date = parse_date(self.expense_date)
        self.payment_mode = normalize_payment_mode(self.payment_mode)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "amount": f"{self.amount:.2f}",
            "category": self.category,
            "description": self.description,
            "date": self.expense_date.isoformat(),
            "payment_mode": self.payment_mode,
            "is_recurring": self.is_recurring,
            "created_at": self.created_at,
        }


@dataclass(slots=True)
class Budget:
    """Represents a monthly budget threshold (overall or per category)."""

    category: str
    monthly_limit: Decimal

    def __post_init__(self) -> None:
        if self.category != OVERALL_BUDGET_KEY:
            self.category = normalize_category(self.category)
        self.monthly_limit = parse_amount(self.monthly_limit)
