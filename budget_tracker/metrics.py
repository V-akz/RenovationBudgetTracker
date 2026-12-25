"""Expense metrics, filtering, and export helpers."""

from __future__ import annotations

from typing import Any
import csv
import io

from .storage import CATEGORIES


SORT_OPTIONS = [
    "Date (newest first)",
    "Date (oldest first)",
    "Amount (high to low)",
    "Amount (low to high)",
    "Name (A-Z)",
]


def filter_expenses(
    expenses: list[dict[str, Any]],
    *,
    query: str = "",
    categories: list[str] | None = None,
    date_from: str = "",
    date_to: str = "",
) -> list[dict[str, Any]]:
    """Filter expenses by search text, category, and inclusive date range."""
    q = query.strip().lower()
    selected = set(categories) if categories else None
    result: list[dict[str, Any]] = []
    for exp in expenses:
        if selected is not None and exp.get("category") not in selected:
            continue
        exp_date = str(exp.get("date") or "")
        if date_from and (not exp_date or exp_date < date_from):
            continue
        if date_to and (not exp_date or exp_date > date_to):
            continue
        if q:
            haystack = " ".join(
                [
                    str(exp.get("name", "")),
                    str(exp.get("category", "")),
                    str(exp.get("vendor", "")),
                    str(exp.get("notes", "")),
                    str(exp.get("date", "")),
                ]
            ).lower()
            if q not in haystack:
                continue
        result.append(exp)
    return result


def sort_expenses(expenses: list[dict[str, Any]], sort_by: str) -> list[dict[str, Any]]:
    """Return a new list sorted by the selected option."""
    items = list(expenses)
    if sort_by == "Date (oldest first)":
        return sorted(
            items,
            key=lambda e: (str(e.get("date") or "9999-99-99"), str(e.get("name", "")).lower()),
        )
    if sort_by == "Amount (high to low)":
        return sorted(items, key=lambda e: float(e.get("amount", 0.0)), reverse=True)
    if sort_by == "Amount (low to high)":
        return sorted(items, key=lambda e: float(e.get("amount", 0.0)))
    if sort_by == "Name (A-Z)":
        return sorted(items, key=lambda e: str(e.get("name", "")).lower())
    # Default / Date (newest first)
    return sorted(
        items,
        key=lambda e: (str(e.get("date") or ""), str(e.get("name", "")).lower()),
        reverse=True,
    )


def total_cost(expenses: list[dict[str, Any]]) -> float:
    return round(sum(float(e.get("amount", 0.0)) for e in expenses) + 1e-12, 2)


def category_totals(expenses: list[dict[str, Any]]) -> dict[str, float]:
    totals = {category: 0.0 for category in CATEGORIES}
    for exp in expenses:
        category = exp.get("category") if exp.get("category") in totals else "Other"
        totals[category] = round(totals[category] + float(exp.get("amount", 0.0)) + 1e-12, 2)
    return totals


def spending_insights(expenses: list[dict[str, Any]], *, budget_target: float | None = None) -> dict[str, Any]:
    total = total_cost(expenses)
    totals = category_totals(expenses)
    count = len(expenses)
    average = round((total / count) + 1e-12, 2) if count else 0.0

    nonzero = {category: amount for category, amount in totals.items() if amount > 0}
    largest_amount = max(nonzero.values()) if nonzero else 0.0
    largest_categories = [
        category for category, amount in totals.items() if amount == largest_amount and largest_amount > 0
    ]
    largest_share = (largest_amount / total * 100) if total > 0 else 0.0

    remaining = None
    over_budget = None
    if budget_target is not None:
        budget_target = round(float(budget_target) + 1e-12, 2)
        remaining = round(budget_target - total + 1e-12, 2)
        over_budget = total > budget_target

    return {
        "total": total,
        "count": count,
        "average": average,
        "category_totals": totals,
        "largest_categories": largest_categories,
        "largest_amount": round(largest_amount + 1e-12, 2),
        "largest_share": largest_share,
        "budget_target": budget_target,
        "remaining": remaining,
        "over_budget": over_budget,
    }


def expenses_to_csv(expenses: list[dict[str, Any]]) -> str:
    fieldnames = ["date", "name", "category", "amount", "vendor", "notes", "id"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for exp in expenses:
        row = {key: exp.get(key, "") for key in fieldnames}
        row["amount"] = f"{float(row['amount'] or 0):.2f}"
        writer.writerow(row)
    return buf.getvalue()
