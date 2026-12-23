""" Vin Sovichhay """


import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import app
from database.db_manager import DatabaseManager
from database.json_handler import JSONHandler


# Prepare sample records for backup and restore tests.
class JSONHandlerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.source = DatabaseManager(
            Path(self.temp_dir.name) / "source.db"
        )
        expense_category_id = self.source.add_category("Food", "expense")
        income_category_id = self.source.add_category("Salary", "income")
        self.source.add_transaction(
            25.5,
            "2026-11-03",
            expense_category_id,
            "expense",
            "Lunch",
        )
        self.source.add_transaction(
            1000,
            "2026-11-01",
            income_category_id,
            "income",
            "Pay",
        )
        self.source.save_budget(expense_category_id, "2026-11", 300)
        self.backup_path = Path(self.temp_dir.name) / "backup.json"
        JSONHandler(self.source).export_to_json(self.backup_path)

    def test_download_layout_and_restore_compatibility(self):
        self.source.add_category('Café "A"', "expense")
        expected = JSONHandler(self.source).backup_data()
        with patch.dict(app.config, DATABASE=self.source.db_path, TESTING=True):
            client = app.test_client()
            response = client.get("/api/backup")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json(), expected)
            body = response.get_data(as_text=True)
            self.assertIn('  "budgets": [\n    { "category_id": ', body)
            self.assertIn('    { "id": 1, "kind": "expense", "name": "Food" }', body)
            self.assertIn('  "transactions": [\n    {\n      "amount": ', body)
            for payload in (response.data, json.dumps(expected, separators=(",", ":"))):
                result = client.post(
                    "/api/restore", data=payload, content_type="application/json",
                    headers={"X-Confirm-Restore": "replace"},
                )
                self.assertEqual(result.status_code, 200)
                self.assertEqual(JSONHandler(self.source).backup_data(), expected)

            app.config["MAX_BACKUP_BYTES"] = len(response.data) - 1
            self.assertEqual(client.get("/api/backup").status_code, 413)

    def test_noncanonical_transaction_date_cannot_replace_saved_records(self):
        handler = JSONHandler(self.source)
        original = handler.backup_data()
        backup = handler.backup_data()
        backup["transactions"][0]["transaction_date"] = "20261101"
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            handler.restore_data(backup)
        self.assertEqual(handler.backup_data(), original)

    def test_legacy_case_variants_keep_separate_records_on_restore(self):
        handler = JSONHandler(self.source)
        backup = handler.backup_data()
        backup["categories"].append({"id": 3, "name": "food", "kind": "expense"})
        backup["budgets"][0]["category_id"] = 3
        handler.restore_data(backup)
        self.assertEqual(handler.backup_data(), backup)
        self.source.add_starter_categories()
        self.assertEqual(len(self.source.list_categories()), 9)

    # Protect the database and old backups during export.
    def test_export_cannot_overwrite_database(self):
        path = Path(self.source.db_path)
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            JSONHandler(self.source).export_to_json(path)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(len(self.source.list_transactions()), 2)

    def test_failed_export_preserves_previous_backup_and_cleans_up(self):
        before = self.backup_path.read_bytes()
        files = set(self.backup_path.parent.iterdir())
        with patch(
            "database.json_handler.json.dump", side_effect=OSError("Disk full")
        ):
            with self.assertRaises(OSError):
                JSONHandler(self.source).export_to_json(self.backup_path)
        self.assertEqual(self.backup_path.read_bytes(), before)
        self.assertEqual(set(self.backup_path.parent.iterdir()), files)

    def test_legacy_income_budget_cannot_replace_a_valid_backup(self):
        before = self.backup_path.read_bytes()
        with closing(self.source.connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO budgets (category_id, period, limit_amount)
                SELECT id, '2026-12', 100 FROM categories WHERE kind = 'income'
                """
            )
        with self.assertRaisesRegex(ValueError, "expense category"):
            JSONHandler(self.source).export_to_json(self.backup_path)
        self.assertEqual(self.backup_path.read_bytes(), before)

    # Check that a successful export includes recent changes.
    def test_export_replaces_existing_backup_with_latest_data(self):
        category_id = self.source.add_category("Books", "expense")
        self.source.save_budget(category_id, "2026-11", "19.95")
        JSONHandler(self.source).export_to_json(self.backup_path)
        target = DatabaseManager(Path(self.temp_dir.name) / "target.db")
        JSONHandler(target).restore_from_json(self.backup_path)
        budgets = target.list_budgets("2026-11")
        self.assertEqual(budgets[0]["category_name"], "Books")
        self.assertEqual(budgets[0]["limit_amount"], 19.95)

    # Reject invalid amounts before replacing records.
    def test_invalid_money_does_not_replace_existing_data(self):
        target = DatabaseManager(Path(self.temp_dir.name) / "target.db")
        target.add_category("Keep", "expense")
        original = self.backup_path.read_text(encoding="utf-8")
        for table, key, value in (
            ("budgets", "limit_amount", True),
            ("budgets", "limit_amount", 1.005),
            ("transactions", "amount", 0.001),
        ):
            with self.subTest(table=table, value=value):
                backup = json.loads(original)
                backup[table][0][key] = value
                self.backup_path.write_text(json.dumps(backup), encoding="utf-8")
                with self.assertRaises(ValueError):
                    JSONHandler(target).restore_from_json(self.backup_path)
                self.assertEqual(target.list_categories()[0]["name"], "Keep")

    # Verify that restoring a backup replaces existing records.
    def test_export_and_restore_replaces_existing_database_data(self):
        target = DatabaseManager(Path(self.temp_dir.name) / "target.db")
        old_category_id = target.add_category("Old", "expense")
        target.add_transaction(
            10,
            "2026-11-02",
            old_category_id,
            "expense",
            "Old transaction",
        )
        handler = JSONHandler(target)

        counts = handler.restore_from_json(self.backup_path)

        self.assertEqual(
            counts,
            {"categories": 2, "transactions": 2, "budgets": 1},
        )
        self.assertEqual(
            [row["name"] for row in target.list_categories()],
            ["Food", "Salary"],
        )
        self.assertEqual(len(target.list_transactions()), 2)
        self.assertEqual(len(target.list_budgets()), 1)

    # Protect saved data from malformed backups.
    def test_invalid_backup_does_not_replace_existing_data(self):
        target = DatabaseManager(Path(self.temp_dir.name) / "target.db")
        target.add_category("Keep", "expense")
        handler = JSONHandler(target)
        invalid_backup_path = Path(self.temp_dir.name) / "invalid.json"

        backup = json.loads(self.backup_path.read_text(encoding="utf-8"))
        backup["transactions"][0]["category_id"] = 999
        invalid_backup_path.write_text(
            json.dumps(backup),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            handler.restore_from_json(invalid_backup_path)

        self.assertEqual(
            [row["name"] for row in target.list_categories()],
            ["Keep"],
        )
        self.assertEqual(target.list_transactions(), [])

    def test_restore_rejects_non_integer_backup_version(self):
        target = DatabaseManager(Path(self.temp_dir.name) / "target.db")
        target.add_category("Keep", "expense")
        handler = JSONHandler(target)
        invalid_backup_path = Path(self.temp_dir.name) / "wrong-version.json"

        backup = json.loads(self.backup_path.read_text(encoding="utf-8"))
        backup["version"] = 1.0
        invalid_backup_path.write_text(
            json.dumps(backup),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            handler.restore_from_json(invalid_backup_path)

        self.assertEqual(
            [row["name"] for row in target.list_categories()],
            ["Keep"],
        )
