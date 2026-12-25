# Renovation Budget Tracker

A lightweight local app for recording renovation expenses, tracking costs by category, and reviewing spending insights. Both the web app and the CLI share one JSON data file so records stay consistent whichever entry point you use.

## Overview

Add expenses as they occur, organize them by room or trade, set a planned budget, and review overall and category-level spending in one dashboard.

## Features

- Add expenses with a name, amount, category, optional date, vendor, and notes.
- Choose from Kitchen, Bathroom, Flooring, Electrical, Plumbing, Furniture, or Other.
- Search, filter by category and date range, and sort recorded expenses.
- Edit existing expenses or delete them after confirming.
- Set a planned budget target and see remaining funds or over-budget alerts.
- Export filtered expenses as CSV.
- See total renovation cost, category totals, bar and pie charts, and breakdown percentages.
- Read plain-language spending insights (highest category, tie handling, expense count, average expense, budget status). These are calculated locally from saved data; no external AI service is used.
- Automatic migration of legacy `expenses.csv` and `expenses.json` data into the shared `renovation_expenses.json` store.

## Folder structure

```text
RenovationBudgetTracker/
├── app.py                     # Streamlit web app entry point
├── main.py                    # Menu-driven CLI entry point
├── budget_tracker/            # Shared, testable logic
│   ├── storage.py             # Data normalization, migration, load/save
│   ├── metrics.py             # Filtering, sorting, totals, insights, CSV export
│   └── __init__.py
├── tests/                     # Unit and Streamlit AppTest tests
│   ├── test_storage.py
│   ├── test_metrics.py
│   └── test_app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Run locally

### Requirements

- Python 3.10 or newer
- pip

### Setup

1. Clone the repository and open its directory:

   ```bash
   git clone https://github.com/V-akz/RenovationBudgetTracker.git
   cd RenovationBudgetTracker
   ```

2. Create and activate a virtual environment.

   **Windows PowerShell:**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS or Linux:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the web app:

   ```bash
   streamlit run app.py
   ```

   Streamlit prints a local URL (usually `http://localhost:8501`) where the tracker is available.

### CLI entry point

`main.py` is a simpler, menu-driven CLI that uses the same shared data file and schema:

```bash
python main.py
```

It supports adding, listing, editing, deleting, summarizing expenses, and setting a budget target.

## Data storage

Both entry points read and write `renovation_expenses.json` beside the application files. The app creates it on the first save and automatically migrates older `expenses.csv` / `expenses.json` data when the new file does not exist yet. Keep this file to retain your records; back it up before moving or replacing project files.

For a custom data file location (useful for backups or automated tests), set the `RENOVATION_BUDGET_DATA_FILE` environment variable to an absolute or relative path.

Local data files are ignored by Git via `.gitignore` so personal renovation records are not committed. If you are working from an older clone that already tracks `expenses.csv` or `expenses.json`, run `git rm --cached expenses.csv expenses.json` to stop tracking them without deleting your local copies.

## Tests

Run the unit and Streamlit UI tests with:

```bash
python -m unittest discover -v tests
```

## Technologies used

- **Python** — application logic, data normalization, and JSON/CSV handling
- **Streamlit** — web interface, charts, and interactive controls
- **Pandas** — tabular display and chart data
- **JSON** — local shared expense storage (with legacy CSV/JSON migration)

## Future improvements

- Track project phases and multiple renovation projects.
- Add receipt attachments and vendor contact details.
- Add recurring expense reminders.
- Export a printable project summary or PDF report.
- Optional cloud sync for multi-device access.
