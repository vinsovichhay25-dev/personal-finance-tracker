import math
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from database.db_manager import DatabaseManager


class DatabaseBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        database_path = Path(self.temp_dir.name) / "finance.db"
        self.database = DatabaseManager(database_path)
        self.category_id = self.database.add_category("Food", "expense")

    def test_save_and_list_budget(self):
        self.database.save_budget(self.category_id, "2026-11", 100)

        budgets = self.database.list_budgets("2026-11")

        self.assertEqual(len(budgets), 1)
        self.assertEqual(budgets[0]["limit_amount"], 100)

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

    def test_save_budget_rejects_invalid_period_and_limit(self):
        for period in ("2026-99", "abcd-xy"):
            with self.subTest(period=period):
                with self.assertRaises(ValueError):
                    self.database.save_budget(self.category_id, period, 100)

        for amount in (math.nan, math.inf, -math.inf):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    self.database.save_budget(self.category_id, "2026-11", amount)