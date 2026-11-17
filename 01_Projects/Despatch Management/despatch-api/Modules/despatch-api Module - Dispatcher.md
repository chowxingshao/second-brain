---
created: 2026-11-17
tags: [despatch, despatch-api, module, dispatcher]
status: active
---

# despatch-api Module - Dispatcher

Dispatchers are the drivers. A dispatcher row in the customer's database is created automatically the first time someone logs in on the phone (see [[despatch-api - Auth and Sessions#Mobile login]]). The website lists and edits them. The dispatcher's **status** gates what the phone may do next: reserve and collect need `Available`, and starting with several consignments needs `ReadyForDelivery`.

Related: [[despatch-api]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Report]] · [[despatch-api - Data Model]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [DispatcherController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/DispatcherController.cs) · [Dispatcher model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Dispatcher.cs) · [DispatcherRepo](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Repositories/DispatcherRepository)

## Endpoints

Route prefix `api/Dispatcher`.

| Method and route | Purpose |
| --- | --- |
| `GET /` | All dispatchers |
| `GET /{id}` | One dispatcher by code |
| `GET token` | The dispatcher in my token |
| `POST /` | Create (`DispatcherCreateDto`) |
| `PUT /{id}` | Update (`DispatcherUpdateDto`) |
| `DELETE /{id}` | Delete |
| `PATCH update-status?status=` | Set **my own** status |

## Data

`Dispatcher`: `DispatcherCode` (key, the Cloud Verification user code), name, email, contact number, `Status`, `DeviceToken` (optional, for push; not used by the API), `LastActiveDateTime`.

## Status

| Status | Meaning in code | Set by |
| --- | --- | --- |
| `Offline` | Not logged in | Default; the phone via `update-status` |
| `Available` | Logged in, nothing optimized yet | Reserve/collect (from `Offline`), completing the last delivery |
| `ReadyForDelivery` | Route optimized | Optimize, completing a delivery with more on hand |
| `OutForDelivery` | Delivering | Start |
| `Busy` | Other tasks | Only through `update-status` |

`update-status` accepts **any** status, so the phone can jump straight to `ReadyForDelivery` and skip the optimize gate.

## Known issues

1. No role checks: a dispatcher token can create, edit or delete other dispatchers.
2. Deleting a dispatcher leaves their consignments, routes and breadcrumbs pointing at a missing code.
3. `update-status` bypasses the workflow rules the consignment actions enforce.
4. `LastActiveDateTime` and `DeviceToken` are never written by the API.
