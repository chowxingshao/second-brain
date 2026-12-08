---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, mobile, feature, scanning]
status: active
---

# warehouse-mobile Feature - Scanner

The scanner feature turns something physical into a string: a barcode or QR code through the camera, printed text through ML Kit OCR, or keystrokes from a rugged handheld's built-in scanner. It only returns that string. Each calling feature decides what the string means (stock code, bin, basket, document number) and whether to validate it, beep and write anything. The feature makes no API calls and stores nothing except the camera-or-handheld preference.

Related: [[warehouse-mobile]] · [[warehouse-mobile - Architecture]] · [[warehouse-mobile Feature - Settings]] · [[warehouse-mobile Feature - Utility]] · [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-mobile Feature - Stock Check]] · [[warehouse-mobile Feature - Stock Verification]] · [[warehouse-mobile Feature - Stock Movement]] · [[warehouse-mobile Feature - Stock Take]] · [[warehouse-mobile Feature - Stock Information]] · [[warehouse-mobile Feature - Document Information]] · [[warehouse-mobile Feature - Progress Tracker]]

Last checked against source: 2026-12-08 (mobile `2bff1be`, backend `f0db4dd`)

## Building blocks

Slice `lib/features/scanner/`.

| Piece | Role |
| --- | --- |
| `ScannerPage` | The shared full-screen scanner route. Shows a barcode camera or the text scanner, an optional **Switch** button between them, and optional named scan modes. |
| `BarcodeScanner` (widget) | `mobile_scanner` (`^7.4.2`) on the back camera, flashlight button, optional action button under it. The scan window is 78 % of the width by 180 px; a mode with `largePreview` uses 92 % of the width, up to 260 px high. A mode can also be **tap-to-scan** (below). |
| `TextScanner` (widget) | Captures or picks a photo with `image_picker` (`^1.1.1`, quality 85), runs OCR, then lets the operator pick one line or word. |
| `TextScannerService` | `google_mlkit_text_recognition` (`^0.15.1`) with the Latin script recogniser. |
| `ScannerProvider` | Per-page `ChangeNotifier`: current `ScannerMode` (`barcode`/`text`), OCR processing flag, chosen image, `TextScanResult`, selected text. Created inside `ScannerPage`, not app-wide. |
| `ScannerAudio` | One static `audioplayers` (`^6.5.1`) player: `playSuccessSound` plays `assets/scanner_audio/Scan.mp3`, `playWarningSound` plays `Warning2.mp3`. A new sound cuts off the one playing. |
| `AppSettingsProvider` (core) | App-wide camera vs handheld preference (`ScannerInputMode`, `isHandheld`), persisted through `UserPreferencesStorage` under `scanner_input_mode`. Toggled on the Settings page; see [[warehouse-mobile Feature - Settings]]. |

## ScannerPage contract

Parameters a caller passes:

| Parameter | Default | Effect |
| --- | --- | --- |
| `title`, `featureTheme` | "Scanner", default theme | App bar text and the calling feature's accent colours. |
| `initialMode` | `barcode` | Start with camera barcode or text OCR. |
| `allowSwitching` | `true` | Shows the **Switch** button between barcode and text. |
| `instructionTitle`, `instructionSubtitle` | barcode: "Align the barcode inside the box" / "Scanning will start automatically"; text: "Choose an image containing text" / "We will detect sentences and words for you to pick" | Text over the camera. |
| `onResult` | none | Called with the trimmed result (legacy, single-mode use). |
| `popAfterScan` | `true` | `true`: pop with the result after the first scan. `false`: stay open for continuous scanning. |
| `scanModes` + `initialScanModeKey` | empty | List of `ScannerActionMode`s, each with its own key, label, theme, instructions, `popAfterScan`, action button, detail overlay, `onScanned` callback and the tap-to-scan options below. A row of buttons at the top switches modes (a bordered segmented bar when any mode is tap-to-scan). |
| `leading` | none | Custom back button (Quick Add uses it to save before leaving). |
| `playCaptureSound` | `true` | Beep as soon as a code is read. Callers that validate set it `false` and play success or warning themselves, so an invalid scan never beeps twice. |

`ScannerActionMode` options for tap-to-scan:

| Option | Effect |
| --- | --- |
| `tapToScan` | One barcode per **Scan +1** press instead of continuous scanning. |
| `largePreview` | Wider scan frame; instructions are left to the footer. |
| `footer` | Content below the camera: the bottom bar normally, or the summary inside the tool panel in tap-to-scan. |
| `scanHistory` | Tap-to-scan only: shown under **Complete Scanning**, such as the codes scanned so far. It scrolls when long. |

The page no longer pads the bottom for the system navigation bar (`safeAreaBottom: false`): the camera fills the screen and the scanners keep their own buttons above the bar.

