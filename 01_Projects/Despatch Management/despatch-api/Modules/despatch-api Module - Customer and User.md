---
created: 2026-11-17
tags: [despatch, despatch-api, module]
status: active
---

# despatch-api Module - Customer and User

Two one-endpoint controllers. **Customer** lets a dispatcher correct a customer's map position, for example after finding the real drop-off point. **User** uploads the signed-in user's profile photo, which is stored by [[Cloud Verification]], not in Despatch.

Related: [[despatch-api]] · [[despatch-api Module - Consignment]] · [[despatch-api - Data Model]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [CustomerController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/CustomerController.cs) · [UserController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/UserController.cs) · [Customer model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Customer.cs)

## `PUT api/Customer/UpdateLocation`

Body `{ customerCode, latitude, longitude }`. It finds the customer in `Customer_tbl` (the desktop system's own customer table), sets the coordinates and commits. The reply is "<name> location had been changed to <lat>, <lng>"; an unknown code returns `404`. Coordinates are not validated, and any signed-in user can move any customer. The new position is used by the next route built for that customer, but not by routes already stored.

## `POST api/user/uploadProfileImage`

Multipart field `Image`. The API forwards the file to Cloud Verification `User/{userCode}/uploadProfileImage` with the caller's token and returns Cloud Verification's answer and status code. The user code comes from the token. The image URL then comes back in later logins as `userProfileImage`.
