# One command for contributors: `make test` builds the firmware (no hardware needed), runs the bridge tests and
# validates the Docker stack config. Other targets are shortcuts for the steps in CONTRIBUTING.md.
PIO ?= $(shell command -v pio 2>/dev/null || echo "uvx --from platformio pio")
PYTHON ?= python3

.PHONY: test firmware bridge compose stack integration wokwi help

test: firmware bridge compose ## everything CI checks except the Docker integration test

firmware: ## build every PlatformIO env (real board and Wokwi simulator)
	cd firmware && $(PIO) run

bridge: ## bridge unit tests
	cd bridge && $(PYTHON) -m pytest -q test_bridge.py

compose: ## validate compose config and the Mosquitto entrypoint (no containers started)
	@test -f .env || cp .env.example .env
	docker compose config -q
	sh infra/mosquitto/test_entrypoint.sh

integration: ## bridge against a real throwaway Mosquitto (needs Docker and a real MQTT_PASSWORD in .env)
	docker compose up -d mosquitto
	cd bridge && $(PYTHON) -m pytest -v test_integration.py

stack: ## start Mosquitto, InfluxDB, Grafana and the bridge
	docker compose up -d --wait

wokwi: ## build the simulator firmware; open firmware/diagram.json with the Wokwi VS Code extension to run it
	cd firmware && $(PIO) run -e wokwi

help:
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'
