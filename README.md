# esp32-iot-kit

Ready-to-use IoT template: an ESP32 with a DHT22 publishes temperature and humidity over MQTT, and you see them in Grafana within minutes.

[Leer en español](docs/README.es.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/joaquincuevas/esp32-iot-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/joaquincuevas/esp32-iot-kit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/joaquincuevas/esp32-iot-kit)](https://github.com/joaquincuevas/esp32-iot-kit/releases)
[![Good first issues](https://img.shields.io/github/issues/Joaquincuevas/esp32-iot-kit/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-4-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

![Grafana dashboard with temperature and humidity panels](docs/img/dashboard.png)

## Contribute

You don't need an ESP32 to help: `make test` builds the firmware (and a [Wokwi](https://wokwi.com) simulator build)
and runs the bridge tests on any machine. Firmware, bridge, Grafana, docs, translations and photos of your build all
count, and every contributor is listed [below](#contributors).

- 🟢 [Good first issues](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue), each with the
  files to touch, acceptance criteria and a hint
- ⚡ [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/esp32-iot-kit?quickstart=1):
  PlatformIO, Docker and the tests ready on startup
- 🗺️ [ROADMAP.md](ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md) ·
  [Discussions](https://github.com/Joaquincuevas/esp32-iot-kit/discussions)

## Try it without hardware

No ESP32 yet? With Docker and `make`, one command starts the whole stack plus a simulated device:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit && make demo
```

Open <http://localhost:3000/d/esp32-climate> (user and password: `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD` in the `.env` it created). `demo-01` arrives with 24 hours of simulated history and a new reading every 10 seconds, over the same MQTT topic a real board uses.

`make demo-stop` stops the simulated device. To also delete its data, run `docker compose --profile demo down -v`, which erases **every** reading stored so far.

Teaching an IoT lab? See the [90-minute classroom guide](docs/classroom.md) (no boards needed).

## Quick start

Requires an ESP32 DevKit with a DHT22 sensor ([wiring](#required-hardware)), Docker with Compose v2.20+ and [PlatformIO](https://platformio.org/install/cli).

1. Clone the repository:
   ```bash
   git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit
   ```
2. Create `.env` and replace **every** `change-me-*` value (for example with `openssl rand -hex 24`). Mosquitto and the bridge refuse to start while a value still begins with `change-me`:
   ```bash
   cp .env.example .env
   ```
3. Start Mosquitto, InfluxDB, Grafana and the bridge, and wait until they are healthy:
   ```bash
   docker compose up -d --wait
   ```
4. Create the firmware config and fill in WiFi, `MQTT_HOST` (your machine's IP on the local network) and the MQTT credentials from `.env`:
   ```bash
   cp firmware/include/config.example.h firmware/include/config.h
   ```
5. Connect the ESP32 over USB, flash the firmware and watch the serial log:
   ```bash
   cd firmware && pio run -t upload && pio device monitor
   ```

Open <http://localhost:3000/d/esp32-climate> (user and password: `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD`). The first reading arrives as soon as the device connects.

## Common errors

- **[`... is missing - copy .env.example to .env`](docs/troubleshooting.md#docker-compose-up-says--is-missing---copy-envexample-to-env).** Compose can't find a required value. If `.env` is missing, run `cp .env.example .env` in the repository root. Fill in any empty values and replace every `change-me-*` placeholder.
- **[Mosquitto or the bridge keeps restarting](docs/troubleshooting.md#mosquitto-or-the-bridge-will-not-start-still-has-its-example-value).** A password or token still starts with `change-me`. Check `docker compose logs mosquitto bridge`, replace the example values in `.env` and run `docker compose up -d --wait` again.
- **`bind: address already in use` on port 3000.** Another app is using Grafana's host port. Set `GRAFANA_PORT=3001` in `.env` if 3001 is free, run `docker compose up -d --wait` and open <http://localhost:3001/d/esp32-climate>. See [Ports](#ports).
- **[No serial/COM port or `pio run -t upload` fails](docs/troubleshooting.md#the-esp32-does-not-show-up-as-a-serial-port--pio-run--t-upload-fails).** A charge-only cable or missing USB driver can hide the board. Use a data cable, install the driver for the board's USB chip and check `pio device list`. If the port is busy, close the serial monitor before retrying.
- **[`[wifi] failed, retry in ... ms`](docs/troubleshooting.md#wifi-does-not-connect-wifi-failed-retry-in--ms).** This ESP32 can't join a 5 GHz-only network. Set `WIFI_SSID` and `WIFI_PASSWORD` in `firmware/include/config.h` for a 2.4 GHz network and upload again.

## Architecture

```mermaid
flowchart LR
    subgraph Device
        DHT[DHT22] -->|GPIO4| ESP[ESP32]
    end
    subgraph "Docker Compose"
        MQ[(Mosquitto<br/>:1883)]
        BR[bridge<br/>Python]
        IN[(InfluxDB 2<br/>:8086)]
        GR[Grafana<br/>:3000]
    end
    ESP -->|"WiFi · MQTT<br/>devices/{id}/telemetry"| MQ
    MQ -->|"subscribes devices/+/telemetry"| BR
    BR -->|"measurement climate"| IN
    IN -->|Flux| GR
```

The ESP32 reads the sensor every 60 s and publishes to `devices/{device_id}/telemetry`:

```json
{"temperature": 23.40, "humidity": 45.10, "rssi": -58, "uptime_s": 3600, "ts": 1762171200}
```

The bridge validates each message and writes it to InfluxDB (measurement `climate`, tag `device_id`, fields `temperature`, `humidity`, and optional integer fields `rssi` in dBm and `uptime_s` in seconds since boot). Older payloads without `rssi` or `uptime_s` still work, and an out-of-range `rssi` or `uptime_s` drops only that field. Grafana starts with the datasource and dashboard already provisioned, including a **Device health** row to tell weak WiFi from a reboot loop (see [troubleshooting](docs/troubleshooting.md#readings-drop-out-weak-wifi-or-reboot-loop)).

## Required hardware

| Component | Quantity |
|---|---|
| ESP32 DevKit (ESP32-WROOM-32) | 1 |
| DHT22 (AM2302) sensor, preferably on a 3-pin module | 1 |
| 10 kΩ resistor (only if the DHT22 is not on a module) | 1 |
| USB data cable and 3 dupont wires | — |

| DHT22 | ESP32 |
|---|---|
| VCC (`+`) | `3V3` |
| DATA (`out`) | `GPIO4` |
| GND (`-`) | `GND` |

Bare-sensor wiring diagram, power and calibration: [docs/hardware.md](docs/hardware.md).

**Software:** Docker with Compose v2.20 or later and [PlatformIO](https://platformio.org/install/cli) (CLI or VS Code extension). The firmware pins the `espressif32@6.9.0` platform (Arduino-ESP32 core 2.0.17, ESP-IDF 4.4.7) in [platformio.ini](firmware/platformio.ini).

## Configuration

### Server (`.env`)

| Variable | Description | Example |
|---|---|---|
| `MQTT_USER` | MQTT user for the ESP32 and the bridge | `esp32` |
| `MQTT_PASSWORD` | MQTT password | — |
| `INFLUX_ADMIN_USER` | InfluxDB UI admin user | `admin` |
| `INFLUX_ADMIN_PASSWORD` | InfluxDB admin password (min. 8 characters) | — |
| `INFLUX_ORG` | InfluxDB organization | `esp32-iot-kit` |
| `INFLUX_BUCKET` | Bucket where readings are stored | `telemetry` |
| `INFLUX_TOKEN` | Admin token, used by the bridge and Grafana | — |
| `GRAFANA_ADMIN_USER` | Grafana admin user | `admin` |
| `GRAFANA_ADMIN_PASSWORD` | Grafana admin password | — |
| `MOSQUITTO_PORT` | Host port published for Mosquitto (optional) | `1883` |
| `INFLUX_PORT` | Host port published for InfluxDB, on `127.0.0.1` only (optional) | `8086` |
| `GRAFANA_PORT` | Host port published for Grafana (optional) | `3000` |
| `GRAFANA_BIND` | Host address Grafana listens on (optional) | `127.0.0.1` |
| `HA_DISCOVERY` | `1` makes the simulated device of `make demo` publish [Home Assistant](#home-assistant) discovery (optional) | `0` |
| `HA_PORT` | Host port of the optional Home Assistant, on `127.0.0.1` only (optional) | `8123` |
| `LOG_LEVEL` | Bridge log level: `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` (optional) | `INFO` |

The `INFLUX_*` variables are applied only on first start (see [troubleshooting](docs/troubleshooting.md#influxdb-rejects-the-token-after-editing-env)). The bridge can also run outside Docker, reading `MQTT_HOST`, `MQTT_PORT` (default `1883`) and `INFLUX_URL` from the environment. If any required variable is missing, the bridge exits at startup and lists all of them.

### Firmware (`firmware/include/config.h`)

| Constant | Description | Default |
|---|---|---|
| `WIFI_SSID` / `WIFI_PASSWORD` | **2.4 GHz** WiFi network | — |
| `MQTT_HOST` | Local IP of the machine running Docker | `192.168.1.100` |
| `MQTT_PORT` | Mosquitto port | `1883` |
| `MQTT_USER` / `MQTT_PASSWORD` | Same values as in `.env` | — |
| `DEVICE_ID` | Unique identifier; used in the topic and the InfluxDB tag | `esp32-01` |
| `DHT_PIN` | DHT22 data GPIO | `4` |
| `READ_INTERVAL_MS` | Interval between readings | `60000` |
| `TEMP_OFFSET_C` / `HUMIDITY_OFFSET` | Calibration added to every reading | `0.0` |
| `NTP_SERVER` | Time server for the `ts` field | `pool.ntp.org` |
| `HA_DISCOVERY` | `1` publishes [Home Assistant](#home-assistant) discovery on every MQTT connection | `0` |

`config.h` is in `.gitignore`. Without it, `pio run` builds with the example values and prints a warning. If the WiFi or MQTT credentials still have their example values, the firmware does not connect and prints a `[config]` message every 5 s.

## Ports

| Service | Port | Reachable from |
|---|---|---|
| Mosquitto | `1883` (`MOSQUITTO_PORT`) | Local network (used by the ESP32 devices) |
| Grafana | `3000` (`GRAFANA_PORT`) | `localhost` only, unless `GRAFANA_BIND` is changed |
| InfluxDB | `8086` (`INFLUX_PORT`) | `localhost` only |
| Home Assistant (optional, `--profile homeassistant`) | `8123` (`HA_PORT`) | `localhost` only |

If you change `MOSQUITTO_PORT`, set the same value in `MQTT_PORT` in the firmware `config.h`. If you change `GRAFANA_PORT`, use it in the dashboard URL: `http://localhost:<GRAFANA_PORT>/d/esp32-climate`.

### Opening Grafana to the local network

By default Grafana only accepts connections from the machine running Docker. To open it from other devices on your network, set this in `.env` and apply it:

```bash
GRAFANA_BIND=0.0.0.0
```

```bash
docker compose up -d --wait
```

Then open `http://<machine-ip>:3000/d/esp32-climate`, where `<machine-ip>` is the same local IP used as `MQTT_HOST`. Use a strong `GRAFANA_ADMIN_PASSWORD` first, and do not expose this port to the internet. To allow a single interface only, use its IP instead of `0.0.0.0`.

## Home Assistant

With `HA_DISCOVERY` on, the sensor appears in Home Assistant by itself through [MQTT discovery](https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery), with no YAML: one device named after `DEVICE_ID` with a temperature and a humidity sensor, fed by the same telemetry topic that reaches Grafana.

1. Turn the option on. On the board, set `#define HA_DISCOVERY 1` in `firmware/include/config.h` and flash again. Without hardware, set `HA_DISCOVERY=1` in `.env` and run `make demo`.
2. In Home Assistant, open **Settings → Devices & services → Add integration → MQTT** and enter this Mosquitto: broker = the machine's IP (the same as `MQTT_HOST`), port = `MOSQUITTO_PORT` (`1883`), username and password = `MQTT_USER` and `MQTT_PASSWORD` from `.env`.
   No Home Assistant yet? `docker compose --profile homeassistant up -d` starts one at <http://localhost:8123> (`HA_PORT`, `localhost` only). Create the user it asks for, then add the MQTT integration with broker `mosquitto` and port `1883`.
3. Open **Settings → Devices & services → MQTT**: the device `esp32-01` (`demo-01` for the demo) has the sensors **Temperature** (°C) and **Humidity** (%), plus two diagnostic sensors — **WiFi signal** (dBm) and **Uptime** (s) — updated with every reading. If three reading intervals pass without one (3 minutes with the default `READ_INTERVAL_MS`, 30 seconds for the demo), they show as unavailable.

The device publishes the configs retained to `homeassistant/sensor/<DEVICE_ID>_<field>/config` (`temperature`, `humidity`, `rssi` and `uptime_s`) every time it connects to MQTT. Characters of `DEVICE_ID` other than letters, digits, `_` and `-` become `_` in those topics. The bridge ignores them.

**Removing the entities.** Turn the option off first, or the device publishes the configs again on its next connection. Then, with Home Assistant connected, send an empty retained message to each topic (replace `esp32-01` with your `DEVICE_ID`, `demo-01` for the demo):

```bash
for s in temperature humidity rssi uptime_s; do
  docker compose exec mosquitto sh -c "mosquitto_pub -u \"\$MQTT_USER\" -P \"\$MQTT_PASSWORD\" -r -n -t homeassistant/sensor/esp32-01_$s/config"
done
```

This Mosquitto has no TLS: credentials and readings travel in clear text, and anyone with the MQTT credentials can add or remove Home Assistant entities. Keep it, and Home Assistant's connection to it, on a trusted local network.

## Limitations

- **v0.1 does not store readings while the MQTT connection is down.** If WiFi or the broker goes down, those readings are lost.
- MQTT runs without TLS: meant for a trusted local network, not for exposing port 1883 to the internet.
- All devices and the bridge share a single MQTT user, with no per-device ACL.
- Only the DHT22 sensor and 2.4 GHz WiFi networks are supported.
- If the ESP32 cannot sync NTP, the bridge uses the receive time as the timestamp.

## Troubleshooting

The most common issues (serial port, 5 GHz WiFi, MQTT credentials, NTP not synced, no data in Grafana) are covered in [docs/troubleshooting.md](docs/troubleshooting.md).

## Roadmap

Planned, each tracked in an issue:

- Flash the firmware from the browser with Web Serial ([#25](https://github.com/Joaquincuevas/esp32-iot-kit/issues/25)).
- Captive portal for WiFi and broker setup, without recompiling ([#26](https://github.com/Joaquincuevas/esp32-iot-kit/issues/26)).
- Automatic device discovery in the dashboard ([#27](https://github.com/Joaquincuevas/esp32-iot-kit/issues/27)).
- YAML sensor catalog (DHT22, BME280, DS18B20, soil moisture, PIR) that generates firmware and Grafana panels. The DS18B20 ([#17](https://github.com/Joaquincuevas/esp32-iot-kit/issues/17)) and BME280 ([#22](https://github.com/Joaquincuevas/esp32-iot-kit/issues/22)) driver work comes first and will be ported to the catalog.

Larger items, open for design discussion:

- Alerts and anomaly detection ([#44](https://github.com/Joaquincuevas/esp32-iot-kit/issues/44)).
- Deep sleep for battery operation ([#41](https://github.com/Joaquincuevas/esp32-iot-kit/issues/41)).
- Offline buffer that keeps readings while WiFi or MQTT is down ([#42](https://github.com/Joaquincuevas/esp32-iot-kit/issues/42)).
- Signed OTA updates ([#43](https://github.com/Joaquincuevas/esp32-iot-kit/issues/43)).

The full plan is in [ROADMAP.md](ROADMAP.md).

## Contributing

Issues and PRs are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) to set up the environment and run the tests.
Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Contributors

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Joaquincuevas"><img src="https://avatars.githubusercontent.com/u/104908303?v=4&size=80" width="80px" height="80px" alt="Joaquín Cuevas"/><br /><sub><b>Joaquín Cuevas</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Code">💻</a> <a href="#example-Joaquincuevas" title="Examples">💡</a> <a href="#infra-Joaquincuevas" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Documentation">📖</a> <a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Tests">⚠️</a> <a href="#maintenance-Joaquincuevas" title="Maintenance">🚧</a> <a href="#translation-Joaquincuevas" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/NginxL"><img src="https://avatars.githubusercontent.com/u/8777777?v=4&size=80" width="80px" height="80px" alt="NginxL"/><br /><sub><b>NginxL</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=NginxL" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/haseemajaz"><img src="https://avatars.githubusercontent.com/u/41672065?v=4&size=80" width="80px" height="80px" alt="Haseem Ajaz"/><br /><sub><b>Haseem Ajaz</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=haseemajaz" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mahdi-taghi"><img src="https://avatars.githubusercontent.com/u/106886609?v=4&size=80" width="80px" height="80px" alt="Mahdi Taghi"/><br /><sub><b>Mahdi Taghi</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=mahdi-taghi" title="Documentation">📖</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

## Sibling projects

- [**ridgehop**](https://github.com/Joaquincuevas/ridgehop): an MCP server that tells AI agents whether a LoRa /
  Meshtastic link will reach over real terrain, and where to put a repeater.
- [**clarent**](https://github.com/Joaquincuevas/clarent): classic decision and engineering methods (CIA's ACH,
  Kepner-Tregoe, TRIZ, control charts) as tools that compute, for developers and AI agents.

## License

[MIT](LICENSE) © 2026 Joaquin
