# One command for contributors: `make test` builds the firmware (no hardware needed), runs the bridge tests and
# validates the Docker stack config. Other targets are shortcuts for the steps in CONTRIBUTING.md.
PIO ?= $(shell command -v pio 2>/dev/null || echo "uvx --from platformio pio")
PYTHON ?= python3

.PHONY: test firmware bridge compose stack demo demo-stop readings integration wokwi help

test: firmware bridge compose ## everything CI checks except the Docker integration test

firmware: ## build every PlatformIO env (real board and Wokwi simulator)
	cd firmware && $(PIO) run

bridge: ## bridge unit tests
	cd bridge && $(PYTHON) -m pytest -q test_bridge.py test_demo.py

compose: ## validate compose config and the Mosquitto entrypoint (no containers started)
	@test -f .env || cp .env.example .env
	docker compose config -q
	sh infra/mosquitto/test_entrypoint.sh

integration: ## bridge against a real throwaway Mosquitto (needs Docker and a real MQTT_PASSWORD in .env)
	docker compose up -d mosquitto
	cd bridge && $(PYTHON) -m pytest -v test_integration.py

stack: ## start Mosquitto, InfluxDB, Grafana and the bridge
	docker compose up -d --wait

demo: ## try the whole stack without an ESP32: creates .env if needed and sends simulated readings
	sh scripts/new_env.sh
	docker compose --profile demo up -d --build --wait
	@echo "Open http://localhost:3000/d/esp32-climate (user and password: GRAFANA_ADMIN_* in .env)"

demo-stop: ## stop the simulated device and leave the rest of the stack running
	docker compose --profile demo rm -sf demo

readings: ## show the latest readings stored in InfluxDB
	docker compose exec -T influxdb sh -c 'influx query --org "$$DOCKER_INFLUXDB_INIT_ORG" --token "$$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN" "from(bucket: \"$$DOCKER_INFLUXDB_INIT_BUCKET\") |> range(start: -15m) |> filter(fn: (r) => r._measurement == \"climate\") |> keep(columns: [\"_time\", \"device_id\", \"_field\", \"_value\"]) |> tail(n: 2)"'

wokwi: ## build the simulator firmware; open firmware/diagram.json with the Wokwi VS Code extension to run it
	cd firmware && $(PIO) run -e wokwi

help:
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'
