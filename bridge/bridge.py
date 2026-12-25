"""MQTT -> InfluxDB 2 bridge for esp32-iot-kit telemetry."""

import json
import logging
import os
import signal
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WriteOptions, WritePrecision

TOPIC = "devices/+/telemetry"
MEASUREMENT = "climate"
# DHT22 datasheet limits; anything outside is a wiring or sensor fault.
TEMP_RANGE = (-40.0, 80.0)
HUMIDITY_RANGE = (0.0, 100.0)
# WiFi RSSI in dBm and monotonic uptime in seconds (signed 64-bit max for InfluxDB integers).
RSSI_RANGE = (-120, 0)
UPTIME_RANGE = (0, 2**63 - 1)

REQUIRED_ENV = (
    "MQTT_HOST",
    "MQTT_USER",
    "MQTT_PASSWORD",
    "INFLUX_URL",
    "INFLUX_TOKEN",
    "INFLUX_ORG",
    "INFLUX_BUCKET",
)

# Prefix of the values in .env.example; starting with them would leave the stack with known credentials.
PLACEHOLDER_PREFIX = "change-me"

log = logging.getLogger("bridge")


def parse_message(topic, payload, received_at):
    """Return a reading dict or raise ValueError describing why the message was rejected."""
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != "devices" or parts[2] != "telemetry" or not parts[1]:
        raise ValueError(f"unexpected topic {topic!r}")

    try:
        data = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"invalid JSON: {e}") from None
    if not isinstance(data, dict):
        raise ValueError("payload is not a JSON object")

    reading = {"device_id": parts[1]}
    for field, (lo, hi) in (("temperature", TEMP_RANGE), ("humidity", HUMIDITY_RANGE)):
        value = data.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} missing or not a number: {value!r}")
        if not lo <= value <= hi:
            raise ValueError(f"{field}={value} outside [{lo}, {hi}]")
        reading[field] = float(value)

    ts = data.get("ts")
    if ts is None:
        ts = received_at
    elif isinstance(ts, bool) or not isinstance(ts, int) or ts <= 0:
        raise ValueError(f"ts must be a positive integer epoch in seconds: {ts!r}")
    reading["ts"] = ts

    for field, (lo, hi) in (("rssi", RSSI_RANGE), ("uptime_s", UPTIME_RANGE)):
        if field not in data:
            continue
        value = data[field]
        if isinstance(value, bool) or not isinstance(value, int):
            log.warning("Dropped %s on %s: not an integer (%r)", field, topic, value)
            continue
        if not lo <= value <= hi:
            log.warning("Dropped %s on %s: %d outside [%d, %d]", field, topic, value, lo, hi)
            continue
        reading[field] = int(value)

    return reading


class ConfigError(Exception):
    pass


def load_config(environ):
    """Read settings from the environment, reporting every problem at once."""
    missing = [name for name in REQUIRED_ENV if not environ.get(name)]
    if missing:
        raise ConfigError(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". With Docker Compose, copy .env.example to .env and fill it in."
        )
    placeholders = [name for name in REQUIRED_ENV if environ[name].startswith(PLACEHOLDER_PREFIX)]
    if placeholders:
        raise ConfigError(
            "These variables still have their example value: "
            + ", ".join(placeholders)
            + ". Set real ones in .env (for example with: openssl rand -hex 24)."
        )
    config = {name: environ[name] for name in REQUIRED_ENV}
    raw_level = (environ.get("LOG_LEVEL") or "INFO").upper()
    levels = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    level = levels.get(raw_level)
    if level is None:
        raise ConfigError(
            f"LOG_LEVEL must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL, got {raw_level!r}"
        )
    config["LOG_LEVEL"] = level
    raw_port = environ.get("MQTT_PORT") or "1883"
    try:
        config["MQTT_PORT"] = int(raw_port)
    except ValueError:
        raise ConfigError(f"MQTT_PORT must be an integer, got {raw_port!r}") from None
    return config


