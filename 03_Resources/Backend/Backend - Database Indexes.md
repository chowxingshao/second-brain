---
created: 2026-12-02
tags: [resource, backend, database, ef-core, sql]
status: reference
---

# Backend - Database Indexes

An index is a separate, ordered data structure that lets the database find rows without scanning the whole table. It works like the index at the back of a textbook: look up the topic, jump to the page.

Related: [[Backend]] · [[EF Core Migrations]] · [[Query Execution Plans]]

## Without an index

A `Users` table holds one million rows.

```sql
SELECT * FROM Users
WHERE Email = 'john@gmail.com';
```

With no suitable index the database runs a **full table scan**: it checks every row, and keeps going after the match because another row could also match.

```mermaid
flowchart TD
    A[Execute query] --> B[Check Alice]
    B --> C[Check Ben]
    C --> D[Check Chris]
    D --> E[Check David]
    E --> F[Check John - match]
    F --> G[Continue scanning remaining rows]
```

## With an index

```sql
CREATE INDEX IX_Users_Email
ON Users (Email);
```

The database now keeps an ordered lookup structure of `Email` values, each pointing to its row. Relational databases usually build it as a B-tree or B+ tree.

```mermaid
flowchart TD
    A[Search email] --> B[A-I]
    A --> C[J-Z]
    B --> D[Alice]
    B --> E[Chris]
    C --> F[John]
    C --> G[Kevin]
    F --> H[Matching user record]
    classDef match fill:#dcfce7,stroke:#16a34a,color:#14532d
    class C,F,H match
```

The tree lets the search skip whole branches that cannot hold the value (simplified).

## Why it is faster

| Search method | Comparisons for 1 million rows (theory) |
|---|---:|
| Sequential scan, worst case | 1,000,000 |
| Balanced binary tree lookup | About 20 |

This shows logarithmic search (log₂ 1,000,000 ≈ 20), not a benchmark. A real B-tree is wider and shallower than a binary tree, and actual speed depends on the execution plan, caching, disk reads and how many rows match.

## Types of index

| Index type | Purpose |
|---|---|
| Primary key | Find a row by its primary key |
| Unique | Enforce that values are unique (NULL handling differs by database) |
| Single-column | Speed up searches on one column |
| Composite | Speed up searches on several columns together |
| Clustered | Store the table's rows in index-key order, where supported (SQL Server: one per table) |
| Non-clustered | Keep a separate lookup structure that points to the rows |
| Filtered / partial | Index only rows matching a condition, such as `WHERE IsActive = 1` |
| Full-text | Speed up word and phrase searches in text |

### Composite index and column order

```sql
CREATE INDEX IX_Orders_CompanyId_Status
ON Orders (CompanyId, Status);
```

Helps queries such as:

```sql
SELECT * FROM Orders
WHERE CompanyId = 10
  AND Status = 'Pending';
```

**Column order matters.** A B-tree on `(CompanyId, Status)` is sorted by `CompanyId` first, so it serves `CompanyId` alone well and `Status` alone poorly. Put the column that is always filtered on first.

## The cost of indexes

| Operation | Effect |
|---|---|
| SELECT | Faster when a suitable index is used |
| INSERT | Slower: every index must be updated |
| UPDATE | Slower when an indexed value changes |
| DELETE | Slower: every index must be updated |
| Storage | Each index takes extra space |

Indexing every column slows every write and wastes space. Too many indexes can make the whole database slower.

## When to add one

Columns that appear often in:

- `WHERE` conditions
- `JOIN` conditions
- `ORDER BY` clauses
- Foreign key lookups
- Business identifiers people search by (codes, emails, document numbers)

In a centralised multi-tenant backend, `TenantId`, `CompanyId`, `UserId` and `ProductId` are likely candidates, usually as the first column of a composite index. Check the existing indexes and the execution plan before adding one.

## EF Core

Configure indexes in the entity's `IEntityTypeConfiguration<T>`.

```csharp
// Single column
builder.HasIndex(x => x.Email);

// Unique
builder.HasIndex(x => x.Email)
       .IsUnique();

// Composite
builder.HasIndex(x => new { x.TenantId, x.ProductId });

// Filtered (SQL Server syntax)
builder.HasIndex(x => x.UserId)
       .HasFilter("[IsActive] = 1");
```

Then generate and apply a migration:

```bash
dotnet ef migrations add AddIndexes
dotnet ef database update
```

## Seen in my projects

- [[modulith-backend Module - Audit]]: four composite indexes on `AuditTrails`, each matched to one query (list, history of one record, changes by one user, one change set).
- [[gma-api Module - Leave]]: composite indexes `(EmployeeId, CreatedOn)` and `(Status, CreatedOn)` to filter and then sort by date.
- [[gma-api Module - Attendance]]: a filtered index for the "does this user have an open session?" check.
- [[gma-api Module - Chat]] and [[GMA - Chat End-to-End Encryption]]: filtered unique indexes that enforce business rules in the database (one direct chat per pair of users, one active device per bucket).
- [[gma-api Module - Notifications]]: a unique index on `dedup_keys` drops duplicate notifications.

## Key takeaway

An ordinary index never changes which rows a query returns, only how fast the database finds them. A unique index also enforces a rule on the data. Design indexes from the queries the app actually runs, not by indexing every column.
