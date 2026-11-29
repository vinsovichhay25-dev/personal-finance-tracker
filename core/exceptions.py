class FinanceTrackerError(Exception):
    """Base exception for the finance tracker."""
    pass

class TransactionNotFoundError(FinanceTrackerError):
    """Raised when a transaction cannot be found."""
    pass

class InvalidTransactionError(FinanceTrackerError):
    """Raised when transaction data is invalid."""
    pass