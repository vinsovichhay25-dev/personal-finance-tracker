import math
import unittest
from decimal import Decimal

from analytics.budget import Budget
from analytics.category import Category
from analytics.report import Report


# Check budget limits, category rules, and monthly reports.
class AnalyticsTests(unittest.TestCase):
    def test_spending_exactly_the_budget_is_not_over_budget(self):
        transactions = [
            {"transaction_date": "2026-12-01", "type": "expense", "amount": 0.10},
            {"transaction_date": "2026-12-02", "type": "expense", "amount": 0.20},
            {"transaction_date": "2026-12-03", "type": "income", "amount": 0.30},
        ]
        summary = Report().monthly_summary(transactions, "2026-12")
        self.assertEqual(summary["expenses"], Decimal("0.30"))
        self.assertEqual(summary["net_balance"], Decimal("0.00"))
        self.assertEqual(summary["savings_rate"], 0)

        budget = Budget(1, "2026-12", 0.30)
        progress = budget.check_progress(summary["expenses"])
        self.assertEqual(progress["remaining"], Decimal("0.00"))
        self.assertFalse(progress["over_budget"])
        self.assertTrue(budget.check_progress(0.31)["over_budget"])
        self.assertEqual(budget.check_progress(0)["remaining"], Decimal("0.30"))

    # Reject invalid money inputs.
    def test_budget_rejects_booleans_and_partial_cents(self):
        budget = Budget(1, "2026-12", 100)
        for amount in (True, False, 0.004, "1.005"):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    Budget(1, "2026-12", amount)
                with self.assertRaises(ValueError):
                    budget.check_progress(amount)

    # Check category cleanup and allowed types.
    def test_category_normalizes_name_and_kind(self):
        category = Category(" Food ", " EXPENSE ")

        self.assertEqual(category.name, "Food")
        self.assertEqual(category.kind, "expense")

    def test_category_rejects_invalid_kind(self):
        with self.assertRaises(ValueError):
            Category("Food", "saving")

    # Check period and spending validation.
    def test_budget_rejects_invalid_period_and_limit(self):
        for period in ("2026-99", "abcd-xy"):
            with self.subTest(period=period):
                with self.assertRaises(ValueError):
                    Budget(1, period, 100)

        for limit in (math.nan, math.inf, -math.inf):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    Budget(1, "2026-11", limit)

    def test_budget_progress_rejects_negative_or_non_finite_spending(self):
        budget = Budget(1, "2026-11", 100)

        for amount_spent in (-1, math.nan, math.inf, -math.inf):
            with self.subTest(amount_spent=amount_spent):
                with self.assertRaises(ValueError):
                    budget.check_progress(amount_spent)

    # Require a full year and month for reports.
    def test_report_requires_exact_month(self):
        report = Report()
        transactions = [
            {"transaction_date": "2026-01-15", "amount": 20, "type": "expense"},
            {"transaction_date": "2026-10-15", "amount": 50, "type": "expense"},
        ]

        with self.assertRaises(ValueError):
            report.monthly_summary(transactions, "2026-1")

        summary = report.monthly_summary(transactions, "2026-01")

        self.assertEqual(summary["expenses"], 20)
