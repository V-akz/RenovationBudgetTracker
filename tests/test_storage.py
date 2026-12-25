"""Tests for storage normalization and persistence."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from budget_tracker.storage import (
    add_expense,
    delete_expense,
    load_store,
    normalize_expense,
    save_store,
    update_expense,
)


class StorageTests(unittest.TestCase):
    def test_normalize_legacy_expense_schema(self) -> None:
        expense = normalize_expense({"Expense": "Paint", "Amount": "12.5", "Category": "kitchen"})
        self.assertEqual(expense["name"], "Paint")
        self.assertEqual(expense["amount"], 12.5)
        self.assertEqual(expense["category"], "Kitchen")
        self.assertTrue(expense["id"])

    def test_load_store_migrates_legacy_csv(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "expenses.csv").write_text(
                "Expense,Amount,Category\nTiles,100.00,Flooring\nBad,not-a-number,Other\n",
                encoding="utf-8",
            )
            store = load_store(base / "renovation_expenses.json")
            self.assertEqual(len(store["expenses"]), 1)
            self.assertEqual(store["expenses"][0]["name"], "Tiles")
            self.assertEqual(store["expenses"][0]["category"], "Flooring")

    def test_load_store_migrates_legacy_json_list(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "expenses.json").write_text(
                json.dumps([{"name": "Sink", "amount": 55}, {"name": "", "amount": 1}]),
                encoding="utf-8",
            )
            store = load_store(base / "renovation_expenses.json")
            self.assertEqual(len(store["expenses"]), 1)
            self.assertEqual(store["expenses"][0]["name"], "Sink")
            self.assertEqual(store["expenses"][0]["category"], "Other")

    def test_save_and_reload_store(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "renovation_expenses.json"
            store = {"version": 1, "budget_target": 5000, "expenses": []}
            store = add_expense(store, {"name": "Tap", "amount": 99.9, "category": "Plumbing"})
            save_store(path, store)
            loaded = load_store(path)
            self.assertEqual(loaded["budget_target"], 5000.0)
            self.assertEqual(len(loaded["expenses"]), 1)
            self.assertEqual(loaded["expenses"][0]["name"], "Tap")

    def test_update_and_delete_expense(self) -> None:
        store = {"version": 1, "budget_target": None, "expenses": []}
        store = add_expense(store, {"name": "Door", "amount": 200, "category": "Other"})
        expense_id = store["expenses"][0]["id"]
        store = update_expense(store, expense_id, {"amount": 250, "vendor": "Home store"})
        self.assertEqual(store["expenses"][0]["amount"], 250.0)
        self.assertEqual(store["expenses"][0]["vendor"], "Home store")
        store = delete_expense(store, expense_id)
        self.assertEqual(store["expenses"], [])

    def test_invalid_amount_rejected(self) -> None:
        with self.assertRaises(ValueError):
            normalize_expense({"name": "Bad", "amount": -1, "category": "Other"})


if __name__ == "__main__":
    unittest.main()
