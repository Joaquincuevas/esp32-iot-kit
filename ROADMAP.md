# Roadmap

esp32-iot-kit is a **template you can understand in an afternoon**: one ESP32 sensor → MQTT → InfluxDB → Grafana,
secure by default, with the server in one `docker compose` command. The roadmap keeps that simplicity while adding the
things people ask for most: more sensors, no-hardware trials, Home Assistant, and battery operation. 🟢 = good first
issue; comment on an issue to take it.

## Now (v0.2)

- 🟢 Try it without hardware: Wokwi simulator project + docs (#36); firmware unit tests on the host (#29, #30)
- 🟢 More boards build-tested: ESP32-C3 (#33), ESP32-S3 (#34)
- 🟢 Ops basics: status LED (#32), bridge `LOG_LEVEL` (#31), Grafana "last reading" panel (#35)
- 🟢 Docs: wiring diagram (#18), common errors in the quick start (#19), Spanish review (#20), Portuguese (#37),
  build gallery (#38), editorconfig/pre-commit (#39)
- DS18B20 (#17) and BME280 (#22) sensors; RSSI and uptime telemetry (#40)

## Next (v0.3)

- **Home Assistant MQTT discovery** (#45): the same sensor shows up in HA automatically
- Demo mode with simulated data in the bridge (#23); visual alerts in Grafana (#21)
- YAML sensor catalog that generates firmware and Grafana panels, porting #17 and #22

## Later (roadmap items, design discussion first)

- Flash from the browser with Web Serial (#25)
- Captive portal for WiFi and broker setup (#26)
- Automatic device discovery in the dashboard (#27)
- Deep sleep for battery operation (#41)
- Offline buffer while WiFi/MQTT is down (#42)
- Signed OTA updates (#43)
- Alerts and anomaly detection (#44)

## Not planned

- Cloud backends or accounts: the stack stays local and self-hosted.
- A general-purpose firmware framework (ESPHome and Tasmota already do that well); this stays a small, readable
  template.
