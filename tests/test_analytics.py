import math
import unittest

from analytics.budget import Budget
from analytics.category import Category
from analytics.report import Report


class AnalyticsTests(unittest.TestCase):
    def test_category_normalizes_name_and_kind(self):
        category = Category(" Food ", " EXPENSE ")

        self.assertEqual(category.name, "Food")
        self.assertEqual(category.kind, "expense")

    def test_category_rejects_invalid_kind(self):
        with self.assertRaises(ValueError):
            Category("Food", "saving")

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
