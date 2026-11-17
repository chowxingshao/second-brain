---
created: 2026-11-17
tags: [despatch, despatch-api, module, report]
status: active
---

# despatch-api Module - Report

One report: a performance summary per dispatcher over a date range. It counts completed consignments, items delivered, average, fastest and slowest delivery time, and distance. A dispatcher sees only themselves. The website (a company token with no user code) sees everyone, one dispatcher, or a ranked comparison of several.

Related: [[despatch-api]] · [[despatch-api Module - Dispatcher]] · [[despatch-api Module - Consignment]] · [[despatch-web - Operations Screens]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [ReportController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ReportController.cs) · [ReportRepo](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Repositories/ReportRepository/ReportRepo.cs) · [DateRangeFilterDto](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/ReportDtos/DateRangeFilterDto.cs) · [summary DTO](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Dtos/ReportDtos)

## Endpoint

`GET api/Report/dispatcher-summary?dispatcherCodes=&period=&startDate=&endDate=`

| Caller | `dispatcherCodes` | Result |
| --- | --- | --- |
| Token with a user code (phone) | Ignored | That dispatcher's summary only |
| Token without a user code (website) | Empty | Every dispatcher |
| | One code | That dispatcher |
| | Several (comma-separated) | Comparison with rankings |

## Periods

`Last30Days`, `Last60Days`, `Last90Days` (from now back), `CurrentMonth`, `LastMonth`, `CurrentYear`, `LastYear`, or `Custom` with `startDate`/`endDate`. With no period, the default is the last 30 days. Times use the server's local clock.

## Figures

From consignments `Completed` in the range:

| Figure | Formula |
| --- | --- |
| Completed consignments | Count |
| Items delivered | Sum of line quantities |
| Average per day | Completed ÷ days in range |
| Delivery time (avg, fastest, slowest) | `CompletedDateTime − CollectedDateTime`, so it includes time waiting on hand before Start |
| Distance | Sum of `RouteDistanceMeters`, Google's planned single-delivery route, **not** the distance actually driven |

## Known issues

1. `LastMonth` and `LastYear` end at midnight **at the start of** the last day, so deliveries on the last day of the month or year are left out.
2. "Distance traveled" is the planned route length, not breadcrumb distance.
3. Delivery time measures from collection, not from Start.
