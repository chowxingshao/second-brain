---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Tickets

Two ticket systems in one module. **Workflow tickets** follow a Super-Admin-designed, multi-stage route
between people and departments (tasks, hand-offs, approvals). **General tickets** are JIRA-style issues
any employee can raise, with type, priority, labels, assignee, collaborators, sub-tasks and links. Staff
raise and work tickets on the web; mobile is a read-only status view.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Department]] · [[GMA Module - Notifications]] · [[GMA Module - Dashboard]] · [[GMA Module - Media]]

Last checked against source: 2026-11-12

## What it does

**Workflow tickets**

| Use case | Who |
| --- | --- |
| Design ticket types (stages, routing), publish, archive | Super-Admin (`Ticket.ManageTypes`) |
| List types I may raise | Any user |
| Raise a ticket from a published type | Users allowed by the type's starter scope |
| Complete my stage (task, assign next handler, attach files) | Current holder |
| Approve or reject an approval stage | Current holder |
| Claim a public department queue | Member of that department |
| Reserve a private department queue for a member | Admin of that department |
| Comment (with files, GIFs, @mentions) | Anyone who can view the ticket |
| Cancel | Initiator or Super-Admin |

**General tickets**

| Use case | Who |
| --- | --- |
| Raise a general ticket (or a sub-task under a parent) | Any user |
| View any general ticket (open team board) | Any user |
| Change status, priority; create sub-tasks | Assignee, collaborators, ticket admins |
| Assign to a person or a department queue; manage collaborators | Assignee, ticket admins |
| Edit title, description, type, labels, attachments; link tickets | Reporter, assignee, ticket admins |
| Claim an unassigned department queue | Member of that department |
| Request cancellation (with reason) | Reporter or assignee |
| Approve or reject a cancellation request; cancel directly | Ticket admins |
| Set department ticket-key prefixes | Super-Admin |

"Ticket admins" means a Super-Admin, or an Admin whose department is the ticket's assigned department.

## Domain rules

**Workflow tickets**

- `TicketType` lifecycle `Draft` → `Published` → `Archived`; only Published types accept tickets. Each
  type has a KEY prefix of 2–8 alphanumerics, giving keys like `QA-1024`.
- `StarterScope`: `AnyUser` or `Departments` (only members of configured departments may raise it).
- Each stage has an `AssigneeRule` (`Initiator`, `SpecificUser`, `Department`, `AssignedEarlier`) and a
  `StageActionType`: `Task` (do the work, optionally or mandatorily attach files), `Assign` (pick the
  next handler, person or department), `Approve` (approve, or reject back to the previous stage, or
  cancel when there is none), `None` (a pass-through that completes instantly).
- Department stages: `AllowClaim = true` opens a public queue every member sees, first to claim owns
  it; `AllowClaim = false` is a private queue only the department's admins see, and one reserves it to
  a member.
- A ticket snapshots its type's stages at raise time, so later type edits never rewrite live tickets.
- `TicketStatus`: `Open`, `Completed`, `Cancelled`. `StageStatus`: `Pending`, `Active`, `Completed`.
  `StageDecision`: `Approved`, `Rejected`.
- Participants have roles `Initiator`, `Assignee`, `Watcher`. Attachments are `StageTemplate`,
  `Submission` or `CommentMedia`.
- Comments support @mentions (added 2026-09-08).

**General tickets**

- `IssueType`: `Bug`, `Task`, `Story`, `Epic`, `SubTask` (the web UI shows Story and Epic as Feature and
  Initiative). `IssuePriority`: `Lowest`, `Low`, `Medium`, `High`, `Highest`.
- Status is a free-form string from a `WorkflowDefinition`; the default set is `New`, `In Progress`,
  `Review`, `Done` ("Testing" was removed 2026-08-05). Any status can move to any other. `IsResolved`
  and `Lifecycle` (`Active`, `Cancelled`) sit on top. A fractional `Rank` orders the board.
- Keys are `{PREFIX}-{n}`. The prefix comes from the handling department: a Super-Admin override in
  ticket settings, else the department code, else a code derived from its name ("Human Resources" →
  `HR`), else the historical fallback `TKT`. The prefix is frozen at creation so quoted keys never change;
  numbering is per prefix and concurrency-safe.
