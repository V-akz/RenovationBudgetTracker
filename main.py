from __future__ import annotations

from pathlib import Path

from budget_tracker import (
    DEFAULT_DATA_FILE,
    add_expense,
    delete_expense,
    load_store,
    resolve_data_file,
    save_store,
    sort_expenses,
    spending_insights,
    update_expense,
)

DATA_FILE = resolve_data_file(Path(__file__).parent)
CATEGORIES = [
    "Kitchen",
    "Bathroom",
    "Flooring",
    "Electrical",
    "Plumbing",
    "Furniture",
    "Other",
]


def _prompt_amount(prompt: str) -> float:
    while True:
        raw = input(prompt).strip()
        try:
            amount = float(raw)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if amount < 0:
            print("Amount cannot be negative.")
            continue
        return round(amount, 2)


def _print_expenses(expenses: list[dict]) -> None:
    if not expenses:
        print("No expenses have been recorded yet.")
        return
    print("\nRecorded expenses:")
    for index, expense in enumerate(sort_expenses(expenses, "Date (newest first)"), start=1):
        date = expense.get("date") or "No date"
        vendor = f" | Vendor: {expense['vendor']}" if expense.get("vendor") else ""
        notes = f" | Notes: {expense['notes']}" if expense.get("notes") else ""
        print(
            f"{index}. [{expense['id'][:8]}] {date} | {expense['name']} | "
            f"{expense['category']} | ${expense['amount']:.2f}{vendor}{notes}"
        )


def _choose_expense(expenses: list[dict]) -> dict | None:
    if not expenses:
        print("No expenses available.")
        return None
    _print_expenses(expenses)
    choice = input("Enter expense number or ID prefix: ").strip().lower()
    if not choice:
        return None
    if choice.isdigit():
        idx = int(choice) - 1
        ordered = sort_expenses(expenses, "Date (newest first)")
        if 0 <= idx < len(ordered):
            return ordered[idx]
        print("Invalid expense number.")
        return None
    matches = [e for e in expenses if e["id"].lower().startswith(choice)]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print("ID prefix matches multiple expenses. Use a longer prefix.")
    else:
        print("No matching expense found.")
    return None


def _prompt_category(default: str = "Other") -> str:
    print("Categories:")
    for i, category in enumerate(CATEGORIES, start=1):
        marker = "*" if category == default else " "
        print(f"  {i}. {category} {marker}")
    raw = input(f"Choose category number/name (Enter for {default}): ").strip()
    if not raw:
        return default
    if raw.isdigit():
        idx = int(raw) - 1
        if 0 <= idx < len(CATEGORIES):
            return CATEGORIES[idx]
    for category in CATEGORIES:
        if raw.lower() == category.lower():
            return category
    print("Unknown category; using 'Other'.")
    return "Other"


