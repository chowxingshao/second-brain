---
created: 2026-11-14
status: active
tags: [despatch, despatch-api, data-model]
---

# despatch-api - Data Model

The XPO classes despatch-api reads and writes in each customer's own database. Despatch adds its own tables for consignments, lines, dispatchers, routes and breadcrumbs. It also reads the desktop system's customer and stock tables and writes to one of them. XPO is set to `AutoCreateOption.None`, so **the tables must already exist** in every customer database; the API never creates or migrates them.

Related: [[despatch-api]] · [[despatch-api - Architecture]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Route]] · [[despatch-api Module - Tracking]] · [[despatch-api Module - Dispatcher]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [Models](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Models) · [DataLayerConfig](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Data/DataLayerConfig.cs)

## Tables

| Class (table) | Key | Owner | Holds |
| --- | --- | --- | --- |
| `Consignment` | `ConsignmentCode` | Despatch | One delivery: customer, status, who reserved or collected it, timestamps, return info, remark, proof photo URLs, planned route, customer link token |
| `ConsignmentDetail` | `ConsignmentDetailCode` | Despatch | One line: `ConsignmentCode`, `StockCode`, `Quantity` (integer) |
| `Dispatcher` | `DispatcherCode` | Despatch | Driver: name, email, contact, status, device token, last active |
| `DispatchRoute` | `DispatchRouteCode` | Despatch | A confirmed multi-stop run (versioned) |
| `DispatchRouteStop` | `DispatchRouteStopCode` | Despatch | One stop of a run |
| `Breadcrumb` | `BreadcrumbCode` (phone's id) | Despatch | One GPS fix |
| `Customer` (`Customer_tbl`) | `Customer Code` | Desktop system | Name, initial, address, delivery address, telephone, area, **latitude/longitude** (Despatch writes these) |
| `Stock` | `Stock Code` | Desktop system | Read for line descriptions |

There are no database foreign keys in the model; links are plain code fields.

## Consignment

| Field | Notes |
| --- | --- |
| `ConsignmentCode` | Key |
| `CustomerCode` | Link to `Customer_tbl` |
| `Status` | `Created`, `Reserved`, `Collected`, `OnTheWay`, `Completed`, `Returned`, `Cancelled` (last two never set by the API) |
| `ReservedBy` | Dispatcher holding a reservation |
| `DispatcherCode` | Dispatcher who collected it |
| `CreatedDateTime`, `ReservedDateTime`, `CollectedDateTime`, `CompletedDateTime` | Server local time |
| `IsReturn`, `ReturnReason`, `ReturnDesc` | Return goods. Reasons: `None`, `CustomerNotHome`, `CustomerRejected`, `DamagedItem`, `WrongAddress`, `UnableToContact`, `Rescheduled`, `Other` |
| `Remark` | Set at completion |
| `ImageProof` | Comma-separated proof photo URLs |
| `RoutePolyline`, `RouteDistanceMeters`, `RouteDuration` | Planned single route from Start |
| `Token` | Customer tracking link token, set at Start |

A delivery-address override (`DispatchTo` and its coordinates) is commented out: deliveries always go to the customer's coordinates.

## Routes

`DispatchRoute`: dispatcher, company, `Version`, `Status` (`Active`, `Superseded`, `Completed`, `Cancelled`; only the first two are used), origin coordinates and name, `OverallPolyline` (null = Google failed and this is a fallback), total distance, duration and stops, `CreatedAt`, `SupersededAt`, `SupersededByRouteCode`.

`DispatchRouteStop`: route, consignment, `StopOrder` (1-based), stop coordinates and customer name **snapshotted** at confirm time, leg polyline from the previous stop, leg distance and duration, `CumulativeEtaMinutes` from the origin. The stop's delivery status is read live from its consignment.

## Breadcrumbs

Dispatcher, company, consignment, latitude, longitude, accuracy, speed, heading, `CapturedAt` (device, UTC), `CreatedAt` (server receipt, UTC) and device id. Append-only; see [[despatch-api Module - Tracking]].

## Gotchas

- Changing a customer's coordinates affects future routes only. Stored stops keep their snapshot.
- Line `Quantity` is an integer; fractional quantities from the desktop system would be truncated.
- With no foreign keys, deleting a dispatcher or customer leaves orphaned codes.

## Open questions

- Where is the DDL that creates the Despatch tables in a customer database? It is not in this repository.
