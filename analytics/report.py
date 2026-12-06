from analytics.budget import validate_period

class Report:
    def monthly_summary(self, transactions, period):
        period = validate_period(period)
        income = 0.0
        expenses = 0.0

        for transaction in transactions:
            if transaction["transaction_date"][:7] != period:
                continue

            amount = float(transaction["amount"])

            if transaction["type"] == "income":
                income += amount 
            elif transaction["type"] == "expense":
                expenses += amount

        net_balance = income - expenses

        if income > 0:
            savings_rate = net_balance / income
        else:
            savings_rate = 0.0

        return {
            "period": period,
            "income": income,
            "expenses": expenses,
            "net_balance": net_balance,
            "savings_rate": savings_rate,
        }