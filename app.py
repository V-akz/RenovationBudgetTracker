"""Renovation Budget Tracker - Streamlit app."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from budget_tracker import (
    CATEGORIES,
    DEFAULT_DATA_FILE,
    add_expense,
    delete_expense,
    expenses_to_csv,
    filter_expenses,
    load_store,
    resolve_data_file,
    save_store,
    sort_expenses,
    spending_insights,
    update_expense,
)

DATA_FILE = resolve_data_file(Path(__file__).parent)
SORT_OPTIONS = [
    "Date (newest first)",
    "Date (oldest first)",
    "Amount (high to low)",
    "Amount (low to high)",
    "Name (A-Z)",
]


def _rerun() -> None:
    """Trigger a rerun across Streamlit versions."""
    rerun = getattr(st, "rerun", None) or getattr(st, "experimental_rerun")
    rerun()


@st.cache_data(show_spinner=False)
def load_store_cached(path_str: str, mtime_ns: int) -> dict:
    # mtime_ns is part of the cache key so edits on disk are picked up.
    return load_store(Path(path_str))


def get_store() -> dict:
    # If the canonical file does not exist yet, load_store handles migration/defaults.
    mtime_ns = DATA_FILE.stat().st_mtime_ns if DATA_FILE.exists() else -1
    store = load_store_cached(str(DATA_FILE), mtime_ns)
    # Keep a mutable copy in session state for the current run.
    if st.session_state.get("_store_mtime_ns") != mtime_ns:
        st.session_state["store"] = store
        st.session_state["_store_mtime_ns"] = mtime_ns
    if "store" not in st.session_state:
        st.session_state["store"] = store
    return st.session_state["store"]


def persist_store(store: dict) -> None:
    save_store(DATA_FILE, store)
    load_store_cached.clear()
    st.session_state["store"] = load_store(DATA_FILE)
    st.session_state["_store_mtime_ns"] = DATA_FILE.stat().st_mtime_ns if DATA_FILE.exists() else -1


def _parse_iso_date(value: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _format_currency(amount: float) -> str:
    if amount < 0:
        return f"-${abs(amount):,.2f}"
    return f"${amount:,.2f}"


def _expense_label(expense: dict) -> str:
    exp_date = expense.get("date") or "No date"
    return f"{exp_date} | {expense['name']} | {expense['category']} | {_format_currency(expense['amount'])}"


st.set_page_config(page_title="Renovation budget tracker", page_icon=":material/home_repair_service:", layout="wide")

st.title("Renovation budget tracker")
st.caption(
    "Track renovation expenses, review spending by category, and keep a local record you can back up."
)

# Load data
load_error = None
try:
    store = get_store()
except ValueError as error:
    store = {"version": 1, "budget_target": None, "expenses": []}
    load_error = str(error)

if load_error:
    st.error(load_error)

expenses = store.get("expenses", [])
insights = spending_insights(expenses, budget_target=store.get("budget_target"))

# Sidebar: budget target and data info
with st.sidebar:
    st.header("Budget settings")
    current_target = store.get("budget_target")
    target_value = float(current_target) if isinstance(current_target, (int, float)) else 0.0
    with st.form("budget_form", border=False):
        new_target = st.number_input(
            "Planned budget target",
            min_value=0.0,
            value=target_value,
            step=100.0,
            format="%.2f",
            help="Set to 0 to clear the budget target.",
        )
        save_budget = st.form_submit_button("Save budget target", icon=":material/savings:")
    if save_budget:
        store["budget_target"] = None if new_target == 0 else round(float(new_target), 2)
        try:
            persist_store(store)
        except OSError as error:
            st.error(f"Could not save the budget target: {error}")
        else:
            st.success("Budget target saved.")
            _rerun()

    st.divider()
    st.subheader("Data")
    st.write(f"Data file: `{DATA_FILE.name}`")
    st.caption("Expenses are stored locally next to the app. Back up this file before moving or replacing it.")

# Summary metrics
metric_cols = st.columns(4)
metric_cols[0].metric("Total spent", _format_currency(insights["total"]))
metric_cols[1].metric("Expenses recorded", str(insights["count"]))
metric_cols[2].metric("Average expense", _format_currency(insights["average"]))

if insights["budget_target"] is not None:
    remaining = insights["remaining"] or 0.0
    if insights["over_budget"]:
        metric_cols[3].metric(
            "Budget remaining",
            _format_currency(remaining),
            delta=f"-{_format_currency(abs(remaining))} over budget",
            delta_color="inverse",
        )
    else:
        metric_cols[3].metric(
            "Budget remaining",
            _format_currency(remaining),
            delta=_format_currency(remaining),
        )
else:
    metric_cols[3].metric("Budget remaining", "No target set")

if insights["budget_target"] is not None and insights["over_budget"]:
    st.warning(
        f"Over budget by {_format_currency(abs(insights['remaining'] or 0.0))}. "
        f"Spent {_format_currency(insights['total'])} of {_format_currency(insights['budget_target'])}."
    )
elif insights["budget_target"] is not None:
    st.success(
        f"Within budget. {_format_currency(insights['remaining'] or 0.0)} remaining out of "
        f"{_format_currency(insights['budget_target'])}."
    )

# Add expense
st.subheader("Add expense")
with st.form("add_expense_form", clear_on_submit=True):
    name = st.text_input("Expense name", placeholder="e.g. Kitchen tiles")
    amount = st.number_input("Amount", min_value=0.0, value=0.0, step=0.01, format="%.2f")
    category = st.selectbox("Category", CATEGORIES, index=len(CATEGORIES) - 1)
    expense_date = st.date_input("Date", value=None, format="YYYY-MM-DD")
    vendor = st.text_input("Vendor (optional)", placeholder="Store or contractor")
    notes = st.text_area("Notes (optional)", placeholder="Any details you want to remember")
    submitted = st.form_submit_button("Add expense", icon=":material/add:")

if submitted:
    if not name.strip():
        st.error("Please enter an expense name.")
    elif amount <= 0:
        st.error("Please enter an amount greater than 0.")
    else:
        try:
            updated = add_expense(
                store,
                {
                    "name": name,
                    "amount": amount,
                    "category": category,
                    "date": expense_date.isoformat() if isinstance(expense_date, date) else "",
                    "vendor": vendor,
                    "notes": notes,
                },
            )
            persist_store(updated)
        except (ValueError, OSError) as error:
            st.error(f"Could not save the expense: {error}")
        else:
            st.success("Expense added.")
            _rerun()

st.divider()

# Filters
st.subheader("Expenses")
filter_cols = st.columns([2, 2, 1, 1, 2])
with filter_cols[0]:
    query = st.text_input(
        "Search expenses",
        key="q",
        bind="query-params",
        placeholder="Name, vendor, notes, category, or date",
        label_visibility="collapsed",
    )
with filter_cols[1]:
    selected_categories = st.multiselect(
        "Filter categories",
        CATEGORIES,
        key="cats",
        bind="query-params",
        placeholder="All categories",
        label_visibility="collapsed",
    )
with filter_cols[2]:
    date_from = st.date_input("From date", value=None, key="from", bind="query-params", format="YYYY-MM-DD")
with filter_cols[3]:
    date_to = st.date_input("To date", value=None, key="to", bind="query-params", format="YYYY-MM-DD")
with filter_cols[4]:
    sort_by = st.selectbox("Sort by", SORT_OPTIONS, key="sort", bind="query-params", label_visibility="collapsed")

filtered = filter_expenses(
    expenses,
    query=query,
    categories=selected_categories or None,
    date_from=date_from.isoformat() if isinstance(date_from, date) else "",
    date_to=date_to.isoformat() if isinstance(date_to, date) else "",
)
filtered = sort_expenses(filtered, sort_by)

if not expenses:
    st.info("No expenses yet. Add your first expense above to get started.")
elif not filtered:
    st.info("No expenses match the current filters.")

if filtered:
    display_df = pd.DataFrame(
        [
            {
                "Date": exp.get("date") or "",
                "Expense": exp.get("name", ""),
                "Category": exp.get("category", ""),
                "Amount": float(exp.get("amount", 0.0)),
                "Vendor": exp.get("vendor", ""),
                "Notes": exp.get("notes", ""),
            }
            for exp in filtered
        ]
    )
    st.dataframe(
        display_df,
        hide_index=True,
        width="stretch",
        alt="Renovation expenses table filtered by the selected search, category, and date options",
        column_config={
            "Date": st.column_config.TextColumn("Date"),
            "Expense": st.column_config.TextColumn("Expense"),
            "Category": st.column_config.TextColumn("Category"),
            "Amount": st.column_config.NumberColumn("Amount", format="$%.2f"),
            "Vendor": st.column_config.TextColumn("Vendor"),
            "Notes": st.column_config.TextColumn("Notes"),
        },
    )

    csv_data = expenses_to_csv(filtered)
    st.download_button(
        "Download filtered expenses as CSV",
        data=csv_data,
        file_name="renovation-expenses.csv",
        mime="text/csv",
        icon=":material/download:",
    )

# Edit / delete
st.subheader("Edit or delete an expense")
if expenses:
    expense_options = {exp["id"]: _expense_label(exp) for exp in sort_expenses(expenses, "Date (newest first)")}
    selected_id = st.selectbox(
        "Select an expense",
        options=list(expense_options.keys()),
        format_func=lambda exp_id: expense_options.get(exp_id, exp_id),
    )
    selected_expense = next((exp for exp in expenses if exp["id"] == selected_id), None)

    if selected_expense:
        with st.form(f"edit_expense_{selected_id}"):
            edit_name = st.text_input("Expense name", value=selected_expense["name"])
            edit_amount = st.number_input(
                "Amount",
                min_value=0.0,
                value=float(selected_expense["amount"]),
                step=0.01,
                format="%.2f",
            )
            current_category = selected_expense.get("category", "Other")
            category_index = CATEGORIES.index(current_category) if current_category in CATEGORIES else len(CATEGORIES) - 1
            edit_category = st.selectbox("Category", CATEGORIES, index=category_index)
            edit_date = st.date_input(
                "Date",
                value=_parse_iso_date(str(selected_expense.get("date") or "")),
                format="YYYY-MM-DD",
            )
            edit_vendor = st.text_input("Vendor (optional)", value=selected_expense.get("vendor", ""))
            edit_notes = st.text_area("Notes (optional)", value=selected_expense.get("notes", ""))
            col_save, col_delete = st.columns([1, 1])
            with col_save:
                save_changes = st.form_submit_button("Save changes", icon=":material/save:")
            with col_delete:
                delete_requested = st.form_submit_button("Delete expense", icon=":material/delete:")

        if save_changes:
            if not edit_name.strip():
                st.error("Please enter an expense name.")
            elif edit_amount <= 0:
                st.error("Please enter an amount greater than 0.")
            else:
                try:
                    updated = update_expense(
                        store,
                        selected_id,
                        {
                            "name": edit_name,
                            "amount": edit_amount,
                            "category": edit_category,
                            "date": edit_date.isoformat() if isinstance(edit_date, date) else "",
                            "vendor": edit_vendor,
                            "notes": edit_notes,
                        },
                    )
                    persist_store(updated)
                except (ValueError, KeyError, OSError) as error:
                    st.error(f"Could not update the expense: {error}")
                else:
                    st.success("Expense updated.")
                    _rerun()

        if delete_requested:
            st.session_state["pending_delete_id"] = selected_id

        pending_delete_id = st.session_state.get("pending_delete_id")
        if pending_delete_id == selected_id:
            st.warning(f"Delete '{selected_expense['name']}'? This cannot be undone.")
            confirm_col, cancel_col = st.columns(2)
            with confirm_col:
                if st.button("Confirm delete", icon=":material/delete_forever:", key=f"confirm_delete_{selected_id}"):
                    try:
                        updated = delete_expense(store, selected_id)
                        persist_store(updated)
                    except (KeyError, OSError) as error:
                        st.error(f"Could not delete the expense: {error}")
                    else:
                        st.session_state.pop("pending_delete_id", None)
                        st.success("Expense deleted.")
                        _rerun()
            with cancel_col:
                if st.button("Cancel", icon=":material/close:", key=f"cancel_delete_{selected_id}"):
                    st.session_state.pop("pending_delete_id", None)
                    _rerun()
else:
    st.caption("Add an expense to enable editing and deleting.")

st.divider()

# Charts and insights
st.subheader("Spending summary")
summary_cols = st.columns(2)

totals = insights["category_totals"]
chart_df = pd.DataFrame(
    [{"Category": category, "Amount": amount} for category, amount in totals.items() if amount > 0]
)

with summary_cols[0]:
    st.markdown("#### Spending by category")
    if chart_df.empty:
        st.info("No spending recorded yet.")
    else:
        bar_spec = {
            "dataset": {"source": chart_df},
            "tooltip": {"trigger": "axis", "valueFormatter": "dollar"},
            "xAxis": {"type": "category", "name": "Category"},
            "yAxis": {"type": "value", "name": "Amount (USD)", "axisLabel": {"formatter": "dollar"}},
            "series": [
                {
                    "type": "bar",
                    "encode": {"x": "Category", "y": "Amount"},
                }
            ],
        }
        st.echarts_chart(
            bar_spec,
            height=360,
            alt="Bar chart of renovation spending totals by category",
        )

with summary_cols[1]:
    st.markdown("#### Category share")
    if chart_df.empty:
        st.info("No spending recorded yet.")
    else:
        pie_spec = {
            "tooltip": {"trigger": "item", "formatter": "{b}: ${c} ({d}%)"},
            "legend": {"orient": "vertical", "left": "left"},
            "series": [
                {
                    "name": "Spending",
                    "type": "pie",
                    "radius": "70%",
                    "data": [
                        {"name": row["Category"], "value": float(row["Amount"])}
                        for _, row in chart_df.iterrows()
                    ],
                }
            ],
        }
        st.echarts_chart(
            pie_spec,
            height=360,
            alt="Pie chart showing each category's share of total renovation spending",
        )

st.markdown("#### Category breakdown")
breakdown_rows = []
for category, amount in totals.items():
    percent = (amount / insights["total"] * 100) if insights["total"] > 0 else 0.0
    breakdown_rows.append(
        {
            "Category": category,
            "Amount": amount,
            "Share of total": percent,
        }
    )
breakdown_df = pd.DataFrame(breakdown_rows)
st.dataframe(
    breakdown_df,
    hide_index=True,
    width="stretch",
    alt="Table of renovation spending by category with amount and share of total",
    column_config={
        "Category": st.column_config.TextColumn("Category"),
        "Amount": st.column_config.NumberColumn("Amount", format="$%.2f"),
        "Share of total": st.column_config.ProgressColumn(
            "Share of total",
            min_value=0,
            max_value=100,
            format="%.1f%%",
        ),
    },
)

st.subheader("Insights")
if insights["total"] <= 0:
    st.write("No spending has been recorded yet, so spending insights are not available.")
else:
    if len(insights["largest_categories"]) == 1:
        largest = insights["largest_categories"][0]
        st.write(
            f"Highest spending category: **{largest}** at "
            f"{insights['largest_share']:.1f}% of total spending "
            f"({_format_currency(insights['largest_amount'])})."
        )
    else:
        names = ", ".join(insights["largest_categories"])
        st.write(
            f"Highest spending categories (tied): **{names}** at "
            f"{insights['largest_share']:.1f}% each "
            f"({_format_currency(insights['largest_amount'])})."
        )

    st.write(f"Recorded expenses: **{insights['count']}**")
    st.write(f"Average expense: **{_format_currency(insights['average'])}**")

    if insights["budget_target"] is not None:
        if insights["over_budget"]:
            st.write(
                f"Budget status: **Over budget** by {_format_currency(abs(insights['remaining'] or 0.0))}."
            )
        else:
            st.write(
                f"Budget status: **Within budget** with {_format_currency(insights['remaining'] or 0.0)} remaining."
            )
