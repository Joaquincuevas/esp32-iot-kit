# r/homeassistant

Best posted **after** HA MQTT discovery (#45) is merged; until then, frame it as "would you want this?".

**Title**

```
Open-source ESP32 climate sensor template (MQTT + Grafana): working on HA MQTT discovery, want feedback
```

**Body**

```markdown
I maintain esp32-iot-kit: an ESP32 + DHT22 publishes over MQTT to a locked-down Mosquitto, and a docker compose
stack stores it in InfluxDB and shows it in Grafana. Many of you already run HA, so the next step is Home Assistant
MQTT discovery: the same ESP32 would appear in HA automatically while still feeding Grafana.

Before I build it: would you rather have discovery on by default, or opt-in? Any discovery gotchas you've hit
(payload size, retained configs)?

Issue (happy to have help): https://github.com/Joaquincuevas/esp32-iot-kit/issues/45
Repo: https://github.com/Joaquincuevas/esp32-iot-kit
```
