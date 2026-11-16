---
created: 2026-11-16
tags: [warehouse, mobile, stock-verification]
status: active
---

# warehouse_application Feature - Stock Verification

Stock Verification prepares a packing/check document locally and sends its header, checked lines and comparison rows to the API as one logical upload. Related: [[Warehouse-Application-Backend Module - Stock Verification]], [[Warehouse app - Integration Gaps]].

The app queries related invoice and picking documents and can create one or grouped local verifications. `SVProvider` manages `SCPackingMain`, `SCPackingDetail` and `SCPackingCompare` SQLite records, including scan-assisted line entry and comparison summaries. Those rows remain drafts until upload. [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/providers/sv_provider.dart) · [API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/services/sv_service.dart)

`uploadVerification`, grouped upload and batch upload assemble the combined DTO and call the backend. After successful upload, the provider deletes the local main/detail/compare records together. The backend assigns the final `PACKCHK` number and inserts the three table families. The app's history and detail view query server records. [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/providers/sv_provider.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs)

The provider tries an optional `start-check` progress-stage call during local creation, while the checked backend lacks that route. Its failure is treated as non-fatal for local save. Record upload and progress tracking therefore have different integration status. [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/providers/sv_provider.dart) · [[Warehouse app - Integration Gaps]]
