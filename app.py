""" Vin Sovichhay """


import json
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path
from textwrap import indent

from flask import Flask, g, jsonify, render_template, request

from analytics.budget import Budget, validate_period
from analytics.report import Report
from core.exceptions import InvalidTransactionError, TransactionNotFoundError
from core.transaction import Transaction, build_transaction
from core.user import User
from database.db_manager import DatabaseManager, DuplicateCategoryError
from database.json_handler import JSONHandler
from database.validation import transaction_from_record

# Configure Flask, the database path, and the upload limit.
app = Flask(__name__)
app.config.update(
    DATABASE=Path(app.root_path) / "finance_tracker.db",
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
    MAX_BACKUP_BYTES=32 * 1024 * 1024,
)


# Reuse one database manager per request.
def database() -> DatabaseManager:
    if "database" not in g:
        g.database = DatabaseManager(app.config["DATABASE"])
    return g.database


# Require a valid JSON object in the request body.
def json_body() -> dict:
    if not request.is_json:
        raise ValueError("Expected a JSON request.")
    try:
        data = json.loads(request.get_data(), parse_float=Decimal)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("Invalid JSON file or request.") from error
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    return data


# Return clear errors for invalid input, conflicts, and large uploads.
@app.errorhandler(TransactionNotFoundError)
def missing_transaction(error):
    return jsonify(error=str(error)), 404