Empty or whitespace results are ignored. The page returns the trimmed string when it pops.

## Barcode behaviour

- **Formats** (since 2026-10, `barcode_selection.dart`): decoding is restricted to the label formats the warehouse uses: Code 128, Code 39, Code 93, EAN-13, EAN-8, UPC-A, UPC-E, ITF-14, Codabar and QR. This keeps the detector fast and ignores stray Data Matrix or PDF417 codes.
- **Several codes in one frame**: empty values are dropped, then a 1D barcode wins over QR; otherwise the first code is used.
- **Scan window**: a rectangle drawn by `ScanWindowOverlay` is also passed to `MobileScanner.scanWindow`, so only what is inside the drawn frame is decoded. Everything outside is dimmed.
- **Zoom hunt**: `ZoomHuntController` zooms in to read distant codes. It starts when the camera zooms by itself (ML Kit's Android `autoZoom` found a code it cannot decode yet), or after 1.5 s with nothing decoded. It steps up every 350 ms, rests 10 s between hunts, and `ZoomGlide` ramps smoothly between steps instead of snapping. When a hunt ends with no decode it calls `onGiveUp` as the zoom returns to wide; tap-to-scan uses that to end the request. A pill on the frame shows "Zooming in…" or "Zoomed in" with a level bar.
- **One scan at a time**: while a result is being handled (including any dialog the caller opens, because the callback is awaited), further reads are ignored.
- **Cooldown**: in continuous mode the same code is ignored for 1.5 s after handling ends; a different code is accepted at once.
- **Tap-to-scan** (`tapToScan`): the camera runs but ignores detections until **Scan +1** is pressed. A press accepts one barcode, then shows "Saving..." while the caller handles it. If no code is read, the request ends at the end of one zoom pass (10 s backstop; 2 s on a device without zoom) with "No barcode found. Tap Scan to try again." Native auto-zoom is off in this mode and the zoom hunt starts on the press, not on a timer. **Complete Scanning** waits for the scan in flight, then closes the page. A torch button sits beside **Scan +1**; in landscape the Complete button moves to a side slot.
- **Pause**: the camera is paused only when the page is about to pop, to avoid a close/reopen race that used to strand the preview.
- **Flashlight**: toggles the torch; a device without one shows "Flashlight is not available on this device."
- A debug-only hot-reload workaround pauses and resumes the camera on Android.

## Text (OCR) behaviour

1. On open, the text scanner immediately launches the camera capture; **Camera** and **Gallery** buttons re-run it.
2. ML Kit returns blocks of lines of word pieces.
3. No text: warning snackbar "No text detected. Try another image." Otherwise a success beep (when enabled) and `TextScanSelectionSheet` (since 2026-10):
   - every **line exactly as read** comes first, so whatever is printed on the label can always be picked as is;
   - then **suggestions**: code-like text from `ocr_code_candidates.dart`. These are digit-bearing pieces, with neighbours ML Kit split apart re-joined ("26 22" → "2622"), and a short bracketed tag kept as part of the code ("000 043 206 56 (G)");
   - "Show all words" adds every single word, with a search box.
4. Picking a text returns it to the caller. **Retake** reopens the camera. Swiping the sheet away returns nothing.

Text mode exists for references printed without a barcode, such as PO, SO or DO numbers on a document.

## Handheld (keyboard-wedge) scanners

Rugged handhelds type the scanned code as key events and finish with Enter. The app supports this in three ways:

| Mechanism | Where | How |
| --- | --- | --- |
| Focused text field | Any search bar or `AppTextField` | The scan lands in the field; Enter fires `onSubmitted`. `StockTextField` verifies the code after a 500 ms debounce. |
| Global `HardwareKeyboard` handler | Stock Information search page | Buffers characters when **no** editable field has focus; Enter routes the buffer into the search. The buffer resets if Enter does not arrive within 500 ms. |
| Global handler plus dedicated page | Picking Quick Add (`QuickAddHandheldPage`) | Same buffering; used instead of the camera Quick Add when Settings has **Handheld barcode scanner** on (`AppSettingsProvider.isHandheld`). Basket is optional. |
| Shared `HardwareScanBuffer` (`hardware_scan_listener.dart`, since 2026-10) | Packing Check (check page and quantity sheet), Stock Verification (My Verifications and detail page) | A pure buffer with an explicit clock, unit-tested: characters collect until Enter, and a pause over 500 ms discards the buffer so a stray key never joins the next scan. My Verifications accepts a scanned **document** number to open or create a verification. |

Every other feature ignores the handheld preference and opens the camera when **Scan** is tapped. The preference is stored in secure user preferences, so it survives restarts but not a reinstall.

## Who opens the scanner and what they do with the result

| Caller | Mode and options | Result handling |
| --- | --- | --- |
| `AppScaffold` search bar (`showScanner: true`): Stock Check lists, details, add and edit pages; Picking "My Pick" details and history; Stock Information search; Stock Movement and Stock Take entry forms; Verification detail form | Barcode, switchable, pops | Passed to the page's `onScannerResult`, normally written into the search box. |
| `StockTextField` (Utility widget used by entry forms) | Barcode, switchable, `playCaptureSound: false` | Written into the field and verified against the server stock master (`getStockByCode`); success or warning beep by result. See [[warehouse-mobile Feature - Utility]]. |
| `BinShelfDropdown` (Utility) | Barcode, switching configurable, beep suppressed when validating | With `validateOnScan`: checks the bin exists, then beeps; otherwise selects it directly. |
| Picking Quick Add (`QuickAddScannerPage`) | Two `ScannerActionMode`s, **Basket** and **Item**, starts in Item, continuous, own beeps | Basket mode sets the active basket; Item mode adds one quantity to the matching line. Back runs a save-and-leave flow. See [[warehouse-mobile Feature - Picking and Returns]]. |
| Picking edit page | Barcode, switchable | Fills the basket field ("Basket scanned: …"). |
| Stock Check "My Check" details | Barcode, switchable | Fills the search box and runs the line search. |
| Stock Movement entry form | Barcode, switchable to text | Fills **Reference No**. |
| Stock Verification `SVScannerPage` | Barcode only, continuous | Resolves a scanned verification document while a spinner overlays the camera. |
| Stock Verification count list Quick Scan +1 (`SVCountList`) | **Barcode** (tap-to-scan, large preview, footer and scanned-stock list) and **Text (OCR)** modes, `playCaptureSound: false` | Each **Scan +1** press adds one to the stock's counted line; a text scan closes the scanner and the user confirms the stock. A summary snackbar reports added and ignored scans on exit. See [[warehouse-mobile Feature - Stock Verification]]. |
| Progress Tracker | Barcode, switchable | Resolves the scanned document and its stage. |
| Document Information | Own `DIBarcodePage`, not `ScannerPage` | See [[warehouse-mobile Feature - Document Information]]. |

## Permissions

- Android manifest declares `CAMERA` (plus `RECORD_AUDIO` and legacy storage permissions). iOS declares `NSCameraUsageDescription` ("…scan barcodes and capture images").
- The app does not request camera permission itself; it relies on the scanner plugin and `image_picker` to prompt on first use.

## Edge cases

- Scanned values are trimmed by `ScannerPage` and again by most callers. Case is preserved; callers that compare stock codes lowercase both sides.
- A failing or stalled audio player never blocks the scan loop: the capture beep is fire-and-forget with errors swallowed.
- Exceptions in a caller's handler are logged and the scanner re-arms.
- In continuous mode the system back gesture is the only exit unless the caller supplies `leading`.

## Gotchas and known issues

- Since 2026-10 Document Information's `DIBarcodePage` embeds the shared `BarcodeScanner`, so there is one camera scanner implementation.
- Unfocused handheld input is handled on Stock Information, Picking Quick Add, Packing Check and Stock Verification. On other pages a handheld scan with no focused field is lost.
- The repository guide `CLAUDE.md` lists scanning features but not the handheld mode; follow the code.

## Open questions

- Should the handheld preference also switch Stock Check, Stock Take, Stock Movement and Verification to keyboard capture instead of the camera?

## Source

- [scanner/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/2bff1be/lib/features/scanner) · [scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/scanner/presentation/pages/scanner_page.dart) · [barcode_scanner.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/scanner/presentation/widgets/barcode_scanner.dart) · [text_scanner.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/scanner/presentation/widgets/text_scanner.dart) · [text_scanner_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/scanner/services/text_scanner_service.dart) · [scanner_audio_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/scanner/services/scanner_audio_service.dart)
- [app_settings_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/providers/app_settings_provider.dart) · [app_scaffold.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/presentation/widgets/layouts/app_scaffold.dart)
- Handheld input: [si_search_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_information/presentation/pages/si_search_page.dart) · [quick_add_handheld_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/presentation/pages/quick_add_handheld_page.dart) · [stock_text_field.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/utility/presentation/widgets/stock_text_field.dart)
- Callers: [quick_add_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/presentation/pages/quick_add_scanner_page.dart) · [sv_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/pages/sv_scanner_page.dart) · [sv_count_list.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/widgets/sv_count_list.dart) · [bin_shelf_dropdown.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/utility/presentation/widgets/bin_shelf_dropdown.dart) · [AndroidManifest.xml](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/android/app/src/main/AndroidManifest.xml)
