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
