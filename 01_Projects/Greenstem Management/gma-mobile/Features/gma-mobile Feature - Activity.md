---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Activity

The `gma-mobile` side of the Activity module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Activity]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Activity]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Activity]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/activity`.

- **Screens**:
  - `ActivityScreen`: the feed with a Mine/Team toggle (same endpoint with or without `scope=mine`), cursor-paginated.
  - `ActivityFormScreen`: log or edit one entry.
  - `ActivityBulkScreen`: paste a whole day; `activity_bulk_parser.dart` turns the text into rows for review.
  - `ActivityAnalyticsScreen`: charts for any user (volume strip, status split bar, ranking lists).
  - `ActivityReportScreen`: Admin and Super-Admin.
  - `ActivityCustomerNamesScreen`: Super-Admin dedupe and merge tool, with alias rows.
- **Role gating**: reads `currentUserProvider` to show the report and customer-name screens only to the right roles. The client must not build a department filter for non-Super-Admins; the server ignores it anyway.
- **Data model notes**: analytics never name people who logged nothing; only the report does. The same stat shape is reused for top customers and top internal projects.
- **Naming**: `activity_ranking_list.dart` ranks people or customers by entry count inside this feature. It is unrelated to any attendance leaderboard and to Engagement.
- **Offline/caching**: none.

## Status and gaps

Implemented on both backend and mobile.

## Open questions

- **Feed visibility changed without a changelog entry.** The 2026-08-26 changelog says "everyone can read the whole feed". The current source (`ActivityScope.cs`) and the mobile doc say non-Super-Admins see only their own department. When and why this changed is not recorded.

## Source docs

- [docs/features/activity.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/activity.md) — mobile slice, screens, RBAC tiers
- [lib/core/network/api_endpoints.dart](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/lib/core/network/api_endpoints.dart) — `/activities` routes used by the app
