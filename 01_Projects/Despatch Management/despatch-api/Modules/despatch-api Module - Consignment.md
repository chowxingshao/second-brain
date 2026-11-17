---
created: 2026-11-17
tags: [despatch, despatch-api, module, consignment]
status: active
---

# despatch-api Module - Consignment

A consignment is one delivery to one customer. Dispatchers **reserve** it on the phone, **collect** it at the warehouse, **start** it (which builds a Google route and a customer tracking link), and **complete** it with up to five proof photos. The operations website creates, edits and lists consignments and assigns return consignments to a dispatcher. Consignment lines (stock and quantity) live in `ConsignmentDetail`. Read endpoints join consignment, lines, customer and dispatcher into one "full details" shape.

Related: [[despatch-api]] · [[despatch-api Module - Route]] · [[despatch-api Module - Dispatcher]] · [[despatch-api - Data Model]] · [[despatch-mobile - Delivery Workflow]] · [[despatch-web - Operations Screens]] · [[Despatch Management - End-to-End Delivery]]

Last checked against source: 2026-11-17, commit `ef73391` (2026-06-20).

Source: [ConsignmentController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs) · [ConsignmentDetailController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentDetailController.cs) · [ConsignmentService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) · [ConsignmentDetailRepo](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Repositories/ConsignmentDetailRepository/ConsignmentDetailRepo.cs) · [Consignment model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Consignment.cs)

## Who can call what

Every endpoint needs a valid token and `X-Session-Id` (see [[despatch-api - Auth and Sessions]]). **No endpoint checks the caller's role.** A dispatcher token can create, edit or delete any consignment of the company, and a company (website) token can call the dispatcher actions. The "dispatcher" in each action is whoever's user code is in the token.

## Endpoints

### `api/Consignment`

| Method and route | Purpose | Caller in practice |
| --- | --- | --- |
| `GET /` | All consignments | Website |
| `GET /{id}` | One consignment | Both |
| `POST /` | Create (`ConsignmentCreateDto`) | Website |
| `PUT /{id}` | Update (`ConsignmentUpdateDto`) | Website |
| `DELETE /{id}` | Delete | Website |
| `POST reserve/{code}?force=` | Reserve for me | Mobile |
| `POST unreserve/{code}` | Release my reservation | Mobile |
| `POST unreserve-all` | Release all my reservations | Mobile |
| `POST collect/{code}?force=` | Collect (take on hand) | Mobile |
| `POST start/{code}` | Start delivery, body = origin `{ latitude, longitude }` | Mobile |
| `POST complete/{code}` | Complete, multipart: `Remarks`, `ImageFiles[]`, `NewLatitude`, `NewLongitude` | Mobile |
| `POST optimize-route` | Order my collected consignments, body = origin | Mobile, see [[despatch-api Module - Route]] |
| `POST reset-and-optimize-route` | Re-order including the one on the way | Mobile, see [[despatch-api Module - Route]] |
| `POST assign` | Assign a **return** consignment to a dispatcher (`consignmentCode`, `dispatcherCode`) | Website |

### `api/ConsignmentDetail`

| Method and route | Purpose |
| --- | --- |
| `GET /`, `GET /{id}`, `POST /`, `PUT /{id}`, `DELETE /{id}` | CRUD on lines |
| `GET GetAllConsignmentWithFullDetails?status=` | Every consignment with lines, customer and dispatcher; repeatable `status` filter |
| `GET GetAllConsignmentWithFullDetailsByDispatcher?status=` | The same for the token's dispatcher |
| `GET GetConsignmentWithFullDetailsByCode/{code}` | One consignment, full |
| `GET GetConsignmentWithFullDetailsByToken/{token}` | Customer tracking page. Marked `[AllowAnonymous]`, but see known issues |

## State machine

Statuses: `Created`, `Reserved`, `Collected`, `OnTheWay`, `Completed`, `Returned`, `Cancelled`. Nothing in this API ever sets `Returned` or `Cancelled`.

