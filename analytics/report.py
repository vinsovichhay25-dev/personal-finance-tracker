from collections.abc import Iterable
from decimal import Decimal
from sqlite3 import Row

from analytics.budget import validate_period
from core.money import validate_money


class Report:
    def monthly_summary(
        self, transactions: Iterable[dict | Row], period: str
    ) -> dict[str, str | Decimal]:
        period = validate_period(period)
        income = Decimal("0.00")
        expenses = Decimal("0.00")

        for transaction in transactions:
            if transaction["transaction_date"][:7] != period:
                continue

            amount = validate_money(transaction["amount"], "Transaction amount")

            if transaction["type"] == "income":
                income += amount
            elif transaction["type"] == "expense":
                expenses += amount

        net_balance = income - expenses

        if income > 0:
            savings_rate = net_balance / income
        else:
            savings_rate = Decimal("0")

        return {
            "period": period,
            "income": income,
            "expenses": expenses,
            "net_balance": net_balance,
            "savings_rate": savings_rate,
        }
