import csv
import math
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
    "Furniture",
    "Other",
]
CHART_COLORS = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#B07AA1"]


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


def make_bar_chart_svg(category_totals):
    # Draw a horizontal bar for each category using simple SVG shapes.
    chart_width = 740
    row_height = 48
    chart_height = row_height * len(CATEGORIES) + 24
    maximum = max(category_totals.values(), default=0.0)
    parts = [
        f'<svg width="100%" height="{chart_height}" '
        f'viewBox="0 0 {chart_width} {chart_height}" '
        'role="img" aria-label="Bar chart of spending by category" '
        'xmlns="http://www.w3.org/2000/svg">'
    ]

    for index, category in enumerate(CATEGORIES):
        amount = category_totals[category]
        y_position = 18 + index * row_height
        bar_width = 420 * amount / maximum if maximum else 0
        parts.append(
            f'<text x="145" y="{y_position + 24}" text-anchor="end" '
            f'font-family="sans-serif" font-size="15">{category}</text>'
        )
        parts.append(
            f'<rect x="160" y="{y_position}" width="{bar_width:.2f}" '
            f'height="30" fill="{CHART_COLORS[index]}" rx="3" />'
        )
        parts.append(
            f'<text x="{170 + bar_width:.2f}" y="{y_position + 21}" '
            f'font-family="sans-serif" font-size="14">${amount:,.2f}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def make_pie_chart_svg(category_totals):
    # Draw a colored slice for each category that has spending.
    chart_width = 700
    chart_height = 330
    center_x = 165
    center_y = 165
    radius = 125
    spending = [
        (category, category_totals[category], CHART_COLORS[index])
        for index, category in enumerate(CATEGORIES)
        if category_totals[category] > 0
    ]
    total = sum(amount for _, amount, _ in spending)
    parts = [
        f'<svg width="100%" height="{chart_height}" '
        f'viewBox="0 0 {chart_width} {chart_height}" '
        'role="img" aria-label="Pie chart of spending by category" '
        'xmlns="http://www.w3.org/2000/svg">'
    ]

    if not spending:
        parts.append(
            f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" '
            'fill="#E5E7EB" />'
        )
        parts.append(
            f'<text x="{center_x}" y="{center_y}" text-anchor="middle" '
            'font-family="sans-serif" font-size="14">No spending yet</text>'
        )
    elif len(spending) == 1:
        # Use a circle for one category because a single SVG arc is not a full pie.
        parts.append(
            f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" '
            f'fill="{spending[0][2]}" />'
        )
    else:
        start_angle = -90
        for _, amount, color in spending:
            slice_angle = amount / total * 360
            end_angle = start_angle + slice_angle
            start_x = center_x + radius * math.cos(math.radians(start_angle))
            start_y = center_y + radius * math.sin(math.radians(start_angle))
            end_x = center_x + radius * math.cos(math.radians(end_angle))
            end_y = center_y + radius * math.sin(math.radians(end_angle))
            large_arc = 1 if slice_angle > 180 else 0
            parts.append(
                f'<path d="M {center_x} {center_y} L {start_x:.2f} {start_y:.2f} '
                f'A {radius} {radius} 0 {large_arc} 1 {end_x:.2f} {end_y:.2f} Z" '
                f'fill="{color}" />'
            )
            start_angle = end_angle

    # Add a legend so each slice can be matched to its category and amount.
    for index, (category, amount, color) in enumerate(spending):
        y_position = 55 + index * 38
        parts.append(
            f'<rect x="345" y="{y_position - 16}" width="18" height="18" '
            f'fill="{color}" rx="2" />'
        )
        parts.append(
            f'<text x="375" y="{y_position}" font-family="sans-serif" '
            f'font-size="15">{category} - ${amount:,.2f}</text>'
        )

    parts.append("</svg>")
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

    for index, expense in enumerate(expenses):
        # Put the edit button beside its expense row.
        expense_column, edit_column = st.columns([5, 1])
        with expense_column:
            st.write(
                f"{expense['Expense']} ({expense['Category']}) - "
                f"${expense['Amount']:.2f}"
            )
        with edit_column:
            if st.button("Edit", key=f"edit_expense_{index}"):
                # Start editing this expense and prefill its edit fields.
                st.session_state["editing_expense_index"] = index
                st.session_state[f"edit_name_{index}"] = expense["Expense"]
                st.session_state[f"edit_amount_{index}"] = float(expense["Amount"])
                st.session_state[f"edit_category_{index}"] = expense["Category"]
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

# Add the expense amounts together to show the renovation cost so far.
total_cost = sum(expense["Amount"] for expense in expenses)
st.metric("Total renovation cost", f"${total_cost:,.2f}")

# Add the amounts for each category to show where the budget is going.
category_totals = {category: 0.0 for category in CATEGORIES}
for expense in expenses:
    category_totals[expense["Category"]] += expense["Amount"]

st.subheader("Spending by category")
for category, amount in category_totals.items():
    st.write(f"{category} - ${amount:,.2f}")

# These charts are SVG, so no dataframe library is needed.
st.subheader("Category spending bar chart")
st.html(make_bar_chart_svg(category_totals))

st.subheader("Category spending pie chart")
st.html(make_pie_chart_svg(category_totals))