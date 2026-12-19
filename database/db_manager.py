""" Veng Kimsang """


import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from analytics.budget import validate_budget_limit, validate_period
from analytics.category import Category
from core.money import MoneyInput, to_storage_amount
from core.transaction import Transaction
from database.validation import (
    normalize_positive_id,
    normalize_transaction,
    normalize_transaction_type,
)


class DuplicateCategoryError(sqlite3.IntegrityError):
    """A category already uses this name, ignoring capitalization."""


# Manage SQLite storage for the tracker.
class DatabaseManager:
    def __init__(self, db_path: str | Path = "finance_tracker.db") -> None:
        self.db_path = db_path
        self.create_tables()

    # Enable foreign keys and named column access.
    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    # Create any missing tables.
    def create_tables(self) -> None:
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
            # Upgrade the date column in older databases.
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(transactions)")
            }
            if "date" in columns and "transaction_date" not in columns:
                connection.execute(
                    "ALTER TABLE transactions RENAME COLUMN date TO transaction_date"
                )

    @staticmethod
    def _category_names_for_insert(connection: sqlite3.Connection) -> set[str]:
        # Reserve the write before checking names so concurrent requests cannot race.
        connection.execute("BEGIN IMMEDIATE")
        return {
            row["name"].strip().casefold()
            for row in connection.execute("SELECT name FROM categories")
        }

    # Validate and save a category.
    def add_category(self, name: str, kind: str) -> int:
        category = Category(name, kind)
        with closing(self.connect()) as connection, connection:
            if category.name.casefold() in self._category_names_for_insert(connection):
                raise DuplicateCategoryError("A category with this name already exists.")
            cursor = connection.execute(
                "INSERT INTO categories (name, kind) VALUES (?, ?)",
                (category.name, category.kind),
            )
        return cursor.lastrowid

    # Fetch the available categories.
    def list_categories(self) -> list[sqlite3.Row]:
        with closing(self.connect()) as connection, connection:
            return connection.execute(
                "SELECT id, name, kind FROM categories ORDER BY name"
            ).fetchall()

    # Add default categories without creating duplicates.
    def add_starter_categories(self) -> None:
        categories = [
            ("Food", "expense"), ("Housing", "expense"), ("Utilities", "expense"),
            ("Transport", "expense"), ("Entertainment", "expense"),
            ("Shopping", "expense"), ("Salary", "income"), ("Freelance", "income"),
        ]
        with closing(self.connect()) as connection, connection:
            existing = self._category_names_for_insert(connection)
            connection.executemany(
                "INSERT INTO categories (name, kind) VALUES (?, ?)",
                [(name, kind) for name, kind in categories if name.casefold() not in existing],
            )

    # Check that the category exists and matches the entry type.
    @staticmethod
    def _validate_category_type(
        connection: sqlite3.Connection, category_id: int, expected_kind: str
    ) -> None:
        category = connection.execute(
            "SELECT kind FROM categories WHERE id = ?",
            (category_id,),
        ).fetchone()

        if category is None:
            raise ValueError(f"Category {category_id} does not exist.")
        if category["kind"] != expected_kind:
            raise ValueError(
                f"Category {category_id} must be an {expected_kind} category."
            )

    # Insert a validated transaction and return its ID.
    def add_transaction(
        self,
        amount: MoneyInput,
        transaction_date: date | str,
        category_id: int | str,
        transaction_type: str,
        description: str | None = "",
    ) -> int:
        entry = normalize_transaction(
            amount, transaction_date, category_id, transaction_type, description
        )
        return self.add_entry(entry)

    def add_entry(self, entry: Transaction) -> int:
        with closing(self.connect()) as connection, connection:
            self._validate_category_type(
                connection, entry.category_id, entry.get_type()
            )
            cursor = connection.execute(
                """
                INSERT INTO transactions
                    (amount, transaction_date, category_id, type, description)
                VALUES (:amount, :transaction_date, :category_id, :type, :description)
                """,
                entry.to_dict(),
            )
            return cursor.lastrowid

    # Look up one transaction by ID.
    def get_transaction(self, transaction_id: int | str) -> sqlite3.Row | None:
        transaction_id = normalize_positive_id(transaction_id, "Transaction ID")

        with closing(self.connect()) as connection, connection:
            return connection.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()

    # Combine optional filters and bind their values separately.
    def list_transactions(
        self,
        period: str | None = None,
        category_id: int | str | None = None,
        transaction_type: str | None = None,
    ) -> list[sqlite3.Row]:
        conditions = []
        parameters = []

        if period is not None:
            period = validate_period(period)
            conditions.append("substr(transaction_date, 1, 7) = ?")
            parameters.append(period)
        if category_id is not None:
            category_id = normalize_positive_id(category_id, "Category ID")
            conditions.append("category_id = ?")
            parameters.append(category_id)
        if transaction_type is not None:
            transaction_type = normalize_transaction_type(transaction_type)
            conditions.append("type = ?")
            parameters.append(transaction_type)

        query = "SELECT * FROM transactions"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY transaction_date, id"

        with closing(self.connect()) as connection, connection:
            return connection.execute(query, parameters).fetchall()

    # Validate the replacement values before updating a transaction.
    def update_transaction(
        self,
        transaction_id: int | str,
        amount: MoneyInput,
        transaction_date: date | str,
        category_id: int | str,
        transaction_type: str,
        description: str | None = "",
    ) -> bool:
        entry = normalize_transaction(
            amount, transaction_date, category_id, transaction_type, description
        )
        return self.update_entry(transaction_id, entry)

    def update_entry(self, transaction_id: int | str, entry: Transaction) -> bool:
        transaction_id = normalize_positive_id(transaction_id, "Transaction ID")
        with closing(self.connect()) as connection, connection:
            existing = connection.execute(
                "SELECT id FROM transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()
            if existing is None:
                return False

            self._validate_category_type(
                connection, entry.category_id, entry.get_type()
            )
            connection.execute(
                """
                UPDATE transactions
                SET amount = :amount,
                    transaction_date = :transaction_date,
                    category_id = :category_id,
                    type = :type,
                    description = :description
                WHERE id = :id
                """,
                {"id": transaction_id, **entry.to_dict()},
            )
            return True

    # Return whether a transaction was deleted.
    def delete_transaction(self, transaction_id: int | str) -> bool:
        transaction_id = normalize_positive_id(transaction_id, "Transaction ID")

        with closing(self.connect()) as connection, connection:
            cursor = connection.execute(
                "DELETE FROM transactions WHERE id = ?",
                (transaction_id,),
            )
            return cursor.rowcount == 1

    # Save one expense limit per category and month.
    def save_budget(
        self, category_id: int | str, period: str, limit_amount: MoneyInput
    ) -> None:
        category_id = normalize_positive_id(category_id, "Category ID")
        limit_amount = to_storage_amount(validate_budget_limit(limit_amount))
        period = validate_period(period)

        with closing(self.connect()) as connection, connection:
            self._validate_category_type(connection, category_id, "expense")
            connection.execute(
                """
                INSERT INTO budgets (category_id, period, limit_amount)
                VALUES(?, ?, ?)
                ON CONFLICT(category_id, period)
                DO UPDATE SET limit_amount = excluded.limit_amount
                """,
                (category_id, period, limit_amount),
            )

    # Remove a budget using its ID.
    def delete_budget(self, budget_id: int) -> bool:
        budget_id = normalize_positive_id(budget_id, "Budget ID")
        with closing(self.connect()) as connection, connection:
            cursor = connection.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))
            return cursor.rowcount == 1

    # Join budgets with category names and optionally filter by month.
    def list_budgets(self, period: str | None = None) -> list[sqlite3.Row]:
        query = """
            SELECT budgets.id,
                   budgets.category_id,
                   categories.name AS category_name,
                   budgets.period,
                   budgets.limit_amount
            FROM budgets
            JOIN categories ON categories.id = budgets.category_id
        """
        parameters = []
        if period is not None:
            query += " WHERE budgets.period = ?"
            parameters.append(validate_period(period))
        query += " ORDER BY budgets.period, categories.name"

        with closing(self.connect()) as connection, connection:
            return connection.execute(query, parameters).fetchall()
