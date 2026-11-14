---
created: 2026-11-14
status: active
tags: [despatch, backend, auth, cloud-verification]
---

# Despatch_Backend - Auth and Sessions

Source: [auth controller at `ef73391`](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs), reviewed 2026-11-14. Related: [[Despatch_Backend]] · [[Despatch - Cloud Verification Integration]] · [[cloudverification-api - Mobile Login Flow]].

## Mobile login

`POST /api/auth/mobile-login` forwards the request to Cloud Verification's `mobile/auth/login`. The [request DTO](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) defaults the application code to `DPA`. Company selection, device remarks, force login and device approval responses are passed back for [[Despatch_Mobile]] to handle.

On full success, the backend takes Cloud Verification's tenant database credential, creates a Despatch connection session, and returns the session ID with the access token, refresh token and user profile. It also attempts to create the dispatcher in the tenant database if missing. That attempt is nonfatal.

`POST /api/auth/mobile-auto-login` asks Cloud Verification to validate the refresh token, then checks that the Despatch session still exists. `POST /api/auth/mobile-logout` calls Cloud Verification and removes the Despatch session. Password recovery routes proxy forgot-password, OTP verification and reset-password.

## Website login

`POST /api/auth/website-login` forwards to Cloud Verification's `website/auth/login`. It returns company selection when necessary. A completed login creates the same kind of tenant connection session, then returns a token, session ID and company profile to [[Despatch_Frontend|Despatch Web]].

## Protected requests

[AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) validates the Despatch session and token signature, then routes by role. [UserMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) refreshes expired mobile access tokens using Cloud Verification. The new access token is returned in `X-New-Access-Token` with HTTP 409 so Mobile can retry. [BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) retrieves the tenant credential from the session when opening a unit of work.

The session store is in memory with an eight-hour idle timeout. A still-valid Cloud Verification token alone cannot recover a missing Despatch session after a process restart.

## Mobile handshake in detail

[AuthController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) returns a Cloud Verification response unchanged while any company/device/force-login step remains. Only a final response with a tenant credential creates a Despatch session and returns the Mobile login shape. A missing database credential on a completed response is an error. Dispatcher creation is attempted using that tenant connection and is deliberately nonfatal.

`mobile-auto-login` reads `X-Refresh-Token` and `X-Session-Id`. It validates the refresh token with Cloud Verification, then validates the local Despatch session. A failed central refresh removes the local session and returns 401; unavailable refresh service returns 502. A successful refresh can replace the refresh token and returns the same session ID. `mobile-logout` forwards central logout and removes the local session.

## Request middleware and client response

[AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) checks the session before extracting token claims; it can validate a token signature while ignoring its lifetime so role routing can still occur. [UserMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) handles expiry and can return HTTP 409 with `X-New-Access-Token` for the mobile interceptor to save and replay once. This 409 is a token-refresh signal; it is unrelated to `canRetry` business confirmations.

Website login uses `website/auth/login` and creates a tenant session only when no company selection remains, a token exists and the tenant credential is present. Web saves both token and session ID. Neither client receives the tenant database password.