class Bridge:
    """MQTT callbacks, kept apart from main() so they can be tested without a broker."""

    def __init__(self, write_api, bucket, ready_file=None):
        self.write_api = write_api
        self.bucket = bucket
        self.ready_file = ready_file

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connection refused: %s (check MQTT_USER and MQTT_PASSWORD)", reason_code)
            return
        # Subscribing here, not once at startup, restores the subscription after every reconnect.
        log.info("MQTT connected, subscribing to %s", TOPIC)
        client.subscribe(TOPIC, qos=1)

    def on_subscribe(self, client, userdata, mid, reason_codes, properties):
        if not reason_codes or any(reason.is_failure for reason in reason_codes):
            log.error("MQTT subscription to %s refused: %s", TOPIC, reason_codes)
            return
        if self.ready_file is not None:
            self.ready_file.touch()

    def on_disconnect(self, client, userdata, flags, reason_code, properties):
        if self.ready_file is not None:
            self.ready_file.unlink(missing_ok=True)
        if reason_code != 0:
            log.warning("MQTT disconnected (%s), reconnecting", reason_code)

    def on_message(self, client, userdata, msg):
        try:
            r = parse_message(msg.topic, msg.payload, int(time.time()))
        except ValueError as e:
            log.warning("Dropped message on %s: %s", msg.topic, e)
            return
        point = (
            Point(MEASUREMENT)
            .tag("device_id", r["device_id"])
            .field("temperature", r["temperature"])
            .field("humidity", r["humidity"])
            .time(r["ts"], WritePrecision.S)
        )
        for field in ("rssi", "uptime_s"):
            if field in r:
                point = point.field(field, r[field])
        self.write_api.write(bucket=self.bucket, record=point)
        extras = "".join(f" {k}={r[k]}" for k in ("rssi", "uptime_s") if k in r)
        log.info("%s temperature=%.2f humidity=%.2f%s ts=%d", r["device_id"], r["temperature"], r["humidity"], extras, r["ts"])


def create_mqtt_client(config, handlers, client_id="esp32-iot-kit-bridge"):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    client.username_pw_set(config["MQTT_USER"], config["MQTT_PASSWORD"])
    client.on_connect = handlers.on_connect
    client.on_subscribe = handlers.on_subscribe
    client.on_disconnect = handlers.on_disconnect
    client.on_message = handlers.on_message
    client.reconnect_delay_set(min_delay=1, max_delay=60)
    return client


def main():
    ready_path = os.environ.get("BRIDGE_READY_FILE")
    ready_file = Path(ready_path) if ready_path else None
    if ready_file is not None:
        ready_file.unlink(missing_ok=True)

    try:
        config = load_config(os.environ)
    except ConfigError as e:
        sys.exit(str(e))
    logging.basicConfig(level=config["LOG_LEVEL"], format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    influx = InfluxDBClient(url=config["INFLUX_URL"], token=config["INFLUX_TOKEN"], org=config["INFLUX_ORG"])
    # Batching mode retries failed writes with backoff, so a short InfluxDB outage loses nothing.
    write_api = influx.write_api(
        write_options=WriteOptions(batch_size=100, flush_interval=1_000),
        error_callback=lambda conf, data, err: log.error("InfluxDB write failed: %s", err),
        retry_callback=lambda conf, data, err: log.warning("InfluxDB write retry: %s", err),
    )
    client = create_mqtt_client(config, Bridge(write_api, config["INFLUX_BUCKET"], ready_file))

    signal.signal(signal.SIGTERM, lambda *_: client.disconnect())

    host, port = config["MQTT_HOST"], config["MQTT_PORT"]
    log.info("Connecting to MQTT %s:%d", host, port)
    client.connect_async(host, port)
    try:
        client.loop_forever(retry_first_connection=True)
    except KeyboardInterrupt:
        pass
    finally:
        if ready_file is not None:
            ready_file.unlink(missing_ok=True)
        log.info("Shutting down, flushing pending writes")
        write_api.close()
        influx.close()


if __name__ == "__main__":
    main()
