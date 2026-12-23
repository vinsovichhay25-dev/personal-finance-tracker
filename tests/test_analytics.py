""" Vin Sovichhay """


import math
import unittest
from datetime import date
from decimal import Decimal

from analytics.budget import Budget
from analytics.category import Category
from analytics.report import Report
from core.transaction import Expense, Income
from core.user import User


# Check budget limits, category rules, and monthly reports.
class AnalyticsTests(unittest.TestCase):
    def test_category_edits_validate_before_changing_state(self):
        category = Category("Food", "expense")
        category.name = "  Pay "
        category.kind = " INCOME "
        with self.assertRaises(ValueError):
            category.kind = "saving"
        with self.assertRaises(ValueError):
            category.name = " "
        self.assertEqual((category.name, category.kind), ("Pay", "income"))

    def test_budget_edits_preserve_previous_valid_values(self):
        budget = Budget(1, "2026-12", 100)
        budget.limit_amount = "25.50"
        for field, value in (
            ("category_id", True), ("category_id", 0), ("period", "2026-13"),
            ("limit_amount", -5), ("limit_amount", "0.001"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    setattr(budget, field, value)
        self.assertEqual(budget.category_id, 1)
        self.assertEqual(budget.period, "2026-12")
        self.assertEqual(budget.check_progress(5)["remaining"], Decimal("20.50"))

    def test_report_and_user_agree_for_monthly_objects(self):
        user = User("Alex")
        day = date(2026, 12, 1)
        user.add_transaction(Income(100, 1, "Pay", day))
        user.add_transaction(Expense(25.50, 2, "Food", day))
        entries = user.get_transactions()
        entries.append(Expense(50, 2, "Travel", date(2027, 1, 1)))
        summary = Report().monthly_summary(iter(entries), "2026-12")
        self.assertEqual(summary["income"], user.get_total_income())
        self.assertEqual(summary["expenses"], user.get_total_expenses())
        self.assertEqual(summary["net_balance"], user.get_balance())
        self.assertEqual(summary["savings_rate"], Decimal("0.745"))

    def test_report_rejects_unknown_record_type(self):
        record = {"transaction_date": "2026-12-01", "type": "typo", "amount": 10}
        with self.assertRaises(ValueError):
            Report().monthly_summary([record], "2026-12")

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
