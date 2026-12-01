"""Bridge against a real Mosquitto broker; skipped unless MQTT_HOST is set.

Point it at a throwaway broker as CONTRIBUTING.md shows: a running bridge on the same broker would write the
test readings to InfluxDB.
"""

import os
import socket
import threading
import time
import uuid

import paho.mqtt.client as mqtt
import pytest

from bridge import Bridge, create_mqtt_client

pytestmark = pytest.mark.skipif(
    not os.environ.get("MQTT_HOST"), reason="needs a running Mosquitto: set MQTT_HOST, MQTT_USER and MQTT_PASSWORD"
)

TIMEOUT = 10
TOPIC = "devices/esp32-it/telemetry"


class RecordingWriteApi:
    def __init__(self):
        self.records = []
        self.written = threading.Event()

    def write(self, bucket, record):
        self.records.append((bucket, record))
        self.written.set()


@pytest.fixture(scope="session")
def broker():
    config = {
        "MQTT_HOST": os.environ["MQTT_HOST"],
        "MQTT_PORT": int(os.environ.get("MQTT_PORT") or 1883),
        "MQTT_USER": os.environ["MQTT_USER"],
        "MQTT_PASSWORD": os.environ["MQTT_PASSWORD"],
    }
    deadline = time.monotonic() + 30
    while True:
        try:
            socket.create_connection((config["MQTT_HOST"], config["MQTT_PORT"]), timeout=1).close()
            return config
        except OSError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.5)


def start(config, write_api, client_id):
    """Run the bridge's own MQTT client and return it with a semaphore released on every SUBACK."""
    client = create_mqtt_client(config, Bridge(write_api, "telemetry"), client_id=client_id)
    subscribed = threading.Semaphore(0)
    bridge_on_subscribe = client.on_subscribe

    def on_subscribe(*args):
        bridge_on_subscribe(*args)
        subscribed.release()

    client.on_subscribe = on_subscribe
    client.connect(config["MQTT_HOST"], config["MQTT_PORT"])
    client.loop_start()
    return client, subscribed


@pytest.fixture
def bridge(broker):
    write_api = RecordingWriteApi()
    client_id = f"bridge-test-{uuid.uuid4().hex[:8]}"
    client, subscribed = start(broker, write_api, client_id)
    assert subscribed.acquire(timeout=TIMEOUT), "bridge never subscribed"
    yield write_api, client_id, subscribed
    client.disconnect()
    client.loop_stop()


def publish(config, payload, client_id=None):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id or "")
    client.username_pw_set(config["MQTT_USER"], config["MQTT_PASSWORD"])
    client.connect(config["MQTT_HOST"], config["MQTT_PORT"])
    client.loop_start()
    if payload is not None:
        client.publish(TOPIC, payload, qos=1).wait_for_publish(TIMEOUT)
    client.disconnect()
    client.loop_stop()


def test_telemetry_published_to_broker_is_written(broker, bridge):
    write_api, _, _ = bridge
    publish(broker, b'{"temperature":21.5,"humidity":40.2,"ts":1762170000}')
    assert write_api.written.wait(TIMEOUT)
    bucket, point = write_api.records[0]
    assert bucket == "telemetry"
    assert point.to_line_protocol() == "climate,device_id=esp32-it humidity=40.2,temperature=21.5 1762170000"


def test_invalid_message_does_not_stop_the_bridge(broker, bridge, caplog):
    write_api, _, _ = bridge
    with caplog.at_level("WARNING", logger="bridge"):
        publish(broker, b"not json")
        publish(broker, b'{"temperature":22,"humidity":41}')
        assert write_api.written.wait(TIMEOUT)
    assert len(write_api.records) == 1
    assert "Dropped message" in caplog.text


def test_subscription_is_restored_after_the_broker_drops_the_bridge(broker, bridge):
    write_api, client_id, subscribed = bridge
    # A second client with the same id makes Mosquitto close the bridge's connection.
    publish(broker, None, client_id=client_id)
    assert subscribed.acquire(timeout=TIMEOUT), "bridge did not subscribe again after reconnecting"
    publish(broker, b'{"temperature":23,"humidity":42}')
    assert write_api.written.wait(TIMEOUT)


def test_wrong_password_is_refused(broker, caplog):
    config = {**broker, "MQTT_PASSWORD": "wrong-password"}
    with caplog.at_level("ERROR", logger="bridge"):
        client, subscribed = start(config, RecordingWriteApi(), f"bridge-test-{uuid.uuid4().hex[:8]}")
        try:
            deadline = time.monotonic() + TIMEOUT
            while "MQTT connection refused" not in caplog.text and time.monotonic() < deadline:
                time.sleep(0.1)
        finally:
            client.disconnect()
            client.loop_stop()
    assert "MQTT connection refused" in caplog.text
    assert not subscribed.acquire(blocking=False)