| Action | Allowed from | Result | Refused when |
| --- | --- | --- | --- |
| Reserve | `Created` | `Reserved`, `ReservedBy` = me | Already reserved by me or someone else; already collected |
| Unreserve | `Reserved` by me | `Created`, reservation cleared | Not reserved; reserved by someone else; collected |
| Unreserve all | My `Reserved` | All back to `Created` | — (returns the count) |
| Collect | `Created`, or `Reserved` by me | `Collected`, `DispatcherCode` = me, `CollectedDateTime` | Collected already; reserved by someone else |
| Start | `Collected` by me | `OnTheWay`, route and customer token stored; dispatcher → `OutForDelivery` | Not mine; another consignment already on the way; several on hand but route not optimized (confirmable) |
| Complete | `OnTheWay` by me | `Completed`, `CompletedDateTime`, remark, proof photos; dispatcher → `ReadyForDelivery` if more on hand, else `Available` | Not mine; any status other than `OnTheWay`. Already `Completed` returns success again (idempotent) |
| Assign (website) | Return consignments only (`IsReturn`) | `Collected` by the chosen dispatcher; push notification | Not a return; already assigned |

### Dispatcher status side effects

- Reserve and collect reset an `Offline` dispatcher to `Available`.
- When the dispatcher is not `Available` (already optimized or delivering), reserve and collect throw a **confirmable** error. The response has `canRetry = true`, and the phone may resend with `force=true`.
- Start requires `ReadyForDelivery` when more than one consignment is on hand. Otherwise a confirmable error says to optimize first.

## Start, step by step

1. Checks ownership and status as above.
2. Calls Google Routes `computeRoutes` from the given origin to the customer (drive, traffic-aware) with the company's **Google Maps API key, which comes from a claim in the caller's token**.
3. Stores `RoutePolyline`, `RouteDistanceMeters` and `RouteDuration` on the consignment.
4. Generates a **customer page token**: a JWT signed with the shared `Jwt:Key`, carrying only `ConsignmentCode`, valid 1 day (the code comment says 7 days; the default used is 1,440 minutes). It is stored in `Consignment.Token` and becomes the link the customer opens on [[despatch-web - Auth and Customer Access|the website]].
5. Sets the consignment `OnTheWay` and the dispatcher `OutForDelivery`, all in one XPO commit.

## Complete, step by step

1. Checks ownership. `OnTheWay` continues; `Completed` returns at once.
2. At most **5** images, each `image/*` and under 10 MB (`400`-type error otherwise, delivered as `500`; see errors).
3. Sets `Completed`, `CompletedDateTime` (server local time) and `Remark`.
4. Saves each photo with `FileManager.UploadImage` under `wwwroot/delivery/<companyId>/Consignment/`. `companyId` is the company code parsed as a number, **defaulting to 1** when it is not numeric. It then stores their public URLs comma-separated in `ImageProof`.
5. Sets the dispatcher to `ReadyForDelivery` when they still hold `Collected` or `OnTheWay` consignments, else `Available`.

`NewLatitude` and `NewLongitude` are accepted but ignored. Correcting a customer's location goes through [[despatch-api Module - Customer and User]].

## Assign a return

Website only in practice. The consignment must have `IsReturn = true` and no dispatcher yet. It becomes `Collected` by the chosen dispatcher with `CollectedDateTime = now`. The API then sends a push through [[Cloud Verification]] (`Notification/send`, application `DPA`, to the dispatcher's email): title = consignment code, body "You have a new return consignment assigned to you". The call is fire-and-forget, so a failed push is never reported.

## Errors

Every failure comes back as **HTTP 500** with `success: false` and a message (see [[despatch-api - Architecture#Errors]]). Confirmable errors add `canRetry: true`.

## Known issues

1. **No role checks:** any authenticated user of the company can create, update or delete consignments and assign returns.
2. **The customer tracking link cannot work for a customer.** The global auth middleware runs before `[AllowAnonymous]` and requires a token and session. The session also picks the tenant database. Only a browser already signed in as an operator of the same company can open it. The token is matched as a stored string; its JWT expiry is never checked.
3. Proof photos go to the API server's disk. 128 real delivery photos are committed under `wwwroot/delivery/1/Consignment/` in the repository.
4. A non-numeric company code stores photos under company `1`.
5. The Google Maps API key travels inside the user's JWT, readable by anyone who decodes their token.
6. `Returned` and `Cancelled` exist but have no transition.

## Open questions

- Who creates consignments in production: the website, or the desktop system writing the tables directly?
- Should completion use `NewLatitude`/`NewLongitude` to correct the customer's location?
