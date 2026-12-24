"""Simulated device for trying the stack without an ESP32: same topic and payload as the firmware."""

import json
import logging
import math
import os
import random
import signal
import sys
import threading
import time

DEVICE_ID = "demo-01"
DAY = 24 * 3600

log = logging.getLogger("demo")


def reading(ts, rng):
    """A plausible indoor reading: warmest around 15:00 UTC, humidity moving the other way, plus sensor noise."""
    cycle = math.sin(2 * math.pi * (ts % DAY - 9 * 3600) / DAY)
    return {
        "temperature": round(22.0 + 4.0 * cycle + rng.gauss(0, 0.15), 2),
        "humidity": round(50.0 - 12.0 * cycle + rng.gauss(0, 0.6), 2),
        "ts": int(ts),
    }


def history(now, hours, step, rng):
    """Readings for the last `hours`, oldest first, so the dashboard has a curve from the first minute."""
    start = int(now) - int(hours * 3600)
    return [reading(ts, rng) for ts in range(start, int(now), step)]


def main():
    import paho.mqtt.client as mqtt

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    topic = f"devices/{DEVICE_ID}/telemetry"
    interval = int(os.environ.get("DEMO_INTERVAL_S") or 10)
    hours = float(os.environ.get("DEMO_HISTORY_H") or 24)
    rng = random.Random()
    connected, stop = threading.Event(), threading.Event()

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connection refused: %s (check MQTT_USER and MQTT_PASSWORD)", reason_code)
            return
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

    past = history(time.time(), hours, 300, rng)
    for item in past:
        client.publish(topic, json.dumps(item), qos=1)
    log.info("Sent %d simulated readings for the last %g h as %s", len(past), hours, DEVICE_ID)

    while not stop.is_set():
        item = reading(time.time(), rng)
        client.publish(topic, json.dumps(item), qos=1)
        log.info("%s temperature=%.2f humidity=%.2f", DEVICE_ID, item["temperature"], item["humidity"])
        stop.wait(interval)
    client.disconnect()
    client.loop_stop()


if __name__ == "__main__":
    main()
