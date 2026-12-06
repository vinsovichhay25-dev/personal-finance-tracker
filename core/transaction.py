import math
from abc import ABC, abstractmethod
from datetime import date

class Transaction(ABC):
    def __init__(self, amount, category, description, transaction_date):
        self.amount = amount
        self.category = category
        self.description = description
        self.transaction_date = transaction_date  
                  
    def __str__(self):
        return (
            f"{self.get_type()}: ${self.amount:.2f} | "
            f"Category: {self.category} | "
            f"Date: {self.transaction_date}"
        )
        
    def to_dict(self):
        return {
            "type": self.get_type(),
            "amount": self.amount,
            "category": self.category,
            "description": self.description,
            "transaction_date": self.transaction_date.isoformat()
        }
        
    @property
    def amount(self):
        return self._amount
    
    @amount.setter
    def amount(self, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Amount must be a number.")

        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Amount must be finite and greater than zero.")

        if value <= 0:
            raise ValueError("Amount must be greater than zero.")
        
        self._amount = value
        
    @property
    def category(self):
        return self._category

    @category.setter
    def category(self, value):
        if not value:
            raise ValueError("Category cannot be empty.")
        
        self._category = value
        
    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value 
            
    @property
    def transaction_date(self):
        return self._transaction_date

    @transaction_date.setter
    def transaction_date(self, value):
        if not isinstance(value, date):
            raise TypeError("Transaction date must be a date object.")

        self._transaction_date = value
        
    @abstractmethod
    def get_type(self):
        pass
    

class Income(Transaction):
    def get_type(self):
        return "Income"
    
class Expense(Transaction):
    def get_type(self):
        return "Expense"    