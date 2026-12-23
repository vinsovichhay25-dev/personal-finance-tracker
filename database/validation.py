""" Veng Kimsang """


from datetime import date

from core.money import MoneyInput
from core.transaction import Transaction, build_transaction


# Convert numeric IDs to positive integers.
def normalize_positive_id(value: int | str, field_name: str) -> int:
    if isinstance(value, bool):
        raise TypeError(f"{field_name} must be a positive integer.")

    if isinstance(value, int):
        identifier = value
    elif isinstance(value, str):
        try:
            identifier = int(value.strip())
        except ValueError as error:
            raise ValueError(f"{field_name} must be a positive integer.") from error
    else:
        raise TypeError(f"{field_name} must be a positive integer.")

    if identifier <= 0:
        raise ValueError(f"{field_name} must be a positive integer.")

    return identifier


# Normalize transaction types to income or expense.
def normalize_transaction_type(transaction_type: str) -> str:
    if not isinstance(transaction_type, str):
        raise TypeError("Transaction type must be 'income' or 'expense'.")

    normalized_type = transaction_type.strip().lower()
    if normalized_type not in {"income", "expense"}:
        raise ValueError("Transaction type must be 'income' or 'expense'.")

    return normalized_type


# Apply the same checks to new and edited transactions.
def normalize_transaction(
    amount: MoneyInput,
    transaction_date: date | str,
    category_id: int | str,
    transaction_type: str,
    description: str | None,
) -> Transaction:
    return build_transaction(
        normalize_transaction_type(transaction_type),
        amount,
        normalize_positive_id(category_id, "Category ID"),
        "" if description is None else description,
        transaction_date,
    )


def transaction_from_record(record: dict) -> Transaction:
    """Read a stored transaction or backup record without its database ID."""
    return normalize_transaction(
        record.get("amount"),
        record.get("transaction_date"),
        record.get("category_id"),
        record.get("type"),
        record.get("description", ""),
    )
