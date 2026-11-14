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

## Shared records, different client behavior

The backend owns workshop document validation and persistence. Mobile's seven document features call its appointment, registration, inspection, job-order, quotation, job-sheet and invoice endpoints. Frontend has corresponding workshop pages, but the clients build different UI and request bodies. The mobile [multipart builder](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/gs/gs_form_data.dart) exists because ASP.NET form binding expects dotted/indexed field names for line collections and images. A change to the controller's binder or save model may affect both clients differently.

The strongest cross-client risk is edit-time data loss. Registration Additional Info can be hidden in Mobile yet populated on Web; Mobile still submits it to avoid clearing it. A saved job-sheet completion stamp and invoice warranty/serial/batch picks likewise have to survive a Mobile resave. Compare the mobile DTO, backend save handler and web form when altering one of those fields.

## Coordination points

| Change | Check across repositories |
| --- | --- |
| Workshop field added | Backend model/save behavior, web form/read mapping, mobile DTO/form/save/transfer mapping |
| New stock validation | Backend stock/serial/batch rules, both clients' item pickers and invoice line submission |
| Company or login change | Backend OAuth/UserCompany behavior, client token handling and tenant state reset |
| Report endpoint change | Backend/report deployment URL and Mobile's separate report host configuration |

[[Greenplus_Mobile - Workshop Features]] and [[Greenplus_Mobile - Backend Contract]] give the detailed mobile side. This map is based on source at the pinned commits; it does not certify the clients against a live environment.
