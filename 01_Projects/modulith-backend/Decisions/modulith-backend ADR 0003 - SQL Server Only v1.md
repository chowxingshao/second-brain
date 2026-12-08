---
created: 2026-12-08
synced: 2026-12-08
tags: [modulith-backend, mirror]
status: mirror
source: https://github.com/jackyjiale-oss/modulith-backend/blob/117d6b14bdc6de0e5aa362598cc76e3eadef7a83/docs/adr/0003-sql-server-only-v1.md
---

> [!info] Mirrored from [docs/adr/0003-sql-server-only-v1.md](https://github.com/jackyjiale-oss/modulith-backend/blob/117d6b14bdc6de0e5aa362598cc76e3eadef7a83/docs/adr/0003-sql-server-only-v1.md) at `117d6b1`. Edit the repo, not this note; the next sync overwrites it. Back to [[modulith-backend]].

# 0003. SQL Server only for v1

- Status: Accepted
- Date: 2026-10-07
- Deciders: Lee Jia Le

## Context
The blueprint offered a switch between SQL Server and PostgreSQL. EF Core migrations are provider-specific, so two providers mean two migration sets per module. Dapper read models use provider-specific SQL, and the blueprint's schema already relies on SQL Server-only types and features (`DATETIME2`, `ROWVERSION`, `ISJSON`). Supporting both would double the work for every module and every test run (blueprint review, D2).

## Options considered
1. SQL Server and PostgreSQL behind a provider switch — widest reach; but two migration sets per module, two SQL dialects for Dapper, and a doubled integration-test matrix.
2. SQL Server only for v1 — one migration set, one SQL dialect, one test container; excludes teams that need PostgreSQL until it is added.
3. PostgreSQL only — open source and cross-platform; but it does not match the SQL Server and IIS hosting this template targets first.

## Decision
We chose option 2. v1 targets SQL Server only. PostgreSQL becomes a post-v1 switch, decided separately.

## Consequences
- Positive: one migration set per module, one SQL dialect, a single Testcontainers image, and SQL Server types usable without abstraction.
- Negative / trade-offs accepted: teams that need PostgreSQL cannot use v1 as is.
- Follow-up actions: revisit when PostgreSQL is added; sequential GUID ordering (ADR 0004) and `datetime2(3)` choices are SQL Server-specific and must be re-evaluated then.
