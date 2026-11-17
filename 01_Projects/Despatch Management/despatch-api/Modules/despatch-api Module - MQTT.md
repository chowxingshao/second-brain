---
created: 2026-11-17
tags: [despatch, despatch-api, module, mqtt]
status: active
---

# despatch-api Module - MQTT

A controller for publishing and subscribing to an MQTT broker, meant for pushing live updates. **It is switched off:** the MQTT service and its background connection are commented out in `Program.cs`, so the controller cannot be created and every call to it fails. MQTT itself is in use, but without the API: the phone publishes driver positions straight to the broker and [[despatch-web - Live Tracking|the website]] subscribes straight from the browser, with the same credentials.

Related: [[despatch-api]] · [[despatch-api - Architecture]] · [[despatch-api Module - Tracking]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [MqttController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/MqttController.cs) · [MqttService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/MqttService/MqttService.cs) · [MqttBackgroundService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/MqttService/MqttBackgroundService.cs) · [Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs)

## Endpoints (all failing today)

| Method and route | Intended purpose |
| --- | --- |
| `GET api/Mqtt/status` | Connection state |
| `POST api/Mqtt/publish` | Publish text to a topic |
| `POST api/Mqtt/publish-json` | Publish a JSON object |
| `POST api/Mqtt/subscribe` / `unsubscribe` | Manage subscriptions |

## Why they fail

`IMqttService` and `MqttBackgroundService` registrations are commented out, but `MqttController` still asks for `IMqttService` in its constructor. ASP.NET Core cannot resolve it, so every request to `api/Mqtt/*` ends in a dependency-injection error (`500`).

## Configuration still present

`appsettings.json` has an `Mqtt` section: a WebSocket broker host on the Despatch API domain, port 9001, a username, and a **committed password**. The same password is hard-coded in the website’s browser code, so it is public (see [[despatch-web - Architecture#MQTT client]]). Library: MQTTnet 4.3 with the managed client.

## Open question

- Is MQTT planned for live tracking, or should the controller and the committed broker credentials be removed?
