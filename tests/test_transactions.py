import math
import unittest
from datetime import date

from core.user import User
from core.transaction import Income, Expense
from core.exceptions import (
    TransactionNotFoundError,
    InvalidTransactionError
)


class TransactionTests(unittest.TestCase):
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

    def test_to_dict_uses_shared_transaction_field_names(self):
        transaction = Income(1000, 1, "Monthly salary", date.today())

        data = transaction.to_dict()

        self.assertEqual(data["type"], "income")
        self.assertEqual(data["category_id"], 1)
        self.assertIn("transaction_date", data)
        self.assertNotIn("date", data)

    def test_amount_must_be_finite_and_positive(self):
        invalid_amounts = (0, -1, math.nan, math.inf, -math.inf)
        for amount in invalid_amounts:
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    Income(amount, 1, "Monthly salary", date.today())

    def test_amount_must_be_numeric(self):
        for amount in ("10", True, None):
            with self.subTest(amount=amount):
                with self.assertRaises(TypeError):
                    Income(amount, 1, "Monthly salary", date.today())
                    
    def test_category_id_must_be_positive_integer(self):
        for category_id in (0, -1):
            with self.subTest(category_id=category_id):
                with self.assertRaises(ValueError):
                    Income(100, category_id, "Salary", date.today())

        for category_id in ("1", True, None):
            with self.subTest(category_id=category_id):
                with self.assertRaises(TypeError):
                    Income(100, category_id, "Salary", date.today())