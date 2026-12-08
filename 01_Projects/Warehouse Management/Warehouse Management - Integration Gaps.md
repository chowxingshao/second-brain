---
created: 2026-11-16
status: active
tags: [warehouse, integration, risks]
---

# Warehouse Management - Integration Gaps

Places where [[warehouse-mobile]] and [[warehouse-api]] disagree, or where one side's behaviour surprises the other. Each item names both sides. Checked against API `f0db4dd` (2026-11-14) and mobile `15d7a74` (2026-11-04) on 2026-11-17. A partial recheck on 2026-12-08 follows. Recheck after either repository changes.

Last checked against source: 2026-12-08 (mobile `2bff1be`, backend `572bd7c`) for the picking upload body (gap 9) and the Stock Verification requests, which still match the API. Every other item was last checked at the commits in the first paragraph.

Related: [[Warehouse Management]] · [[Warehouse Management - Core Workflows]] · [[warehouse-api]] · [[warehouse-mobile]]

> An earlier version of this note (2026-11-16) listed Progress Tracker, `start-check`, `StockTake/upload/stockin|stockout` and `GetDocTypes` as missing from the API. They were missing only from a **local checkout 23 commits behind `origin/main`**. All of them exist on `main`. Fetch before documenting either repo.

## Routes the phone calls that the API does not have

| Phone call | API | Effect |
| --- | --- | --- |
| `POST /Auth/auto-login` with `X-Session-Id`, `X-Refresh-Token` | `HEAD auto-login` behind a middleware that needs `AccessToken`/`RefreshToken`; no session id is ever returned | Auto login never runs. A cold start after the access token expires always needs a full login. See [[warehouse-mobile Feature - Authentication#App start]] |
| `PUT /StockVerification/release` | No such route | Releasing records from the removed "take from server" flow always fails with `404` |
| `GET /StockPickReturn/fetch-by-user` (needed, not called) | No such route | A return taken on one phone cannot be restored on another. Picking can |

## Contracts that work but surprise

1. **Verification upload returns no number.** The API creates a `PACKCHK` document but returns no data, and its message shows the client's old number. Users find uploads by reference number. ([[warehouse-api Module - Stock Verification]])
2. **Movement upload returns one object or a list,** depending on how many rows were sent. The phone handles both. ([[warehouse-api Module - Stock Movement]])
3. **`409` means two things.** It is a token rotation when `x-new-access-token` is present, and a business conflict (Packing Check, Progress Tracker) otherwise. The phone checks the header and retries only rotations. Keep it that way. ([[warehouse-mobile - Architecture#Networking]])
4. **Stock in and stock out depend on the screen.** From Stock Movement they move `Stock_Loc_Bin.[Movement Qty]`. From Stock Take the same rows do not. Both appear in movement history. ([[warehouse-api Module - Stock Take]])
5. **Stock Take `records` holds counts only.** The phone always asks for entry type 1, so this matches, but any client asking for stock in or out gets nothing.
6. **Stock Check history is empty for checks done on the phone.** The phone uploads status `C`; the API lists `P`. ([[warehouse-api Module - Stock Check]])
7. **Empty self-generated stock checks** upload one by one but fail in "upload all", because the API's batch route requires at least one line. ([[warehouse-mobile Feature - Stock Check]])
8. **Batch upload for picking and returns** exists on both sides but no screen uses it. The API versions are broken: picking skips the stock update and tracker, and returns crash after saving the first document.
9. **Multi-bin picking splits are dropped.** Every picking line the phone uploads carries `binAllocations: [{binShelfNo, quantity}]`, one entry per bin once the line has been saved from the bin editor and empty otherwise. The API at `572bd7c` has no `binAllocations` handling in any `.cs` file, so `PUT /StockPick/upload` accepts the body, ignores the split and does not fail. `StockPickService.cs` still deducts the whole quantity from `BinNo = item.BinShelfNo`, so a line taken 2 from A-01 and 5 from B-03 takes 7 from A-01 and nothing from B-03. The backend's own [multiple-bin plan](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/docs/multiple_bin/multiple-bin-backend-changes.md) says the work is not done. The switch is off by default, so lines from a single bin behave as before. `take` and `remove` send only the main row, so they carry no lines. ([[warehouse-mobile Feature - Picking and Returns]])

## Identity and permission

- **Module access is enforced only in the app.** The dashboard hides modules the company does not subscribe to, but the API checks no module on any endpoint.
- **Who did it.** Picking `take`, Packing Check and the Progress Tracker use the server session's Check By. Picking Return (`receiveBy`), Stock Check (`checkBy`/`takenBy`), Stock Take (`CheckBy`) and Stock Movement (`PickBy`) trust the name the phone sends.
- **Progress Tracker `force-release`** has no permission check on the API and no button on the phone.

## Configuration

- `ApiConfig.isLocal` is `true` on mobile `main`, pointing at a developer tunnel. Flip it before every release build.
- The API keeps tenant sessions in memory. After an API restart, every phone gets `401` and must log in again, even with valid Cloud Verification tokens.

## Checks worth running against a live environment

1. Log in with company choice, device remark and device approval, then call a protected lookup. This tests the Cloud Verification response, tenant credential and API session as one chain.
2. Let the access token expire, then fire several requests at once. Expect one refresh, `409` with both new-token headers, one retry each, and the API session following the new key.
3. Take the same picking document from two phones; only one should win. Then check the tracker shows PICK claimed by the winner.
4. Upload a Stock Take batch with one valid and one invalid row. Only the valid row should leave the phone.
5. Restart the API mid-shift and confirm phones recover with a clean re-login prompt.

These notes describe two repositories at pinned commits. They do not establish which build a live site runs.
