import tempfile
import unittest
from pathlib import Path

from app import app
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

    def test_starter_categories_are_optional_and_repeatable(self):
        self.assertEqual(self.client.get("/api/categories").json, [])
        for _ in range(2):
            response = self.client.post("/api/categories/starter", json={})
            self.assertEqual(response.status_code, 204)
        self.assertEqual(len(self.client.get("/api/categories").json), 8)
        duplicate = self.client.post("/api/categories", json={"name": "Food", "kind": "expense"})
        self.assertEqual(duplicate.status_code, 409)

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
