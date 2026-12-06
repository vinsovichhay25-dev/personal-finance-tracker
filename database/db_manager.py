import math
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from analytics.budget import validate_budget_limit, validate_period


def _normalize_positive_id(value, field_name):
    if isinstance(value, bool):
        raise TypeError(f"{field_name} must be a positive integer.")

    if isinstance(value, int):
        identifier = value
    elif isinstance(value, str):
        try:
            identifier = int(value.strip())
        except ValueError as error:
            raise ValueError(f"{field_name} must be a positive integer.") from error
    else:
        raise TypeError(f"{field_name} must be a positive integer.")

    if identifier <= 0:
        raise ValueError(f"{field_name} must be a positive integer.")

    return identifier


def _normalize_transaction_amount(amount):
    if isinstance(amount, bool):
        raise TypeError("Transaction amount must be a number.")

    try:
        normalized_amount = float(amount)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Transaction amount must be finite and positive.") from error

    if not math.isfinite(normalized_amount) or normalized_amount <= 0:
        raise ValueError("Transaction amount must be finite and positive.")

    return normalized_amount


def _normalize_transaction_date(transaction_date):
    if isinstance(transaction_date, datetime):
        raise TypeError("Transaction date must be a date, not a datetime.")

    if isinstance(transaction_date, date):
        return transaction_date.isoformat()

    if not isinstance(transaction_date, str):
        raise TypeError("Transaction date must be an ISO date string or date.")

    try:
        parsed_date = date.fromisoformat(transaction_date)
    except ValueError as error:
        raise ValueError("Transaction date must use YYYY-MM-DD format.") from error

    if parsed_date.isoformat() != transaction_date:
        raise ValueError("Transaction date must use YYYY-MM-DD format.")

    return transaction_date


def _normalize_transaction_type(transaction_type):
    if not isinstance(transaction_type, str):
        raise TypeError("Transaction type must be 'income' or 'expense'.")

    normalized_type = transaction_type.strip().lower()
    if normalized_type not in {"income", "expense"}:
        raise ValueError("Transaction type must be 'income' or 'expense'.")

    return normalized_type


