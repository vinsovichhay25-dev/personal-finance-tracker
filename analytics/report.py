""" Veng Kimsang """


from collections.abc import Iterable, Iterator, Mapping
from decimal import Decimal

from analytics.budget import validate_period
from core.money import calculate_totals, validate_money
from core.transaction import Transaction, parse_transaction_date


def _monthly_amounts(
    transactions: Iterable[Transaction | Mapping], period: str
) -> Iterator[Decimal]:
    for entry in transactions:
        if isinstance(entry, Transaction):
            if entry.transaction_date.isoformat()[:7] == period:
                yield entry.get_signed_amount()
            continue

        # Older report callers supply just date, amount and type.
        day = parse_transaction_date(entry["transaction_date"])
        if day.isoformat()[:7] != period:
            continue
        amount = validate_money(entry["amount"], "Transaction amount")
        if entry["type"] == "income":
            yield amount
        elif entry["type"] == "expense":
            yield -amount
        else:
            raise ValueError("Choose income or expense.")


class Report:
    def monthly_summary(
        self, transactions: Iterable[Transaction | Mapping], period: str
    ) -> dict[str, str | Decimal]:
        period = validate_period(period)
        income, expenses = calculate_totals(_monthly_amounts(transactions, period))
        net_balance = income - expenses

        # Avoid division by zero when there is no income.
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
