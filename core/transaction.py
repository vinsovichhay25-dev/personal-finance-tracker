""" Vin Sovichhay """


from abc import ABC, abstractmethod
from datetime import date, datetime
from decimal import Decimal

from core.money import MoneyInput, parse_money, to_storage_amount, validate_money


# Share validation and formatting across income and expenses.
class Transaction(ABC):
    def __init__(
        self,
        amount: int | float | Decimal,
        category_id: int,
        description: str,
        transaction_date: date,
    ) -> None:
        self.amount = amount
        self.category_id = category_id
        self.description = description
        self.transaction_date = transaction_date

    # Format a transaction for display.
    def __str__(self) -> str:
        return (
            f"{self.get_type().title()}: ${self.amount:.2f} | "
            f"Category ID: {self.category_id} | "
            f"Date: {self.transaction_date}"
        )

    # Use the field names expected by the API and database.
    def to_dict(self) -> dict[str, str | int | float]:
        return {
            "type": self.get_type(),
            "amount": float(self.amount),
            "category_id": self.category_id,
            "description": self.description,
            "transaction_date": self.transaction_date.isoformat(),
        }

    # Keep amounts positive and precise to the cent.
    @property
    def amount(self) -> Decimal:
        return self._amount

    @amount.setter
    def amount(self, value: int | float | Decimal) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise TypeError("Amount must be a number.")

        normalized = validate_money(value, "Amount")
        to_storage_amount(normalized)
        self._amount = normalized

    # Require a positive category ID.
    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Category ID must be an integer.")
        if value <= 0:
            raise ValueError("Category ID must be positive.")

        self._category_id = value

    # Trim the description when it changes.
    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Description must be a string.")

        self._description = value.strip()

    # Accept a calendar date without a time component.
    @property
    def transaction_date(self) -> date:
        return self._transaction_date

    @transaction_date.setter
    def transaction_date(self, value: date) -> None:
        if isinstance(value, datetime) or not isinstance(value, date):
            raise TypeError("Transaction date must be a date object.")

        self._transaction_date = value

    @abstractmethod
    def get_signed_amount(self) -> Decimal:
        """Return the change this transaction makes to the balance."""


    @abstractmethod
    def get_type(self) -> str:
        pass


# Label money received as income.
class Income(Transaction):
    def get_type(self) -> str:
        return "income"

    def get_signed_amount(self) -> Decimal:
        return self.amount


# Label money spent as an expense.
class Expense(Transaction):
    def get_type(self) -> str:
        return "expense"

    def get_signed_amount(self) -> Decimal:
        return -self.amount


def parse_transaction_date(value: date | str) -> date:
    """Accept calendar dates and canonical YYYY-MM-DD strings."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise TypeError("Transaction date must be an ISO date string or date.")
    message = "Use a valid date in YYYY-MM-DD format."
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(message) from error
    if parsed.isoformat() != value:
        raise ValueError(message)
    return parsed


def build_transaction(
    kind: str,
    amount: MoneyInput,
    category_id: int,
    description: str,
    transaction_date: date | str,
) -> Transaction:
    """Convert external fields into a validated income or expense."""
    if kind not in ("income", "expense"):
        raise ValueError("Choose income or expense.")
    model = Income if kind == "income" else Expense
    return model(
        parse_money(amount, "Amount") if isinstance(amount, str) else amount,
        category_id,
        description,
        parse_transaction_date(transaction_date),
    )
