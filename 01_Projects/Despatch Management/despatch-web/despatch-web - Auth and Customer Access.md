---
created: 2026-11-14
updated: 2026-12-08
status: active
tags: [despatch, despatch-web, authentication]
---

# despatch-web - Auth and Customer Access

Company staff sign in with their Cloud Verification company email and password through [[despatch-api]]. A user whose email belongs to several companies picks one. The browser keeps only the Despatch **session id** and the company object in `localStorage`; the Cloud Verification tokens stay on the backend, which refreshes them. The public customer page takes a link token from the URL and is meant to work without signing in, but as built it only works in a browser where a staff member is already signed in.

Related: [[despatch-web]] · [[despatch-web - Architecture]] · [[despatch-api - Auth and Sessions]] · [[despatch-api Module - Consignment]] · [[Despatch Management - Cloud Verification Integration]] · [[Cloud Verification - Decisions]]

Last checked against source: 2026-12-08, commit `2fd06bf`. The sign-in changed on 2026-11-27 in `2fd06bf`, together with the backend's `company-login`.

Source: [useAuth.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/hooks/useAuth.js) · [baseapi.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/services/baseapi.js) · [SignInPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/pages/SignInPage.js) · [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/App.js) · [userUtils.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/utils/userUtils.js) · [CustomerPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/pages/CustomerPage.js) · [useConsignmentDetail.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/hooks/useConsignmentDetail.js) · [useMqttService.js](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/services/useMqttService.js)

## Sign in

1. `POST /api/auth/company-login` with `{ email, password, companyCode? }`.
2. If the reply has `requiresCompanySelection`, the page shows `availableCompanies` and sends again with the chosen `companyCode`.
3. On `{ sessionId, company }`: save `sessionId` and `loggedInUser` (the company JSON: code, name, email, Google Maps key and map id) in `localStorage`, then go to the app. No token is stored.
4. Any other reply shows its message.

"Remember me" keeps the **email** only. The page deletes any `rememberedPassword` an older version saved. There is no forgot-password link on the website (the API has the routes).

## Staying signed in

- Every request sends only `X-Session-Id`. The backend puts its own access token on the request and refreshes it shortly before it expires (see [[despatch-api - Auth and Sessions#Website token refresh]]).
- `ProtectedRoute` treats a stored `sessionId` as signed in.
- A `401` from the API means the sign-in really ended. `baseapi` clears `Authorization` (left over from the old sign-in), `sessionId` and `loggedInUser`, shows the message, and goes to `/signin` after 1.5 seconds.
- The sign-in ends after 8 idle hours (the backend session), 12 hours after login (Cloud Verification ends it), or when the backend restarts.

## Sign out

`baseapi.signOut()` calls `POST /api/auth/company-logout`, which ends the sign-in at Cloud Verification too, then clears storage. A failed call still signs out locally.

The sidebar shows the signed-in company's name, or "Guest" when there is none.

## Customer page

`/customer?token=<customer link token>`. The link token is created when a dispatcher starts the delivery (see [[despatch-api Module - Consignment#Start, step by step]]).

What it does:

1. Calls `GET /api/ConsignmentDetail/GetConsignmentWithFullDetailsByToken/{token}` and again every **30 s**.
2. Shows a progress tracker (`Progress`), the driver card (`DriverDetail`), the stock lines, and a map with the customer and the driver.
3. Takes the driver's live position from MQTT topic `greenstem/<companyCode>/<dispatcherCode>/location`.

Why it fails for a real customer:

- The API call carries `X-Session-Id` from `localStorage`, which a customer's browser does not have. The API's auth middleware answers `401 "Missing access token."` before the endpoint's `[AllowAnonymous]` applies, and the session is also what selects the customer database.
- Since `2fd06bf` that `401` sends the customer to the staff sign-in page after 1.5 seconds.
- The MQTT subscription needs `companyCode`, now read from `loggedInUser`. A customer has none, so there is no live dot.
- An `ETA` label exists, but nothing ever sets its value.

In a browser already signed in as staff of the same company, the page works.

## Known issues

1. The customer page needs a staff session, and now redirects a customer to sign-in (see above).
2. The session id and the company's Maps key sit in `localStorage`. The Maps key is a browser key; the session id is enough to act as the signed-in company until the session ends.

## Open questions

- Should the API expose a truly public token endpoint that resolves the company from the link token?
