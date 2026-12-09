---
created: 2026-11-16
tags: [flutter-bedrock, flutter, forms, validation]
---

# flutter-bedrock - Forms and Validation

I use Flutter `Form` and shared labelled controls for input, then translate server validation into a typed `ValidationException`. The Items form shows both halves: fast local checks before a request and field-level feedback after the backend rejects one. Product forms can change rules, but should keep the visible labels, enabled and loading state, leave-guard and error path consistent. [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart) · [Shared text field](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_text_field.dart) · [Forms guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/forms.md) · [Form rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/forms.md)

Related: [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - Localization and Formatting]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Deep Links and Notifications]] · [[flutter-bedrock - Testing]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Shared control contract

`AppTextField` wraps `TextFormField` with an external `AppFieldLabel`, a required marker, hint, helper and error text, focus and disabled states, keyboard configuration, formatters, obscured input, a validator and change/submit callbacks. It uses the central `AppInputTheme` and takes a rounded or pill `shape`. `AppTextArea` carries the same language to multi-line input (3 to 6 lines by default). `AppDropdownField` wraps `DropdownMenu` with a matching-width menu and central styling; it keys the menu by the selected value and the options so choices that arrive asynchronously can apply a preselected value. [Text field](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_text_field.dart) · [Text area](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_text_area.dart) · [Dropdown](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_dropdown_field.dart)

The shared library also has autocomplete, checkbox, switch, radio group, slider and range slider, date, time, date-time, date-range and calendar controls. I use these instead of raw Material equivalents in app, feature and catalog screens so focus, validation, sizing and theming change in one place. `Row`, `Column`, `Text`, `Padding`, `Form` and descriptor objects stay ordinary Flutter. A source-scan test enforces the raw-control ban; see [[flutter-bedrock - UI Rulebook and Catalog#Reuse rule]]. [Inventory](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-inventory.md) · [UI conventions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ui-conventions.md)

## Form rules

The repo's form rules page has four rules. Only the first is enforced by a check; the other three are review conventions.

| Rule | Check |
| --- | --- |
| Inputs use `AppTextField`, `AppTextArea`, `AppDropdownField` and the other shared controls, not `TextFormField` or `TextField` | `test/tool/shared_widget_usage_test.dart` |
| Validators return localized ARB strings, never English literals | Review |
| An editable form wraps its screen in `AppUnsavedChangesGuard` | Review |
| Fields are disabled and the submit button shows its loading state while a save is in flight | Review |

[Form rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/forms.md) · [Reuse test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/shared_widget_usage_test.dart)

## Items form lifecycle

1. A create form starts blank; an edit form starts from a fetched `Item` (`ItemEditRoute` loads it through `itemProvider`, then shows the form and keeps it on screen while the provider refreshes after a save).
2. The local `Form` requires a trimmed nonempty name of at most 120 characters and a description of at most 2000. It offers an active or archived status.
3. `_save` ignores a second submit, clears old server errors, runs `validate()`, then sets `_saving`. While saving, the fields are disabled and the button shows its loading state.
4. `ItemRepository.create` or `update` returns a `Result`. On success the form invalidates `itemsListProvider` (and the item's own provider when editing), then closes with `popOrGoHome(true)`. A create also logs the `item_created` analytics event and records a significant event for the review prompt.
5. On a `ValidationException`, the rejected field names become inline errors: the form marks those fields and shows one localized "invalid" message under each. Editing a rejected field clears that marker. Any other failure shows one localized message below the fields; a duplicate-name `ITEM_EXISTS` shows the conflict text and every other code the generic error.

The form uses `Form` with a `GlobalKey`, `TextEditingController`s it disposes, and the shared fields' own validators for step 2. [Form implementation](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart) · [Mock validation](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart)

## Unsaved changes

`AppUnsavedChangesGuard(dirty:, busy:, onDiscard:)` wraps the screen. The Items form records its initial values and sets `dirty` when the current values differ, so typing and then undoing is clean. While `busy` (saving), leaving is blocked with no prompt. When `dirty`, a leave attempt on the app-bar back button, Android back or the iOS swipe shows a confirm dialog with a destructive Discard; Discard calls `onDiscard`, which the Items form sets to `popOrGoHome`, so a form opened by a deep link has somewhere to go.

After a successful save the form leaves with `popOrGoHome`, which closes the route without consulting the guard. A `context.go` that replaces the whole stack (an incoming deep link, a sign-out redirect) is not intercepted. The guard's behaviour and that limit are described in [[flutter-bedrock - State and Routing#Unsaved changes]], and the deep-link side in [[flutter-bedrock - Deep Links and Notifications]]. The guard has no catalog story because it only changes behaviour; it is one of the four exemptions in [[flutter-bedrock - UI Rulebook and Catalog#Story coverage and exemptions]]. [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_unsaved_changes_guard.dart) · [Guard test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/shared/widgets/app_unsaved_changes_guard_test.dart)

## Server validation errors

`mapDioException` turns a 400 or 422 into a `ValidationException`. It reads field errors from an `errors` map or from `details.fields`, accepting a list of messages or a single value per field, and keeps non-standard top-level fields as `details`. If a real backend uses another shape, I adjust that mapping at the boundary rather than parsing raw response bodies in every form. I localize product error codes and field hints; a server's diagnostic message is not automatically safe, clear user copy. [Mapper](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/error/error_mapper.dart)

## Mobile checks before shipping a form

- Check narrow phones, keyboard open, safe areas and `TextScaler` near 2. Long Malay and Chinese labels should wrap without hiding the action.
- Check focus order, labels, disabled state and screen-reader feedback. Autovalidation on interaction should not announce an error before a user has a chance to type.
- Check a slow or failed submit, a 422 field error, a 409 conflict, and back navigation both while saving and with unsaved edits.
- Check date, time and dropdown behaviour with RTL test direction, even though the shipped languages are LTR.

The repo's tests for this form are `item_form_test.dart` (a server field error is localized and keeps the entered values) and `item_form_dirty_test.dart` (an untouched form leaves silently, an edit asks, undoing the edit does not, a save leaves without asking) under `test/features/items/`. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/testing.md) · [Item form tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/features/items) · [Shared control tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/shared/widgets)
