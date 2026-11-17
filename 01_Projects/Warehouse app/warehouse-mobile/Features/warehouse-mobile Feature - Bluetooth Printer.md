---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, printing, bluetooth]
status: active
---

# warehouse-mobile Feature - Bluetooth Printer

App-wide printing to one saved Bluetooth thermal printer. It handles receipt printers (ESC/POS) and gap-label printers (TSPL). Every page is drawn with Flutter's own text engine and sent to the printer as a **1-bit image**. Any language, font or barcode therefore prints exactly as the on-screen preview shows, including Chinese and Malay text. The printer stays connected in the background and reconnects by itself. Today only Picking prints: pick sheets and line labels. The feature was rewritten in 2026-10, replacing an older text-command printer module.

Related: [[warehouse-mobile]] · [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-mobile - Architecture]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [bluetooth_printer/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/bluetooth_printer) · [printer_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/bluetooth_printer/state/printer_provider.dart) · [print_renderer.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/bluetooth_printer/rendering/print_renderer.dart) · [printer_transport.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/bluetooth_printer/services/printer_transport.dart) · [paper_preset.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/bluetooth_printer/models/paper_preset.dart) · [print_sheet.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/bluetooth_printer/presentation/widgets/print_sheet.dart)

## Pieces

| Layer | File | Job |
| --- | --- | --- |
| Model | `print_document.dart` | A document is a list of layout blocks (text, left/right line, divider, barcode...). It knows nothing about the feature that built it |
| Model | `print_type.dart` | `pickList` or `lineLabels`. Each type keeps its own paper, language and label-copies mode |
| Model | `paper_preset.dart` | Paper sizes at 203 dpi (8 dots per mm) |
| Model | `printer_profile.dart` | The one saved printer plus per-type settings. Forgetting the printer keeps the settings |
| Rendering | `print_renderer.dart`, `mono_bitmap.dart` | Lays the document out with Flutter text, then turns each page into a 1-bit bitmap |
| Encoding | `escpos_encoder.dart` | Receipt printers: the bitmap goes out as raster `GS v 0` bands, small enough for cheap printers' buffers |
| Encoding | `tspl_encoder.dart` | Label printers: one TSPL bitmap command per label |
| Transport | `printer_transport.dart` | Bluetooth link (`print_bluetooth_thermal`). Abstract so connection logic can be tested with a fake. Each job is written in **one** call, because the Android plugin adds a newline to every write and splits large ones into 16 KB chunks |
| Discovery | `bluetooth_discovery_service.dart` | Scans for and pairs unpaired printers. A device counts as a printer by its Bluetooth class (Imaging, `0x0600`) or by name |
| Permissions | `printer_permission_service.dart` | Android 12+: Nearby devices. Older Android: location. iOS: Bluetooth |
| State | `printer_provider.dart` | App-wide `PrinterProvider` that owns the connection |
| Storage | `printer_storage.dart` | Profile saved as JSON under `printer_profile` in shared preferences. Keys from the old printer feature are deleted on first run |
| UI | `printer_setup_page.dart`, `print_sheet.dart`, `printer_status_button.dart` | Setup, print sheet, app-bar icon |

## Paper presets

| Preset | Type |
| --- | --- |
| Receipt 58 mm, Receipt 80 mm | Continuous roll (ESC/POS) |
| Label 100×150, 100×50, 80×50, 50×30 mm | Gap label (TSPL) |
| Custom label | Any width × height, gap default 3 mm |

## Connection policy

- Connects at app start and whenever the app returns to the foreground.
- A heartbeat checks the link every 30 seconds while the app is open.
- When the link drops it retries with growing delays: 2, 5, 10, then 30 seconds.
- It checks again just before each print, and retries a failed print once after 500 ms.
- Leaving a screen never disconnects.
- The app-bar printer icon shows a dot: green when ready, amber while connecting, grey when off or not set up. Tapping it opens setup.

## Setup page

One screen: pick the printer (the device list stays folded away once a printer is saved), with a scan to find and pair new ones. Then set paper and language **per print type** on tabs. A **test print** checks edge alignment, non-Latin text and a scannable barcode in one page.

## Print sheet

The "Print" bottom sheet prints with the saved defaults of its `PrintType`, so nothing needs switching before each print. "Edit defaults" opens the setup page on that type. For line labels it also sets copies: one per line, or one per picked unit (`matchPickedQty`).

## Callers

| Screen | Prints |
| --- | --- |
| `SPMyPicksPage` | Whole pick sheet (header and every line) |
| `SPMyPickDetailsPage` | Pick sheet, or labels for the ticked lines |

What goes on each document is built in Picking (`sp_print_documents.dart`), see [[warehouse-mobile Feature - Picking and Returns#Printing]].

## Tests

`print_renderer_test`, `printer_encoders_test`, `printer_profile_storage_test`, `printer_provider_test`, `printer_setup_page_test`, `print_sheet_test` and `sp_print_documents_test` cover rendering, encoding, storage, the connection policy and the sheet.

## Known issues and gotchas

- Only one printer can be saved. Two printer types (one receipt, one label) mean switching the saved device.
- Sending images is slower than text commands on large receipts, but it is the only way non-Latin text prints reliably on these printers.
- No other module (Stock Check, Verification, Packing Check) prints yet.
