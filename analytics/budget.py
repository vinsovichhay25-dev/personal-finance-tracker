import math
from datetime import datetime

def validate_period(period):
    if not isinstance(period, str) or len(period) != 7 or period[4] != "-":
        raise ValueError("Period must use YYYY-MM format, such as 2026-11.")

    try:
        parsed_period = datetime.strptime(period, "%Y-%m")
    except ValueError as error:
        raise ValueError(
            "Period must use a valid YYYY-MM month, such as 2026-11."
        ) from error

    if parsed_period.strftime("%Y-%m") != period:
        raise ValueError("Period must use YYYY-MM format, such as 2026-11.")

    return period


def validate_budget_limit(limit_amount):
    try:
        amount = float(limit_amount)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Budget limit must be finite and positive.") from error

    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Budget limit must be finite and positive.")

    return amount


class Budget:
    def __init__(self, category_id, period, limit_amount):
        self.category_id = category_id
        self.period = validate_period(period)
        self.limit_amount = validate_budget_limit(limit_amount)

        if not isinstance(self.category_id, int) or isinstance(self.category_id, bool) or self.category_id <= 0:
            raise ValueError("Category ID must be a positive integer.")

    def check_progress(self, amount_spent):
        try:
            amount_spent = float(amount_spent)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(
                "Amount spent must be finite and non-negative."
            ) from error

        if not math.isfinite(amount_spent) or amount_spent < 0:
            raise ValueError("Amount spent must be finite and non-negative.")

        remaining = self.limit_amount - amount_spent

        return {
            "spent": amount_spent,
            "remaining": remaining,
            "over_budget": amount_spent > self.limit_amount,
        }

