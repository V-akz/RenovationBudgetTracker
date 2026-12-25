"""Tests for metrics and CSV export."""

from __future__ import annotations

import unittest

from budget_tracker.metrics import (
    category_totals,
    expenses_to_csv,
    filter_expenses,
    sort_expenses,
    spending_insights,
    total_cost,
)


def sample_expenses() -> list[dict]:
    return [
        {"id": "1", "name": "Tiles", "amount": 100.0, "category": "Flooring", "date": "2026-01-02", "vendor": "A", "notes": ""},
        {"id": "2", "name": "Paint", "amount": 50.0, "category": "Kitchen", "date": "2026-01-01", "vendor": "B", "notes": "blue"},
        {"id": "3", "name": "Sink", "amount": 75.0, "category": "Kitchen", "date": "2026-01-03", "vendor": "A", "notes": ""},
    ]


class MetricsTests(unittest.TestCase):
    def test_total_and_category_totals(self) -> None:
        expenses = sample_expenses()
        self.assertEqual(total_cost(expenses), 225.0)
        totals = category_totals(expenses)
        self.assertEqual(totals["Kitchen"], 125.0)
        self.assertEqual(totals["Flooring"], 100.0)
        self.assertEqual(totals["Bathroom"], 0.0)

    def test_filter_and_sort(self) -> None:
        expenses = sample_expenses()
        filtered = filter_expenses(expenses, query="kitchen")
        self.assertEqual({e["id"] for e in filtered}, {"2", "3"})
        filtered_by_date = filter_expenses(expenses, date_from="2026-01-02", date_to="2026-01-03")
        self.assertEqual({e["id"] for e in filtered_by_date}, {"1", "3"})
        sorted_items = sort_expenses(expenses, "Amount (high to low)")
        self.assertEqual([e["id"] for e in sorted_items], ["1", "3", "2"])

    def test_insights_budget_and_ties(self) -> None:
        expenses = [
            {"id": "1", "name": "A", "amount": 100.0, "category": "Kitchen", "date": "", "vendor": "", "notes": ""},
            {"id": "2", "name": "B", "amount": 100.0, "category": "Bathroom", "date": "", "vendor": "", "notes": ""},
        ]
        insights = spending_insights(expenses, budget_target=150)
        self.assertEqual(insights["total"], 200.0)
        self.assertEqual(insights["remaining"], -50.0)
        self.assertTrue(insights["over_budget"])
        self.assertEqual(set(insights["largest_categories"]), {"Kitchen", "Bathroom"})
        self.assertEqual(insights["largest_share"], 50.0)

    def test_csv_export(self) -> None:
        csv_text = expenses_to_csv(sample_expenses()[:1])
        self.assertIn("date,name,category,amount,vendor,notes,id", csv_text.splitlines()[0])
        self.assertIn("Tiles", csv_text)
        self.assertIn("100.00", csv_text)


if __name__ == "__main__":
    unittest.main()
