# Changelog

[Leer en español](docs/es/CHANGELOG.md)

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Optional `rssi` (dBm) and 64-bit `uptime_s` fields in telemetry payloads, bridge validation (dropping only bad optional fields), demo publisher, Home Assistant diagnostic sensors, and a **Device health** Grafana row with EN/ES troubleshooting docs (#40).
- 90-minute classroom lab guide ([docs/classroom.md](docs/classroom.md) and [Spanish](docs/es/classroom.md)) with no hardware needed, plus a `make readings` shortcut to inspect InfluxDB.
- Home Assistant MQTT discovery: with `HA_DISCOVERY` on (default off) the firmware, and `make demo` with `HA_DISCOVERY=1`, publish retained configs so temperature and humidity appear in Home Assistant with no YAML; an optional `homeassistant` compose profile to try it (#45).
- Demo mode: `make demo` starts the whole stack with a simulated device (`demo-01`, 24 hours of history), no ESP32 needed. It creates `.env` with random passwords when there is none; `make demo-stop` stops the device. CI runs it end to end (#23).
- Quick start fixes for missing settings, example credentials, port conflicts, USB uploads and WiFi in both READMEs.
- Bridge: configurable log level via `LOG_LEVEL` (default `INFO`); an unknown level exits at startup naming the valid values.
- Host-native unit tests for the reconnect backoff (`pio test -e native`), run in CI.
- Wokwi simulator build (`pio run -e wokwi`, `firmware/diagram.json`, `firmware/wokwi.toml`) and a CI job that runs
  the simulation (DHT22 → WiFi → MQTT publish) when the `WOKWI_CLI_TOKEN` secret is set.
- `make test`: one command that builds the firmware, runs the bridge tests and validates the compose config.
- Devcontainer / Codespaces with PlatformIO, Docker and the tests ready; a zero-to-first-PR path and a one-page
  architecture in CONTRIBUTING; ROADMAP; a welcome message for first-time contributors; an all-contributors table;
  triage and maintenance guides with a weekly report script.
- A [Code of Conduct](CODE_OF_CONDUCT.md) with a private reporting contact.
- Bridge integration test against the real Mosquitto from the stack (delivery, dropped messages, re-subscribing after a disconnect, refused credentials), run in CI.
- A [security policy](SECURITY.md) covering supported versions and private vulnerability reporting.
- `MOSQUITTO_PORT`, `INFLUX_PORT` and `GRAFANA_PORT` in `.env` change the published host ports (defaults `1883`, `8086` and `3000`).

### Changed

- Dependabot no longer proposes minor or major Python upgrades for the bridge image, which stays on Python 3.12.
- The firmware accepts an empty `WIFI_PASSWORD`, so open networks work (the other credentials must still be set).
- The Roadmap in the README links each planned milestone to its issue (#25, #26, #27), adds the YAML sensor catalog (building on #17 and #22) and lists alerts and anomalies, deep sleep, offline buffer and signed OTA as future milestones.
- The [hardware guide](docs/hardware.md) no longer gives a release for deep sleep; it points to the roadmap.
- Grafana is published on `127.0.0.1` by default; set `GRAFANA_BIND=0.0.0.0` to open it to the local network.

## [0.1.1] - 2026-11-24

### Added

- The firmware stops with a clear `[config]` message when `config.h` still has the example credentials.
- Bridge tests for reconnection (re-subscribing), refused credentials, dropped messages and the InfluxDB write.
- Mosquitto and the bridge refuse to start, with a clear message, when a value keeps the `change-me` prefix from `.env.example`.
- CI job that validates the Docker Compose file with `.env.example` and runs the Mosquitto entrypoint shell test.

### Changed

- The bridge reports every missing environment variable at once and validates `MQTT_PORT`, instead of failing on the first one or with a traceback.
- `docker compose up` without `.env` says to copy `.env.example` instead of showing a path error.
- The documentation (hardware, troubleshooting, CONTRIBUTING and CHANGELOG) is now in English; the Spanish versions are in `docs/es/`.

## [0.1.0] - 2026-11-03

### Added

- ESP32 firmware (PlatformIO, Arduino): DHT22 reading with a configurable interval and JSON publishing to `devices/{device_id}/telemetry`.
- WiFi and MQTT reconnection with exponential backoff (1 s to 60 s).
- NTP timestamp; without synchronization, the message is sent without `ts`.
- Temperature and humidity calibration offsets.
- Python 3.12 MQTT-to-InfluxDB 2 bridge with message validation, reconnection and pytest tests.
- Docker Compose with Mosquitto (mandatory authentication), InfluxDB 2, Grafana and the bridge.
- Grafana with an automatically provisioned datasource and a temperature and humidity dashboard per device.
- Hardware and troubleshooting documentation, and CI with GitHub Actions.

[Unreleased]: https://github.com/joaquincuevas/esp32-iot-kit/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/joaquincuevas/esp32-iot-kit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/joaquincuevas/esp32-iot-kit/releases/tag/v0.1.0
