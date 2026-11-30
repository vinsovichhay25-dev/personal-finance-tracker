import sqlite3
from pathlib import Path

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
        with self.connect() as connection:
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
                    date TEXT NOT NULL,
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
    def add_category(self, name, kind):
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO categories (name, kind) VALUES (?, ?)",
                (name, kind),
            )
            return cursor.lastrowid
    def list_categories(self):
        with self.connect() as connection:
            return connection.execute(
                "SELECT id, name, kind FROM categories ORDER BY name"
            ).fetchall()
    def save_budget(self, category_id, period, limit_amount):
        limit_amount = float(limit_amount)

        if limit_amount <= 0:
            raise ValueError(" Butdet limit must be positive.")

        if len(period) !=7 or period[4] != "-":
            raise ValueError(" Period must look like 2026-11.")

        with self.connect() as connection:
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
        with self.connect() as connection:
            if period:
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