# Personal Finance and Expense Tracker System

A local web-based application developed as an Object-Oriented Programming (OOP) group project at the Institute of Technology of Cambodia.

## Project Description

The Personal Finance and Expense Tracker System helps users manage their personal finances by recording income and expenses, setting monthly budgets, and viewing financial summaries.

## Technologies

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Database:** SQLite
- **Data Backup:** JSON

## Main Features

- Record, update, and delete income and expenses.
- Organize transactions by category.
- Set and monitor monthly budgets.
- View financial summaries and reports.
- Back up and restore data using JSON.

## Project Structure

```text
core/        Core OOP classes
analytics/   Categories, budgets, and reports
database/    Database and JSON handling
templates/   HTML pages
static/      CSS and JavaScript
tests/       Project tests
docs/        Project documentation
app.py       Flask application entry point
```

## Installation

1. Clone the repository using Git. These steps assume Windows PowerShell and Python 3.10 or newer.

   ```bash
   git clone https://github.com/vinsovichhay25-dev/personal-finance-tracker.git
   cd personal-finance-tracker
   git switch feat/integration
   ```

2. Create a virtual environment:

   ```bash
   py -m venv .venv
   ```

3. Activate it on Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

## Running the Application

```powershell
.\.venv\Scripts\python.exe app.py
```

Open [the dashboard](http://127.0.0.1:5000/) and check for **SQLite connected**.
Flask serves both the pages and the API. VS Code Live Server only serves static files.
Press Ctrl+C in the terminal to stop Flask.

On an empty database, click **Add starter categories** or create categories in
**Settings**. Add income and expenses using **Add Transaction**. Choose a month
to see its transactions, spending limits and six-month report.

This single-user demo has no login. Keep it on localhost and use sample data
when demonstrating it. The app saves financial data in `finance_tracker.db`
in the project root. Keep the database and any JSON backups out of Git.
Display name, theme and the manual KHR conversion rate are browser preferences.
The **Backup** tab downloads all months. Restoring a backup replaces all current
records after confirmation. Web backup downloads and restores share a 32 MiB
limit so a downloaded file fits the restore form. For larger backups, use
the Python methods in [Database transactions and JSON backups](#database-transactions-and-json-backups).
Other requests retain the 10 MiB limit.

Run the tests with `.\.venv\Scripts\python.exe -m unittest`. Tests use temporary
databases.

## Transaction models

Flask builds an `Income` or `Expense` object for each new or edited transaction.
Both inherit from `Transaction`. The model checks the amount using
`core/money.py` and serializes the validated fields for SQLite. The database
checks that the category exists and matches the transaction type.

Python callers can pass a model to `add_entry` or `update_entry`. The existing
`add_transaction` and `update_transaction` methods still accept individual fields.
These methods and JSON restore use the same model builder as Flask. Dates must
be calendar dates or strings in `YYYY-MM-DD` format. The web form requires a
description, while older backups can retain empty descriptions.

`User` provides the default display name and supports in-memory calculations
for Python callers. The dashboard reads saved records from SQLite and keeps
custom display names in browser storage. Each installation has one ledger.

### OOP demonstration

[UML diagram (PDF)](docs/Personal_Finance_Tracker_UML.drawio.pdf) |
[Editable diagram](docs/Personal_Finance_Tracker_UML.drawio)

The dashboard converts saved records into transaction objects for each month.
An income of $100 contributes +$100 to the balance. An expense of $25
contributes -$25. Both amounts remain positive in storage. `User` and
`Report` share `calculate_totals` in `core/money.py` so both produce $75
for the same entries. Reports also accept earlier three-field records
(date, amount and type) and reject unknown types in the requested month.

`Category` and `Budget` validate edits through property setters. A rejected
assignment leaves the previous value in place. Editing an in-memory object
does not automatically update a saved record.

## Database transactions and JSON backups

The database manager supports adding, retrieving, listing, updating, and deleting
transactions. A category must exist, and its kind (`income` or `expense`) must
match the transaction type.

New category names are unique across income and expenses. The tracker ignores
capitalization and surrounding spaces when checking names. Older backups with
both `Food` and `food` keep their separate IDs, transactions and budgets.

Only expense categories can have budgets. Transaction amounts and budget limits
must be positive whole-cent values. Reports and budget calculations use Python
`Decimal`. SQLite continues to store `REAL` values and JSON uses numbers.

This transaction example uses a separate sample database.

```python
from database.db_manager import DatabaseManager

database = DatabaseManager("sample.db")
food_category_id = database.add_category("Food", "expense")
transaction_id = database.add_transaction(
    amount=25.50,
    transaction_date="2026-11-03",
    category_id=food_category_id,
    transaction_type="expense",
    description="Lunch",
)

```

To export the existing tracker database, run this from the project root.
Choose a new filename for each export to keep earlier backups.

```python
from datetime import datetime
from database.db_manager import DatabaseManager
from database.json_handler import JSONHandler

backup = JSONHandler(DatabaseManager("finance_tracker.db"))
backup.export_to_json(datetime.now().strftime("finance-%Y-%m-%d-%H%M%S-%f.json"))
```

`restore_from_json(path)` replaces the database's current categories,
transactions, and budgets with the records in that backup.

Export validates the records before replacing a backup. If older records contain
fractions of a cent or budgets for income categories, correct those records
before exporting. The existing backup stays unchanged if validation or writing
fails. Always use a separate file for the backup.

## Team

Group 5 – Department of Applied Mathematics and Statistics  
Institute of Technology of Cambodia
