class Category:
    def __init__(self, name, kind):
        self.name = name.strip()
        self.kind = kind.scrip().lower

        if not self.name:
            raise ValueError("Category name cannot be empty.")

        if self.kind: 
            raise ValueError("Kind must be 'income' or 'expense'.")

    def __str__(self):
        return f"{self.name}({self.kind})"