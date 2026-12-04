# Show HN

**Title**

```
Show HN: esp32-iot-kit – ESP32 sensor to Grafana in one docker compose, secure by default
```

**URL:** https://github.com/Joaquincuevas/esp32-iot-kit

**First comment**

```
Hi HN. Every ESP32 + MQTT + InfluxDB + Grafana tutorial I followed ended with an anonymous broker, admin/admin and a
half-working reconnect. This is the template I wanted: a DHT22 on an ESP32 publishes over MQTT, a small Python bridge
validates and writes to InfluxDB 2, and Grafana shows it, with the whole server side in one `docker compose up`.

What I cared about:
- Secure defaults: Mosquitto without anonymous access, every credential from .env, and the services refuse to start
  while a value still says `change-me`. Grafana binds to localhost by default.
- The firmware reconnects with exponential backoff and timestamps readings with NTP (the bridge falls back to
  receive time).
- The bridge validates each message (JSON shape, ranges) and has an integration test against the real Mosquitto in CI.
- No hardware needed to hack on it: `make test` builds the firmware and runs the tests, and there's a Wokwi simulator
  build (virtual DHT22 → WiFi → MQTT).

It's deliberately small (one sensor, one dashboard). The roadmap has DS18B20/BME280, Home Assistant MQTT discovery,
deep sleep and an offline buffer, mostly as good first issues.

[Disclose here how the project was built, if relevant.]

I'd like to know what you'd change about the defaults, and which sensor you'd add first.
```
