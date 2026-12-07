import csv
from pathlib import Path

import streamlit as st


# Keep the CSV file beside this app so it is easy to find.
EXPENSES_FILE = Path(__file__).with_name("expenses.csv")
CSV_COLUMNS = ["Expense", "Amount", "Category"]
CATEGORIES = [
    "Kitchen",
    "Bathroom",
    "Flooring",
    "Electrical",
    "Plumbing",
    "Furniture",
    "Other",
]
CHART_COLORS = [
    "#4E79A7",
    "#F28E2B",
    "#E15759",
    "#76B7B2",
    "#EDC948",
    "#59A14F",
    "#B07AA1",
]


def save_expenses(expenses):
    # Rewrite the CSV with the full list so every expense stays saved.
    with EXPENSES_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(expenses)


def load_expenses():
    # Make a new CSV with its column headers the first time the app runs.
    if not EXPENSES_FILE.exists():
        save_expenses([])

    # Read rows and give older expenses without a category the "Other" category.
    with EXPENSES_FILE.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        has_category_column = "Category" in (reader.fieldnames or [])
        expenses = [
            {
                "Expense": row["Expense"],
                "Amount": float(row["Amount"]),
                "Category": row.get("Category") or "Other",
            }
            for row in reader
        ]

    # Add the category column to older CSV files without losing their expenses.
    if not has_category_column:
        save_expenses(expenses)

    return expenses


def make_pie_chart_html(category_totals):
    # Turn category amounts into slices for a CSS conic-gradient pie chart.
    spending = [
        (category, category_totals[category], CHART_COLORS[index])
        for index, category in enumerate(CATEGORIES)
        if category_totals[category] > 0
    ]
    total = sum(amount for _, amount, _ in spending)
    if spending:
        # CSS needs slice boundaries as percentages of the full pie.
        current_percent = 0.0
        slices = []
        for _, amount, color in spending:
            next_percent = current_percent + amount / total * 100
            slices.append(f"{color} {current_percent:.2f}% {next_percent:.2f}%")
            current_percent = next_percent
        pie_background = f"conic-gradient({', '.join(slices)})"
    else:
        pie_background = "#E5E7EB"

    # Use simple HTML for the pie and its legend so the browser renders it clearly.
    parts = [
        '<div style="display:flex;align-items:center;gap:24px;flex-wrap:wrap;'
        'font-family:sans-serif;">',
        '<div role="img" aria-label="Pie chart of spending by category" '
        f'style="width:220px;height:220px;border-radius:50%;'
        f'background:{pie_background};flex:none;"></div>',
        '<ul style="list-style:none;padding:0;margin:0;">',
    ]

    if not spending:
        parts.append("<li>No spending yet.</li>")

    for category, amount, color in spending:
        parts.append(
            '<li style="display:flex;align-items:center;gap:8px;margin:8px 0;">'
            f'<span style="width:16px;height:16px;background:{color};'
            'display:inline-block;"></span>'
            f'<span>{category}: ${amount:,.2f}</span>'
            "</li>"
        )

    parts.extend(["</ul>", "</div>"])
    return "".join(parts)


# Give the browser tab and page a clear title.
st.set_page_config(page_title="Renovation Budget Tracker")
st.title("Renovation Budget Tracker")

# Load saved expenses once; session state keeps them available on later reruns.
if "expenses" not in st.session_state:
    st.session_state["expenses"] = load_expenses()

# Collect the details for one renovation expense.
expense_name = st.text_input("Expense name")
expense_amount = st.number_input(
    "Expense amount",
    min_value=0.0,
    value=0.0,
    step=0.01,
    format="%.2f",
)
expense_category = st.selectbox("Category", CATEGORIES)

# Add the expense to the session's list when the button is clicked.
if st.button("Add Expense"):
    if expense_name.strip():
        new_expense = {
            "Expense": expense_name.strip(),
            "Amount": expense_amount,
            "Category": expense_category,
        }
        updated_expenses = [*st.session_state["expenses"], new_expense]
        try:
            save_expenses(updated_expenses)
        except OSError as error:
            st.error(f"Could not save expenses to {EXPENSES_FILE.name}: {error}")
        else:
            st.session_state["expenses"] = updated_expenses
    else:
        st.error("Please enter an expense name.")

