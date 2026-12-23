""" Veng Kimsang """


from datetime import datetime
from decimal import Decimal

from core.money import MoneyInput, validate_money


# Check that the period is a real month in YYYY-MM format.
def validate_period(period: str) -> str:
    if not isinstance(period, str) or len(period) != 7 or period[4] != "-":
        raise ValueError("Period must use YYYY-MM format, such as 2026-11.")

    try:
        parsed_period = datetime.strptime(period, "%Y-%m")
    except ValueError as error:
        raise ValueError(
            "Period must use a valid YYYY-MM month, such as 2026-11."
        ) from error

    if parsed_period.date().isoformat()[:7] != period:
        raise ValueError("Period must use YYYY-MM format, such as 2026-11.")

    return period


# Require a positive limit in whole cents.
def validate_budget_limit(limit_amount: MoneyInput) -> Decimal:
    return validate_money(limit_amount, "Budget limit")


# Set one monthly spending limit for a category.
class Budget:
    def __init__(
        self, category_id: int, period: str, limit_amount: MoneyInput
    ) -> None:
        self.category_id = category_id
        self.period = period
        self.limit_amount = limit_amount

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, category_id: int) -> None:
        if (
            isinstance(category_id, bool)
            or not isinstance(category_id, int)
            or category_id <= 0
        ):
            raise ValueError("Category ID must be a positive integer.")

        self._category_id = category_id

    @property
    def period(self) -> str:
        return self._period

    @period.setter
    def period(self, period: str) -> None:
        self._period = validate_period(period)

    @property
    def limit_amount(self) -> Decimal:
        return self._limit_amount

    @limit_amount.setter
    def limit_amount(self, limit_amount: MoneyInput) -> None:
        self._limit_amount = validate_budget_limit(limit_amount)

    # Show how much is left and whether spending exceeds the limit.
    def check_progress(self, amount_spent: MoneyInput) -> dict[str, Decimal | bool]:
        amount_spent = validate_money(amount_spent, "Amount spent", allow_zero=True)
        remaining = self.limit_amount - amount_spent

        return {
            "spent": amount_spent,
            "remaining": remaining,
            "over_budget": amount_spent > self.limit_amount,
        }
