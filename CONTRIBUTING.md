# Contributing

[Leer en español](docs/es/CONTRIBUTING.md)

Thanks for your interest. This template prioritizes being **clear and easy to use**: a change that makes it harder to understand needs a very good reason.

## From zero to your first PR (~15 minutes, no ESP32 needed)

1. **Pick an issue** from the [good first issues](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue)
   and comment to claim it. Each lists the files to touch, acceptance criteria and a hint.
2. **Get an environment.** Either:
   - [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/esp32-iot-kit?quickstart=1):
     the devcontainer installs PlatformIO, the bridge dependencies and Docker, then runs `make test`; or
   - locally: Python 3.12, Docker, and PlatformIO (`pip install platformio`; the Makefile falls back to
     `uvx --from platformio pio` if you have [uv](https://docs.astral.sh/uv/) instead).
3. **One command for the checks:**
   ```bash
   make test   # firmware build (real board + Wokwi simulator), bridge unit tests, compose config
   make help   # the other targets: integration, stack, wokwi
   ```
4. **Change, test, commit** on a branch (`git switch -c fix/short-name`); add an `Unreleased` line to the CHANGELOG.
5. **Open the PR** with `Closes #N`. You'll get a first review within 48 hours.

Stuck? Ask in the issue or in [Discussions → Q&A](https://github.com/Joaquincuevas/esp32-iot-kit/discussions/categories/q-a).

## Architecture in one page

```
ESP32 (firmware/)                         Docker Compose (compose.yaml, infra/)
┌───────────────────────────┐   MQTT     ┌──────────────┐  paho   ┌────────────────┐  line protocol  ┌──────────┐
│ main.cpp                  │ ─────────▶ │ Mosquitto    │ ──────▶ │ bridge.py      │ ──────────────▶ │ InfluxDB │
│  DHT22 read every         │ devices/   │ password auth│         │ parse_message: │                 │ bucket   │
│  READ_INTERVAL_MS         │ <id>/      │ (infra/      │         │ validates JSON │                 └────┬─────┘
│  WiFi/MQTT backoff        │ telemetry  │  mosquitto)  │         │ and ranges     │                      │ Flux
│  NTP timestamps           │            └──────────────┘         └────────────────┘                 ┌────▼─────┐
│ config.h (or .example /   │                                                                         │ Grafana  │
│  .wokwi for the simulator)│                                                                         │ dashboard│
└───────────────────────────┘                                                                         └──────────┘
```

| Part | Files | Tests |
|---|---|---|
| Firmware | `firmware/src/main.cpp`, `firmware/include/config*.h`, `platformio.ini` (envs `esp32dev`, `wokwi`) | builds in CI; simulated in Wokwi when the token is set |
| Message format | `devices/<DEVICE_ID>/telemetry`, JSON `{"temperature", "humidity", "ts"?}` | `bridge/test_bridge.py` |
| Bridge | `bridge/bridge.py` (config from env, validation, write to InfluxDB) | `bridge/test_bridge.py`, `test_integration.py` |
| Broker | `infra/mosquitto/` (entrypoint creates users from `.env`, refuses `change-me-*`) | `infra/mosquitto/test_entrypoint.sh` |
| Dashboards | `infra/grafana/` (provisioned datasource and dashboard JSON) | loads on `docker compose up` |

**Simulator.** `firmware/diagram.json` + `wokwi.toml` run the firmware in [Wokwi](https://wokwi.com) with a virtual DHT22,
the open `Wokwi-GUEST` WiFi and the public `test.mosquitto.org` broker (`include/config.wokwi.h`). Locally: build with
`make wokwi` and open `diagram.json` with the Wokwi VS Code extension. In CI the `wokwi` job runs it when the
`WOKWI_CLI_TOKEN` secret is set (maintainer setting; fork PRs skip it).

## Before you start

- Follow the [Code of Conduct](CODE_OF_CONDUCT.md) in all project spaces.
- For bugs, open an issue with: board, repo version, serial log (`pio device monitor`) and/or `docker compose logs bridge`. **Remove passwords and tokens** before pasting logs.
- For new features, open an issue first to discuss it; check the [Roadmap](README.md#roadmap).

## Development environment

```bash
# Firmware: must build without config.h (it falls back to config.example.h)
cd firmware && pio run

# Bridge: tests with Python 3.12
cd bridge && pip install -r requirements.txt pytest && pytest -q
# or without a local Python 3.12:
docker run --rm -v "$PWD/bridge:/app" -w /app python:3.12 sh -c "pip install -r requirements.txt pytest && pytest -q"
# Bridge against a real Mosquitto (needs .env with a real MQTT_PASSWORD). It uses a throwaway
# broker on port 18830 so test readings never reach a stack you have running.
docker compose -p esp32-iot-kit-test run -d --rm --name esp32-iot-kit-test-broker -p 18830:1883 mosquitto
(set -a && . ./.env && cd bridge && MQTT_HOST=localhost MQTT_PORT=18830 pytest -q test_integration.py)
docker stop esp32-iot-kit-test-broker && docker volume rm esp32-iot-kit-test_mosquitto-data && docker network rm esp32-iot-kit-test_default

# Full stack
cp .env.example .env && docker compose config -q   # validates without starting anything
sh infra/mosquitto/test_entrypoint.sh
docker compose up -d
```

## Pull requests

1. Create a branch from `main`.
2. Keep the PR focused on a single change.
3. If you change the MQTT message format, update `parse_message` in the bridge, its tests and the README.
4. If you change configuration, update `config.example.h` or `.env.example` and the README table.
5. Add an entry under `Unreleased` in [CHANGELOG.md](CHANGELOG.md).
6. CI (`pio run` for every env, `pytest`, the bridge integration test against Mosquitto, `docker compose config`, the Mosquitto shell test and, when configured, the Wokwi simulation) must pass.

## Style

- **Firmware:** Arduino-framework C++, no new dependencies if a few lines will do. Comment the *why*, not the *what*.
- **Bridge:** Python 3.12, standard library plus `paho-mqtt` and `influxdb-client` only. Configuration through environment variables only.
- **Secrets:** never in code or commits. Use placeholders in `*.example` files.
- **Commits:** in English and imperative mood (`Add ...`, `Fix ...`).

By contributing, you agree that your code is published under the [MIT license](LICENSE).
