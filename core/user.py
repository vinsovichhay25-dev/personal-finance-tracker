""" Vin Sovichhay """


from decimal import Decimal

from core.exceptions import InvalidTransactionError, TransactionNotFoundError
from core.money import calculate_totals
from core.transaction import Transaction


# Track transactions for one user.
class User:
    default_username = "Guest"

    def __init__(self, username: str) -> None:
        self.username = username
        self._transactions: list[Transaction] = []

    # Prevent adding the same transaction twice.
    def add_transaction(self, transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise InvalidTransactionError("Invalid transaction object.")
        if transaction in self._transactions:
            raise InvalidTransactionError("Transaction already exists.")

        self._transactions.append(transaction)

    # Report a missing transaction before removal.
    def remove_transaction(self, transaction: Transaction) -> None:
        if transaction not in self._transactions:
            raise TransactionNotFoundError("Transaction not found.")

        self._transactions.remove(transaction)

    # Return a copy so callers cannot edit the internal list.
    def get_transactions(self) -> list[Transaction]:
        return self._transactions.copy()

    def _totals(self) -> tuple[Decimal, Decimal]:
        return calculate_totals(t.get_signed_amount() for t in self._transactions)

    def get_total_income(self) -> Decimal:
        income, _ = self._totals()
        return income

    def get_total_expenses(self) -> Decimal:
        _, expenses = self._totals()
        return expenses

    def get_balance(self) -> Decimal:
        income, expenses = self._totals()
        return income - expenses

    # Provide a default name and check custom names.
    @classmethod
    def get_default_username(cls) -> str:
        return cls.default_username

    @staticmethod
    def is_valid_username(username: object) -> bool:
        return isinstance(username, str) and bool(username.strip())

    # Store the username without surrounding spaces.
    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        if not self.is_valid_username(value):
            raise ValueError("Username must be a non-empty string.")

        self._username = value.strip()
