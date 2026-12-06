import csv
from pathlib import Path

import streamlit as st


# Keep the CSV file beside this app so it is easy to find.
EXPENSES_FILE = Path(__file__).with_name("expenses.csv")
CSV_COLUMNS = ["Expense", "Amount"]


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

    # Read each CSV row and convert its amount back to a number.
    with EXPENSES_FILE.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        return [
            {"Expense": row["Expense"], "Amount": float(row["Amount"])}
            for row in reader
        ]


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

# Add the expense to the session's list when the button is clicked.
if st.button("Add Expense"):
    if expense_name.strip():
        new_expense = {
            "Expense": expense_name.strip(),
            "Amount": expense_amount,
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
    for expense in expenses:
        st.write(f"{expense['Expense']} - ${expense['Amount']:.2f}")
else:
    st.info("No expenses have been added yet.")

# Add the expense amounts together to show the renovation cost so far.
total_cost = sum(expense["Amount"] for expense in expenses)
st.metric("Total renovation cost", f"${total_cost:,.2f}")