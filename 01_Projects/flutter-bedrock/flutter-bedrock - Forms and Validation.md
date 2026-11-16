---
created: 2026-11-16
tags: [flutter-bedrock, flutter, forms, validation]
---

# flutter-bedrock - Forms and Validation

I use Flutter `Form` and shared labelled controls for input, then translate server validation into a typed `ValidationException`. The Items form shows both halves: fast local checks before a request and field-level feedback after the backend rejects one. Product forms can change rules, but should keep the visible labels, enabled/loading state and error path consistent. [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/item_form_screen.dart) · [Shared text field](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/forms/app_text_field.dart)

Related: [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - Localization and Formatting]].

## Shared control contract

`AppTextField` wraps `TextFormField` with an external `AppFieldLabel`, required marker, hint/helper/error text, focus and disabled states, keyboard configuration, formatting, obscured input, validation and change/submit callbacks. It uses central `AppInputTheme` and supports rounded/pill shape. `AppTextArea` extends the same language for multi-line input. `AppDropdownField` wraps `DropdownMenu` with a matching-width menu and central styling; it keys the menu by selected value and options so asynchronously arriving choices can apply a preselected value. [Text field](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/forms/app_text_field.dart) · [Text area](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/forms/app_text_area.dart) · [Dropdown](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/forms/app_dropdown_field.dart)

The shared library also has autocomplete, checkbox/switch/radio, slider/range, date/time/range/calendar and selection controls. I use these instead of raw Material equivalents in app/features/catalog screens so focus, validation, sizing and theming change in one place. `Row`, `Column`, `Text`, `Padding`, `Form` and descriptor objects remain ordinary Flutter building blocks. [Inventory](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/component-inventory.md) · [UI conventions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ui-conventions.md)

## Items form lifecycle

1. A create form starts blank; an edit form starts from a fetched `Item`.
2. The local `Form` requires a trimmed nonempty name of at most 120 characters and description no longer than 2000. It offers active/archived status.
3. `_save` prevents concurrent submissions, disables fields while saving and uses `PopScope` to prevent leaving during the request.
4. `ItemRepository.create/update` returns `Result`. On success the list refreshes and the form closes.
5. On a `ValidationException`, field names are mapped to localized inline errors. Editing a rejected field clears that server marker. A duplicate-name `ITEM_EXISTS` shows localized conflict text; other failures show a generic localized error.

[Form implementation](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/item_form_screen.dart) · [Mock validation](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

`ErrorMapper` accepts common `errors` or `details.fields` maps. If a real backend uses another shape, I adjust that mapping at the boundary rather than parsing raw response bodies in every form. I localize product error codes and field hints; a server's diagnostic message is not automatically safe, clear user copy. [Mapper](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/error/error_mapper.dart)

## Mobile checks before shipping a form

- Check narrow phones, keyboard open, safe areas and `TextScaler` near 2. Long Malay/Chinese labels should wrap without hiding the action.
- Check focus order, labels, disabled state and screen-reader feedback. Autovalidation on interaction should not announce an error before a user has a chance to type.
- Check a slow or failed submit, a 422 field error, a 409 conflict and back navigation during save.
- Check date/time and dropdown behavior with RTL test direction, even though the shipped languages are LTR.

[Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/testing.md) · [Shared control tests](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test/shared/widgets)
