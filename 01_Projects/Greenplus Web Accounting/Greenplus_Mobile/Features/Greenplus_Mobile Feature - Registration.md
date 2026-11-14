---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, registration]
---

# Greenplus_Mobile Feature - Registration

Source: [registration feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_registration). See [[Greenplus_Mobile - Backend Contract]].

## Vehicle record

The [registration form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_registration/presentation/screens/registration_form_screen.dart) has Car Details, Customer Details and Next Service sections. It stores registration and vehicle identifiers, model/brand, mileage and customer/contact details used by later workshop documents. Car brand filters car model choices. Choosing a customer fills related contact fields. New records seed next mileage from current mileage on first save.

Staff can scan vehicle text with the camera and run VIN lookup to fill vehicle details. Three separate debounced checks guard duplicate registration, chassis and engine numbers. The [remote data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_registration/data/datasources/registration_remote_data_source.dart) treats the API's expected negative duplicate response as “available,” even though the global `status:false` interceptor normally raises an error. Keep that feature-specific recovery when changing validation.

An unregistered appointment can open this form with a prefill. On successful save it returns the saved registration code so the appointment flow can call `LinkVehicle` without another lookup. This is a specific handoff; ordinary registration creation has no appointment context.

## Additional Info and data preservation

An optional fourth section holds commercial-vehicle information. `GET /api/FieldSetting?form=Registration` controls visibility and captions by company. The section can be hidden while its stored values still exist. The backend writes all Additional Info fields on **every** registration save, so the DTO and form must load and submit them even when hidden. Dropping them would erase values entered on the web. The fields include vehicle type, intercooler/turbo, axle, BTM/BDM, Puspakom centre and due dates. [Contract guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) lists the full preservation set.

## Change points

- Preserve `compressedId` from VIN lookup as an external key for maintenance schedule calls.
- Keep duplicate checks independent so one field's failure does not mask another.
- Verify a save round trip against web-entered Additional Info before trimming DTO fields.

## API and form details

`/api/WKRegistration/Get` returns registration fields directly rather than the `{id, model}` envelope used by several other documents. `/save` sends raw DTO JSON, with `id` and `del` in the query. Separate endpoints check registration number, engine number and chassis number. Vehicle Type and Puspakom lookups live on this controller, not `/api/Utilities`; `FieldSetting` supplies optional-field visibility.

The current form shows **Current Mileage** as editable and **Next Service Mileage** as read-only. On a new registration it seeds `NextMileage` from the current reading; edits preserve the prior next-service value. The Next Service Date picker is also read-only and a new record falls back to the current date if no value exists. Registration Date is displayed but disabled in all modes. These details come from the [current form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_registration/presentation/screens/registration_form_screen.dart); the repository's [field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_registration.md) includes earlier observations that no longer match every visible control.

One current VIN mapping deserves review: the form reads `carInfo('EngineModel')` and assigns it to its engine-number controller. If the VIN provider means an engine model name, that would put it in the backend `EngineNo` field. This is a source observation, not a verified data error; check a real VIN response before changing the mapping. The registration's `ModifiedDate` also participates in optimistic locking, so preserve its read/write round trip.

