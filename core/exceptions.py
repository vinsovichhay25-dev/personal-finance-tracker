""" Vin Sovichhay """


# Let callers catch all tracker errors through one base class.
class FinanceTrackerError(Exception):
    """Base exception for the finance tracker."""


# Identify requests for missing transactions.
class TransactionNotFoundError(FinanceTrackerError):
    """Raised when a transaction cannot be found."""


# Identify transactions that fail validation.
class InvalidTransactionError(FinanceTrackerError):
    """Raised when transaction data is invalid."""
