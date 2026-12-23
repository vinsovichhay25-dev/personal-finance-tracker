""" Vin Sovichhay """


import json
import math
import unittest
from datetime import date, datetime
from decimal import Decimal

from core.exceptions import InvalidTransactionError, TransactionNotFoundError
from core.transaction import Expense, Income, Transaction
from core.user import User


# Check usernames, balances, and transaction ownership.
class UserTests(unittest.TestCase):
    def test_username_cannot_be_empty_or_non_string(self):
        for name in ("", "   ", None, 123):
            with self.subTest(name=name):
                self.assertFalse(User.is_valid_username(name))
                with self.assertRaises(ValueError):
                    User(name)

    def test_username_is_trimmed_and_validated_on_update(self):
        user = User("  Alex ")
        self.assertEqual(user.username, "Alex")
        user.username = " Sam "
        with self.assertRaises(ValueError):
            user.username = " "
        self.assertEqual(user.username, "Sam")

    def test_default_username(self):
        self.assertEqual(User.get_default_username(), "Guest")

    # Check empty balances and decimal precision.
    def test_empty_user_balance(self):
        user = User("Alex")
        totals = (user.get_total_income(), user.get_total_expenses(), user.get_balance())
        for total in totals:
            self.assertIsInstance(total, Decimal)
            self.assertEqual(total, Decimal("0.00"))

    def test_decimal_balance_precision(self):
        user = User("Alex")
        user.add_transaction(Income(0.10, 1, "Tip", date.today()))
        user.add_transaction(Income(0.20, 1, "Tip", date.today()))
        user.add_transaction(Expense(Decimal("0.30"), 2, "Snack", date.today()))

        self.assertEqual(user.get_total_income(), Decimal("0.30"))
        self.assertEqual(user.get_balance(), Decimal("0.00"))

    # Prevent unintended list changes and duplicate entries.
    def test_get_transactions_returns_copy(self):
        user = User("Alex")
        expense = Expense(5, 1, "Lunch", date.today())
        user.add_transaction(expense)
        user.get_transactions().clear()
        self.assertEqual(user.get_transactions(), [expense])

    def test_same_transaction_can_only_be_added_once_until_removed(self):
        user = User("Alex")
        expense = Expense(5, 1, "Lunch", date.today())
        user.add_transaction(expense)

        with self.assertRaises(InvalidTransactionError):
            user.add_transaction(expense)
        self.assertEqual(user.get_balance(), -5)

        user.remove_transaction(expense)
        user.add_transaction(expense)
        self.assertEqual(user.get_transactions(), [expense])

    def test_separate_transactions_can_have_identical_details(self):
        user = User("Alex")
        today = date.today()
        user.add_transaction(Expense(5, 1, "Coffee", today))
        user.add_transaction(Expense(5, 1, "Coffee", today))

        self.assertEqual(user.get_total_expenses(), 10)

    # Check totals and transaction removal.
    def test_financial_calculations(self):
        user = User("Alex")
        user.add_transaction(
            Income(1000, 1, "Monthly salary", date.today())
        )
        user.add_transaction(
            Income(300, 2, "Freelance work", date.today())
        )
        user.add_transaction(
            Expense(50, 3, "Lunch", date.today())
        )
        user.add_transaction(
            Expense(20, 4, "Bus fare", date.today())
        )

        self.assertEqual(user.get_total_income(), 1300)
        self.assertEqual(user.get_total_expenses(), 70)
        self.assertEqual(user.get_balance(), 1230)

    def test_remove_transaction_and_raise_when_missing(self):
        user = User("Alex")
        income = Income(1000, 1, "Monthly salary", date.today())
        user.add_transaction(income)

        user.remove_transaction(income)
        self.assertNotIn(income, user.get_transactions())

        with self.assertRaises(TransactionNotFoundError):
            user.remove_transaction(income)

    def test_add_transaction_rejects_invalid_object(self):
        user = User("Alex")

        with self.assertRaises(InvalidTransactionError):
            user.add_transaction("Not a transaction")


# Check the shared rules for income and expense entries.
class TransactionTests(unittest.TestCase):
    def test_signed_amount_changes_balance_but_preserves_storage_amount(self):
        day = date(2026, 12, 1)
        entries = [Income(2.50, 1, "Pay", day), Expense(3, 2, "Lunch", day)]
        self.assertEqual(
            [entry.get_signed_amount() for entry in entries],
            [Decimal("2.50"), Decimal("-3.00")],
        )
        self.assertEqual(entries[1].to_dict()["amount"], 3.0)

    def test_transaction_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            Transaction(100, 1, "Salary", date.today())

    def test_to_dict_uses_shared_transaction_field_names(self):
        transaction = Income(Decimal("12.34"), 1, "  Salary  ", date(2026, 12, 1))
        data = json.loads(json.dumps(transaction.to_dict(), allow_nan=False))
        self.assertEqual(
            data,
            {
                "type": "income",
                "amount": 12.34,
                "category_id": 1,
                "description": "Salary",
                "transaction_date": "2026-12-01",
            },
        )

    # Validate descriptions and calendar dates.
    def test_description_must_be_string(self):
        with self.assertRaises(TypeError):
            Expense(10, 1, None, date.today())

    def test_transaction_date_rejects_datetime_and_non_dates(self):
        transaction = Expense(10, 1, "Lunch", date(2026, 12, 1))
        for value in (datetime(2026, 12, 1, 12), "2026-12-01", None):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    transaction.transaction_date = value
        self.assertEqual(transaction.to_dict()["transaction_date"], "2026-12-01")

    # Check amount precision, range, and type.
    def test_amount_rejects_partial_cents_and_preserves_previous_value(self):
        transaction = Expense(Decimal("1.200"), 1, "Lunch", date.today())
        for value in (0.004, Decimal("1.005")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    transaction.amount = value
        self.assertEqual(transaction.amount, Decimal("1.20"))

    def test_amount_rejects_values_that_cannot_be_serialized_accurately(self):
        for amount in (10**400, Decimal("100000000000000.01")):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    Income(amount, 1, "Salary", date.today())

    def test_amount_must_be_finite_and_positive(self):
        invalid_amounts = (0, -1, math.nan, math.inf, -math.inf, Decimal("NaN"))
        for amount in invalid_amounts:
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    Income(amount, 1, "Monthly salary", date.today())

    def test_amount_must_be_numeric(self):
        for amount in ("10", True, None):
            with self.subTest(amount=amount):
                with self.assertRaises(TypeError):
                    Income(amount, 1, "Monthly salary", date.today())

    # Require a positive integer category ID.
    def test_category_id_must_be_positive_integer(self):
        for category_id in (0, -1):
            with self.subTest(category_id=category_id):
                with self.assertRaises(ValueError):
                    Income(100, category_id, "Salary", date.today())

        for category_id in ("1", True, None):
            with self.subTest(category_id=category_id):
                with self.assertRaises(TypeError):
                    Income(100, category_id, "Salary", date.today())
