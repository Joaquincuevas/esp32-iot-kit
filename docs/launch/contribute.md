# Call for contributors (Discussions → Announcements, then r/opensource)

**Title**

```
esp32-iot-kit: 15 scoped good first issues for an ESP32 → MQTT → Grafana template (no ESP32 needed to start)
```

**Body**

```markdown
esp32-iot-kit is a small, secure-by-default IoT template: an ESP32 sensor publishes over MQTT, and one docker compose
gives you Mosquitto, InfluxDB and Grafana. I'm looking for contributors, and you don't need a board:
`make test` builds the firmware and runs the tests, and there's a Codespace with everything installed.

Good first issues, each with files to touch, acceptance criteria and a hint:
- Firmware (C++): unit-test the reconnect backoff (#29) and the payload builder (#30) on the host, status LED (#32)
- Boards: build for ESP32-C3 (#33) and S3 (#34)
- Bridge (Python): `LOG_LEVEL` (#31)
- Grafana: "last reading" panel that turns red (#35)
- Docs and community: Wokwi "try it without hardware" (#36), wiring diagram (#18), Portuguese README (#37),
  a gallery of real builds (#38)

Bigger ones: Home Assistant MQTT discovery (#45), DS18B20/BME280 sensors (#17, #22), deep sleep (#41).

Codespace: https://codespaces.new/Joaquincuevas/esp32-iot-kit?quickstart=1
All good first issues: https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue

First reply within 48 h, and every contributor goes in the README table.
```
