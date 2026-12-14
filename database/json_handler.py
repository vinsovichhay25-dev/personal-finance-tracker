import json
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

from analytics.budget import validate_budget_limit, validate_period
from analytics.category import Category
from core.money import to_storage_amount
from database.db_manager import (
    DatabaseManager,
    _normalize_positive_id,
    _normalize_transaction,
)


# Move tracker data between SQLite and JSON backups.
class JSONHandler:
    def __init__(self, database_manager: DatabaseManager) -> None:
        if not isinstance(database_manager, DatabaseManager):
            raise TypeError("database_manager must be a DatabaseManager.")

        self.database_manager = database_manager

    # Collect categories, transactions, and budgets in one backup.
    def backup_data(self) -> dict:
        backup = {
            "version": 1,
            "categories": [
                dict(row) for row in self.database_manager.list_categories()
            ],
            "transactions": [
                dict(row) for row in self.database_manager.list_transactions()
            ],
            "budgets": [
                {
                    "id": row["id"],
                    "category_id": row["category_id"],
                    "period": row["period"],
                    "limit_amount": row["limit_amount"],
                }
                for row in self.database_manager.list_budgets()
            ],
        }

        # Check older data before replacing a usable backup.
        self._validate_backup(backup)
        return backup

    # Protect the live database from accidental overwrites.
    def export_to_json(self, file_path: str | Path) -> Path:
        path = Path(file_path)
        database_path = Path(self.database_manager.db_path)
        if path.resolve() == database_path.resolve() or (
            path.exists() and path.samefile(database_path)
        ):
            raise ValueError("Cannot overwrite the active database with a backup.")
        path.parent.mkdir(parents=True, exist_ok=True)
        backup = self.backup_data()
        backup_file = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        )
        temporary_path = Path(backup_file.name)
        # Write a temporary file before replacing the previous backup.
        try:
            with backup_file:
                json.dump(
                    backup, backup_file, ensure_ascii=False, indent=2, allow_nan=False
                )
                backup_file.write("\n")
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)

        return path

    # Read a saved backup from disk.
    def restore_from_json(self, file_path: str | Path) -> dict[str, int]:
        """Replace all current database records with the contents of a backup."""
        with Path(file_path).open("r", encoding="utf-8") as backup_file:
            backup = json.load(backup_file, parse_float=Decimal)
        return self.restore_data(backup)

    # Validate all records before replacing them in one transaction.
    def restore_data(self, backup: dict) -> dict[str, int]:
        categories, transactions, budgets = self._validate_backup(backup)

        with closing(self.database_manager.connect()) as connection, connection:
            connection.execute("DELETE FROM transactions")
            connection.execute("DELETE FROM budgets")
            connection.execute("DELETE FROM categories")

            connection.executemany(
                "INSERT INTO categories (id, name, kind) VALUES (?, ?, ?)",
                categories,
            )
            connection.executemany(
                """
                INSERT INTO transactions
                    (id, amount, transaction_date, category_id, type, description)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                transactions,
            )
            connection.executemany(
                """
                INSERT INTO budgets (id, category_id, period, limit_amount)
                VALUES (?, ?, ?, ?)
                """,
                budgets,
            )

        return {
            "categories": len(categories),
            "transactions": len(transactions),
            "budgets": len(budgets),
        }

    # Check the backup version and required record lists.
    @staticmethod
    def _validate_backup(backup):
        if not isinstance(backup, dict):
            raise ValueError("JSON backup must contain an object.")
        version = backup.get("version")
        if type(version) is not int or version != 1:
            raise ValueError("Unsupported or missing JSON backup version.")

        categories_data = backup.get("categories")
        transactions_data = backup.get("transactions")
        budgets_data = backup.get("budgets")
        if not all(
            isinstance(records, list)
            for records in (categories_data, transactions_data, budgets_data)
        ):
            raise ValueError(
                "JSON backup must contain categories, transactions, and budgets lists."
            )

        # Track category names, IDs, and types for later checks.
        categories = []
        category_kinds = {}
        category_names = set()
        for record in categories_data:
            if not isinstance(record, dict):
                raise ValueError("Each category backup entry must be an object.")

            category_id = _normalize_positive_id(
                record.get("id"), "Category ID"
            )
            category = Category(record.get("name"), record.get("kind"))
            if category_id in category_kinds or category.name in category_names:
                raise ValueError("JSON backup contains duplicate categories.")

            category_kinds[category_id] = category.kind
            category_names.add(category.name)
            categories.append((category_id, category.name, category.kind))

        # Validate each transaction against its category.
        transactions = []
        transaction_ids = set()
        for record in transactions_data:
            if not isinstance(record, dict):
                raise ValueError("Each transaction backup entry must be an object.")

            transaction_id = _normalize_positive_id(
                record.get("id"), "Transaction ID"
            )
            if transaction_id in transaction_ids:
                raise ValueError("JSON backup contains duplicate transaction IDs.")
            transaction_ids.add(transaction_id)

            values = _normalize_transaction(
                record.get("amount"),
                record.get("transaction_date"),
                record.get("category_id"),
                record.get("type"),
                record.get("description", ""),
            )
            if category_kinds.get(values.category_id) != values.transaction_type:
                raise ValueError(
                    "Transaction category must exist and match its type."
                )

            transactions.append((transaction_id, *values))

        # Reject duplicate limits and budgets for non-expense categories.
        budgets = []
        budget_ids = set()
        budget_keys = set()
        for record in budgets_data:
            if not isinstance(record, dict):
                raise ValueError("Each budget backup entry must be an object.")

            budget_id = _normalize_positive_id(record.get("id"), "Budget ID")
            if budget_id in budget_ids:
                raise ValueError("JSON backup contains duplicate budget IDs.")
            budget_ids.add(budget_id)

            category_id = _normalize_positive_id(
                record.get("category_id"), "Category ID"
            )
            if category_kinds.get(category_id) != "expense":
                raise ValueError("Budget category must be an expense category.")

            period = validate_period(record.get("period"))
            limit_amount = to_storage_amount(
                validate_budget_limit(record.get("limit_amount"))
            )
            budget_key = (category_id, period)
            if budget_key in budget_keys:
                raise ValueError("JSON backup contains duplicate category budgets.")
            budget_keys.add(budget_key)
            budgets.append((budget_id, category_id, period, limit_amount))

        return categories, transactions, budgets
