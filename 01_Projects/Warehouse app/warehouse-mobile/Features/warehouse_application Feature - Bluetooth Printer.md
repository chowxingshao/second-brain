---
created: 2026-11-16
tags: [warehouse, warehouse_application, mobile, feature, printing]
status: active
---

# warehouse_application Feature - Bluetooth Printer

The Bluetooth printer feature prints labels and pick lists on a paired thermal printer. It is a generic print engine: a calling feature converts its own data into `PrintJobModel`s, opens the printer page, and the operator connects a printer, chooses jobs and copies, and prints in **TSPL** (label printers) or **ESC/POS** (receipt printers). At this commit the only caller is Picking and Returns. Nothing is sent to the backend.

Related: [[warehouse_application]] · [[warehouse_application - Architecture]] · [[warehouse_application Feature - Picking and Returns]] · [[warehouse_application Feature - Settings]] · [[warehouse_application Feature - Scanner]]

Last checked against source: 2026-11-16 (mobile `c26b8a5`)

## What it does

| Use case | Who | Where |
| --- | --- | --- |
| Print item labels for a picked or returned document (one label per unit, up to the line's quantity) | Operator with the task in My Picks | Picking details → **Print Details** → *Print Detail Only* |
| Print a full pick list (summary plus all lines) | Same | Picking details → **Print Details** → *Print Full Document* |
| Connect or disconnect a paired printer, run a self-test | Same | `BluetoothPrinterPage` |
| Set label size, margins and command language | Any user | Printer page **Edit** template, or Settings → Printer Settings |

## Screens

Slice `lib/features/bluetooth_printer/`.

- **`BluetoothPrinterPage`** (receives `printJobs`):
  - On open it loads paired devices; when the app returns to the foreground it re-checks the connection.
  - *Printer* panel: connection status, **Refresh**, command-mode menu (TSPL / ESC/POS), **Self-test**, and a list of paired devices with **Connect** / **Connected** (tap to disconnect).
  - *Template* card: current label name, size and margins, with **Edit**.
  - Job list: a checkbox per job and, for jobs with `maxCopies`, a copies stepper (`n/max`). App-bar button selects or deselects all.
  - Bottom bar: **Print (n)** where n is the total copies, enabled only when connected, something is selected and no print or test is running.
  - Error banner with **Dismiss** and, for Bluetooth-off or missing-permission errors, a shortcut to Bluetooth settings or app settings.
- **`LabelTemplateEditorPage`**: template name, preset chips (50 x 30, 58 x 40, 80 x 50 mm), width, height, X and Y padding; **Save** pops the new template.
- **Printer Settings** (owned by the Settings feature, route `PrinterSettingsPage.routeName`): command mode, template editor, and three "paper sizes" (small, medium, large). See [[warehouse_application Feature - Settings]].
- **`DesignScreen`** (`printing_design_page.dart`): a drag-and-drop label designer on a grid. Not reachable from any route.

## State

`BluetoothPrinterProvider` (in `state/`) is created **per printer page** by `StockPickPrintFacade.openPrinterPage`, not app-wide.

| State | Notes |
| --- | --- |
| `devices`, `isLoadingDevices` | Paired devices from the plugin. |
| `connectionStatus` (`disconnected`/`connecting`/`connected`), `connectedDevice`, `connectingMac` | Updated by connect, disconnect and `refreshConnectionStatus`. |
| `commandMode` | `tspl` (default) or `escPos`; read from and saved to `PrinterConfigStorage`. |
| `template` | `LabelTemplate`; read from and saved to `PrinterConfigStorage`. |
| `selectedIds`, `selectedCopies` | Selection per job id; copies default 1, clamped to 1…`maxCopies`. |
| `isPrinting`, `isTestingPrint`, `errorMessage`, settings shortcut target | UI flags. |

## Packages and transport

- `print_bluetooth_thermal` (`^1.1.9`): Bluetooth enabled check, permission check, paired device list, connect by MAC, connection status, `writeBytes`. Classic Bluetooth SPP to **already-paired** devices; the app does not discover or pair.
- `esc_pos_utils_plus` (`^2.0.4`): ESC/POS byte generation (58 mm paper when the label width is 60 mm or less, otherwise 80 mm).
- `app_settings`: opens Bluetooth or app settings from the error banner.
- Writes are chunked at **2,048 bytes** with a 90 ms gap (180 ms for large jobs), a 350 ms pause after each job (900 ms for large ones), and 500 ms after connecting. A job counts as large when it has 8 or more detail rows, spans more than one page, or the command exceeds 2,500 characters. After every job the service re-checks the connection.

## Print jobs

`PrintJobModel` is the only input: `id`, `title`, `subtitle`, `fields` (label/value rows), optional `barcode1D` (Code 128), `barcode2D`, `maxCopies`, `pageLabel`. Feature code maps its data through a `PrintJobMapper<T>`; the printer feature never imports domain models.

Job ids carry meaning in TSPL mode:

| Id pattern | Meaning |
| --- | --- |
| `<docNo>-main` | Summary job. Followed by its detail jobs, it is printed as a multi-page **pick list**. |
| `<docNo>-L<line>` | Detail job for one line. |
| `<id>-P<n>` | Copy n of a job with several copies; printed with page label `n/total`. |

### Picking and Returns mapping

`StockPickPrintFacade` reloads all local detail rows from SQLite (`SPLocalProvider.loadAllDetailRecords`) and maps one document, using `ARPickingMainTbl`/`ARPickingDetailTbl` for picks and `SCTaggingMain`/`SCTaggingDetail` for returns.

| Mode | Jobs built |
| --- | --- |
| *Print Detail Only* | One job per line with quantity > 0, sorted by line: title = document no, subtitle = description (or stock), fields Stock, Req, Qty, Basket, barcode = stock code (or `<docNo>-<line>` when blank). `maxCopies` = whole-number part of the picked quantity. |
| *Print Full Document* | Summary job `Pick <docNo>` / `Return <docNo>` with customer name, Type, Date, Issue, PickBy or RecvBy, Zone, Lines, total Qty, barcode = document no; then one detail job per line with Stock, Req, Qty, UOM, Loc, Basket. |

If no jobs result, the page is not opened and a snackbar says "No rows available to print."

## Layouts

### TSPL (default)

Every command starts with `SIZE <w> mm, <h> mm`, `GAP 2 mm, 0 mm`, `DIRECTION 1`, `SPEED 1`, `DENSITY 10`, `CLS` and ends with `PRINT 1,1`. Coordinates are in dots at 8 dots per mm, offset by the template padding. Lines are sent with CRLF; quotes and backslashes are escaped.

- **Single label**: title in font 3 with the page label right-aligned, wrapped subtitle, one `label: value` line per field, Code 128 barcode 50 dots high.
- **Pick list** (summary followed by its details): header "PICKING LIST (<docNo>)", Customer, Date (today if missing), Picked By (PickBy, else RecvBy), a column header "No / Stock Code / Description / Qty", then rows of number, stock code (cropped to 24 characters), right-aligned quantity and wrapped description, separated by thin bars. Rows flow onto further pages, each with an "x / y" footer.
- **Minimum size for a pick list**: usable area must be at least 360 x 320 dots (45 x 40 mm after padding); otherwise the job fails with "Template size is too small for full document format. Use a larger label (recommended >= 100x150 mm) or reduce padding." The default 50 x 30 mm template therefore cannot print *Print Full Document* in TSPL.
- **Self-test**: a ruler of numbered lines filling the label width, for checking character width and margins.

### ESC/POS

Reset, bold title line (with page label padded to the right), wrapped subtitle, a rule, one `label: value` line per field, Code 128 barcode with text below (non-printable characters stripped; failures ignored), three line feeds. Summary jobs are printed as ordinary labels, not as a pick list. The self-test prints "RULER TEST WIDTH n" and ruler lines.

## Local storage

`PrinterConfigStorage`, registered as a singleton in `injection_container.dart`, stores settings in SharedPreferences:

| Key | Value |
| --- | --- |
| `printer_command_mode` | `tspl` (default) or `escpos` |
| `printer_template` | JSON `LabelTemplate`: `id`, `name`, `labelSize` (`widthMm`, `heightMm`), `paddingX`, `paddingY` (defaults: "Default", 50 x 30 mm, 2 mm, 2 mm) |
| `printer_small_width` … `printer_large_height` | Six paper dimensions from Printer Settings |

The connected printer is **not** saved. Each time the printer page opens, the operator picks the device again (the plugin may still hold the previous socket; see gotchas).

## Permissions

- Android: `BLUETOOTH`, `BLUETOOTH_ADMIN`, `BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT`, `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`. iOS: `NSBluetoothAlwaysUsageDescription` and `NSBluetoothPeripheralUsageDescription` ("…connect to thermal printers").
- The app does not request these itself. `loadDevices` checks Bluetooth is on, then asks the plugin whether permission is granted. Failures show "Bluetooth is turned off. Enable it in settings." or "Nearby devices permission is missing. Open app settings and allow Bluetooth permission." with the matching settings shortcut.

## Validation and failure handling

| Situation | Behaviour |
| --- | --- |
| No paired devices | "No paired Bluetooth devices found. Pair printer in Bluetooth settings first." |
| Connect fails | Status returns to disconnected: "Could not connect to <name>. Make sure printer is on and in range." |
| Print or self-test while not connected | Service throws "Printer is not connected."; button is disabled anyway. |
| A chunk write fails | "writeBytes failed at chunk n (offset x) for "<job>"." Printing stops; earlier jobs have already printed. |
| Connection lost between jobs | "Printer connection dropped after sending a job." Printing stops. |
| Template editor values out of range | Clamped: width 20–120 mm, height 10–200 mm, padding 0–20 mm; unparsable values fall back to 50, 30, 2, 2. |
| Copies stepper | Clamped to 1…`maxCopies`. |

There is no retry or resume: after a failure the operator reselects and prints again, which reprints jobs that already succeeded.

## Gotchas and known issues

- **Only Picking and Returns prints.** Stock Check, Verification, Movement and Stock Take have no print path.
- **QR is never printed.** `barcode2D` exists on the model and in comments but neither TSPL nor ESC/POS output uses it.
- **Paper sizes are saved but unused.** The small/medium/large dimensions on Printer Settings are not read by any print code; only the template size matters.
- **Unused SQLite template stack.** `PrinterSettingsTemplate` (with command standard, paper mode, font index, barcode options, auto-cut), its repository and `PrinterSettingsTemplateProvider` are not registered in DI and their `PrinterSettingsTemplate` table is not created by `DatabaseHelper`. `PrinterHardwareProfile` (a Q108-V TSPL gap printer at 8 dots/mm) is also unused.
- **Duplicate files.** `bluetooth_printer_page 2.dart`, `label_template_editor_page 2.dart`, `printing_design_page 2.dart` and `print_job_mapper 2.dart` are byte-identical copies committed by accident (Finder-style duplicates). Edit the files without " 2".
- **Connection state resets per page.** A fresh provider starts "Not connected" even if the plugin still holds the socket from a previous visit, and `refreshConnectionStatus` only downgrades to disconnected, never upgrades. Reconnecting may be needed each time.
- **Mode applies to everything.** Command mode and template are global; a TSPL pick list on a 50 x 30 mm label fails rather than falling back to individual labels.

## Open questions

- Which printer models are deployed? The unused hardware profile names a Q108-V TSPL printer; the TSPL pick list recommends 100 x 150 mm labels.
- Should the last-used printer MAC be stored and auto-connected?
- Are the paper-size presets and the SQLite template model a planned replacement for the single SharedPreferences template?

## Source

- [bluetooth_printer/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/bluetooth_printer) · [bluetooth_printer_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/services/bluetooth_printer_service.dart) · [bluetooth_printer_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/state/bluetooth_printer_provider.dart) · [bluetooth_printer_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/presentation/pages/bluetooth_printer_page.dart) · [label_template_editor_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/presentation/pages/label_template_editor_page.dart)
- [print_job_model.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/models/print_job_model.dart) · [label_template_model.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/models/label_template_model.dart) · [printer_storage.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/storage/printer_storage.dart) · [printer_settings_template.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/bluetooth_printer/models/printer_settings_template.dart)
- Caller: [stock_pick_print_facade.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/printing/stock_pick_print_facade.dart) · [stock_pick_print_mappers.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/printing/stock_pick_print_mappers.dart) · [sp_my_pick_details_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/presentation/pages/sp_my_pick_details_page.dart) · [printer_settings_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/setting/presentation/pages/printer_settings_page.dart)
