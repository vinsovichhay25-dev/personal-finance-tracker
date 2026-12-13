class FinanceTrackerError(Exception):
    """Base exception for the finance tracker."""


class TransactionNotFoundError(FinanceTrackerError):
    """Raised when a transaction cannot be found."""


class InvalidTransactionError(FinanceTrackerError):
    """Raised when transaction data is invalid."""
