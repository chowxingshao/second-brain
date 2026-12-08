---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/api-codegen.md
---

> [!info] Mirrored from [docs/api-codegen.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/api-codegen.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# API code generation (Orval)

The module screens call cloudverification-api through a client that Orval generates from the API's Swagger.

## The pipeline

1. **The API documents itself.** Every action declares `ApiResponseDto<T>` and has the operationId `{Controller}_{Action}` (cloudverification-api, `SwaggerContractTests`).
2. **`pnpm api:pull`** saves that document as `openapi/cloudverification-api.json`, with the `/api` prefix removed from every path (the client's `baseURL` is already `/api`). It reads `https://localhost:7287/swagger/v1/swagger.json` by default, another URL, or a file. Without a running API, export a file from the API repo: `SWAGGER_OUT=<file> dotnet test tests/CloudVerification.Api.Tests -c Release --filter SwaggerContractTests`, then `pnpm api:pull <file>`.
3. **`pnpm codegen:api`** writes `src/api/generated/`: `endpoints/<tag>/<tag>.ts` (functions and hooks), `model/` (types) and `zod/` (schemas). Only the module tags listed in `orval.config.ts` are generated.
4. **Commit the snapshot and the generated files together.** CI regenerates and fails when `src/api/generated` differs from the commit.

Never edit `src/api/generated` or the snapshot by hand. `src/test/openapi-snapshot.guard.test.ts` checks that the snapshot is stripped, named and typed.

## Names

The operationId `Application_GetPaged` becomes:

| What                       | Name                                                                                   |
| -------------------------- | -------------------------------------------------------------------------------------- |
| Function                   | `applicationGetPaged(params, options?, signal?)`                                       |
| Query params type          | `ApplicationGetPagedParams`                                                            |
| Response schema (envelope) | `ApplicationGetPagedResponse` (zod)                                                    |
| Body schema                | `ApplicationCreateBody`, with limits such as `applicationCreateBodyApplicationNameMax` |
| DTO types                  | `ApplicationReadDto`, `ApplicationCreateDto` (model)                                   |

## How features use it

The mutator (`src/core/api/mutator.ts`) sends every call through the shared `http` instance (auth refresh, request ids, AppError, toasts, logging). Its return type is the envelope's `data` (`EnvelopeData<T>`), because the interceptors unwrap it. It also spells out lists of objects in query strings (`Filters[0].field=Status`), which is how ASP.NET binds them.

Features call the **generated functions** and keep their own hooks:

```ts
import { applicationGetPaged } from '@/api/generated/endpoints/application/application';
import { ApplicationGetPagedResponse } from '@/api/generated/zod/application/application.zod';
import { type PagedQuery, parseData, toPaged } from '@/core/api';

export async function listApplications(query: PagedQuery, signal?: AbortSignal) {
  const data = await applicationGetPaged(query, undefined, signal);
  return toPaged(parseData(ApplicationGetPagedResponse, data), toApplication);
}
```

- `parseData` checks `data` against the generated envelope schema (rule 6: Zod at the boundary).
- Swagger marks every DTO field optional and nullable, so each feature maps a DTO to a view type with the fields the UI needs non-null (`toApplication`). A renamed API field then fails `pnpm typecheck` in that mapper.
- **Dates.** The API sends `DateTime` values without an offset (`2026-12-31T00:00:00`, sometimes with seven fractional digits). `orval.config.ts` sets `dateTimeOptions: { offset: true, local: true }`, so the generated schemas accept them. Read them with `new Date(value)` or the `@/lib/format` formatters, which treat them as local time, as the API means them. Send dates the same way (`${formatISODate(day)}T23:59:59`), never with `toISOString()`, which shifts them to UTC.
- **GUIDs.** The API's ids are .NET `Guid`s, and not all are RFC 9562 UUIDs: EF Core's sequential GUIDs (new staff ids) write clock ticks over the variant bits, which `zod.uuid()` refuses. `orval.config.ts` gives the Zod output an input `transformer` that turns `format: uuid` into an 8-4-4-4-12 hex `pattern`, so the schemas check the shape only. The mock API gives new staff such ids, and `STAFF_IDS.nadia` is one.
- Form schemas take their field limits from the generated body schemas where the API states them.
- The generated React Query hooks exist, but features use their own (`hooks/`), with their own query keys and `keepPreviousData`.
- Sign-in and passwords are not generated: they are hand-written in `src/core/auth` and `src/features/account`, because their 401s are answers, not expired sessions.