class DatabaseManager:
    def __init__(self, db_path="finance_tracker.db"):
        self.db_path = db_path 
        self.create_tables()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def create_tables(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as connection, connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    kind TEXT NOT NULL
                        CHECK (kind IN ('income','expense'))
                );
                CREATE TABLE IF NOT EXISTS transactions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount REAL NOT NULL CHECK (amount > 0),
                    transaction_date TEXT NOT NULL,
                    category_id INTEGER NOT NULL,
                    type TEXT NOT NULL 
                        CHECK (type IN ('income', 'expense')),
                    description TEXT DEFAULT '',
                    FOREIGN KEY (category_id) REFERENCES categories(id)
                );
                CREATE TABLE IF NOT EXISTS budgets(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    period TEXT NOT NULL,
                    limit_amount REAL NOT NULL CHECK (limit_amount > 0),
                    FOREIGN KEY (category_id) REFERENCES categories(id),
                    UNIQUE (category_id, period)
                );
            """)
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(transactions)")
            }
            if "date" in columns and "transaction_date" not in columns:
                connection.execute(
                    "ALTER TABLE transactions RENAME COLUMN date TO transaction_date"
                )

    def add_category(self, name, kind):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Category name cannot be empty.")

        if not isinstance(kind, str):
            raise TypeError("Category kind must be a string.")

        name = name.strip()
        kind = kind.strip().lower()

        if kind not in {"income", "expense"}:
            raise ValueError("Kind must be 'income' or 'expense'.")

        with closing(self.connect()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO categories (name, kind) VALUES (?, ?)",
                (name, kind),
            )
        return cursor.lastrowid

    def list_categories(self):
        with closing(self.connect()) as connection, connection:
            return connection.execute(
                "SELECT id, name, kind FROM categories ORDER BY name"
            ).fetchall()

    @staticmethod
    def _validate_category_type(connection, category_id, transaction_type):
        category = connection.execute(
            "SELECT kind FROM categories WHERE id = ?",
            (category_id,),
        ).fetchone()

        if category is None:
            raise ValueError(f"Category {category_id} does not exist.")
        if category["kind"] != transaction_type:
            raise ValueError(
                "Transaction type must match the category kind."
            )

    def add_transaction(
        self,
        amount,
        transaction_date,
        category_id,
        transaction_type,
        description="",
    ):
        amount = _normalize_transaction_amount(amount)
        transaction_date = _normalize_transaction_date(transaction_date)
        category_id = _normalize_positive_id(category_id, "Category ID")
        transaction_type = _normalize_transaction_type(transaction_type)

        if description is None:
            description = ""
        if not isinstance(description, str):
            raise TypeError("Transaction description must be a string.")

        description = description.strip()

        with closing(self.connect()) as connection, connection:
            self._validate_category_type(connection, category_id, transaction_type)

            cursor = connection.execute(
                """
                INSERT INTO transactions
                    (amount, transaction_date, category_id, type, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (amount, transaction_date, category_id, transaction_type, description),
            )
            return cursor.lastrowid
        
    def get_transaction(self, transaction_id):
        transaction_id = _normalize_positive_id(transaction_id, "Transaction ID")

        with closing(self.connect()) as connection, connection:
            return connection.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()

    def list_transactions(
        self,
        period=None,
        category_id=None,
        transaction_type=None,
    ):
        conditions = []
        parameters = []

        if period is not None:
            period = validate_period(period)
            conditions.append("substr(transaction_date, 1, 7) = ?")
            parameters.append(period)
        if category_id is not None:
            category_id = _normalize_positive_id(category_id, "Category ID")
            conditions.append("category_id = ?")
            parameters.append(category_id)
        if transaction_type is not None:
            transaction_type = _normalize_transaction_type(transaction_type)
            conditions.append("type = ?")
            parameters.append(transaction_type)

        query = "SELECT * FROM transactions"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY transaction_date, id"

        with closing(self.connect()) as connection, connection:
            return connection.execute(query, parameters).fetchall()

    def update_transaction(
        self,
        transaction_id,
        amount,
        transaction_date,
        category_id,
        transaction_type,
        description="",
    ):
        transaction_id = _normalize_positive_id(transaction_id, "Transaction ID")
        amount = _normalize_transaction_amount(amount)
        transaction_date = _normalize_transaction_date(transaction_date)
        category_id = _normalize_positive_id(category_id, "Category ID")
        transaction_type = _normalize_transaction_type(transaction_type)

        if description is None:
            description = ""
        if not isinstance(description, str):
            raise TypeError("Transaction description must be a string.")
        
        description = description.strip()

        with closing(self.connect()) as connection, connection:
            existing = connection.execute(
                "SELECT id FROM transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()
            if existing is None:
                return False

            self._validate_category_type(connection, category_id, transaction_type)
            connection.execute(
                """
                UPDATE transactions
                SET amount = ?,
                    transaction_date = ?,
                    category_id = ?,
                    type = ?,
                    description = ?
                WHERE id = ?
                """,
                (
                    amount,
                    transaction_date,
                    category_id,
                    transaction_type,
                    description,
                    transaction_id,
                ),
            )
            return True

    def delete_transaction(self, transaction_id):
        transaction_id = _normalize_positive_id(transaction_id, "Transaction ID")

        with closing(self.connect()) as connection, connection:
            cursor = connection.execute(
                "DELETE FROM transactions WHERE id = ?",
                (transaction_id,),
            )
            return cursor.rowcount == 1

    def save_budget(self, category_id, period, limit_amount):
        category_id = _normalize_positive_id(category_id, "Category ID")
        limit_amount = validate_budget_limit(limit_amount)
        period = validate_period(period)

        with closing(self.connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO budgets (category_id, period, limit_amount)
                VALUES(?, ?, ?)
                ON CONFLICT(category_id, period)
                DO UPDATE SET limit_amount = excluded.limit_amount
                """,
                (category_id, period, limit_amount),
            )

    def list_budgets(self, period=None):
        if period is not None:
            period = validate_period(period)

        with closing(self.connect()) as connection, connection:
            if period is not None:
                return connection.execute(
                    """
                    SELECT budgets.id,
                           budgets.category_id,
                           categories.name AS category_name,
                           budgets.period,
                           budgets.limit_amount
                    FROM budgets
                    JOIN categories
                      ON categories.id = budgets.category_id
                    WHERE budgets.period = ?
                    ORDER BY categories.name
                    """,
                    (period,),
                ).fetchall()

            return connection.execute(
                """
                SELECT budgets.id,
                       budgets.category_id,
                       categories.name AS category_name,
                       budgets.period,
                       budgets.limit_amount
                FROM budgets
                JOIN categories
                  ON categories.id = budgets.category_id
                ORDER BY budgets.period, categories.name
                """
            ).fetchall()