from abc import ABC, abstractmethod
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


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

        # Use the decimal spelling of floats to avoid binary rounding artifacts.
        amount = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
        if not amount.is_finite() or amount <= 0:
            raise ValueError("Amount must be finite and greater than zero.")

        try:
            normalized = amount.quantize(Decimal("0.01"))
        except InvalidOperation as error:
            raise ValueError("Amount is too large.") from error
        if amount != normalized:
            raise ValueError("Amount must be a whole number of cents.")
        if Decimal(str(float(normalized))) != normalized:
            raise ValueError("Amount would lose precision during serialization.")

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

    # Each subclass supplies its transaction type.
    @abstractmethod
    def get_type(self) -> str:
        pass


# Label money received as income.
class Income(Transaction):
    def get_type(self) -> str:
        return "income"


# Label money spent as an expense.
class Expense(Transaction):
    def get_type(self) -> str:
        return "expense"