@app.errorhandler(InvalidTransactionError)
@app.errorhandler(ValueError)
@app.errorhandler(OverflowError)
def invalid_data(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(sqlite3.IntegrityError)
def invalid_record(error):
    return jsonify(error="Duplicate category or invalid record."), 409


@app.errorhandler(413)
def too_large(error):
    limit = request.max_content_length / (1024 * 1024)
    return jsonify(error=f"The request exceeds the {limit:g} MiB limit."), 413


# Keep browsers from caching financial API responses.
@app.after_request
def no_cache(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


# Serve the main tracker page.
@app.get("/")
def home():
    return render_template("index.html", default_username=User.get_default_username())


# List saved categories.
@app.get("/api/categories")
def categories():
    return jsonify([dict(row) for row in database().list_categories()])


# Create a category from the submitted name and type.
@app.post("/api/categories")
def create_category():
    data = json_body()
    try:
        category_id = database().add_category(data.get("name"), data.get("kind"))
    except DuplicateCategoryError as error:
        return jsonify(error=str(error)), 409
    except TypeError as error:
        raise ValueError(str(error)) from error
    return jsonify(id=category_id), 201


# Add the optional starter categories.
@app.post("/api/categories/starter")
def starter_categories():
    json_body()
    database().add_starter_categories()
    return "", 204


# List transactions for the requested period.
@app.get("/api/transactions")
def transactions():
    rows = database().list_transactions(request.args.get("period"))
    return jsonify([dict(row) for row in rows])


def transaction_from_request() -> Transaction:
    data = json_body()
    try:
        entry = build_transaction(
            data.get("type"),
            data.get("amount"),
            data.get("category_id"),
            data.get("description", ""),
            data.get("transaction_date"),
        )
    except (TypeError, ValueError) as error:
        raise InvalidTransactionError(str(error)) from error
    if not entry.description:
        raise InvalidTransactionError("Enter a transaction description.")
    return entry


# Save a new transaction and return its ID.
@app.post("/api/transactions")
def create_transaction():
    transaction_id = database().add_entry(transaction_from_request())
    return jsonify(id=transaction_id), 201


# Update an existing transaction by ID.
@app.put("/api/transactions/<int:transaction_id>")
def update_transaction(transaction_id):
    if not database().update_entry(transaction_id, transaction_from_request()):
        raise TransactionNotFoundError("Transaction not found.")
    return "", 204


# Delete a transaction or report that it was missing.
@app.delete("/api/transactions/<int:transaction_id>")
def delete_transaction(transaction_id):
    if not database().delete_transaction(transaction_id):
        raise TransactionNotFoundError("Transaction not found.")
    return "", 204


# Build the dashboard summary for the selected month.
@app.get("/api/summary")
def summary():
    period = validate_period(request.args.get("period", date.today().isoformat()[:7]))
    year, month = map(int, period.split("-"))
    db = database()
    history = []
    report = Report()
    # Collect up to six months of history in date order.
    for offset in range(5, -1, -1):
        y, m = divmod(year * 12 + month - 1 - offset, 12)
        if y < 1:
            continue
        key = f"{y:04d}-{m + 1:02d}"
        rows = db.list_transactions(period=key)
        entries = [transaction_from_record(dict(row)) for row in rows]
        history.append(report.monthly_summary(entries, key))

    # The last month of the series is the selected month.
    spending = {}
    for entry in entries:
        if entry.get_signed_amount() < 0:
            category_id = entry.category_id
            spending[category_id] = spending.get(category_id, Decimal(0)) + entry.amount

    # Compare category spending with each monthly limit.
    budgets = []
    for row in db.list_budgets(period):
        budget = Budget(row["category_id"], period, row["limit_amount"])
        progress = budget.check_progress(spending.get(budget.category_id, 0))
        budgets.append({**dict(row), **progress})

    return jsonify(
        history=history,
        spending=spending,
        budgets=budgets,
        transactions=[dict(row) for row in reversed(rows)],
        categories=[dict(row) for row in db.list_categories()],
    )


# List budgets for the requested period.
@app.get("/api/budgets")
def budgets():
    rows = database().list_budgets(request.args.get("period"))
    return jsonify([dict(row) for row in rows])


# Create or update a monthly budget.
@app.post("/api/budgets")
def save_budget():
    data = json_body()
    try:
        database().save_budget(
            data.get("category_id"), data.get("period"), data.get("limit_amount")
        )
    except TypeError as error:
        raise ValueError(str(error)) from error
    return "", 204


# Remove a budget by ID.
@app.delete("/api/budgets/<int:budget_id>")
def delete_budget(budget_id):
    if not database().delete_budget(budget_id):
        return jsonify(error="Budget not found."), 404
    return "", 204


def format_backup(data: dict) -> str:
    """Keep short records on one line and expand transaction details."""
    sections = []
    for key, value in sorted(data.items()):
        if key in ("budgets", "categories") and value:
            rows = []
            for record in value:
                row = json.dumps(
                    record, ensure_ascii=False, sort_keys=True, allow_nan=False
                )
                rows.append("{ " + row[1:-1] + " }")
            content = "[\n  " + ",\n  ".join(rows) + "\n]"
        else:
            content = json.dumps(
                value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2
            )
        sections.append(f"{json.dumps(key)}: {content}")
    return "{\n" + indent(",\n".join(sections), "  ") + "\n}\n"


# Send the backup as a downloadable JSON file.
@app.get("/api/backup")
def backup():
    data = JSONHandler(database()).backup_data()
    response = app.response_class(format_backup(data), mimetype="application/json")
    # Check serialized bytes so every download fits the restore endpoint.
    if response.content_length > app.config["MAX_BACKUP_BYTES"]:
        return jsonify(error=(
            "This backup exceeds the web restore limit. "
            "Use the Python JSON backup instructions in README.md."
        )), 413
    response.headers["Content-Disposition"] = (
        f'attachment; filename="finance-{date.today().isoformat()}.json"'
    )
    return response


# Require confirmation before replacing saved records.
@app.post("/api/restore")
def restore():
    request.max_content_length = app.config["MAX_BACKUP_BYTES"]
    data = json_body()
    if request.headers.get("X-Confirm-Restore") != "replace":
        raise ValueError("Confirm replacement before restoring a backup.")
    try:
        return jsonify(JSONHandler(database()).restore_data(data))
    except TypeError as error:
        raise ValueError(str(error)) from error


# Start the local development server.
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
