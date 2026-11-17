---
created: 2026-11-14
status: active
tags: [despatch, despatch-web, ui]
---

# despatch-web - UI and Components

The building blocks the pages share: an app shell with sidebar and header, a generic data table, form inputs, a custom date-range picker, cards and chips, Recharts wrappers, and the map pieces. Styling is plain CSS, one file per area in `src/style/`, plus a few MUI components. There is no design-token system or theme switch.

Related: [[despatch-web]] · [[despatch-web - Architecture]] · [[despatch-web - Operations Screens]] · [[despatch-web - Live Tracking]] · [[Design]]

Last checked against source: 2026-11-17, commit `92225eb`.

Source: [components/](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components) · [style/](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/style) · [Sidebar.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/Sidebar.js) · [Table.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/tables/Table.js) · [DatePicker.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/forms/DatePicker.js)

## Components

| Folder | Components | Notes |
| --- | --- | --- |
| `layouts` | `Layout`, `AuthenticationLayout`, `Sidebar`, `Header`, `NavigationBar` | Sidebar items: Reports, Consignments, Returns, Dispatchers, Location; Register, Generate Links and Profile are commented out. Sign out clears the token and session |
| `tables` | `Table` | Column config `{ data: "path.to.field", label, align }` with nested paths, row click |
| `forms` | `Input`, `Button`, `ActionButton`, `Dropdown`, `MultiSelectDropdown`, `SearchInput`, `DatePicker` | `DatePicker` is a hand-made range picker using dayjs |
| `common` | `Card`, `CardDetail`, `Chip`, `TimeAgo`, `Chart` | `Chip` colours statuses; `TimeAgo` for "last seen"; `Chart` wraps Recharts |
| `maps` | `Map`, `PlaybackOverlay`, `PlaybackControls` | Google Maps through `@vis.gl/react-google-maps` with the company's map id |
| `customers` | `Progress`, `DriverDetail` | Customer page: delivery steps and driver card |
| `sidepanel` | Side panel used beside the map | |

## Feedback

- Errors: SweetAlert2 dialogs from `baseapi.handleError` (`showSwal`).
- Success and info: the toast helper in `utils/toast.js`.
- Loading: per-page flags; no global spinner.

## Styling

About 20 CSS files (`Card.css`, `Table.css`, `Form.css`, `Sidebar.css`, `ReportPage.css`, `CustomerPage.css`, `Playback.css`, `Authentication.css`...). Colours and spacing are written directly in each file. A shared token set would make the site consistent with [[react-bedrock]]'s design rules if it is ever rebuilt.

## Known issues

- No design tokens and no dark mode. Media queries exist only in some stylesheets (sign-in, cards, charts, date picker, report, customer and privacy pages); the consignment, return and dispatcher tables have none.
- 29 `console.log` calls remain in the source, including one printing the Maps API key.
