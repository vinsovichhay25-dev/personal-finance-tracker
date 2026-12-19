import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
from core.user import User
from database.db_manager import DatabaseManager


# Exercise the Flask API with a temporary database.
class AppTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.addCleanup(app.config.update, DATABASE=app.config["DATABASE"], TESTING=app.testing)
        app.config.update(TESTING=True, DATABASE=self.path)
        self.client = app.test_client()

    # Build sample categories and transactions for requests.
    def add_category(self, name="Food", kind="expense"):
        response = self.client.post("/api/categories", json={"name": name, "kind": kind})
        self.assertEqual(response.status_code, 201)
        return response.json["id"]

    def entry(self, category, amount="0.10"):
        return dict(
            amount=amount, category_id=category, type="expense",
            transaction_date="2026-12-13", description="Lunch",
        )

    # Check the empty app and optional starter data.
    def test_home_and_empty_database(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        for tab in ("dashboard", "transactions", "budgets", "reports", "backup", "settings"):
            self.assertIn(f'href="#{tab}"', page.text)
        summary = self.client.get("/api/summary?period=2026-01").json
        self.assertEqual(summary["transactions"], [])
        self.assertEqual(summary["history"][0]["period"], "2025-08")
        self.assertEqual(summary["history"][-1]["net_balance"], "0.00")
        self.assertEqual(self.client.get("/api/summary?period=2026-13").status_code, 400)

    def test_home_uses_default_username_from_user_model(self):
        with patch.object(User, "default_username", "Alex"):
            page = self.client.get("/")
        self.assertIn('data-default-name="Alex"', page.text)

    def test_missing_transaction_errors_are_json(self):
        entry = self.entry(self.add_category())
        path = "/api/transactions/999"
        for response in (self.client.put(path, json=entry), self.client.delete(path)):
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.json, {"error": "Transaction not found."})

    def test_invalid_edits_keep_original_transaction(self):
        entry = self.entry(self.add_category())
        key = self.client.post("/api/transactions", json=entry).json["id"]
        original = self.client.get("/api/transactions").json
        for invalid in (
            {"transaction_date": "20261213"},
            {"transaction_date": "2026-W50-7"},
            {"transaction_date": None},
            {"amount": "100000000000000.01"},
            {"amount": "NaN"},
            {"category_id": str(entry["category_id"])},
        ):
            with self.subTest(invalid=invalid):
                response = self.client.put(
                    f"/api/transactions/{key}", json={**entry, **invalid}
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.json)
        self.assertEqual(self.client.get("/api/transactions").json, original)

    def test_starter_categories_are_optional_and_repeatable(self):
        self.assertEqual(self.client.get("/api/categories").json, [])
        for _ in range(2):
            response = self.client.post("/api/categories/starter", json={})
            self.assertEqual(response.status_code, 204)
        self.assertEqual(len(self.client.get("/api/categories").json), 8)
        duplicate = self.client.post("/api/categories", json={"name": "Food", "kind": "expense"})
        self.assertEqual(duplicate.status_code, 409)

    def test_category_names_ignore_case_and_outer_spaces_across_types(self):
        self.add_category("Food")
        self.add_category("Café")
        original = self.client.get("/api/categories").json
        for name in ("Food", "food", " FOOD ", "CAFÉ"):
            with self.subTest(name=name):
                response = self.client.post(
                    "/api/categories", json={"name": name, "kind": "income"}
                )
                self.assertEqual(response.status_code, 409)
                self.assertIn("already exists", response.json["error"])
        self.assertEqual(self.client.get("/api/categories").json, original)

    def test_starter_categories_keep_custom_spelling_and_type(self):
        category_id = self.add_category("food", "income")
        for _ in range(2):
            self.assertEqual(self.client.post("/api/categories/starter", json={}).status_code, 204)
        categories = self.client.get("/api/categories").json
        self.assertEqual(len(categories), 8)
        self.assertIn({"id": category_id, "name": "food", "kind": "income"}, categories)

    # Check monthly history and transaction updates.
    def test_first_supported_month_has_no_year_zero_history(self):
        response = self.client.get("/api/summary?period=0001-01")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["period"] for row in response.json["history"]], ["0001-01"])
        self.assertEqual(self.client.get("/api/summary?period=0000-12").status_code, 400)

    def test_transactions_persist_and_can_change_month(self):
        entry = self.entry(self.add_category())
        created = self.client.post("/api/transactions", json=entry)
        self.assertEqual(created.status_code, 201)
        key = created.json["id"]
        path = f"/api/transactions/{key}"
        self.assertEqual(DatabaseManager(self.path).get_transaction(key)["amount"], 0.1)
        entry.update(amount="3.25", transaction_date="2027-01-15")
        self.assertEqual(self.client.put(path, json=entry).status_code, 204)
        self.assertEqual(self.client.get("/api/transactions?period=2026-12").json, [])
        self.assertEqual(app.test_client().get("/api/transactions").json[0]["amount"], 3.25)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.delete(path).status_code, 404)

    # Make sure rejected writes leave saved data unchanged.
    def test_invalid_writes_do_not_change_records(self):
        entry = self.entry(self.add_category())
        for invalid in (
            {"amount": "0.004"}, {"amount": True}, {"category_id": 999},
            {"transaction_date": "2026-02-31"}, {"type": "income"}, {"type": "other"},
        ):
            with self.subTest(invalid=invalid):
                result = self.client.post("/api/transactions", json={**entry, **invalid})
                self.assertEqual(result.status_code, 400)
        self.assertEqual(self.client.get("/api/transactions").json, [])

    def test_create_and_edit_require_nonblank_descriptions(self):
        entry = self.entry(self.add_category())
        entry["description"] = "  Lunch  "
        created = self.client.post("/api/transactions", json=entry)
        path = f"/api/transactions/{created.json['id']}"
        original = self.client.get("/api/transactions").json
        self.assertEqual(original[0]["description"], "Lunch")

        del entry["description"]
        for fields in ({}, {"description": ""}, {"description": " \t\n "},
                       {"description": None}, {"description": 123}):
            with self.subTest(fields=fields):
                payload = {**entry, **fields}
                for response in (
                    self.client.post("/api/transactions", json=payload),
                    self.client.put(path, json=payload),
                ):
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("description", response.json["error"].lower())
                self.assertEqual(self.client.get("/api/transactions").json, original)

    def test_legacy_blank_description_survives_backup_restore(self):
        entry = self.entry(self.add_category())
        self.client.post("/api/transactions", json=entry)
        backup = self.client.get("/api/backup").json
        backup["transactions"][0]["description"] = ""
        restored = self.client.post(
            "/api/restore", json=backup, headers={"X-Confirm-Restore": "replace"}
        )
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(self.client.get("/api/backup").json, backup)

    # Compare summary totals with recorded spending.
    def test_summary_and_budget_match_saved_transactions(self):
        food = self.add_category()
        salary = self.add_category("Salary", "income")
        income = {**self.entry(salary, "0.30"), "type": "income"}
        for entry in [income, self.entry(food), self.entry(food, "0.20")]:
            self.assertEqual(self.client.post("/api/transactions", json=entry).status_code, 201)
        budget = dict(category_id=food, period="2026-12", limit_amount="0.30")
        self.assertEqual(self.client.post("/api/budgets", json=budget).status_code, 204)
        path = "/api/summary?period=2026-12"
        result = self.client.get(path).json
        self.assertEqual(result["history"][-1]["net_balance"], "0.00")
        self.assertEqual(result["spending"][str(food)], "0.30")
        self.assertFalse(result["budgets"][0]["over_budget"])
        budget["limit_amount"] = "0.29"
        self.client.post("/api/budgets", json=budget)
        updated = self.client.get(path).json["budgets"][0]
        self.assertTrue(updated["over_budget"])
        self.assertEqual(updated["remaining"], "-0.01")
        self.assertEqual(self.client.delete(f"/api/budgets/{updated['id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/budgets").json, [])

    # Check restore confirmation and backup recovery.
    def test_backup_restore_needs_confirmation_and_valid_data(self):
        self.add_category()
        response = self.client.get("/api/backup")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        backup = response.json
        self.add_category("Travel")
        self.assertEqual(self.client.post("/api/restore", json=backup).status_code, 400)
        headers = {"X-Confirm-Restore": "replace"}
        invalid = self.client.post("/api/restore", json={"version": 1}, headers=headers)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(len(self.client.get("/api/categories").json), 2)
        restored = self.client.post("/api/restore", json=backup, headers=headers)
        self.assertEqual(restored.json["categories"], 1)
        self.assertEqual(self.client.get("/api/backup").json, backup)

    def test_backup_larger_than_normal_request_limit_round_trips(self):
        entry = self.entry(self.add_category(), "12.34")
        entry["description"] = "a" * (10 * 1024 * 1024)
        self.assertEqual(self.client.post("/api/transactions", json=entry).status_code, 413)
        entry["description"] = "a" * (5 * 1024 * 1024)
        for _ in range(2):
            self.assertEqual(self.client.post("/api/transactions", json=entry).status_code, 201)

        download = self.client.get("/api/backup")
        self.assertEqual(download.status_code, 200)
        self.assertGreater(len(download.data), app.config["MAX_CONTENT_LENGTH"])
        self.add_category("Travel")
        restored = self.client.post(
            "/api/restore", data=download.data, content_type="application/json",
            headers={"X-Confirm-Restore": "replace"},
        )
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(self.client.get("/api/backup").data, download.data)

    def test_web_backup_and_restore_share_the_same_byte_limit(self):
        self.add_category()
        original = self.client.get("/api/backup").data
        self.addCleanup(app.config.update, MAX_BACKUP_BYTES=app.config["MAX_BACKUP_BYTES"])
        app.config["MAX_BACKUP_BYTES"] = len(original)
        self.assertEqual(self.client.get("/api/backup").data, original)
        headers = {"X-Confirm-Restore": "replace", "Content-Type": "application/json"}
        self.assertEqual(self.client.post("/api/restore", data=original, headers=headers).status_code, 200)

        self.add_category("Travel")
        rejected = self.client.get("/api/backup")
        self.assertEqual(rejected.status_code, 413)
        self.assertNotIn("Content-Disposition", rejected.headers)
        upload = self.client.post("/api/restore", data=original + b" ", headers=headers)
        self.assertEqual(upload.status_code, 413)
        self.assertEqual(len(self.client.get("/api/categories").json), 2)

    def test_downloaded_backup_restores_all_months_and_budgets(self):
        food = self.add_category()
        for month in ("2026-12", "2027-01"):
            entry = self.entry(food, "19.95")
            entry.update(transaction_date=month + "-01", description="អាហារ")
            self.assertEqual(self.client.post("/api/transactions", json=entry).status_code, 201)
        budget = dict(category_id=food, period="2027-01", limit_amount="20.00")
        self.assertEqual(self.client.post("/api/budgets", json=budget).status_code, 204)
        download = self.client.get("/api/backup")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.headers["Cache-Control"], "no-store")
        self.add_category("Extra")
        restored = self.client.post(
            "/api/restore", data=download.data, content_type="application/json",
            headers={"X-Confirm-Restore": "replace"},
        )
        self.assertEqual(restored.json, {"categories": 1, "transactions": 2, "budgets": 1})
        self.assertEqual(self.client.get("/api/backup").json, download.json)
        summary = self.client.get("/api/summary?period=2027-01").json
        self.assertEqual(summary["transactions"][0]["description"], "អាហារ")
        self.assertEqual(summary["budgets"][0]["remaining"], "0.05")
