---
created: 2026-11-14
status: active
tags: [greenplus, integration, mobile, web]
---

# Greenplus Web Accounting - Mobile and Web

The **Gplus Workshop** phone app is [Greenplus_Mobile](https://github.com/greenstem-web/Greenplus_Mobile); the browser application is [Greenplus_Frontend](https://github.com/greenstem-web/Greenplus_Frontend). Both are clients in [[Greenplus Web Accounting]], with matching workshop concepts in [Greenplus_Backend](https://github.com/greenstem-web/Greenplus_Backend). This note spans repositories; detailed Mobile notes stay under [[Greenplus_Mobile]].

Source reviewed on 2026-11-14: [Mobile `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873), [Backend `48ae5568`](https://github.com/greenstem-web/Greenplus_Backend/tree/48ae5568), [Frontend `03cf11e0`](https://github.com/greenstem-web/Greenplus_Frontend/tree/03cf11e0). This is a source-level relationship, not a verified production deployment.

| Concern | Mobile | Web and Backend counterpart |
| --- | --- | --- |
| Workshop documents | [Mobile workshop features](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop) include appointment, registration, inspection, job order, quotation, job sheet and invoice | [Web workshop pages](https://github.com/greenstem-web/Greenplus_Frontend/tree/03cf11e0/src/pages/Workshop-Module) and [Backend controllers](https://github.com/greenstem-web/Greenplus_Backend/tree/48ae5568/GreenplusAPI/Controllers) cover the same records |
| Setup data | [Mobile maintenance features](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance) provide masters and pickers | Backend exposes corresponding `WK...` and utility routes; Web has workshop setup pages |
| Authentication and company | Mobile uses Greenplus OAuth, profile and company-switch routes | [Backend OAuth](https://github.com/greenstem-web/Greenplus_Backend/blob/48ae5568/GreenplusAPI/Controllers/OAuthController.cs) and [UserCompany](https://github.com/greenstem-web/Greenplus_Backend/blob/48ae5568/GreenplusAPI/Controllers/UserCompanyController.cs) implement the server side |
| Reports | Mobile can call a separately configured report host | Backend/report deployment details need confirmation from the configured environment |

The Mobile [endpoint registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) and [backend contract note](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) are the best starting points for a cross-client change. Preserve the API's response and save-body shapes when changing Mobile; a matching Web screen does not prove the mobile request contract is identical.
