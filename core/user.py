from core.transaction import Transaction
from core.exceptions import (
    TransactionNotFoundError,
    InvalidTransactionError
)

class User:
    default_username = "Guest"
    
    def __init__(self, username):
        self.username = username
        self._transactions = []
        
    def add_transaction(self, transaction):
        if not isinstance(transaction, Transaction):
            raise InvalidTransactionError("Invalid transaction object.")

        self._transactions.append(transaction)    
            
    def remove_transaction(self, transaction):
        if transaction not in self._transactions:
            raise TransactionNotFoundError("Transaction not found.")
        
        self._transactions.remove(transaction)
        
    def get_transactions(self):
        return self._transactions.copy()
    
    def get_total_income(self):
        return sum (
            transaction.amount
            for transaction in self._transactions
            if transaction.get_type() == "Income"
        )
    
    def get_total_expenses(self):
        return sum(
            transaction.amount
            for transaction in self._transactions
            if transaction.get_type() == "Expense"
        )
    
    def get_balance(self):
        return self.get_total_income() - self.get_total_expenses()
    
    @classmethod
    def get_default_username(cls):
        return cls.default_username
    
    @staticmethod
    def is_valid_username(username):
        return isinstance(username, str) and bool(username.strip())
    
    @property
    def username(self):
        return self._username
    
    @username.setter
    def username(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Username cannot be empty.")
        
        self._username = value.strip()