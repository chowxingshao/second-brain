---
created: 2026-11-14
status: active
tags: [despatch, despatch-web, authentication]
---

# despatch-web - Auth and Customer Access

Company staff sign in with their Cloud Verification email and password through [[despatch-api]]. A user who belongs to several companies picks one. The token, session id and company object are kept in `localStorage`. The public customer page takes a link token from the URL and is meant to work without signing in, but as built it only works in a browser where a staff member is already signed in.

Related: [[despatch-web]] · [[despatch-web - Architecture]] · [[despatch-api - Auth and Sessions]] · [[despatch-api Module - Consignment]] · [[Despatch Management - Cloud Verification Integration]]

Last checked against source: 2026-11-17, commit `92225eb`.

Source: [useAuth.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) · [SignInPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/SignInPage.js) · [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) · [CustomerPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) · [useConsignmentDetail.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignmentDetail.js) · [useMqttService.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js)

## Sign in

1. `POST /api/auth/website-login` with `{ email, password, companyCode? }`.
2. If the reply has `requiresCompanySelection`, the page shows `availableCompanies` and sends again with the chosen `companyCode`.
3. On `{ token, sessionId, company }`: save `Authorization` (`Bearer <token>`), `sessionId` and `loggedInUser` (the company JSON, including its Google Maps key and map id) in `localStorage`, then go to the app.
4. Any other reply shows its message.

There is no forgot-password link on the website (the API has the routes) and no "remember me". Sign out clears the token and session id.

## Staying signed in

- `ProtectedRoute` only checks that a token and session id exist.
- Website (company) tokens are **never refreshed**. When one expires, the API answers `401 "Session expired"`. The site shows "Please login again" but does not clear storage or redirect, so the user must sign out by hand.
- The API session also ends after 8 idle hours or an API restart, with the same effect.

## Customer page

`/customer?token=<customer link token>`. The link token is created when a dispatcher starts the delivery (see [[despatch-api Module - Consignment#Start, step by step]]).

What it does:

1. Calls `GET /api/ConsignmentDetail/GetConsignmentWithFullDetailsByToken/{token}` and again every **30 s**.
2. Shows a progress tracker (`Progress`), the driver card (`DriverDetail`), the stock lines, and a map with the customer and the driver.
3. Takes the driver's live position from MQTT topic `greenstem/<companyCode>/<dispatcherCode>/location`.

Why it fails for a real customer:

- The API call carries `Authorization` and `X-Session-Id` from `localStorage`, which a customer's browser does not have. The API's auth middleware rejects it before the endpoint's `[AllowAnonymous]` applies, and the session is also what selects the customer database.
- The MQTT subscription needs `companyCode`, which is read from the stored staff JWT. A customer has none, so there is no live dot.
- An `ETA` label exists, but nothing ever sets its value.

In a browser already signed in as staff of the same company, the page works.

## Known issues

1. The customer page needs a staff session (see above).
2. No token refresh; expired users are not sent back to sign in.
3. Credentials and the company's Maps key sit in `localStorage`.

## Open questions

- Should the API expose a truly public token endpoint that resolves the company from the link token?
