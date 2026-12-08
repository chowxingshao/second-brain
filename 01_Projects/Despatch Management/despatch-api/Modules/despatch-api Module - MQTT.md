---
created: 2026-11-17
tags: [despatch, despatch-api, module, mqtt]
status: removed
updated: 2026-12-08
---

# despatch-api Module - MQTT

**Removed on 2026-11-27.** despatch-api had an MQTT controller and service for publishing live updates, but they were never switched on: the service registrations were commented out, so every call to `api/Mqtt/*` failed with a dependency-injection `500`. Commit [`8cc1eaf`](https://github.com/greenstem-web/Despatch_Backend/commit/8cc1eaf) deleted `MqttController`, `Services/MqttService/` and the MQTTnet packages; [`d7b87be`](https://github.com/greenstem-web/Despatch_Backend/commit/d7b87be) removed the `Mqtt` section of `appsettings.json`.

MQTT itself is still in use, without the API: the phone publishes driver positions straight to the broker and [[despatch-web - Live Tracking|the website]] subscribes straight from the browser.

Related: [[despatch-api]] · [[despatch-api - Architecture]] · [[despatch-api Module - Tracking]] · [[despatch-web - Architecture#MQTT client]]

Last checked against source: 2026-12-08, commit `aee87f9`. The removed code is at [`ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Services/MqttService).

## What is left

- The broker password the API committed is still in git history. The website hard-codes the same username and password in `src/hooks/useMqtt.js`, so it is public either way. Rotating it means changing the broker, the website and the phone app together.
