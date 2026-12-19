""" Vin Sovichhay """


import math
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from core.transaction import Expense, Income
from database.db_manager import DatabaseManager


# Test SQLite operations in a temporary database.
class DatabaseBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        database_path = Path(self.temp_dir.name) / "finance.db"
        self.database = DatabaseManager(database_path)
        self.category_id = self.database.add_category("Food", "expense")

    # Check budget creation, category rules, and updates.
    def test_save_and_list_budget(self):
        self.database.save_budget(self.category_id, "2026-11", 100)

        budgets = self.database.list_budgets("2026-11")

        self.assertEqual(len(budgets), 1)
        self.assertEqual(budgets[0]["limit_amount"], 100)

    def test_only_existing_expense_categories_can_have_budgets(self):
        income_id = self.database.add_category("Salary", "income")
        for category_id in (income_id, 999):
            with self.subTest(category_id=category_id):
                with self.assertRaises(ValueError):
                    self.database.save_budget(category_id, "2026-11", 100)
        self.assertEqual(self.database.list_budgets(), [])

    def test_budget_update_and_invalid_limits(self):
        self.database.save_budget(self.category_id, "2026-11", "100.00")
        self.database.save_budget(self.category_id, "2026-11", Decimal("99.95"))
        for limit in (True, 0.004, Decimal("100000000000000.01")):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    self.database.save_budget(self.category_id, "2026-11", limit)
        budgets = self.database.list_budgets()
        self.assertEqual(len(budgets), 1)
        self.assertEqual(budgets[0]["limit_amount"], 99.95)

    # Prevent writes that lose cents.
    def test_create_and_update_reject_loss_of_cents(self):
        fields = ("2026-11-01", self.category_id, "expense")
        transaction_id = self.database.add_transaction(Decimal("1.23"), *fields)
        for amount in (0.004, "1.005", Decimal("100000000000000.01")):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    self.database.add_transaction(amount, *fields)
                with self.assertRaises(ValueError):
                    self.database.update_transaction(transaction_id, amount, *fields)
        self.assertEqual(len(self.database.list_transactions()), 1)
        self.assertEqual(self.database.get_transaction(transaction_id)["amount"], 1.23)

    def test_domain_entries_round_trip_and_check_category_kind(self):
        day = date(2024, 2, 29)
        expense = Expense(Decimal("1.20"), self.category_id, "  Lunch  ", day)
        key = self.database.add_entry(expense)
        self.assertEqual(
            dict(self.database.get_transaction(key)), {"id": key, **expense.to_dict()}
        )
        with self.assertRaises(ValueError):
            self.database.update_entry(key, Income(10, self.category_id, "Pay", day))
        salary = self.database.add_category("Salary", "income")
        income = Income(10, salary, "Pay", day)
        self.assertTrue(self.database.update_entry(key, income))
        self.assertEqual(
            dict(self.database.get_transaction(key)), {"id": key, **income.to_dict()}
        )

    def test_field_input_preserves_legacy_conversions_and_rejects_times(self):
        key = self.database.add_transaction(
            "1.20", date(2024, 2, 29), str(self.category_id), " Expense ", None
        )
        row = self.database.get_transaction(key)
        self.assertEqual(row["transaction_date"], "2024-02-29")
        self.assertEqual(row["description"], "")
        with self.assertRaises(TypeError):
            self.database.add_transaction(
                1, datetime(2024, 2, 29), self.category_id, "expense"
            )

    # Check the full transaction lifecycle.
    def test_transaction_crud(self):
        income_category_id = self.database.add_category("Salary", "income")
        transaction_id = self.database.add_transaction(
            125.5,
            "2026-11-03",
            self.category_id,
            "EXPENSE",
            "Lunch",
        )

        transaction = self.database.get_transaction(transaction_id)
        self.assertEqual(transaction["transaction_date"], "2026-11-03")
        self.assertEqual(transaction["type"], "expense")
        self.assertEqual(transaction["category_id"], self.category_id)
        self.assertEqual(
            self.database.list_transactions(
                period="2026-11",
                category_id=self.category_id,
                transaction_type="expense",
            )[0]["id"],
            transaction_id,
        )

        self.assertTrue(
            self.database.update_transaction(
                transaction_id,
                200,
                "2026-11-04",
                income_category_id,
                "income",
                "Refund",
            )
        )
        updated = self.database.get_transaction(transaction_id)
        self.assertEqual(updated["amount"], 200)
        self.assertEqual(updated["type"], "income")
        self.assertEqual(updated["category_id"], income_category_id)

        self.assertTrue(self.database.delete_transaction(transaction_id))
        self.assertIsNone(self.database.get_transaction(transaction_id))
        self.assertFalse(self.database.delete_transaction(transaction_id))
        self.assertFalse(
            self.database.update_transaction(
                transaction_id,
                200,
                "2026-11-04",
                income_category_id,
                "income",
                "Refund",
            )
        )

    # Reject invalid values and mismatched categories.
    def test_transaction_rejects_invalid_values_and_category_type_mismatch(self):
        with self.assertRaises(ValueError):
            self.database.add_transaction(
                10,
                "2026-11-03",
                self.category_id,
                "income",
            )

        for amount in (0, math.nan, math.inf, -math.inf):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    self.database.add_transaction(
                        amount,
                        "2026-11-03",
                        self.category_id,
                        "expense",
                    )

    # Check the date column and migration from older databases.
    def test_transaction_schema_uses_shared_date_name(self):
        with closing(self.database.connect()) as connection, connection:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(transactions)")
            }

        self.assertIn("transaction_date", columns)
        self.assertNotIn("date", columns)

    def test_existing_transaction_date_column_is_migrated(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        with closing(sqlite3.connect(legacy_path)) as connection, connection:
            connection.executescript(
                """
                CREATE TABLE transactions (
                    id INTEGER PRIMARY KEY,
                    date TEXT NOT NULL
                );
                INSERT INTO transactions (date) VALUES ('2026-11-01');
                """
            )

        legacy_database = DatabaseManager(legacy_path)

        with closing(legacy_database.connect()) as connection, connection:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(transactions)")
            }
            row = connection.execute(
                "SELECT transaction_date FROM transactions"
            ).fetchone()

        self.assertIn("transaction_date", columns)
        self.assertNotIn("date", columns)
        self.assertEqual(row["transaction_date"], "2026-11-01")

    # Reject invalid budget months and limits.
    def test_save_budget_rejects_invalid_period_and_limit(self):
        for period in ("2026-99", "abcd-xy"):
            with self.subTest(period=period):
                with self.assertRaises(ValueError):
                    self.database.save_budget(self.category_id, period, 100)

        for amount in (math.nan, math.inf, -math.inf):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    self.database.save_budget(self.category_id, "2026-11", amount)
