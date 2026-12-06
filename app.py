import streamlit as st


# Give the browser tab and page a clear title.
st.set_page_config(page_title="Renovation Budget Tracker")
st.title("Renovation Budget Tracker")

# Session state keeps this list available when Streamlit reruns the app.
if "expenses" not in st.session_state:
    st.session_state["expenses"] = []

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
        st.session_state["expenses"].append(
            {"Expense": expense_name.strip(), "Amount": expense_amount}
        )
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