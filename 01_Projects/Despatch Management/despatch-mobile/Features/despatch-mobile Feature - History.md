---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, history]
status: active
---

# despatch-mobile Feature - History

The History tab: the driver’s completed consignments.

Related: [[despatch-mobile]] · [[despatch-mobile Feature - Dispatch]] · [[despatch-api Module - Consignment]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [history feature](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/history)

## Data

`GET /ConsignmentDetail/GetAllConsignmentWithFullDetailsByDispatcher?status=Completed`, shown as cards with completion time. There is no paging, date filter or search, so every completed delivery the driver ever made is loaded at once.

## Gotchas

- The list grows without limit and loads in one call.
