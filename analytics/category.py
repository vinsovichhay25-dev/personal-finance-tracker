""" Veng Kimsang """


# Group transactions by name and type.
class Category:
    def __init__(self, name: str, kind: str) -> None:
        self.name = name
        self.kind = kind

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, name: str) -> None:
        if not isinstance(name, str):
            raise TypeError("Category name must be a string.")

        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Category name cannot be empty.")

        self._name = normalized_name

    @property
    def kind(self) -> str:
        return self._kind

    @kind.setter
    def kind(self, kind: str) -> None:
        if not isinstance(kind, str):
            raise TypeError("Category kind must be a string.")

        normalized_kind = kind.strip().lower()
        if normalized_kind not in {"income", "expense"}:
            raise ValueError("Kind must be 'income' or 'expense'.")

        self._kind = normalized_kind

    # Display the category name with its type.
    def __str__(self) -> str:
        return f"{self.name}({self.kind})"
