from decimal import Decimal, InvalidOperation

MoneyInput = int | float | Decimal | str


# Convert money inputs to exact decimal amounts.
def validate_money(
    value: MoneyInput, field: str, *, allow_zero: bool = False
) -> Decimal:
    """Accept whole cents, including numeric strings submitted by a form."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        raise ValueError(f"{field} must be a number.")

    try:
        amount = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"{field} must be a number.") from error

    if not amount.is_finite() or amount < 0 or (amount == 0 and not allow_zero):
        requirement = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{field} must be finite and {requirement}.")

    # Reject partial cents before storing the amount.
    try:
        normalized = amount.quantize(Decimal("0.01"))
    except InvalidOperation as error:
        raise ValueError(f"{field} is too large.") from error
    if amount != normalized:
        raise ValueError(f"{field} must be a whole number of cents.")
    return normalized


# Check that converting to a float keeps the same cents.
def to_storage_amount(amount: Decimal) -> float:
    """Keep the existing SQLite REAL format only when it preserves the cents."""
    stored = float(amount)
    if Decimal(str(stored)) != amount:
        raise ValueError("Amount would lose precision in storage.")
    return stored
