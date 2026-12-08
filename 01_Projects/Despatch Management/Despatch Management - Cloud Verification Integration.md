---
created: 2026-11-14
status: active
tags: [despatch, cloud-verification, integration, auth]
---

# Despatch Management - Cloud Verification Integration

Cross-project diagrams and the Warehouse comparison: [[Cloud Verification Ecosystem]], [[Cloud Verification Ecosystem - Login Handoffs]], [[Cloud Verification Ecosystem - Sessions and Refresh]].

[[despatch-api]] is the bridge between [[Cloud Verification]] and the two Despatch clients. [[despatch-mobile]] and [[despatch-web|Despatch Web]] authenticate through Despatch Backend; their authentication code does not call Cloud Verification directly.

Last checked against source: 2026-11-17. Source reviewed: [backend `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391), [mobile `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7), [web `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb). This describes those commits, not a verified deployment.

## Request paths

| Event | Despatch client | Despatch Backend | Cloud Verification |
| --- | --- | --- | --- |
| Dispatcher login | Mobile posts credentials, device ID and optional FCM token to `/api/auth/mobile-login` | Forwards to `mobile/auth/login` with application code `DPA` by default | Checks subscription, company, device and session; returns step flags or tokens and tenant database details |
| Mobile refresh and logout | Mobile sends its session ID and refresh token | Calls `mobile/auth/refresh-token` or `mobile/auth/logout` | Refreshes or ends the central mobile session. The app never calls logout: sign-out only clears the phone (see [[despatch-mobile Feature - Auth#Sign-out]]) |
| Operations login | Web posts credentials and optional company code to `/api/auth/website-login` | Forwards to `website/auth/login` | Returns company selection or a token and tenant database details |
| Return-consignment assignment | Web assigns a dispatcher to a return through Despatch Backend | Validates that the consignment is marked as a return, updates it, then requests `notification/send` with application code `DPA` | Sends the notification to the assigned dispatcher |

Mobile login can require company selection, device remarks, force login or device approval. Despatch Backend passes these Cloud Verification responses to Mobile, which prompts the dispatcher and retries. See [[cloudverification-api - Authentication#Mobile login]].

On completed login, Cloud Verification returns database credentials to **Despatch Backend**. The backend stores them in an in-memory connection session and gives the client a session ID. Clients receive tokens and a session ID, not database credentials. Later requests carry the token and `X-Session-Id`; backend middleware checks the session and uses its tenant connection for data operations. Sessions expire after eight hours of inactivity and are lost if the backend process restarts.

## Boundaries

- **Cloud Verification** decides who may use Despatch under a company and device, issues tokens, and supplies that company's database connection details.
- **Despatch Backend** owns the Despatch session and business API. It creates a dispatcher record in the tenant database on first successful mobile login if missing. A registration failure is logged and does not fail login.
- **Despatch Mobile** publishes live location to MQTT. **Despatch Web** subscribes to that location topic and reads consignments, routes and breadcrumbs through Despatch Backend. The live location path does not go through Cloud Verification.

## Source

- [Backend auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs)
- [Backend mobile login request (`DPA`)](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs)
- [Backend connection session](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs)
- [Backend assignment notification](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs)
- [Mobile auth request](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/datasources/auth_remote_data_source.dart)
- [Web auth hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js)

## Login states and ownership

The mobile login is a multi-step protocol, not a single credentials-to-token call. [MobileLoginResponseDto](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) carries Cloud Verification's step flags and available companies. The mobile [login outcome](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/domain/entities/login_outcome.dart) turns them into UI states: select company, name the device, await approval, or confirm replacing an active login. The device ID and FCM token bind the attempt to this installation. Despatch Backend passes the attempt to Cloud Verification with application code `DPA`; it does not decide whether a subscription or device is allowed.

Website login has its own Cloud Verification endpoint and company-selection response. [useAuth](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) stores the completed Despatch token and session ID, and the browser sends them on later API calls. The web's customer tracking URL is different: a consignment token in the link identifies one delivery, but the current backend middleware may still demand an operations session. See [[despatch-web - Auth and Customer Access]].

## Session consequences

Cloud Verification's token is not sufficient by itself for a data request. Backend must also find the `X-Session-Id` in its process-memory [connection session store](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) to obtain the tenant database. An API restart or a request sent to another instance without shared session storage loses that binding. Mobile's auto-login therefore has to validate the Despatch session as well as the central refresh token. A backend-issued `X-New-Access-Token` on HTTP 409 is a mobile refresh signal, distinct from a consignment operation's `canRetry` confirmation.

## Notification versus location

On web assignment of a **return consignment**, [ConsignmentService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) updates tenant work and invokes Cloud Verification `notification/send` for the dispatcher. Push delivery is requested after assignment; it is not the source of truth for the assignment. Mobile subsequently fetches work from Despatch Backend. Live MQTT location and uploaded breadcrumbs stay within Despatch's own tracking path, even though company identity originally came from Cloud Verification.

## Shared signing key

Despatch validates Cloud Verification’s JWTs with a symmetric key it shares with Cloud Verification, and that key is committed in the Despatch repository (`Jwt:Key`; the same value as Cloud Verification’s, compared by hash on 2026-11-17). Anyone who can read the Despatch repository can mint tokens Cloud Verification accepts. Rotate it in both services and load it from a secret store. See [[despatch-api - Auth and Sessions#Security findings]] and [[cloudverification-api]].
