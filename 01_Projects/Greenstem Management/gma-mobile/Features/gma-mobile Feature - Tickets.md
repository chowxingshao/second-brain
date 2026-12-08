---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Tickets

The `gma-mobile` side of the Tickets module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Tickets]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Tickets]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Tickets]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/ticket`, deliberately **read-only**.

- `TicketsScreen` switches between `WorkflowTicketsTab` and `GeneralTicketsTab`; rows open
  `TicketDetailScreen` or `GeneralTicketDetailScreen`. Both details embed comments.
- Endpoints used: `GET /tickets`, `GET /tickets/{id}`, `GET /tickets/general`,
  `GET /tickets/general/{id}`, all with `scope` and `search`.
- Scope tokens pass straight through: workflow `involved` (default), `mine`, `assigned`, `department`,
  `all`; general `all` (default), `mine`, `assigned`, `reported`. The broad scopes show only for
  `canViewAllTickets` (Super-Admin).
- A holder or assignee label falls back to a department name when a queue is unclaimed.
- Comment attachments show as a count only; no download.
- No create, comment, approve or assign actions; those happen on the web.

## Status and gaps

- Implemented on the API; mobile is view-only.

## Open questions

- The mobile doc notes the `unassigned` general scope is not wired on mobile.

## Source docs

- [docs/features/ticket.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/ticket.md) — mobile slice
