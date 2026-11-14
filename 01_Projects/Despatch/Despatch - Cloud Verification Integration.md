---
created: 2026-11-14
status: active
tags: [despatch, cloud-verification, integration, auth]
---

# Despatch - Cloud Verification Integration

[[Despatch_Backend]] is the bridge between [[Cloud Verification]] and the two Despatch clients. [[Despatch_Mobile]] and [[Despatch_Frontend|Despatch Web]] authenticate through Despatch Backend; their authentication code does not call Cloud Verification directly.

Source reviewed on 2026-11-14: [backend `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391), [mobile `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be), [web `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb). This describes those commits, not a verified deployment.

## Request paths

| Event | Despatch client | Despatch Backend | Cloud Verification |
| --- | --- | --- | --- |
| Dispatcher login | Mobile posts credentials, device ID and optional FCM token to `/api/auth/mobile-login` | Forwards to `mobile/auth/login` with application code `DPA` by default | Checks subscription, company, device and session; returns step flags or tokens and tenant database details |
| Mobile refresh and logout | Mobile sends its session ID and refresh token | Calls `mobile/auth/refresh-token` or `mobile/auth/logout` | Refreshes or ends the central mobile session |
| Operations login | Web posts credentials and optional company code to `/api/auth/website-login` | Forwards to `website/auth/login` | Returns company selection or a token and tenant database details |
| Consignment assignment | Web assigns a dispatcher through Despatch Backend | Updates the consignment, then requests `notification/send` with application code `DPA` | Sends the notification to the assigned dispatcher |

Mobile login can require company selection, device remarks, force login or device approval. Despatch Backend passes these Cloud Verification responses to Mobile, which prompts the dispatcher and retries. See [[cloudverification-api - Mobile Login Flow]].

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
- [Mobile auth request](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/data/datasources/auth_remote_data_source.dart)
- [Web auth hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js)
