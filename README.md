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

1. Clone the repository:

   ```bash
   git clone YOUR_REPOSITORY_URL
   ```

2. Navigate into the project folder:

   ```bash
   cd personal-finance-tracker
   ```

3. Create a virtual environment:

   ```bash
   py -m venv .venv
   ```

4. Activate it on Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```bash
   py -m pip install -r requirements.txt
   ```

## Running the Application

```bash
py app.py
```

_The application is currently under development. More instructions will be added as features are completed._

## Database transactions and JSON backups

The database manager supports adding, retrieving, listing, updating, and deleting
transactions. A category must exist, and its kind (`income` or `expense`) must
match the transaction type.

Only expense categories can have budgets. Transaction amounts and budget limits
must be positive whole-cent values. Reports and budget calculations use Python
`Decimal`. SQLite continues to store `REAL` values and JSON uses numbers.

```python
from database.db_manager import DatabaseManager
from database.json_handler import JSONHandler

database = DatabaseManager()
food_category_id = database.add_category("Food", "expense")
transaction_id = database.add_transaction(
    amount=25.50,
    transaction_date="2026-11-03",
    category_id=food_category_id,
    transaction_type="expense",
    description="Lunch",
)

backup = JSONHandler(database)
backup.export_to_json("finance_backup.json")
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
