---
created: 2026-11-14
updated: 2026-12-08
status: active
tags: [despatch, despatch-web, react, repo]
---

# despatch-web

The Despatch website. Company staff sign in to watch dispatchers live on a map, browse consignments and returns, assign returns to drivers, manage dispatchers, and read performance reports. It also hosts a public **customer page** meant to show one delivery's progress and the driver's position. It is a Create React App single-page app that calls [[despatch-api]], and it subscribes **directly** to the MQTT broker for live driver positions.

Related: [[Despatch Management]] · [[despatch-api]] · [[despatch-mobile]] · [[Despatch Management - End-to-End Delivery]] · [[React]] · [[Frontend]]

**Repository**: https://github.com/greenstem-web/Despatch_Frontend (vault name `despatch-web`)

Last checked against source: 2026-11-17, at commit `92225eb` (2026-06-20). Sign-in, API host and the possible issues below rechecked on 2026-12-08 at `2fd06bf` (2026-11-27, the latest). Written from the code. Nothing was built or run.

## At a glance

| | |
| --- | --- |
| Stack | React 18, Create React App (`react-scripts` 5), React Router 7, axios, MUI 6, `@vis.gl/react-google-maps`, `mqtt` |
| API | `https://despatch-api.greenstem.com.my` (since `64d813d`), or `localhost` when the page itself runs on localhost |
| Auth | Company login through `api/auth/company-login`; only the session id and company in `localStorage`; the backend holds and refreshes the tokens |
| Live data | MQTT over WebSocket for driver positions; API polled every 30 s for the rest |
| Size | About 6,000 lines of JavaScript, 9 pages |
| Tests / CI | None / none |

## Notes

| Note | Covers |
| --- | --- |
| [[despatch-web - Architecture]] | Layout, routing, API client, error handling, MQTT client, configuration, build |
| [[despatch-web - Auth and Customer Access]] | Company login, session storage, protected routes, the customer tracking page |
| [[despatch-web - Operations Screens]] | Consignments, detail, returns and assignment, dispatchers, reports |
| [[despatch-web - Live Tracking]] | Location map, live dots, trails, planned routes, playback |
| [[despatch-web - UI and Components]] | Layout, tables, forms, date picker, charts, styling |

## How to run

```bash
npm install
npm start      # http://localhost:3000, talks to a local API
npm run build
```

## Possible issues

Found by reading the code on 2026-11-17 and rechecked on 2026-12-08. None was confirmed by running it.

1. **MQTT broker username and password are hard-coded in browser code** (`src/hooks/useMqtt.js`; the same values the API once committed). Anyone can read them from the site and subscribe to every company's driver locations (`greenstem/#`).
2. **The customer page does not work for real customers.** Its API call needs an operator's session, the resulting `401` now sends the customer to the staff sign-in page, and its live dot needs the company code of a signed-in operator.
3. The customer page's ETA is never calculated.
4. The Google Maps API key is printed to the browser console.
5. Unused hooks call routes that do not exist (`GET api/Dispatcher/status`) or a client method that does not exist (`baseapi.httpdelete`).
6. The session id lives in `localStorage`, readable by any script on the page, and is enough to act as the signed-in company until the session ends.

Fixed on 2026-11-27 (`2fd06bf`): tokens no longer expire under the user (the backend refreshes them), no token is kept in the browser, and "Remember me" no longer stores the password.

## Open questions

- Is the customer link meant to be opened by customers today, or only by staff?
- Who generates and sends the customer link? The "Generate Links" menu item is commented out.
