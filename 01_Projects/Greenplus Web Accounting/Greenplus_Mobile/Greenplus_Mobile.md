---
created: 2026-11-11
status: active
aliases: [Workshop App, Gplus Workshop]
tags: [project, greenplus, flutter, workshop]
---

# Greenplus_Mobile

**Gplus Workshop** is the Flutter client for Greenplus workshop operations: appointments, vehicle registration and inspection, job orders, quotations, job sheets, invoices and service history. It belongs to [[Greenplus Web Accounting]] alongside the backend and web app.

**Repository:** [Greenplus_Mobile](https://github.com/greenstem-web/Greenplus_Mobile). Source reviewed at [`a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873) on 2026-11-14. This was a code and repository-documentation review; the app was not built or run.

## Notes

- [[Greenplus_Mobile - Architecture]] - Flutter layers, startup, routing, DI and state.
- [[Greenplus_Mobile - Workshop Features]] - maintenance masters and workshop documents.
- [[Greenplus_Mobile - Document Transfers]] - implemented handoffs between workshop records.
- [[Greenplus_Mobile - Auth and Company Switching]] - login, token refresh, roles and tenant changes.
- [[Greenplus_Mobile - Storage and State]] - persisted session, preferences and provider reset.
- [[Greenplus_Mobile - Backend Contract]] - Greenplus response, save and multipart conventions.
- [[Greenplus_Mobile - API and Networking]] - endpoint registry, interceptors and reports host.
- [[Greenplus_Mobile - Configuration and Release]] - flavors, tests, CI and release path.
- [[Greenplus Web Accounting - Mobile and Web]] - how this mobile client shares the product with the backend and web app.

## Project Overview

**Added to vault**: 2026-11-11
**Status**: Active
**Repository**: [Greenplus_Mobile](https://github.com/greenstem-web/Greenplus_Mobile)

## What the app does

The app lets workshop staff run automotive service work on a phone. Its 16 current maintenance feature folders support workshop setup; seven workshop document areas cover the service and sales workflow. It calls the Greenplus backend's actual API, including login, customer and vehicle records, workshop documents, VIN lookup and report generation. The separate web app works with many of the same workshop concepts.

The mobile code is organized into feature slices with data, domain and presentation layers. Riverpod owns UI state, GetIt wires long-lived services, and Dio `BaseApi` handles requests. See [[Greenplus_Mobile - Architecture]] and [[Greenplus_Mobile - Backend Contract]] before changing a feature.

## Progress Log

### 2026-11-14 - Moved into Greenplus Web Accounting

- Consolidated the former Workshop App placeholder under the `Greenplus_Mobile` repository name and added source-backed notes.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.
