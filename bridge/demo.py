"""Simulated device for trying the stack without an ESP32: same topic and payload as the firmware."""

import json
import logging
import math
import os
import random
import re
import signal
import sys
import threading
import time

DEVICE_ID = "demo-01"
DAY = 24 * 3600
# Same fields, order and units as firmware/include/ha_discovery.h, so both publish byte-identical configs.
HA_SENSORS = (
    ("temperature", "Temperature", "temperature", "°C", None),
    ("humidity", "Humidity", "humidity", "%", None),
    ("rssi", "WiFi signal", "signal_strength", "dBm", "diagnostic"),
    ("uptime_s", "Uptime", "duration", "s", "diagnostic"),
)

log = logging.getLogger("demo")


def reading(ts, rng, boot_ts=None):
    """A plausible indoor reading: warmest around 15:00 UTC, humidity moving the other way, plus sensor noise."""
    cycle = math.sin(2 * math.pi * (ts % DAY - 9 * 3600) / DAY)
    rssi = max(-120, min(0, round(-58 + rng.gauss(0, 2.5))))
    uptime_s = max(0, int(ts) - int(boot_ts)) if boot_ts is not None else int(ts) % DAY
    return {
        "temperature": round(22.0 + 4.0 * cycle + rng.gauss(0, 0.15), 2),
        "humidity": round(50.0 - 12.0 * cycle + rng.gauss(0, 0.6), 2),
        "rssi": int(rssi),
        "uptime_s": int(uptime_s),
        "ts": int(ts),
    }


def history(now, hours, step, rng, boot_ts=None):
    """Readings for the last `hours`, oldest first, so the dashboard has a curve from the first minute."""
    start = int(now) - int(hours * 3600)
    if boot_ts is None:
        boot_ts = start - 3600
    return [reading(ts, rng, boot_ts=boot_ts) for ts in range(start, int(now), step)]


def discovery_configs(device_id, interval_s):
    """Home Assistant MQTT discovery (topic, payload) pairs for all sensors, read from the telemetry topic."""
    object_id = re.sub(r"[^a-zA-Z0-9_-]", "_", device_id)
    if not object_id:
        raise ValueError("device id is empty")
    configs = []
    for key, name, device_class, unit, entity_category in HA_SENSORS:
        unique_id = f"{object_id}_{key}"
        config = {
            "name": name,
            "unique_id": unique_id,
            "state_topic": f"devices/{device_id}/telemetry",
            "value_template": f"{{{{ value_json.{key} }}}}",
            "device_class": device_class,
            "state_class": "measurement",
            "unit_of_measurement": unit,
        }
        if entity_category:
            config["entity_category"] = entity_category
        # Readings may miss two intervals before Home Assistant shows the sensor as unavailable.
        config["expire_after"] = 3 * interval_s
        config["device"] = {
            "identifiers": [device_id],
            "name": device_id,
            "manufacturer": "esp32-iot-kit",
            "model": "ESP32 + DHT22",
        }
        config["origin"] = {"name": "esp32-iot-kit", "support_url": "https://github.com/Joaquincuevas/esp32-iot-kit"}
        payload = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
        configs.append((f"homeassistant/sensor/{unique_id}/config", payload))
    return configs


def main():
    import paho.mqtt.client as mqtt

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    topic = f"devices/{DEVICE_ID}/telemetry"
    interval = int(os.environ.get("DEMO_INTERVAL_S") or 10)
    hours = float(os.environ.get("DEMO_HISTORY_H") or 24)
    ha_discovery = os.environ.get("HA_DISCOVERY") == "1"
    rng = random.Random()
    connected, stop = threading.Event(), threading.Event()

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connection refused: %s (check MQTT_USER and MQTT_PASSWORD)", reason_code)
            return
        if ha_discovery:
            # Retained, and sent again after every reconnect, so Home Assistant finds the device whenever it starts.
            for config_topic, payload in discovery_configs(DEVICE_ID, interval):
                client.publish(config_topic, payload, qos=1, retain=True)
            log.info("Published Home Assistant discovery configs for %s", DEVICE_ID)
        connected.set()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="esp32-iot-kit-demo")
    client.username_pw_set(os.environ["MQTT_USER"], os.environ["MQTT_PASSWORD"])
    client.on_connect = on_connect
    client.max_queued_messages_set(0)  # unlimited, so the history is never dropped
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    client.connect_async(os.environ["MQTT_HOST"], int(os.environ.get("MQTT_PORT") or 1883))
    client.loop_start()
    if not connected.wait(timeout=30):
        client.loop_stop()
        sys.exit("Could not connect to MQTT within 30 s")

    now = time.time()
    boot_ts = int(now) - int(hours * 3600) - 3600
    past = history(now, hours, 300, rng, boot_ts=boot_ts)
    for item in past:
        client.publish(topic, json.dumps(item), qos=1)
    log.info("Sent %d simulated readings for the last %g h as %s", len(past), hours, DEVICE_ID)

    while not stop.is_set():
        item = reading(time.time(), rng, boot_ts=boot_ts)
        client.publish(topic, json.dumps(item), qos=1)
        log.info(
            "%s temperature=%.2f humidity=%.2f rssi=%d uptime_s=%d",
            DEVICE_ID,
            item["temperature"],
            item["humidity"],
            item["rssi"],
            item["uptime_s"],
        )
        stop.wait(interval)
    client.disconnect()
    client.loop_stop()


if __name__ == "__main__":
    main()
