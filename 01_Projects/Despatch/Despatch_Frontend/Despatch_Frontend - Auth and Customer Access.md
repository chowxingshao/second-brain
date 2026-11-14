---
created: 2026-11-14
status: active
tags: [despatch, frontend, auth, customer]
---

# Despatch_Frontend - Auth and Customer Access

Source: [web auth at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js), reviewed 2026-11-14. Related: [[Despatch_Frontend]] · [[Despatch_Backend - Auth and Sessions]].

## Operations login

[SignInPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/SignInPage.js) calls `useAuth.login`. The hook posts credentials to `/api/auth/website-login` on [[Despatch_Backend]], which forwards them to [[Cloud Verification]]. If more than one company is available, the page asks the operator to select one and retries with `companyCode`. Full success returns token, Despatch session ID and company information.

[baseapi](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js) stores the bearer token and session ID in browser localStorage and sends them with later API requests. [ProtectedRoute](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) requires both values for operations pages. The backend retains the selected tenant's database credential.

## Customer tracking link

The [customer page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) reads a `token` query parameter and calls the [full-detail-by-token hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignmentDetail.js). It displays consignment progress, dispatcher details, route and location. It is mounted outside `ProtectedRoute` in [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js).

**Possible integration gap:** the [backend detail controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentDetailController.cs) marks the token route `AllowAnonymous`, but [custom middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) still requires a token and Despatch session for every path outside `/api/auth` and `/swagger`. A customer without an operations session may therefore receive 401. This is inferred from source and has not been tested against a running deployment.

## Security observation

The [MQTT hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useMqtt.js) contains a broker credential in client-side source and logs connection options. A browser bundle cannot keep that credential secret. Review broker permissions and rotate the credential if it was intended to be private. No credential value is reproduced here.

## Browser session details

[useAuth](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) sends email/password and optional `companyCode`. A `requiresCompanySelection` response leads [SignInPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/SignInPage.js) to show the available companies and repeat login with the chosen code. On success the hook stores bearer token, session ID and company object. `ProtectedRoute` checks only that token and session ID exist; it does not validate token expiry. The company object also supplies Google Maps configuration to the map utility.

The SignIn page's **Remember Me stores email and plaintext password in localStorage** after a successful login. This is independent of Cloud Verification's server-side device/session policy and exposes the password to scripts running in the browser origin. It should be replaced with a safer mechanism before calling the convenience feature production-ready.

## Customer token boundary

The customer URL uses a consignment token, not a normal operations login. [CustomerPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) loads one consignment, status/progress, delivery and dispatcher details, live MQTT location and planned route. React allows `/customer` outside the protected shell. However Backend's custom middleware currently excludes only `/api/auth` and `/swagger`, while the detail controller's `AllowAnonymous` is applied later. A new browser with no operations token/session may therefore fail before its token lookup runs. Confirm this end to end and explicitly exempt or redesign the intended customer path in Backend.
