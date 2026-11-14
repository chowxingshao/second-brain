---
created: 2026-11-14
status: active
tags: [despatch, frontend, architecture, react]
---

# Despatch_Frontend - Architecture

Source: [repository at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb), reviewed 2026-11-14. Related: [[Despatch_Frontend]] · [[Despatch_Frontend - Operations Screens]] · [[Despatch_Frontend - Live Tracking]].

## Stack and page structure

This is a React 18 app built with Create React App, React Router, Axios, DevExtreme, MUI, Google Maps and MQTT, as declared in [package.json](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/package.json). [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) defines the routes. Authenticated operations pages sit under `ProtectedRoute` and the common [Layout](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/Layout.js). Sign-in has its own layout; customer tracking and privacy pages are outside the operations layout.

The source is organized by role: [pages](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/pages) compose screens, [hooks](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/hooks) own API calls and state, [services](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/services) handle HTTP and MQTT, and [components](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components) hold tables, maps, forms and layouts. CSS is split between global styles, page styles and theme files.

## Data flow

`page → hook → baseapi → HTTP helper → [[Despatch_Backend]]`. The [base API](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js) chooses the backend origin and adds the saved bearer token and Despatch session ID. [httpService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/httpService.js) wraps Axios and unwraps the backend's `data` envelope when present. The [hooks](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/hooks) expose loading, data and action functions to screens.

For the map, the page also calls an [MQTT service](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js). That path supplies current positions, while HTTP supplies consignments, confirmed routes and stored breadcrumbs.

## Authentication boundary

The [login hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) posts to Despatch Backend's website-login route. Backend calls [[Cloud Verification]] and returns a token, session ID and company on success. `ProtectedRoute` checks for a saved token and session ID before showing operations pages. See [[Despatch_Frontend - Auth and Customer Access]].

## Maintenance entry points

- Add or change a page route in [App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js), its navigation in the [layout components](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components/layouts), and the matching hook/API call.
- Backend contract changes usually touch a [hook](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/hooks) and the associated page. Check both success envelope and error behavior in [httpService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/httpService.js).
- The repository README is generic Create React App text. The source files above are the useful map of the current application.

## Route boundaries

[App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) defines three areas: sign-in under `AuthenticationLayout`; protected dispatcher/report/consignment/return/location/detail/assignment routes under the operations `Layout`; and standalone `/customer` and `/privacy`. `ProtectedRoute` checks only whether token and session ID exist in browser storage. It does not verify expiry before render; server errors and hook behavior handle later failure. The [Sidebar](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/Sidebar.js) and [NavigationBar](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/NavigationBar.js) expose the main operations destinations.

## Service and state boundaries

[baseapi](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js) resolves an API origin, adds `Authorization` and `X-Session-Id`, saves new session values and centralizes error handling. [httpService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/httpService.js) wraps Axios verbs, multipart and downloads and unwraps `ApiResponseDto.data` when present. Hooks are page-level adapters: they store loading/error/data and expose operations. A hook relying on an unwrapped `data` must also handle auth's different response shapes and any backend `canRetry` envelope.

The map flow crosses HTTP and MQTT. [useMqttService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) subscribes to `greenstem/{companyCode}/+/location` for all dispatchers or a single code, parses fixes and keeps latest positions in React state. HTTP hooks fetch OnTheWay consignments, active route and breadcrumbs. [LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) combines them into markers and polylines. See [[Despatch_Frontend - Live Tracking]].

## Maintenance risks in current source

- Browser login stores token, session ID and company in localStorage. The sign-in page also stores a remembered plaintext password when Remember Me is selected; this is separate from the session token.
- The browser map logs the loaded Google Maps API key and map ID. Browser keys must be restricted appropriately and key logging should be removed if it exposes unnecessary details.
- Only [App.test.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.test.js) is visible as an application test entry in this source tree. Page-level behavior and the customer integration are not established by a broad automated test suite here.
- The code uses Create React App and page CSS, not the Flutter app's theme/feature architecture. See [[Despatch_Frontend - UI and Components]] for the browser UI structure.
