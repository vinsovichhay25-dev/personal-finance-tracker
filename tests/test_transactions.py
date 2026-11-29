from core.user import User
from core.transaction import Income, Expense
from core.exceptions import (
    TransactionNotFoundError,
    InvalidTransactionError
)
from datetime import date


# 1. Create user and transactions
user = User("Alex")

income1 = Income(1000, "Salary", "Monthly salary", date.today())
income2 = Income(300, "Freelance", "Freelance work", date.today())
expense1 = Expense(50, "Food", "Lunch", date.today())
expense2 = Expense(20, "Transport", "Bus fare", date.today())


# 2. Add transactions
user.add_transaction(income1)
user.add_transaction(income2)
user.add_transaction(expense1)
user.add_transaction(expense2)


# 3. Test financial calculations
print("Total income:", user.get_total_income())
print("Total expenses:", user.get_total_expenses())
print("Net balance:", user.get_balance())

assert user.get_total_income() == 1300
assert user.get_total_expenses() == 70
assert user.get_balance() == 1230

print("Financial calculations passed!")


# 4. Test removing transactions
try:
    user.remove_transaction(income1)
    print("Transaction removed successfully.")

    assert income1 not in user.get_transactions()

    user.remove_transaction(income1)

except TransactionNotFoundError as e:
    print(e)


# 5. Test invalid transaction
try:
    user.add_transaction("Not a transaction")

except InvalidTransactionError as e:
    print(e)