- Assignment: directly to a person, or to a department as a claim queue that any member can claim.
- Sub-tasks: one nesting level, forced type `SubTask`. A cancelled sub-task drops off its parent.
- Links: `Relates`, `Blocks`, `Duplicates`; cross-department; batch linking is atomic.
- Collaborators do the work alongside the assignee: they get status, priority and sub-task rights but
  not assign or manage-collaborator rights. The reporter may be a collaborator.
- Cancellation is reviewed: the reporter or assignee requests it with a reason; a ticket admin approves
  (cancels) or rejects (ticket carries on). An admin calling cancel cancels outright.
- Comment @mentions are stored as user ids, not parsed from text; mentioned users get `ticket.mention`
  (High) instead of the ordinary `ticket.comment`.

**Notifications** (both systems, via `INotificationService`): `ticket.assigned`, `ticket.claimable`,
`ticket.department`, `ticket.status`, `ticket.comment`, `ticket.mention`, `ticket.collaborator`,
`ticket.completed`, `ticket.cancelled`, `ticket.cancel-requested`, `ticket.cancel-rejected`.

**Dashboard**: the `ticket.actionRequired` tile (the caller's work queue) and feed items `ticket.held`
and, for managers, `ticket.approvals` (pending cancellation decisions). Both share
`TicketQueueQueries`. The module has no due date or SLA field.

## API

Base route: `/api/v1/tickets`. All endpoints need authentication; type management needs policy
`Ticket.ManageTypes` (Super-Admin). Other rules are enforced per ticket.

**Ticket types and settings**

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/types` | Super-Admin | All types |
| GET | `/types/{id}` | Super-Admin | Type with stages |
| GET | `/types/startable` | Any user | Published types the caller may raise |
| POST | `/types` | Super-Admin | Create a draft type |
| PUT | `/types/{id}` | Super-Admin | Edit a type |
| POST | `/types/{id}/publish` · `/archive` | Super-Admin | Lifecycle |
| GET | `/settings/prefixes` | Super-Admin | Each department's effective key prefix, ticket count, next key |
| PUT | `/settings/prefixes/{departmentId}` | Super-Admin | Set or clear a prefix override (affects new tickets only) |

**Workflow tickets**

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/` | Any user | Scoped list: `scope=involved\|mine\|assigned\|department\|all`, filters, cursor or page |
| GET | `/{id}` | Viewer | Stages, activity, comments, attachments |
| POST | `/` | Allowed starter | Raise: `{ ticketTypeId, title?, description? }` |
| POST | `/{id}/stages/{stageId}/complete` | Holder | Multipart: `note?`, next assignee user or department, `files` |
| POST | `/{id}/stages/{stageId}/approve` · `/reject` | Holder | Decide an approval stage |
| POST | `/{id}/stages/{stageId}/claim` | Department member | Claim a public queue |
| POST | `/{id}/stages/{stageId}/reserve` | Department admin | Give a private queue to a member |
| POST | `/{id}/comments` | Viewer | Multipart comment with files |
| POST | `/{id}/cancel` | Initiator, Super-Admin | Cancel |

**General tickets**

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/general` | Any user | `scope=all\|mine\|assigned\|reported\|unassigned`, labels, `parentId`, filters, sort, cursor or page |
| GET | `/general/labels` | Any user | Distinct labels in use (picker suggestions) |
| GET | `/general/cancellations` | Ticket admins | Cancellation requests the caller can decide |
| POST | `/general` | Any user | Raise (type, priority, title, description, assignee, labels, `parentTicketId?`) |
| GET | `/general/{id}` | Any user | Detail with activity, comments, attachments, labels, links, parent, sub-tasks |
| PATCH | `/general/{id}` | Per capability | Partial update |
| POST | `/general/{id}/transition` | Work side | Change status |
| POST | `/general/{id}/move` | Work side | Board drag: status plus rank |
| PUT | `/general/{id}/labels` | Content editors | Replace labels |
| POST | `/general/{id}/assign` | Assignee, admins | `{ userId? \| departmentId? }`, null clears |
| POST | `/general/{id}/claim` | Department member | Claim the queue |
| POST · DELETE | `/general/{id}/collaborators[/{userId}]` | Assignee, admins | Manage collaborators |
| POST · DELETE | `/general/{id}/links[/{linkId}]` | Content editors | Link (single or batch `targets`) or unlink |
| POST · DELETE | `/general/{id}/attachments[/{mediaId}]` | Content editors | Ticket-level files |
| POST | `/general/{id}/comments` | Any user | Multipart: `body`, `files`, repeated `mentionUserIds` |
| POST | `/general/{id}/cancel` | Reporter, assignee, admins | Request cancellation, or cancel outright as admin |
| POST | `/general/{id}/cancellation/approve` · `/reject` | Ticket admins | Decide a request |

List conventions (added 2026-08-08): `?field.in=`, `.nin`, `.isnull`, `.notnull`; repeated bare params
are an OR-set; dates are sent as naive local times (no UTC offset); `?sort=priority` and `?sort=type`
sort by meaning; `?page=N` gives full sorting and totals, cursor mode does not; `?q=` searches title,
key and description.

## Data

Schema `ticket` (renamed from `tickets` on 2026-08-29).

| Table group | Tables |
| --- | --- |
| Workflow types | `ticket_types`, `ticket_type_stages` |
| Workflow tickets | `tickets`, `ticket_stages`, `ticket_activities`, `ticket_comments`, `ticket_comment_mentions`, `ticket_attachments`, `ticket_participants`, `ticket_departments` |
| General tickets | `general_tickets`, `general_ticket_comments`, `general_ticket_comment_mentions`, `general_ticket_attachments`, `general_ticket_activities`, `general_ticket_labels`, `general_ticket_collaborators`, `general_ticket_links` |
| Settings | `department_ticket_settings` (unique `Prefix`, 2–8 characters) |

Notable `general_tickets` columns: `Number`, `KeyPrefix` (unique with `Number`), `DisplayKey`, `Type`,
`Priority`, `Status`, `IsResolved`, `Lifecycle`, `Rank`, `ReporterUserId`, `AssigneeUserId`,
`AssigneeDepartmentId`, `ParentTicketId`, and the cancellation request fields. Ticket attachments use
media category `TicketAttachment` (images and documents, 25 MB). Description search is a `LIKE` scan
over up to 8000 characters, the stated scaling limit.

## Mobile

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
- 2026-07-28: workflow engine created. 2026-07-29: general tickets.
- 2026-08-05: flexible assignment, sub-tasks, links, collaborators, "Testing" status removed.
- 2026-08-07: collaborators get work-side rights; fix so collaborators are actually notified.
- 2026-08-08: shared search and filter operators, search indexes.
- 2026-08-10: general-ticket @mentions, richer link rows, batch linking.
- 2026-09-08: @mentions and images in workflow comments.
- Not in the changelog but present in source: reviewed cancellation for general tickets and
  per-department key prefixes with a Super-Admin settings page.

## Open questions

- Tickets has no section in `04-modules.md` or `05-api-reference.md`, and `01-overview.md` does not
  list it. Everything here comes from the changelog and source.
- The 2026-08-05 changelog says only the reporter or a Super-Admin can cancel a general ticket. Source
  now makes cancellation a request reviewed by the department admin; that change has no changelog
  entry.
- The 2026-07-29 changelog says the key prefix is `TKT` from config `Tickets:GeneralTicketPrefix`.
  Source now derives the prefix from the handling department, with `TKT` as a hard-coded fallback; no
  read of that config key was found. The change to department prefixes has no changelog entry.
- The 2026-07-28 changelog lists `GET /types` and `GET /types/{id}` as open to any user. Source
  requires `Ticket.ManageTypes`.
- The mobile doc notes the `unassigned` general scope is not wired on mobile.

## Source docs

- `gma-api/docs/CHANGELOG.md` — 2026-07-28, 2026-07-29, 2026-08-05, 2026-08-07, 2026-08-08, 2026-08-10, 2026-08-29 entries; dashboard entries for ticket tiles
- `gma-api/docs/04-modules.md` — Dashboard section (ticket tile and feed providers)
- `gma-api/src/Modules/GMA.Modules.Ticket/` — `Domain/Enums.cs`, `Domain/GeneralTicketEnums.cs`, `Domain/GeneralTicket.cs`, `Domain/WorkflowDefinition.cs`, `Features/`, `TicketPolicies.cs`
- `gma_mobile/docs/features/ticket.md` — mobile slice
