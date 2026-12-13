class Category:
    def __init__(self, name: str, kind: str) -> None:
        if not isinstance(name, str):
            raise TypeError("Category name must be a string.")

        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Category name cannot be empty.")

        if not isinstance(kind, str):
            raise TypeError("Category kind must be a string.")

        normalized_kind = kind.strip().lower()
        if normalized_kind not in {"income", "expense"}:
            raise ValueError("Kind must be 'income' or 'expense'.")

        self.name = normalized_name
        self.kind = normalized_kind

    def __str__(self) -> str:
        return f"{self.name}({self.kind})"
