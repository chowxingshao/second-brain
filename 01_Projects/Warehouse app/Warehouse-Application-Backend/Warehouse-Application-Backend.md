---
created: 2026-11-16
status: active
tags: [warehouse, backend, dotnet]
---

# Warehouse-Application-Backend

[Git repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend) · Source checked at `5a2600d` on 2026-11-16. This ASP.NET Core API is the tenant-aware boundary between the warehouse mobile app, Cloud Verification and legacy SQL Server warehouse tables. It serves document claims, lookups, uploads and history. Related: [[Warehouse app]], [[warehouse_application]], [[Warehouse app - Core Workflows]].

## Read this repository

| Question | Note |
| --- | --- |
| How requests reach the tenant database | [[Warehouse-Application-Backend - Architecture]] |
| How Cloud Verification and token refresh connect | [[Warehouse-Application-Backend - Authentication and Tenant Sessions]] |
| How picking and returns differ | [[Warehouse-Application-Backend Module - Picking]], [[Warehouse-Application-Backend Module - Picking Return]] |
| How stock checks are claimed and completed | [[Warehouse-Application-Backend Module - Stock Check]] |
| How packing comparisons are uploaded | [[Warehouse-Application-Backend Module - Stock Verification]] |
| How movement entries are persisted | [[Warehouse-Application-Backend Module - Stock Movement]] |
| How baseline counts are validated | [[Warehouse-Application-Backend Module - Stock Take]] |
| How stock and document lookups feed the app | [[Warehouse-Application-Backend Module - Utility Lookups]] |

## Stable design

- Each request carries the access token that identifies an in-memory session holding one tenant database credential. A controller constructs a fresh `ApplicationDbContext` for that tenant.
- Controllers delegate SQL work to repositories and services. `BaseController` handles context disposal, response envelopes, model validation and error mapping.
- Main/detail tables model claimable documents. Document numbers and line keys come from the legacy schema; several upload operations update existing rows rather than insert new documents.
- Cloud Verification supplies authentication and tenant selection. The API does not make Flutter call Cloud Verification directly for its warehouse session.

## Where the source lives

[Program and dependency setup](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Program.cs) · [Controllers](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers) · [Repositories](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Repositories) · [Services](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Services) · [EF context](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Context/ApplicationDbContext.cs)
