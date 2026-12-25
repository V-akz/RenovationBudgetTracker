"""Shared storage for renovation expense data.

This module provides a single JSON-backed data store used by both the Streamlit
app and the CLI. It also migrates legacy ``expenses.csv`` / ``expenses.json``
files into the canonical store.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any
import csv
import json
import uuid

CATEGORIES = [
    "Kitchen",
    "Bathroom",
    "Flooring",
    "Electrical",
    "Plumbing",
    "Furniture",
    "Other",
]

DEFAULT_DATA_FILE = "renovation_expenses.json"
DATA_FILE_ENV_VAR = "RENOVATION_BUDGET_DATA_FILE"
LEGACY_CSV_FILE = "expenses.csv"
LEGACY_JSON_FILE = "expenses.json"


def resolve_data_file(base_dir: Path | None = None, env: dict[str, str] | None = None) -> Path:
    """Resolve the canonical data file, allowing an environment override for tests."""
    import os

    env_map = os.environ if env is None else env
    configured = env_map.get(DATA_FILE_ENV_VAR)
    if configured:
        path = Path(configured).expanduser()
        return path if path.is_absolute() else (base_dir or Path.cwd()) / path
    return (base_dir or Path.cwd()) / DEFAULT_DATA_FILE


def _new_id() -> str:
    return uuid.uuid4().hex


def normalize_category(value: Any) -> str:
    if isinstance(value, str):
        candidate = value.strip()
        if candidate in CATEGORIES:
            return candidate
        for category in CATEGORIES:
            if candidate.lower() == category.lower():
                return category
    return "Other"


def _parse_amount(value: Any) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        amount = float(value)
    elif isinstance(value, str):
        cleaned = value.strip().replace("$", "").replace(",", "")
        amount = float(cleaned) if cleaned else 0.0
    else:
        amount = 0.0
    if amount < 0:
        raise ValueError("Amount cannot be negative.")
    return round(amount + 1e-12, 2)


def _clean_text(value: Any, *, max_len: int = 200) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return value.strip()[:max_len]


def _clean_date(value: Any) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return ""
        try:
            return date.fromisoformat(cleaned).isoformat()
        except ValueError:
            return ""
    return ""


def normalize_expense(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize an expense from canonical or legacy schema."""

    def pick(*keys: str) -> Any:
        for key in keys:
            if key in raw and raw[key] is not None:
                return raw[key]
        return None

    name = _clean_text(pick("name", "Expense"), max_len=120)
    if not name:
        raise ValueError("Expense name is required.")

    expense = {
        "id": _clean_text(pick("id", "ID"), max_len=64) or _new_id(),
        "name": name,
        "amount": _parse_amount(pick("amount", "Amount")),
        "category": normalize_category(pick("category", "Category")),
        "date": _clean_date(pick("date", "Date")),
        "vendor": _clean_text(pick("vendor", "Vendor"), max_len=120),
        "notes": _clean_text(pick("notes", "Notes"), max_len=500),
    }
    return expense


def empty_store() -> dict[str, Any]:
    return {"version": 1, "budget_target": None, "expenses": []}


def _coerce_budget_target(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return None
    if amount < 0:
        return None
    return round(amount + 1e-12, 2)


def normalize_store(data: Any) -> dict[str, Any]:
    store = empty_store()
    raw_expenses: Any = []

    if isinstance(data, dict):
        if any(key in data for key in ("expenses", "budget_target", "version")):
            store["budget_target"] = _coerce_budget_target(data.get("budget_target"))
            raw_expenses = data.get("expenses", [])
        else:
            # Unknown dict shape; ignore.
            raw_expenses = []
    elif isinstance(data, list):
        raw_expenses = data

    expenses: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in raw_expenses if isinstance(raw_expenses, list) else []:
        if not isinstance(item, dict):
            continue
        try:
            expense = normalize_expense(item)
        except (ValueError, TypeError):
            continue
        if expense["id"] in seen_ids:
            expense["id"] = _new_id()
        seen_ids.add(expense["id"])
        expenses.append(expense)

    store["expenses"] = expenses
    return store


def _load_json_file(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _load_legacy_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    expenses: list[dict[str, Any]] = []
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if not isinstance(row, dict):
                continue
            try:
                expenses.append(normalize_expense(row))
            except (ValueError, TypeError):
                continue
    return expenses


def _load_legacy_json_expenses(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        data = _load_json_file(path)
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    expenses: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        try:
            expenses.append(normalize_expense(item))
        except (ValueError, TypeError):
            continue
    return expenses


def _dedupe_expenses(expenses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, float, str, str, str, str]] = set()
    unique: list[dict[str, Any]] = []
    for expense in expenses:
        key = (
            expense["name"],
            float(expense["amount"]),
            expense["category"],
            expense.get("date", ""),
            expense.get("vendor", ""),
            expense.get("notes", ""),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(expense)
    return unique


def load_store(data_file: Path) -> dict[str, Any]:
    """Load the canonical store, migrating legacy files when needed."""
    if data_file.exists():
        try:
            data = _load_json_file(data_file)
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Could not read {data_file.name}: {error}") from error
        return normalize_store(data)

    base = data_file.parent
    migrated: list[dict[str, Any]] = []
    migrated.extend(_load_legacy_csv(base / LEGACY_CSV_FILE))

    legacy_json_path = base / LEGACY_JSON_FILE
    if legacy_json_path.exists():
        try:
            legacy_data = _load_json_file(legacy_json_path)
        except (OSError, json.JSONDecodeError):
            legacy_data = None
        if isinstance(legacy_data, dict) and "expenses" in legacy_data:
            store = normalize_store(legacy_data)
            store["expenses"] = _dedupe_expenses(store["expenses"])
            return store
        if isinstance(legacy_data, list):
            migrated.extend(_load_legacy_json_expenses(legacy_json_path))

    store = empty_store()
    store["expenses"] = _dedupe_expenses(migrated)
    return store


def save_store(data_file: Path, store: dict[str, Any]) -> None:
    normalized = normalize_store(store)
    # Preserve explicit budget target from caller (after coercion).
    if isinstance(store, dict):
        normalized["budget_target"] = _coerce_budget_target(store.get("budget_target"))
    data_file.parent.mkdir(parents=True, exist_ok=True)
    temp_path = data_file.with_suffix(data_file.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(normalized, file, indent=2)
        file.write("\n")
    temp_path.replace(data_file)


def add_expense(store: dict[str, Any], expense: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_store(store)
    if isinstance(store, dict):
        normalized["budget_target"] = _coerce_budget_target(store.get("budget_target"))
    normalized["expenses"].append(normalize_expense(expense))
    return normalized


def update_expense(store: dict[str, Any], expense_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_store(store)
    if isinstance(store, dict):
        normalized["budget_target"] = _coerce_budget_target(store.get("budget_target"))
    for index, expense in enumerate(normalized["expenses"]):
        if expense["id"] == expense_id:
            merged = {**expense, **updates, "id": expense["id"]}
            normalized["expenses"][index] = normalize_expense(merged)
            return normalized
    raise KeyError(f"Expense not found: {expense_id}")


def delete_expense(store: dict[str, Any], expense_id: str) -> dict[str, Any]:
    normalized = normalize_store(store)
    if isinstance(store, dict):
        normalized["budget_target"] = _coerce_budget_target(store.get("budget_target"))
    remaining = [expense for expense in normalized["expenses"] if expense["id"] != expense_id]
    if len(remaining) == len(normalized["expenses"]):
        raise KeyError(f"Expense not found: {expense_id}")
    normalized["expenses"] = remaining
    return normalized
