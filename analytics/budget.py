class Budget:
    def __init__(self, category_id, period, limit_amount):
        self.category_id = category_id
        self.period = period
        self.limit_amount = float(limit_amount)

        if self.category_id <= 0:
            raise ValueError("Category ID must be positive.")

        if len(self.period) !=7 or self.period[4] != "-":
            raise ValueError("Period must use YYYY-MM format, such as 2026-11.")

        if self.limit_amount <= 0:
            raise ValueError("Budget limit must be positive.")

    def check_progress(self, amount_spent):
        amount_spent = float(amount_spent)
        remaining = self.limit_amount - amount_spent

        return {
            "spent": amount_spent,
            "remaining": remaining,
            "over_budget": amount_spent > self.limit_amount,
        }

