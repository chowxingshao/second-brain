---
created: 2026-11-12
tags: [gma, gma-api, module]
---

# gma-api Module - Engagement

Engagement was a planned module for leaderboards and gamification: points and ranks derived from what employees do in other modules. It never got past a placeholder, and the placeholder was removed from the API on 2026-10-22. Several docs still describe it as scaffolded; as of 2026-11-11 nothing of it exists in source.

Related: [[Greenstem Management]] · [[gma-api - Architecture]] · [[gma-api Module - Leave]] · [[gma-api Module - Moments]] · [[gma-api Module - Activity]] · [[GMA - Decisions]] · [[gma-api]]

Last checked against source: 2026-11-12

## What it does

Nothing today. There are no use cases, endpoints, tables or screens.

The intended design, from `04-modules.md`:

| Planned use case | Who |
| --- | --- |
| View the leaderboard | Any signed-in user |
| View my own points and rank | Any signed-in user |
| Recompute the projections | Admin |

## Domain rules

None documented beyond the intended approach:

- Engagement would **consume domain events** from other modules (examples given: `LeaveRequestApproved`, a Moments "posted" event) and keep **read-model projections** up to date.
- It would expose query-only endpoints.
- Other modules would not need to know it exists. This is the use case the post-commit domain-event dispatch in the shared kernel was meant to serve.

No point values, ranking rules or time windows were ever written down.

## API

None. The placeholder was `GET /api/v1/engagement/ping`, anonymous, returning `{ "module": "Engagement", "status": "scaffolded" }`. It was removed on 2026-10-22.

## Data

None. The docs reserved a schema name, `engagement`, but the module never had a `DbContext`, migration or table.

## Mobile

None. `gma-mobile` has no engagement feature folder and no feature doc. Its 23 feature slices do not include one.

## Status and gaps

- **Removed.** The 2026-10-22 changelog entry records "removed the scaffolded Engagement module" and its ping route, noting it never had a schema, endpoints or data and nothing depended on it.
- **Confirmed in source (2026-11-11):** there is no `GMA.Modules.Engagement` folder anywhere under `gma-api/src`, no reference to "Engagement" in any `.cs` or `.csproj` file, and it is not in the module list in `src/GMA.Api/ApplicationModules.cs`.
- If leaderboards are wanted later, the design notes above are the only starting point. Activity (the daily work log) already produces per-person counts and could be a data source; that idea is not in any doc.

## Open questions

- **Stale docs.** These still describe Engagement as a live scaffold and should be updated or the section removed:
  - `gma-api/docs/01-overview.md` (feature module table: "Scaffolded"),
  - `gma-api/docs/02-architecture.md` (architecture diagram lists Engagement),
  - `gma-api/docs/04-modules.md` (intro says all modules are implemented except Engagement; "Scaffolded modules" section; status table row with schema `engagement`),
  - `gma-api/docs/05-api-reference.md` ("Scaffolded modules" section with the ping route).
- **Hub note.** [[Greenstem Management]] lists Engagement as "Leaderboards. Scaffolded only". That came from the stale docs; per the changelog and source it is removed.
- **Is it still wanted?** No doc says whether leaderboards were dropped as a product idea or only the empty scaffold was cleared out. Worth recording the decision in [[GMA - Decisions]].

## Source docs

- `gma-api/docs/04-modules.md` — "Scaffolded modules → Engagement" (intended design) and the module status table
- `gma-api/docs/05-api-reference.md` — "Scaffolded modules" (the old ping route)
- `gma-api/docs/01-overview.md` — feature module table
- `gma-api/docs/CHANGELOG.md` — 2026-10-22 entry recording the removal
- `gma-api/src/GMA.Api/ApplicationModules.cs` — current module list (no Engagement)
