---
created: 2026-11-14
status: active
tags: [despatch, frontend, react, ui]
---

# Despatch_Frontend - UI and Components

Source: [React source at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src). Related: [[Despatch_Frontend - Architecture]] · [[Despatch_Frontend - Operations Screens]].

## Layout and visual system

[App.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) loads DevExtreme light CSS, global rules, typography and colour themes. The signed-in [Layout](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/Layout.js) composes sidebar, top navigation and an outlet. Sign-in has a separate authentication layout; customer tracking has its own page layout. Styling is mostly ordinary CSS in [theme](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/themes) and [style](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/style) files, plus page-specific rules.

## Shared controls

| Component | Used for |
| --- | --- |
| [Table](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/tables/Table.js) | Dispatcher, consignment, return and assignment rows with configured columns and actions |
| [Header](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/layouts/Header.js) | Page title, subtitle, search and filters |
| [SidePanel](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/sidepanel/SidePanel.js) | In-context consignment detail without leaving the list |
| [Forms](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components/forms) | Search, multi-select, dropdown, date picker and action buttons |
| [Cards and Chart](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components/common) | Report summaries and visual comparisons |
| [Map and playback](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/components/maps) | Google map rendering, markers, planned/actual paths and playback controls |

## Page behavior

Operations screens keep loading, error, filter and selection state in hooks and local `useState`. The Consignment page filters backend rows by status server-side and text client-side, then opens detail in a side panel. ReturnPage filters `isReturn` and return reasons before navigating to assignment. ReportPage combines date range and dispatcher selection. LocationPage composes several asynchronous sources, so an empty map can be a data, broker or Google-key problem.

## UI maintenance checks

- Keep navigation entries in sidebar/top bar aligned with routes in `App.js`.
- A changed backend envelope should be handled in the shared HTTP helper and the consuming hook, not patched only in a table.
- For map changes, verify marker type, selection state, decoded polyline, empty-key behavior and the difference between planned and actual colours.
- For the customer route, test in a fresh browser without operations localStorage; the source currently suggests an access mismatch.