def main() -> None:
    try:
        store = load_store(DATA_FILE)
    except ValueError as error:
        print(error)
        store = {"version": 1, "budget_target": None, "expenses": []}

    while True:
        print("\nRenovation budget tracker")
        print("1. Add expense")
        print("2. List expenses")
        print("3. Edit expense")
        print("4. Delete expense")
        print("5. Show summary")
        print("6. Set budget target")
        print("7. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            name = input("Expense name: ").strip()
            if not name:
                print("Expense name is required.")
                continue
            amount = _prompt_amount("Amount: ")
            category = _prompt_category()
            date = input("Date (YYYY-MM-DD, optional): ").strip()
            vendor = input("Vendor (optional): ").strip()
            notes = input("Notes (optional): ").strip()
            try:
                store = add_expense(
                    store,
                    {
                        "name": name,
                        "amount": amount,
                        "category": category,
                        "date": date,
                        "vendor": vendor,
                        "notes": notes,
                    },
                )
                save_store(DATA_FILE, store)
            except (ValueError, OSError) as error:
                print(f"Could not save expense: {error}")
            else:
                print("Expense added.")

        elif choice == "2":
            _print_expenses(store.get("expenses", []))

        elif choice == "3":
            expense = _choose_expense(store.get("expenses", []))
            if not expense:
                continue
            print("Press Enter to keep the current value.")
            name = input(f"Name [{expense['name']}]: ").strip() or expense["name"]
            amount_raw = input(f"Amount [{expense['amount']:.2f}]: ").strip()
            if amount_raw:
                try:
                    amount = round(float(amount_raw), 2)
                    if amount < 0:
                        raise ValueError
                except ValueError:
                    print("Invalid amount.")
                    continue
            else:
                amount = expense["amount"]
            category = _prompt_category(expense["category"])
            date = input(f"Date [{expense.get('date') or ''}]: ").strip()
            if not date:
                date = expense.get("date", "")
            vendor = input(f"Vendor [{expense.get('vendor') or ''}]: ").strip()
            if vendor == "":
                vendor = expense.get("vendor", "")
            notes = input(f"Notes [{expense.get('notes') or ''}]: ").strip()
            if notes == "":
                notes = expense.get("notes", "")
            try:
                store = update_expense(
                    store,
                    expense["id"],
                    {
                        "name": name,
                        "amount": amount,
                        "category": category,
                        "date": date,
                        "vendor": vendor,
                        "notes": notes,
                    },
                )
                save_store(DATA_FILE, store)
            except (ValueError, KeyError, OSError) as error:
                print(f"Could not update expense: {error}")
            else:
                print("Expense updated.")

        elif choice == "4":
            expense = _choose_expense(store.get("expenses", []))
            if not expense:
                continue
            confirm = input(f"Delete '{expense['name']}'? Type 'yes' to confirm: ").strip().lower()
            if confirm != "yes":
                print("Delete cancelled.")
                continue
            try:
                store = delete_expense(store, expense["id"])
                save_store(DATA_FILE, store)
            except (KeyError, OSError) as error:
                print(f"Could not delete expense: {error}")
            else:
                print("Expense deleted.")

        elif choice == "5":
            insights = spending_insights(store.get("expenses", []), budget_target=store.get("budget_target"))
            print(f"\nTotal renovation cost: ${insights['total']:.2f}")
            print(f"Expenses recorded: {insights['count']}")
            print(f"Average expense: ${insights['average']:.2f}")
            if insights["budget_target"] is not None:
                print(f"Budget target: ${insights['budget_target']:.2f}")
                remaining = insights["remaining"] or 0.0
                if insights["over_budget"]:
                    print(f"Over budget by: ${abs(remaining):.2f}")
                else:
                    print(f"Remaining budget: ${remaining:.2f}")
            print("\nSpending by category:")
            for category, amount in insights["category_totals"].items():
                pct = (amount / insights["total"] * 100) if insights["total"] > 0 else 0.0
                print(f"- {category}: ${amount:.2f} ({pct:.1f}%)")
            if insights["largest_categories"]:
                names = ", ".join(insights["largest_categories"])
                print(
                    f"\nHighest spending: {names} (${insights['largest_amount']:.2f}, "
                    f"{insights['largest_share']:.1f}%)."
                )

        elif choice == "6":
            current = store.get("budget_target")
            current_text = f"{current:.2f}" if isinstance(current, (int, float)) else "not set"
            raw = input(f"Budget target [{current_text}] (blank to clear): ").strip()
            if not raw:
                store["budget_target"] = None
            else:
                try:
                    value = float(raw)
                except ValueError:
                    print("Invalid budget amount.")
                    continue
                if value < 0:
                    print("Budget cannot be negative.")
                    continue
                store["budget_target"] = round(value, 2)
            try:
                save_store(DATA_FILE, store)
            except OSError as error:
                print(f"Could not save budget target: {error}")
            else:
                print("Budget target saved.")

        elif choice == "7":
            print("Goodbye!")
            break

        else:
            print("Invalid option. Please choose 1-7.")


if __name__ == "__main__":
    main()
