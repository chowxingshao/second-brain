---
created: 2026-11-14
status: active
tags: [despatch, despatch-web, react, architecture]
updated: 2026-12-08
---

# despatch-web - Architecture

A Create React App single-page app. Pages call [[despatch-api]] through small hooks built on one axios wrapper (`baseapi`), which adds the stored token and session id to every request and turns errors into SweetAlert dialogs. Live driver positions come from an MQTT broker the browser connects to directly over WebSocket. There is no global state library: each page holds its own state through hooks, and the signed-in company sits in `localStorage`.

Related: [[despatch-web]] · [[despatch-web - Auth and Customer Access]] · [[despatch-web - Live Tracking]] · [[despatch-web - UI and Components]] · [[despatch-api - Architecture]]

Last checked against source: 2026-11-17, commit `92225eb`.

Source: [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) · [baseapi.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js) · [httpService.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/httpService.js) · [useMqtt.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useMqtt.js) · [useMqttService.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) · [tokenUtils.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/utils/tokenUtils.js) · [package.json](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/package.json)

## Stack

| Concern | Choice |
| --- | --- |
| Build | Create React App, `react-scripts` 5 |
| UI | React 18, MUI 6 (some), hand-written CSS in `src/style/` |
| Routing | React Router 7 |
| HTTP | axios through `httpService.js` and `baseapi.js` |
| Maps | `@vis.gl/react-google-maps` (also `@react-google-maps/api` installed) |
| Live data | `mqtt` (MQTT over WebSocket) |
| Charts | Recharts 3 |
| Dialogs and toasts | SweetAlert2, own toast helper |
| Dates | dayjs |

## Folder layout

| Folder | Holds |
| --- | --- |
| `src/pages` | `SignInPage`, `ConsignmentPage`, `ConsignmentDetail`, `ReturnPage`, `AssignDispatcher`, `DispatcherPage`, `ReportPage`, `LocationPage`, `CustomerPage`, `PrivacyPage` |
| `src/hooks` | One hook per API area: `useAuth`, `useConsignment`, `useConsignmentDetail`, `useDispatcher`, `useReport`, `useActiveRoute`, `useBreadcrumbs`, `useMqtt` |
| `src/services` | `baseapi.js`, `httpService.js`, `useMqttService.js` |
| `src/components` | `layouts`, `tables`, `forms`, `maps`, `common`, `customers`, `sidepanel` |
| `src/utils` | Dates, map helpers, token decoding, toasts, common helpers |
| `src/style` | One CSS file per area |

## Routes

| Path | Page | Access |
| --- | --- | --- |
| `/`, `/signin` | Sign in | Public |
| `/consignment` | Consignment list | Signed in |
| `/consignment/:consignmentCode` | Consignment detail | Signed in |
| `/return` | Returns list | Signed in |
| `/assign/:consignmentCode` | Pick a dispatcher for a return | Signed in |
| `/dispatcher` | Dispatchers | Signed in |
| `/report` | Performance report | Signed in |
| `/location` | Live map | Signed in |
| `/customer?token=` | Customer tracking page | Public (but see [[despatch-web - Auth and Customer Access#Customer page]]) |
| `/privacy` | Privacy policy | Public |

"Signed in" means `ProtectedRoute` found a token **and** a session id in `localStorage`. It does not check expiry. Commented-out routes and menu items remain for Splash, Status, Register, Generate Links and Profile.

## API client

- Base URL: `https://despatch-api.greenstem.com.my` (since `64d813d`), or `http://localhost:<port>` when the page runs on `localhost`. There is no environment file.
- `baseapi.options()` adds only `X-Session-Id` from `localStorage` (since `2fd06bf`; the backend holds the token). A `401` clears storage and goes to `/signin`. See [[despatch-web - Auth and Customer Access]].
- `httpService` unwraps the API envelope: when the body has a `data` field, the hook receives `data` directly and the full envelope as `apiResponse`.
- `handleError`:
  - no response: "Network Error" dialog;
  - `canRetry` in the body: rethrown so the page can ask to confirm;
  - otherwise a dialog by status (401 "Please login again", 404, 400, default).

  Clearing the session on `401` is commented out, so an expired user stays on the page and sees the dialog on every call.

Because [[despatch-api - Architecture#Errors|the API returns 500 for every failure]], the dialog's status-based titles rarely match the real problem; the message carries it.

## MQTT client

`useMqtt` connects to the broker over secure WebSocket with a **username and password written in the source**. These are the same values the API once committed. `useMqttService` subscribes to `greenstem/<companyCode>/+/location`, or one dispatcher's topic. It reads `companyCode` from the stored company (`loggedInUser`, since `2fd06bf`) and keeps the latest `{ dispatcherCode, userProfileImage, lat, lng, timestamp }` per dispatcher, including retained messages. The phone publishes those messages (see [[despatch-mobile - Tracking and Sync]]).

Anyone can read the credentials from the site's JavaScript and subscribe to `greenstem/#`, which shows every company's drivers.

## Configuration and build

- No `.env`. The API host and broker URL are constants in source.
- The Google Maps API key and map id come from the signed-in company object (`loggedInUser` in `localStorage`) and are **logged to the browser console** when the map loads.
- `npm run build` produces a static bundle. There is no deployment pipeline in the repo.

## Known issues

1. MQTT credentials in browser code; anyone can watch every driver.
2. No token expiry check and no refresh: expired sessions loop on "Please login again".
3. Token and session id in `localStorage`.
4. Maps API key printed to the console.
5. Two Google Maps libraries installed; one would do.