# Show each saved expense as a simple text row, or explain that the list is empty.
expenses = st.session_state["expenses"]
if expenses:
    st.subheader("Expenses")
    if "editing_expense_index" not in st.session_state:
        st.session_state["editing_expense_index"] = None
    if "deleting_expense_index" not in st.session_state:
        st.session_state["deleting_expense_index"] = None

    for index, expense in enumerate(expenses):
        # Put both actions beside the expense so they are easy to find.
        expense_column, edit_column, delete_column = st.columns([5, 1, 1])
        with expense_column:
            st.write(
                f"{expense['Expense']} ({expense['Category']}) - "
                f"${expense['Amount']:.2f}"
            )
        with edit_column:
            if st.button("Edit", key=f"edit_expense_{index}"):
                # Start editing this expense and prefill its edit fields.
                st.session_state["editing_expense_index"] = index
                st.session_state["deleting_expense_index"] = None
                st.session_state[f"edit_name_{index}"] = expense["Expense"]
                st.session_state[f"edit_amount_{index}"] = float(expense["Amount"])
                st.session_state[f"edit_category_{index}"] = expense["Category"]
                st.rerun()
        with delete_column:
            if st.button("Delete", key=f"delete_expense_{index}"):
                # Ask for confirmation before removing the expense.
                st.session_state["deleting_expense_index"] = index
                st.session_state["editing_expense_index"] = None
                st.rerun()

        if st.session_state["deleting_expense_index"] == index:
            st.warning(f"Delete '{expense['Expense']}'? This cannot be undone.")
            confirm_column, cancel_column = st.columns(2)
            with confirm_column:
                confirm_delete = st.button(
                    "Confirm delete",
                    key=f"confirm_delete_{index}",
                )
            with cancel_column:
                cancel_delete = st.button(
                    "Cancel delete",
                    key=f"cancel_delete_{index}",
                )

            if confirm_delete:
                updated_expenses = [
                    item
                    for item_index, item in enumerate(expenses)
                    if item_index != index
                ]
                try:
                    save_expenses(updated_expenses)
                except OSError as error:
                    st.error(
                        f"Could not save expenses to {EXPENSES_FILE.name}: {error}"
                    )
                else:
                    st.session_state["expenses"] = updated_expenses
                    st.session_state["deleting_expense_index"] = None
                    # Rerun so the deleted row and totals disappear immediately.
                    st.rerun()

            if cancel_delete:
                st.session_state["deleting_expense_index"] = None
                st.rerun()

        if st.session_state["editing_expense_index"] == index:
            with st.form(key=f"edit_expense_form_{index}"):
                edited_name = st.text_input(
                    "Expense name",
                    key=f"edit_name_{index}",
                )
                edited_amount = st.number_input(
                    "Expense amount",
                    min_value=0.0,
                    step=0.01,
                    format="%.2f",
                    key=f"edit_amount_{index}",
                )
                edited_category = st.selectbox(
                    "Category",
                    CATEGORIES,
                    key=f"edit_category_{index}",
                )
                save_edit = st.form_submit_button("Save changes")

            if save_edit:
                if edited_name.strip():
                    updated_expenses = [*expenses]
                    updated_expenses[index] = {
                        "Expense": edited_name.strip(),
                        "Amount": edited_amount,
                        "Category": edited_category,
                    }
                    try:
                        save_expenses(updated_expenses)
                    except OSError as error:
                        st.error(
                            f"Could not save expenses to {EXPENSES_FILE.name}: {error}"
                        )
                    else:
                        st.session_state["expenses"] = updated_expenses
                        st.session_state["editing_expense_index"] = None
                        # Rerun so the edited row and totals show the saved values.
                        st.rerun()
                else:
                    st.error("Please enter an expense name.")

            if st.button("Cancel edit", key=f"cancel_edit_{index}"):
                st.session_state["editing_expense_index"] = None
                st.rerun()
else:
    st.info("No expenses have been added yet.")

# Group all spending information under one clear summary heading.
st.header("Summary")

# Add the expense amounts together to show the renovation cost so far.
total_cost = sum(expense["Amount"] for expense in expenses)
st.metric("Total renovation cost", f"${total_cost:,.2f}")

# Add the amounts for each category to show where the budget is going.
category_totals = {category: 0.0 for category in CATEGORIES}
for expense in expenses:
    category_totals[expense["Category"]] += expense["Amount"]

st.subheader("Spending by category")
for category, amount in category_totals.items():
    st.write(f"{category}: ${amount:,.2f}")

# Reuse the summary totals to display each category's share as a progress bar.
st.subheader("Category spending bar chart")

for category, amount in category_totals.items():
    if amount > 0:
        percentage = amount / total_cost * 100 if total_cost else 0

        # Streamlit progress bars use a fraction between 0 and 1.
        st.progress(percentage / 100)
        st.write(f"{category}: ${amount:,.2f} ({percentage:.1f}%)")

st.subheader("Category spending pie chart")
st.html(make_pie_chart_html(category_totals))

# Turn the saved expense totals into plain-language insights.
st.subheader("AI Insights")
expense_count = len(expenses)
average_expense = total_cost / expense_count if expense_count else 0.0

if total_cost > 0:
    largest_category_total = max(category_totals.values())
    largest_categories = [
        category
        for category, amount in category_totals.items()
        if amount == largest_category_total
    ]
    largest_category_percentage = largest_category_total / total_cost * 100

    if len(largest_categories) == 1:
        largest_category = largest_categories[0]
        st.write(
            f"{largest_category} is currently your highest spending category "
            f"at {largest_category_percentage:.1f}% of total recorded spending "
            f"(${largest_category_total:,.2f})."
        )
    else:
        tied_categories = (
            ", ".join(largest_categories[:-1]) + f" and {largest_categories[-1]}"
        )
        st.write(
            f"{tied_categories} are currently tied for highest spending at "
            f"{largest_category_percentage:.1f}% of total recorded spending each."
        )
else:
    st.write(
        "No spending has been recorded yet, so a highest spending category "
        "cannot be determined."
    )

# Show each category's percentage of spending; avoid dividing by zero.
for category, amount in category_totals.items():
    percentage = amount / total_cost * 100 if total_cost > 0 else 0.0
    st.write(
        f"{category} accounts for {percentage:.1f}% of recorded spending "
        f"(${amount:,.2f})."
    )

expense_word = "expense" if expense_count == 1 else "expenses"
st.write(f"You have recorded {expense_count} {expense_word}.")
st.write(f"The average expense amount is ${average_expense:,.2f}.")