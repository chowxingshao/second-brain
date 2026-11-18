---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, appointment]
---

# Greenplus_Mobile Feature - Appointment

Source: [appointment feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_appointment). See [[Greenplus_Mobile - Workshop Features]] and [[Greenplus_Mobile - Document Transfers]].

## Staff flow

The appointment list opens records for add, edit and view and offers a **Transfer to Job Order** action. The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_appointment/presentation/screens/appointment_form_screen.dart) has one section for the booking, customer, vehicle and timing. A vehicle can be selected from registrations or entered as an unregistered vehicle with free-text registration number; the latter has no `RegisterID` yet.

The booking date and time are one saved `appointmentDate`, not a `TimeSlotID`. The form asks [time-slot availability](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance/time_slot_setting) for the chosen day, presents bookable slots and combines the selected slot start with the calendar date. The backend checks capacity and time rules again during save. A rejected slot leaves the form open for another choice.

Even a new appointment loads the server's document settings with `id: 'new'` and an empty `documentNumberPrefix`, so the generated document number follows the backend. The [data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_appointment/data/datasources/appointment_remote_data_source.dart) handles list, get, save, delete, status update, transfer lookup and vehicle linking through `/api/Appointment`.

## Handoff to job order

The [list action](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_appointment/presentation/screens/appointment_list_screen.dart) fetches a transfer result. For an unregistered vehicle it opens a prefilled registration form, links the saved registration back to the appointment, and retries the job-order handoff. The new job order receives header fields such as vehicle, customer, contact, mileage, remarks and appointment ID. No stock lines or images are copied in this handoff. A locked appointment cannot transfer.

## Change points

- Keep the unregistered-vehicle path separate from the registered selector; it affects the later linking step.
- Change slot selection together with the availability query and backend save validation.
- If transfer fields change, inspect both this list action and [[Greenplus_Mobile Feature - Job Order]]'s header prefill.

## API and data details

| Operation       | Endpoint / behavior                                                                                                   |
| --------------- | --------------------------------------------------------------------------------------------------------------------- |
| List and load   | `/api/Appointment/list` and `/api/Appointment/Get`; `Get` supplies document defaults even for `id: 'new'`             |
| Save and delete | `/api/Appointment/save` takes the appointment DTO as raw JSON with `id`/`del` in the query; `/delete` handles removal |
| Status          | `/api/Appointment/UpdateStatus` drives the Pending/Done action in the list                                            |
| Transfer        | `/api/Appointment/GetForTransfer` supplies the job-order seed; `/LinkVehicle` connects a newly registered vehicle     |

The saved header includes `DocumentNo` on edit, `IssueBy`, vehicle registration, customer identity and contact, email, service type, remarks and `AppointmentDate`. `ModifiedDate` is carried for the backend's optimistic-lock check. The backend generates a new document number, but an existing one must round-trip on edit. See the [appointment field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_appointment.md) for the read/write classification of every field; some older “not wired” statements in that audit predate the current transfer UI.

Availability is not just a visual hint. The form derives a date/time from the chosen chip, then the save endpoint may reject a newly full or invalid slot. A correct error path keeps the draft and lets staff pick another time instead of losing the appointment details.

