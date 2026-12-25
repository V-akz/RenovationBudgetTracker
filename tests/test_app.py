"""UI behavior tests for the Streamlit app."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


class AppTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_env = os.environ.get("RENOVATION_BUDGET_DATA_FILE")
        os.environ["RENOVATION_BUDGET_DATA_FILE"] = str(Path(self._tmp.name) / "test_data.json")

    def tearDown(self) -> None:
        if self._old_env is None:
            os.environ.pop("RENOVATION_BUDGET_DATA_FILE", None)
        else:
            os.environ["RENOVATION_BUDGET_DATA_FILE"] = self._old_env
        self._tmp.cleanup()

    def _by_label(self, elements, label: str):
        matches = [element for element in elements if element.label == label]
        self.assertTrue(matches, f"No element with label {label!r}")
        return matches[0]

    def test_add_edit_delete_expense(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
        self.assertFalse(at.exception)

        self._by_label(at.text_input, "Expense name").set_value("Kitchen tiles")
        self._by_label(at.number_input, "Amount").set_value(120.0)
        self._by_label(at.selectbox, "Category").select("Kitchen")
        self._by_label(at.form_submit_button, "Add expense").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.metric[0].value, "$120.00")
        self.assertEqual(len(at.dataframe[0].value), 1)

        # Edit the selected expense's name.
        edit_name = [w for w in at.text_input if w.label == "Expense name"][1]
        edit_name.set_value("Kitchen tiles (updated)")
        self._by_label(at.form_submit_button, "Save changes").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.dataframe[0].value.iloc[0]["Expense"], "Kitchen tiles (updated)")

        # Delete with confirmation.
        self._by_label(at.form_submit_button, "Delete expense").click().run()
        confirm = [b for b in at.button if b.label == "Confirm delete"]
        self.assertEqual(len(confirm), 1)
        confirm[0].click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.metric[0].value, "$0.00")


if __name__ == "__main__":
    unittest.main()
