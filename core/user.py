from decimal import Decimal

from core.exceptions import InvalidTransactionError, TransactionNotFoundError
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

    # Sum only transactions of the requested type.
    def _total_for_type(self, transaction_type: str) -> Decimal:
        amounts = (
            transaction.amount
            for transaction in self._transactions
            if transaction.get_type() == transaction_type
        )
        return sum(amounts, Decimal("0.00"))

    # Calculate income, expenses, and the resulting balance.
    def get_total_income(self) -> Decimal:
        return self._total_for_type("income")

    def get_total_expenses(self) -> Decimal:
        return self._total_for_type("expense")

    def get_balance(self) -> Decimal:
        return self.get_total_income() - self.get_total_expenses()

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
