import json
import tempfile
import unittest
from pathlib import Path

from database.db_manager import DatabaseManager
from database.json_handler import JSONHandler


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
