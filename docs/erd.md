```mermaid
erDiagram
    CATEGORIES ||--o{ TRANSACTIONS : classifies
    CATEGORIES ||--o{ BUDGETS : limits

    CATEGORIES {
        int id PK
        string name
        string kind
    }

    TRANSACTIONS {
        int id PK
        float amount
        string transaction_date
        int category_id FK
        string type
        string description
    }

    BUDGETS {
        int id PK
        int category_id FK
        string period
        float limit_amount
    }
```
