---
created: 2026-11-14
status: active
tags: [despatch, despatch-web, screens]
---

# despatch-web - Operations Screens

The staff screens other than the live map: consignments, consignment detail, returns and assigning them to a driver, dispatchers, and the performance report. All are read-mostly. The only write a page performs is **assigning a return**. Consignments are not created on the website; they come from elsewhere (the desktop system or direct table writes).

Related: [[despatch-web]] · [[despatch-web - Live Tracking]] · [[despatch-web - UI and Components]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Dispatcher]] · [[despatch-api Module - Report]]

Last checked against source: 2026-11-17, commit `92225eb`.

Source: [ConsignmentPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentPage.js) · [ConsignmentDetail.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentDetail.js) · [ReturnPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReturnPage.js) · [AssignDispatcher.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/AssignDispatcher.js) · [DispatcherPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/DispatcherPage.js) · [ReportPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReportPage.js) · [hooks](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/hooks)

## Consignments (`/consignment`)

- Loads `GET /api/ConsignmentDetail/GetAllConsignmentWithFullDetails?status=…`, with a multi-select status filter: Created, Reserved, Collected, OnTheWay, Completed, Returned, Cancelled.
- Free-text search runs in the browser over the loaded list.
- Columns: consignment code, customer number and name, delivery address, dispatcher code and name, status, stock count.
- A row opens the detail page.

## Consignment detail (`/consignment/:code`)

`GET /api/ConsignmentDetail/GetConsignmentWithFullDetailsByCode/{code}`: the consignment, customer, dispatcher and stock lines (code, description, quantity, UOM), plus the proof photos from `imageProof`.

## Returns (`/return`)

- Same full-details call, then filtered in the browser to `isReturn = true` and status not `Completed`.
- Status and return-reason filters (None, Customer Not Home, Customer Rejected, Damaged Item, Wrong Address, Unable To Contact, Rescheduled, Other) and free-text search over code, customer, address and dispatcher.
- Columns include return reason, return description and **"is Received"**. The API model has no `isReceived` field, so that column is always empty.
- A row opens **Assign Dispatcher**.

## Assign dispatcher (`/assign/:code`)

Lists dispatchers (`GET api/Dispatcher`: code, name, email, contact). Choosing one sends `POST /api/Consignment/assign { consignmentCode, dispatcherCode }`. The API accepts only return consignments without a dispatcher and pushes a notification to the driver (see [[despatch-api Module - Consignment#Assign a return]]).

## Dispatchers (`/dispatcher`)

`GET api/Dispatcher`. Columns: code, name, email, contact, status, last active. Read only on screen. The hook also has create, update and delete, but no page uses them. Its delete calls `baseapi.httpdelete`, which does not exist (the method is `httpdel`), and its "status" call targets `GET api/Dispatcher/status`, which the API does not have.

## Report (`/report`)

`GET /api/Report/dispatcher-summary` with a period (Last 30/60/90 days, Current Month, Last Month, Current Year, Last Year, Custom with a date range) and optional dispatchers.

- KPI cards: completed consignments, items delivered, average per day, average time, fastest, slowest, distance.
- Recharts charts: completed consignments, average completion time, items delivered and distance, with "Fastest Average" and "Most Distance" rankings when several dispatchers are compared.
- The figures' definitions and pitfalls are in [[despatch-api Module - Report#Figures]]: "distance" is planned route length, and Last Month drops the last day.

## Known issues

1. No create, edit or cancel for consignments on the website.
2. The "is Received" column has no data.
3. Every list loads the whole company's consignments and filters in the browser; it will slow down as data grows.
4. Unused hooks call a missing client method and a missing API route.
