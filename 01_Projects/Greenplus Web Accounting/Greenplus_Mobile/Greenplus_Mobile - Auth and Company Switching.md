---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, auth, tenancy]
---

# Greenplus_Mobile - Auth and Company Switching

Source: [auth feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/auth), reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus_Mobile - API and Networking]].

## Sign-in and refresh

The [auth data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/auth/data/datasources/auth_remote_data_source.dart) sends login to `POST /oauth/token`, fetches the current user profile, handles logout and password recovery, and calls the company-switch endpoint. A login response with `status: 409` is a duplicate-session prompt, not a token response. The login screen asks the user to confirm before resubmitting.

[SessionManager](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/session/session_manager.dart) holds the access/refresh token pair and authentication state. [AuthInterceptor](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/interceptors/auth_interceptor.dart) attaches the bearer token. On a genuine 401, it performs a single-flight refresh at `POST /OAuth/RefreshToken` and replays the failed request once with the new token. The endpoint casing differs from login and is preserved in the [registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart).

Secure storage keeps tokens and remembered credentials. Profile data supplies the current user and roles. [RoleGate](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/widgets/role_gate.dart) is a UI visibility aid; access control remains the backend's responsibility. The [router guards](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/router/route_guards.dart) redirect between public auth screens and the dashboard.

## Company context

`GET /api/UserCompany/list` supplies the available companies to the [switch-company sheet](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/switch_company/presentation/screens/switch_company_sheet.dart). The [drawer](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/widgets/layouts/app_drawer/app_drawer.dart) and [profile screen](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/profile/presentation/screens/profile_screen.dart) open it. Choosing a different active company calls `POST /api/UserCompany/switch`, receives fresh tokens, closes the sheet and returns to the dashboard. [SessionEpochScope](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/session_epoch_scope.dart) rebuilds the Riverpod tree so company-scoped state does not linger.

The repository's [security guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/06-security-and-auth.md) still calls the interactive picker a placeholder. The current source implements it; follow the sheet and company-list data source rather than that older description.

This is Greenplus's own OAuth/session flow through [[Greenplus Web Accounting]]'s backend. It is different from [[Despatch - Cloud Verification Integration]], where Despatch proxies login through Cloud Verification.
